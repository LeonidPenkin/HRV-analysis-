"""Validation, expected input errors and failure isolation across sources."""

import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import pytest

from hrv import metrics, plotting, reporting
from hrv.hrv_analysis import main
from hrv.models import FloatArray, TimeMetrics
from hrv.pipeline import HRVPipeline
from hrv.preprocessing import InvalidRecordingError, remove_extrasystoles
from hrv.sources import CSVSource, JSONSource, RRSource
from hrv.subject import HRVSubject


@pytest.mark.parametrize(
    "content",
    ["", "800\n\n850\n", "800,850\n", "RR\n800\n", "800\nNaN\n", "Inf\n", '"800\n'],
)
def test_invalid_csv(tmp_path: Path, content: str) -> None:
    path = tmp_path / "subject_01.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(InvalidRecordingError):
        CSVSource().load(path)


@pytest.mark.parametrize("source", [CSVSource(), JSONSource()])
def test_invalid_encoding(tmp_path: Path, source: RRSource) -> None:
    path = tmp_path / f"subject_01{source.suffix}"
    path.write_bytes(b"\xff\xfe\xff")
    with pytest.raises(InvalidRecordingError):
        source.load(path)


@pytest.mark.parametrize("source", [CSVSource(), JSONSource()])
def test_missing_file_is_io_error(tmp_path: Path, source: RRSource) -> None:
    with pytest.raises(FileNotFoundError):
        source.load(tmp_path / f"missing{source.suffix}")


def test_csv_accepts_bom_and_crlf(tmp_path: Path) -> None:
    path = tmp_path / "subject_01.csv"
    path.write_bytes(b"\xef\xbb\xbf800\r\n850\r\n900\r\n820\r\n")
    assert CSVSource().load(path).raw_intervals == [800.0, 850.0, 900.0, 820.0]


def test_json_schema_error_has_shared_type(tmp_path: Path) -> None:
    path = tmp_path / "subject_01.json"
    path.write_text('{"rr_intervals_ms": [NaN]}', encoding="utf-8")
    with pytest.raises(InvalidRecordingError):
        JSONSource().load(path)


@pytest.mark.parametrize(
    "values",
    [[], [math.nan, 800.0], [math.inf, 800.0], [200.0, 2500.0], [800.0], [800.0, 850.0, 900.0]],
)
def test_insufficient_or_nonfinite_recording(values: list[float]) -> None:
    subject = HRVSubject("example", values)
    with pytest.raises(InvalidRecordingError):
        subject.run()
    assert not subject.is_analyzed
    assert subject.time_metrics is None
    assert subject.filtered_intervals == []


def test_empty_filter() -> None:
    assert remove_extrasystoles([]) == []


@pytest.mark.parametrize("values", [[800.0, 850.0, 900.0, 820.0], [800.0] * 4])
def test_short_records_produce_plots(tmp_path: Path, values: list[float]) -> None:
    subject = HRVSubject("example", values)
    subject.run()
    assert subject.is_analyzed
    nonlinear = subject.nonlinear_metrics
    assert nonlinear is not None
    assert math.isnan(nonlinear.hurst)
    assert math.isnan(nonlinear.dfa)
    plotting.generate_plots(subject, tmp_path)
    assert len(list(tmp_path.glob("*.png"))) == 6
    assert not plt.get_fignums()


def test_constant_metrics_are_undefined_where_appropriate() -> None:
    subject = HRVSubject("constant", [800.0] * 64)
    subject.run()
    assert all(math.isnan(value) for value in subject.acf)
    assert subject.frequency_metrics is not None
    assert math.isnan(subject.frequency_metrics.lf_hf)
    assert subject.nonlinear_metrics is not None
    assert math.isnan(subject.nonlinear_metrics.hurst)


def test_constant_recording_outside_old_histogram() -> None:
    subject = HRVSubject("outside_histogram", [1600.0] * 4)
    subject.run()
    assert subject.stress_metrics is not None
    assert subject.stress_metrics.mode_amplitude == 100.0
    assert subject.stress_metrics.interval_range == 0.0
    assert math.isnan(subject.stress_metrics.stress_index)


@pytest.mark.parametrize("source", [CSVSource(), JSONSource()])
def test_bad_recording_does_not_stop_cohort(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: RRSource
) -> None:
    good = [800.0, 850.0, 900.0, 820.0]
    for name, values in (("subject_01", [200.0]), ("subject_02", good)):
        content = "\n".join(str(value) for value in values)
        if source.suffix == ".json":
            content = json.dumps({"rr_intervals_ms": values})
        (tmp_path / f"{name}{source.suffix}").write_text(content, encoding="utf-8")
    monkeypatch.setattr(plotting, "generate_plots", lambda _subject, _output: None)
    pipeline = HRVPipeline(tmp_path, tmp_path / "output", source=source)
    pipeline.run()
    assert pipeline.processed_count == 1
    assert pipeline.subjects[0].subject_id == "subject_02"
    assert pipeline.failed_count == 3
    assert pipeline.failed_files[0] == tmp_path / f"subject_01{source.suffix}"


def test_programming_value_error_propagates(tmp_path: Path) -> None:
    class BrokenSource:
        suffix = ".broken"

        def load(self, _path: Path) -> HRVSubject:
            raise ValueError("programming error")

    pipeline = HRVPipeline(tmp_path, tmp_path / "output", source=BrokenSource())
    with pytest.raises(ValueError, match="programming error"):
        pipeline.run()
    assert pipeline.failed_count == 0


def test_calculation_error_propagates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "subject_01.csv").write_text("800\n850\n900\n820\n", encoding="utf-8")

    def fail(_intervals: FloatArray) -> TimeMetrics:
        raise ValueError("calculation error")

    monkeypatch.setattr(metrics, "calculate_time_metrics", fail)
    pipeline = HRVPipeline(tmp_path, tmp_path / "output")
    with pytest.raises(ValueError, match="calculation error"):
        pipeline.run()
    assert pipeline.failed_count == 0


def test_output_error_propagates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(_subjects: list[HRVSubject], _output: Path) -> None:
        raise OSError("disk error")

    monkeypatch.setattr(reporting, "save_summary", fail)
    pipeline = HRVPipeline(tmp_path, tmp_path / "output")
    with pytest.raises(OSError, match="disk error"):
        pipeline.run()


def test_cli_all_failed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "sys.argv",
        ["hrv_analysis.py", "--input-dir", str(tmp_path), "--output-dir", str(tmp_path / "out")],
    )
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 1
    assert (tmp_path / "out" / "hrv_summary.csv").is_file()
