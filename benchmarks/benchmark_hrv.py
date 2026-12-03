"""Measure ACF scaling and isolated end-to-end HRV runtimes on Linux."""

import argparse
import hashlib
import io
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from collections.abc import Callable
from pathlib import Path

import numpy as np
import scipy

from hrv.metrics import ACF_FFT_THRESHOLD, calculate_acf
from hrv.models import FloatArray

SIZES = (330, 2048, 8192, 50_000, 100_000)
DIRECT_LIMIT = 8192
SEED = 42
DEFAULT_REPEATS = 5
TIMEOUT_SECONDS = 300
KIB_PER_MIB = 1024
ERROR_TAIL_CHARS = 4000
EXPECTED_PLOTS = 18
THREAD_VARIABLES = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
ROOT = Path(__file__).resolve().parents[1]


def _direct_acf(intervals: FloatArray) -> FloatArray:
    centered = intervals - intervals.mean()
    energy = float(np.sum(centered**2))
    if not energy:
        return np.full(intervals.shape, math.nan, dtype=np.float64)
    return np.asarray(
        np.correlate(centered, centered, mode="full")[centered.size - 1 :] / energy,
        dtype=np.float64,
    )


def _measure_acf(
    function: Callable[[FloatArray], FloatArray], intervals: FloatArray, repeats: int
) -> list[float]:
    function(intervals)  # Warm-up, not measured.
    times = []
    for _ in range(repeats):
        started = time.perf_counter()
        function(intervals)
        times.append(time.perf_counter() - started)
    return times


def _benchmark_acf(repeats: int) -> list[dict[str, object]]:
    rows = []
    for size in SIZES:
        intervals = np.random.default_rng(SEED).normal(800.0, 30.0, size)
        fast = _measure_acf(calculate_acf, intervals, repeats)
        direct = None
        if size <= DIRECT_LIMIT:
            np.testing.assert_allclose(
                calculate_acf(intervals), _direct_acf(intervals), rtol=1e-10, atol=1e-12
            )
            direct = _measure_acf(_direct_acf, intervals, repeats)
        rows.append({"n": size, "current_seconds": fast, "direct_seconds": direct})
    return rows


def _git(*arguments: str) -> bytes:
    return subprocess.run(["git", *arguments], cwd=ROOT, check=True, capture_output=True).stdout


def _snapshot(ref: str, target: Path) -> str:
    commit = _git("rev-parse", "--verify", f"{ref}^{{commit}}").decode().strip()
    archive = _git("archive", "--format=zip", commit, "hrv")
    with zipfile.ZipFile(io.BytesIO(archive)) as source:
        source.extractall(target)
    return commit


def _run_workflow(snapshot: Path, work: Path, env: dict[str, str]) -> dict[str, object]:
    work.mkdir()
    shutil.copytree(snapshot / "hrv", work / "hrv")
    output = work / "output"
    output.mkdir()
    measurement = work / "resource.txt"
    with (work / "console.log").open("wb") as log:
        started = time.perf_counter()
        result = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "%M",
                "-o",
                str(measurement),
                sys.executable,
                "hrv/hrv_analysis.py",
            ],
            cwd=work,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=TIMEOUT_SECONDS,
            check=False,
        )
        elapsed = time.perf_counter() - started
    if result.returncode:
        details = (work / "console.log").read_text(encoding="utf-8", errors="replace")
        raise RuntimeError(f"Workflow failed ({result.returncode}):\n{details[-ERROR_TAIL_CHARS:]}")
    if (
        not (output / "hrv_summary.csv").is_file()
        or len(list(output.glob("*.png"))) != EXPECTED_PLOTS
    ):
        raise RuntimeError("Workflow did not generate its expected CSV and 18 plots")
    peak_kib = int(measurement.read_text(encoding="utf-8").strip())
    return {
        "wall_seconds": elapsed,
        "peak_rss_mib": peak_kib / KIB_PER_MIB,
        "summary_sha256": hashlib.sha256((output / "hrv_summary.csv").read_bytes()).hexdigest(),
    }


def _benchmark_workflows(refs: list[str], repeats: int) -> list[dict[str, object]]:
    if not Path("/usr/bin/time").is_file():
        raise RuntimeError("GNU time is required at /usr/bin/time for full benchmarks")
    with tempfile.TemporaryDirectory(prefix="hrv_benchmark_") as directory:
        root = Path(directory)
        env = {**os.environ, **dict.fromkeys(THREAD_VARIABLES, "1"), "MPLBACKEND": "Agg"}
        env["MPLCONFIGDIR"] = str(root / "matplotlib-cache")
        snapshots = [root / f"snapshot_{index}" for index in range(len(refs))]
        commits = [_snapshot(ref, path) for ref, path in zip(refs, snapshots, strict=True)]
        measurements: list[list[dict[str, object]]] = [[] for _ in refs]
        for index, snapshot in enumerate(snapshots):
            _run_workflow(snapshot, root / f"warmup_{index}", env)
        for repeat in range(repeats):
            order = list(range(len(refs)))
            if repeat % 2:
                order.reverse()
            for index in order:
                run = _run_workflow(snapshots[index], root / f"run_{repeat}_{index}", env)
                measurements[index].append(run)
        return [
            {"ref": ref, "commit": commit, "runs": runs}
            for ref, commit, runs in zip(refs, commits, measurements, strict=True)
        ]


def _metadata() -> dict[str, object]:
    return {
        "python": sys.version,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "acf_threshold": ACF_FFT_THRESHOLD,
        "head": _git("rev-parse", "HEAD").decode().strip(),
        "working_tree": _git("status", "--porcelain").decode().strip(),
        "microbenchmark_thread_env": {name: os.environ.get(name) for name in THREAD_VARIABLES},
    }


def main() -> None:
    """Run requested benchmarks and save raw measurements as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("acf", "full", "all"), default="all")
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS)
    parser.add_argument("--ref", action="append", help="Git commit/ref for full runs; repeatable")
    parser.add_argument("--output", type=Path, default=ROOT / "output" / "benchmark.json")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    data: dict[str, object] = {"environment": _metadata(), "repeats": args.repeats}
    if args.mode in ("acf", "all"):
        data["acf"] = _benchmark_acf(args.repeats)
    if args.mode in ("full", "all"):
        data["workflows"] = _benchmark_workflows(
            args.ref or ["dc20268", "ba02739", "HEAD"], args.repeats
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sys.stdout.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
