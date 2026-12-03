"""Regression checks for the HRV workflow and documented fixes."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures"
PLOT_TYPES = ("acf", "hist", "pulsogram", "rhythmogram", "scatter", "spectrum")
SUBJECT_IDS = ("subject_01", "subject_02", "subject_03")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def test_current_workflow(tmp_path: Path) -> None:
    """Check the corrected CSV and all 18 expected plots in an isolated run."""
    shutil.copytree(
        PROJECT_ROOT / "hrv",
        tmp_path / "hrv",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    result = subprocess.run(
        [sys.executable, "hrv/hrv_analysis.py"],
        cwd=tmp_path,
        env={**os.environ, "MPLBACKEND": "Agg"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("Poincare SD1, мс:") == len(SUBJECT_IDS)
    assert result.stdout.count("Poincare SD2, мс:") == len(SUBJECT_IDS)
    expected_csv = FIXTURE_DIR / "hrv_summary_stress_corrected.csv"
    actual_csv = output_dir / "hrv_summary.csv"
    assert actual_csv.read_text(encoding="utf-8") == expected_csv.read_text(encoding="utf-8")

    expected_plots = {
        f"hrv_{plot_type}_{subject_id}.png"
        for subject_id in SUBJECT_IDS
        for plot_type in PLOT_TYPES
    }
    assert {path.name for path in output_dir.glob("*.png")} == expected_plots
    for plot_name in sorted(expected_plots):
        with (output_dir / plot_name).open("rb") as plot_file:
            assert plot_file.read(len(PNG_SIGNATURE)) == PNG_SIGNATURE, plot_name
