"""Source contracts and equivalent local recording formats."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from hrv import metrics, plotting, reporting
from hrv.models import NonlinearMetrics
from hrv.pipeline import HRVPipeline
from hrv.preprocessing import InvalidRecordingError
from hrv.sources import CSVSource, JSONSource, RRSource
from hrv.subject import HRVSubject


@pytest.mark.parametrize("source", [CSVSource(), JSONSource()])
def test_source_constructs_unprocessed_subject(tmp_path: Path, source: RRSource) -> None:
    path = tmp_path / f"subject_01{source.suffix}"
    content = "800\n850\n900\n820\n"
    if source.suffix == ".json":
        content = json.dumps({"rr_intervals_ms": [800, 850, 900, 820]})
    path.write_text(content, encoding="utf-8")
    subject = source.load(path)
    assert subject.subject_id == "subject_01"
    assert subject.raw_intervals == [800.0, 850.0, 900.0, 820.0]
    assert not subject.is_analyzed


@pytest.mark.parametrize(
    "content",
    [
        "{",
        "[]",
        "{}",
        '{"rr_intervals_ms": []}',
        '{"rr_intervals_ms": "800"}',
        '{"rr_intervals_ms": [true]}',
        '{"rr_intervals_ms": ["800"]}',
        '{"rr_intervals_ms": [null]}',
        '{"rr_intervals_ms": [NaN]}',
        '{"rr_intervals_ms": [Infinity]}',
        '{"rr_intervals_ms": [1e999]}',
        '{"rr_intervals_ms": [800], "subject_id": "other"}',
    ],
)
def test_invalid_json_record(tmp_path: Path, content: str) -> None:
    path = tmp_path / "subject_01.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(InvalidRecordingError):
        JSONSource().load(path)


def test_huge_integer_rejected(tmp_path: Path) -> None:
    path = tmp_path / "subject_01.json"
    path.write_text(json.dumps({"rr_intervals_ms": [10**400]}), encoding="utf-8")
    with pytest.raises(InvalidRecordingError, match="float range"):
        JSONSource().load(path)


def test_equivalent_sources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        metrics, "calculate_nonlinear_metrics", lambda _intervals: NonlinearMetrics(0.7, 1.0)
    )
    monkeypatch.setattr(plotting, "generate_plots", lambda _subject, _output: None)
    monkeypatch.setattr(reporting, "print_subject_report", lambda _subject: None)
    (tmp_path / "subject_01.csv").write_text("800\n850\n900\n820\n", encoding="utf-8")
    (tmp_path / "subject_01.json").write_text(
        '{"rr_intervals_ms": [800, 850, 900, 820]}', encoding="utf-8"
    )
    csv_pipeline = HRVPipeline(tmp_path, tmp_path / "csv_output")
    json_pipeline = HRVPipeline(tmp_path, tmp_path / "json_output", source=JSONSource())
    csv_pipeline.run()
    json_pipeline.run()
    assert csv_pipeline.processed_count == json_pipeline.processed_count == 1
    assert csv_pipeline.failed_count == json_pipeline.failed_count == 3
    assert json_pipeline.failed_files[0] == tmp_path / "subject_02.json"
    assert (csv_pipeline.output_dir / "hrv_summary.csv").read_bytes() == (
        json_pipeline.output_dir / "hrv_summary.csv"
    ).read_bytes()


def test_structural_polymorphism(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class MemorySource:
        suffix = ".memory"

        def load(self, path: Path) -> HRVSubject:
            if path.stem != "subject_01":
                raise FileNotFoundError(path)
            return HRVSubject(path.stem, [800.0, 850.0, 900.0, 820.0])

    monkeypatch.setattr(
        metrics, "calculate_nonlinear_metrics", lambda _intervals: NonlinearMetrics(0.7, 1.0)
    )
    monkeypatch.setattr(plotting, "generate_plots", lambda _subject, _output: None)
    monkeypatch.setattr(reporting, "print_subject_report", lambda _subject: None)
    source: RRSource = MemorySource()
    pipeline = HRVPipeline(tmp_path, tmp_path / "output", source=source)
    pipeline.run()
    assert pipeline.processed_count == 1
    assert pipeline.subjects[0].is_analyzed
    assert pipeline.failed_files[0] == tmp_path / "subject_02.memory"
    assert pipeline.failed_count == 3


def test_invalid_json_is_tracked(tmp_path: Path) -> None:
    (tmp_path / "subject_01.json").write_text("{}", encoding="utf-8")
    pipeline = HRVPipeline(tmp_path, tmp_path / "output", source=JSONSource())
    pipeline.run()
    assert pipeline.processed_count == 0
    assert pipeline.failed_count == 4
    assert pipeline.failed_files[0] == tmp_path / "subject_01.json"


def test_unexpected_source_error_propagates(tmp_path: Path) -> None:
    class BrokenSource:
        suffix = ".broken"

        def load(self, _path: Path) -> HRVSubject:
            raise RuntimeError("unexpected source failure")

    pipeline = HRVPipeline(tmp_path, tmp_path / "output", source=BrokenSource())
    with pytest.raises(RuntimeError, match="unexpected source failure"):
        pipeline.run()
    assert pipeline.failed_count == 0


def test_json_workflow(tmp_path: Path) -> None:
    project_root = Path(__file__).resolve().parents[1]
    input_dir = tmp_path / "json"
    input_dir.mkdir()
    for path in sorted((project_root / "hrv" / "data").glob("subject_*.csv")):
        subject = CSVSource().load(path)
        (input_dir / f"{subject.subject_id}.json").write_text(
            json.dumps({"rr_intervals_ms": subject.raw_intervals}, allow_nan=False),
            encoding="utf-8",
        )
    output_dir = tmp_path / "output"
    result = subprocess.run(
        [
            sys.executable,
            "hrv/hrv_analysis.py",
            "--input-format",
            "json",
            "--input-dir",
            str(input_dir),
            "--output-dir",
            str(output_dir),
        ],
        cwd=project_root,
        env={**os.environ, "MPLBACKEND": "Agg"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    fixture = project_root / "tests" / "fixtures" / "hrv_summary_stress_corrected.csv"
    assert (output_dir / "hrv_summary.csv").read_bytes() == fixture.read_bytes()
    assert len(list(output_dir.glob("*.png"))) == 18
