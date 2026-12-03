"""Tests for result value semantics and object representation."""

from dataclasses import FrozenInstanceError
from pathlib import Path

import numpy as np
import pytest

from hrv import metrics
from hrv.models import FrequencyMetrics, NonlinearMetrics, Spectrum, TimeMetrics
from hrv.pipeline import HRVPipeline
from hrv.subject import HRVSubject


def test_scalar_dataclass_value_semantics() -> None:
    first = TimeMetrics(850.0, 50.0, 50.0, 5.0)
    second = TimeMetrics(850.0, 50.0, 50.0, 5.0)
    assert first == second
    assert first is not second
    with pytest.raises(FrozenInstanceError):
        first.mean = 900.0


def test_frequency_properties_are_derived() -> None:
    result = FrequencyMetrics(hf=2.0, lf=4.0, vlf=1.0, ulf=1.0)
    assert result.total_power == 8.0
    assert result.lf_hf == 2.0


def test_spectrum_value_equality() -> None:
    first = Spectrum(np.array([0.0, 0.1]), np.array([1.0, np.nan]))
    second = Spectrum(first.frequencies.copy(), first.power.copy())
    assert first == second
    assert first is not second
    second.power[0] = 2.0
    assert first != second


def test_spectrum_equality_checks_grid_and_shape() -> None:
    first = Spectrum(np.array([0.0, 0.1]), np.array([1.0, 2.0]))
    assert first != Spectrum(np.array([0.0, 0.2]), first.power.copy())
    assert first != Spectrum(np.array([0.0]), np.array([1.0]))
    assert first != object()


def test_spectrum_is_not_hashable() -> None:
    result = Spectrum(np.array([0.0, 0.1]), np.array([1.0, 2.0]))
    with pytest.raises(TypeError):
        hash(result)


def test_subject_repr_reflects_state(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        metrics, "calculate_nonlinear_metrics", lambda _intervals: NonlinearMetrics(0.7, 1.0)
    )
    subject = HRVSubject("example", [800.0, 850.0, 900.0, 820.0])
    assert repr(subject) == "HRVSubject(subject_id='example', interval_count=4, is_analyzed=False)"
    subject.run()
    assert repr(subject) == "HRVSubject(subject_id='example', interval_count=4, is_analyzed=True)"


def test_pipeline_repr_uses_cohort_counts(tmp_path: Path) -> None:
    pipeline = HRVPipeline(tmp_path / "data", tmp_path / "output")
    assert "processed_count=0, failed_count=0" in repr(pipeline)
    pipeline.run()
    assert "processed_count=0, failed_count=4" in repr(pipeline)
