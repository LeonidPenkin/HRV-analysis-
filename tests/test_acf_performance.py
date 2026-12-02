"""Check that the fast ACF preserves the direct definition at every lag."""

import numpy as np
import pytest

from hrv.metrics import ACF_FFT_THRESHOLD, calculate_acf


@pytest.mark.parametrize("size", [7, 330, ACF_FFT_THRESHOLD - 1, ACF_FFT_THRESHOLD, 8192])
def test_acf_matches_direct_reference(size: int) -> None:
    intervals = np.random.default_rng(42).normal(800.0, 30.0, size)
    centered = intervals - intervals.mean()
    reference = np.correlate(centered, centered, mode="full")[size - 1 :] / np.sum(centered**2)
    actual = calculate_acf(intervals)
    np.testing.assert_allclose(actual, reference, rtol=1e-10, atol=1e-12)
    assert actual[0] == pytest.approx(1.0)


def test_fft_acf_constant_series() -> None:
    assert np.isnan(calculate_acf(np.full(8192, 800.0))).all()


def test_fft_acf_large_series() -> None:
    intervals = np.random.default_rng(42).normal(800.0, 30.0, 100_000)
    actual = calculate_acf(intervals)
    centered = intervals - intervals.mean()
    energy = np.sum(centered**2)
    assert actual.shape == intervals.shape
    for lag in (0, 1, 2, 25, 999, len(intervals) - 1):
        reference = np.dot(centered[: len(intervals) - lag], centered[lag:]) / energy
        assert actual[lag] == pytest.approx(reference, abs=1e-12)
