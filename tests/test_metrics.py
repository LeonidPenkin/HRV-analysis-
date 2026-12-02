"""Small independently checkable legacy calculations."""

import math

import numpy as np
import pytest

from hrv import metrics, preprocessing
from hrv.subject import HRVSubject


def test_initial_subject_state() -> None:
    subject = HRVSubject("example", [800.0, 850.0, 900.0])
    assert subject.filtered_intervals == []
    assert subject.clean_intervals == []
    assert subject.time_metrics is None
    assert subject.stress_metrics is None
    assert subject.frequency_metrics is None
    assert subject.nonlinear_metrics is None
    assert subject.poincare_metrics is None
    assert subject.spectrum is None
    assert subject.state is None
    assert subject.acf == []
    assert subject.timestamps == []


def test_filter_bounds_and_sequential_comparison() -> None:
    assert preprocessing.remove_outliers([299, 300, 2000, 2001]) == [300, 2000]
    assert preprocessing.remove_extrasystoles([800, 960, 850, 900]) == [800, 850, 900]


def test_time_domain_metrics() -> None:
    result = metrics.calculate_time_metrics(np.array([800.0, 850.0, 900.0]))
    assert result.mean == pytest.approx(850.0)
    assert result.sdnn == pytest.approx(50.0)
    assert result.rmssd == pytest.approx(50.0)
    assert result.cv == pytest.approx(100 * 50 / 850)


def test_histogram_stress() -> None:
    result = metrics.calculate_stress_metrics(np.array([800.0, 810.0, 850.0, 950.0]))
    assert result.mode == 825.0
    assert result.mode_amplitude == 50.0
    assert result.interval_range == 150.0
    assert result.stress_index == pytest.approx(50 * 1_000_000 / (2 * 825 * 150))


def test_stress_range_with_empty_bins() -> None:
    result = metrics.calculate_stress_metrics(np.array([801.0, 810.0, 1201.5]))
    assert result.mode == 825.0
    assert result.interval_range == 400.5
    assert result.mode_amplitude == pytest.approx(200 / 3)
    assert result.stress_index == pytest.approx((200 / 3) * 1_000_000 / (2 * 825 * 400.5))


def test_stress_histogram_bounds_and_ties() -> None:
    result = metrics.calculate_stress_metrics(np.array([300.0, 349.0, 1950.0, 2000.0]))
    assert result.mode == 325.0
    assert result.mode_amplitude == 50.0
    assert result.interval_range == 1700.0
    assert result.stress_index == pytest.approx(50 * 1_000_000 / (2 * 325 * 1700))


def test_stress_constant_intervals() -> None:
    result = metrics.calculate_stress_metrics(np.array([800.0, 800.0]))
    assert result.mode_amplitude == 100.0
    assert result.interval_range == 0.0
    assert math.isnan(result.stress_index)
    assert metrics.classify_state(0.0, result.stress_index) == "сниженная вариабельность"


@pytest.mark.parametrize(
    "values", [[], [299.0], [2001.0], [math.nan], [math.inf], [[800.0, 900.0]]]
)
def test_stress_rejects_invalid_intervals(values: list[float] | list[list[float]]) -> None:
    with pytest.raises(ValueError, match="Stress index requires"):
        metrics.calculate_stress_metrics(np.array(values, dtype=np.float64))


def test_timestamps() -> None:
    actual = metrics.calculate_timestamps(np.array([800.0, 850.0, 900.0]))
    np.testing.assert_allclose(actual, [0.0, 0.8, 1.65])


def test_state_thresholds() -> None:
    assert metrics.classify_state(69.0, 36.0) == "сниженная вариабельность, напряжение"
    assert metrics.classify_state(70.0, 30.0) == "нормальная вариабельность"
    assert metrics.classify_state(100.0, 29.0) == "повышенная вариабельность, расслабление"
