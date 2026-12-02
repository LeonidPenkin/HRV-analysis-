"""Tests for the public interface and ownership of analysis state."""

from pathlib import Path

import numpy as np
import pytest

from hrv import metrics, plotting, reporting
from hrv.models import FloatArray, NonlinearMetrics
from hrv.pipeline import HRVPipeline
from hrv.subject import HRVSubject


@pytest.fixture
def subject(monkeypatch: pytest.MonkeyPatch) -> HRVSubject:
    # Isolate object-state tests from the external nonlinear estimator.
    monkeypatch.setattr(
        metrics, "calculate_nonlinear_metrics", lambda _intervals: NonlinearMetrics(0.7, 1.0)
    )
    return HRVSubject("example", [800.0, 850.0, 900.0, 820.0])


def test_original_input_is_owned_by_subject() -> None:
    values = [800.0, 850.0, 900.0]
    subject = HRVSubject("example", values)
    values.clear()
    subject.raw_intervals.clear()
    assert subject.raw_intervals == [800.0, 850.0, 900.0]
    assert subject.interval_count == 3
    assert not subject.is_analyzed


def test_csv_constructor(tmp_path: Path) -> None:
    path = tmp_path / "subject_example.csv"
    path.write_text("800\n850\n900\n", encoding="utf-8")
    subject = HRVSubject.from_csv(path)
    assert subject.subject_id == "subject_example"
    assert subject.raw_intervals == [800.0, 850.0, 900.0]
    assert not subject.is_analyzed


def test_run_does_not_expose_mutable_state(subject: HRVSubject) -> None:
    subject.run()
    assert subject.is_analyzed
    assert subject.filtered_intervals == [800.0, 850.0, 900.0, 820.0]
    assert subject.time_metrics is not None
    assert subject.time_metrics.mean == pytest.approx(842.5)
    for name in ("clean_intervals", "filtered_intervals", "acf", "timestamps"):
        original = getattr(subject, name)
        exposed = getattr(subject, name)
        exposed.clear()
        assert getattr(subject, name) == original


def test_spectrum_arrays_are_independent(subject: HRVSubject) -> None:
    subject.run()
    first = subject.spectrum
    assert first is not None
    expected_power = first.power.copy()
    expected_frequencies = first.frequencies.copy()
    first.power[:] = -1
    first.frequencies[:] = -1
    second = subject.spectrum
    assert second is not None
    np.testing.assert_array_equal(second.power, expected_power)
    np.testing.assert_array_equal(second.frequencies, expected_frequencies)


@pytest.mark.parametrize("name", ["subject_id", "raw_intervals", "time_metrics", "state"])
def test_subject_properties_are_read_only(subject: HRVSubject, name: str) -> None:
    with pytest.raises(AttributeError):
        setattr(subject, name, None)


@pytest.mark.parametrize("previous_result", [False, True])
def test_failed_analysis_does_not_publish_partial_state(
    subject: HRVSubject, monkeypatch: pytest.MonkeyPatch, previous_result: bool
) -> None:
    if previous_result:
        subject.run()
    previous_time = subject.time_metrics
    previous_filtered = subject.filtered_intervals
    previous_state = subject.state

    def fail(_intervals: FloatArray) -> NonlinearMetrics:
        raise RuntimeError("calculation failed")

    monkeypatch.setattr(metrics, "calculate_nonlinear_metrics", fail)
    with pytest.raises(RuntimeError, match="calculation failed"):
        subject.run()
    assert subject.time_metrics == previous_time
    assert subject.filtered_intervals == previous_filtered
    assert subject.state == previous_state
    assert subject.is_analyzed is previous_result


def test_cohort_owns_its_collections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, subject: HRVSubject
) -> None:
    input_dir = tmp_path / "data"
    input_dir.mkdir()
    (input_dir / "subject_01.csv").write_text("800\n850\n900\n820\n", encoding="utf-8")
    pipeline = HRVPipeline(input_dir, tmp_path / "output")
    assert pipeline.processed_count == pipeline.failed_count == 0
    monkeypatch.setattr(plotting, "generate_plots", lambda _subject, _output: None)
    monkeypatch.setattr(reporting, "print_subject_report", lambda _subject: None)
    # The fixture has already replaced the nonlinear estimator.
    assert not subject.is_analyzed
    pipeline.run()
    assert pipeline.processed_count == 1
    assert pipeline.failed_count == 3
    pipeline.subjects.clear()
    pipeline.failed_files.clear()
    assert pipeline.processed_count == 1
    assert pipeline.failed_count == 3
    pipeline.run()
    assert pipeline.processed_count == 1
    assert pipeline.failed_count == 3
