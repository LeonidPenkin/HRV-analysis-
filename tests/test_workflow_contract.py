"""Regression tests for object lifecycle and output failure contracts."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import pytest

from hrv import plotting, reporting
from hrv.pipeline import HRVPipeline
from hrv.subject import HRVSubject

RECORDING = "800\n850\n900\n820\n"


def test_cohort_rerun_replaces_previous_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = tmp_path / "subject_01.csv"
    second = tmp_path / "subject_02.csv"
    first.write_text(RECORDING, encoding="utf-8")
    monkeypatch.setattr(plotting, "generate_plots", lambda _subject, _output: None)
    pipeline = HRVPipeline(tmp_path, tmp_path / "output")
    pipeline.run()
    assert pipeline.processed_count == 1
    assert pipeline.subjects[0].subject_id == "subject_01"
    previous_subject = pipeline.subjects[0]

    first.unlink()
    second.write_text(RECORDING, encoding="utf-8")
    pipeline.run()

    assert pipeline.processed_count == 1
    assert pipeline.failed_count == 3
    assert pipeline.failed_files == [
        first,
        tmp_path / "subject_03.csv",
        tmp_path / "subject_04.csv",
    ]
    assert pipeline.subjects[0].subject_id == "subject_02"
    assert previous_subject.subject_id == "subject_01"
    assert previous_subject.is_analyzed
    with (pipeline.output_dir / "hrv_summary.csv").open(encoding="utf-8", newline="") as handle:
        assert [row["subject"] for row in csv.DictReader(handle)] == ["subject_02"]


def test_console_report_requires_completed_analysis() -> None:
    subject = HRVSubject("example", [800.0, 850.0, 900.0, 820.0])
    with pytest.raises(ValueError, match="analysis has not completed"):
        reporting.print_subject_report(subject)


def test_summary_requires_completed_analysis(tmp_path: Path) -> None:
    subject = HRVSubject("example", [800.0, 850.0, 900.0, 820.0])
    with pytest.raises(ValueError, match="analysis has not completed"):
        reporting.save_summary([subject], tmp_path)
    assert not (tmp_path / "hrv_summary.csv").exists()


def test_plot_write_failure_closes_figure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "subject_01.csv").write_text(RECORDING, encoding="utf-8")
    pipeline = HRVPipeline(tmp_path, tmp_path / "output")

    def fail(_path: Path) -> None:
        assert plt.get_fignums()
        raise OSError("simulated image write failure")

    monkeypatch.setattr(plt, "savefig", fail)
    with pytest.raises(OSError, match="simulated image write failure"):
        pipeline.run()
    assert not plt.get_fignums()
    assert pipeline.processed_count == pipeline.failed_count == 0
    assert not (pipeline.output_dir / "hrv_summary.csv").exists()
