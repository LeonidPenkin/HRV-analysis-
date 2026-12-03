"""Check diagnostic events and CLI failure signals independently of HRV formulas."""

import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest

from hrv import plotting
from hrv.pipeline import HRVPipeline

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RECORDING = "800\n850\n900\n820\n"


def test_partial_cohort_logs_progress(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    (tmp_path / "subject_01.csv").write_text(RECORDING, encoding="utf-8")
    (tmp_path / "subject_02.csv").write_text("bad\n", encoding="utf-8")
    monkeypatch.setattr(plotting, "generate_plots", lambda _subject, _output: None)
    with caplog.at_level(logging.DEBUG, logger="hrv.pipeline"):
        HRVPipeline(tmp_path, tmp_path / "out").run()
    assert "Loaded subject_01: 4 RR intervals" in caplog.messages
    assert "Completed subject_01" in caplog.messages
    assert "Cohort complete: processed=1 failed=3 total=4" in caplog.messages
    warnings = [record for record in caplog.records if record.levelno == logging.WARNING]
    assert len(warnings) == 3
    assert any("subject_02.csv" in record.message for record in warnings)
    assert not any(record.levelno >= logging.CRITICAL for record in caplog.records)


def test_empty_cohort_logs_one_critical_alert(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="hrv.pipeline"):
        HRVPipeline(tmp_path, tmp_path / "out").run()
    critical = [record.message for record in caplog.records if record.levelno == logging.CRITICAL]
    assert critical == ["ALERT: no valid recordings; analysis unsuccessful"]


def _run_cli(input_dir: Path, output_dir: Path, level: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "hrv.hrv_analysis",
            "--input-dir",
            str(input_dir),
            "--output-dir",
            str(output_dir),
            "--log-level",
            level,
        ],
        cwd=PROJECT_ROOT,
        env={**os.environ, "MPLBACKEND": "Agg"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )


def test_cli_all_failed_emits_critical_on_stderr(tmp_path: Path) -> None:
    result = _run_cli(tmp_path, tmp_path / "out", "WARNING")
    assert result.returncode == 1
    assert "WARNING hrv.pipeline:" in result.stderr
    assert result.stderr.count("ALERT: no valid recordings; analysis unsuccessful") == 1
    assert "CRITICAL hrv.pipeline:" in result.stderr
    assert "INFO hrv.pipeline:" not in result.stderr
    assert "ALERT:" not in result.stdout


def test_cli_fatal_output_failure_emits_traceback(tmp_path: Path) -> None:
    blocked = tmp_path / "blocked"
    blocked.write_text("not a directory", encoding="utf-8")
    result = _run_cli(tmp_path, blocked, "INFO")
    assert result.returncode == 1
    assert "CRITICAL hrv.cli: ALERT: fatal workflow failure" in result.stderr
    assert "Traceback (most recent call last):" in result.stderr
    assert "FileExistsError" in result.stderr
    assert "ALERT: no valid recordings" not in result.stderr


def test_cli_critical_level_keeps_summary_and_plots(tmp_path: Path) -> None:
    (tmp_path / "subject_01.csv").write_text(RECORDING, encoding="utf-8")
    output = tmp_path / "out"
    result = _run_cli(tmp_path, output, "CRITICAL")
    assert result.returncode == 0, result.stderr
    assert "INFO hrv.pipeline:" not in result.stderr
    assert "WARNING hrv.pipeline:" not in result.stderr
    assert "Poincare SD1, мс:" in result.stdout
    assert (output / "hrv_summary.csv").is_file()
    assert len(list(output.glob("*.png"))) == 6
