"""Cohort orchestration and missing input handling."""

from pathlib import Path

import pytest

from hrv import plotting
from hrv.pipeline import HRVPipeline

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_pipeline_tracks_missing_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    input_dir = PROJECT_ROOT / "hrv" / "data"
    output_dir = tmp_path / "new_output"
    pipeline = HRVPipeline(input_dir, output_dir)
    assert pipeline.subjects == []
    assert pipeline.failed_files == []
    monkeypatch.setattr(plotting, "generate_plots", lambda _subject, _output_dir: None)
    pipeline.run()
    assert [subject.subject_id for subject in pipeline.subjects] == [
        "subject_01",
        "subject_02",
        "subject_03",
    ]
    assert pipeline.failed_files == [input_dir / "subject_04.csv"]
    assert [len(subject.filtered_intervals) for subject in pipeline.subjects] == [328, 324, 312]
    assert (output_dir / "hrv_summary.csv").is_file()
