"""Numerical HRV calculations preserving the original algorithms."""

import math

import nolds
import numpy as np

from hrv.models import (
    FloatArray,
    FrequencyMetrics,
    NonlinearMetrics,
    Spectrum,
    StressMetrics,
    TimeMetrics,
)

HISTOGRAM_BINS = range(400, 1300, 50)
HISTOGRAM_BIN_WIDTH = HISTOGRAM_BINS.step
LEGACY_MODE_MS = 975.0
STRESS_SCALE = 1_000_000
HF_MIN = 0.15
HF_MAX = 0.4
LF_MIN = 0.04
VLF_MIN = 0.015
SDNN_LOW = 70
SDNN_HIGH = 100
STRESS_HIGH = 35
STRESS_LOW = 30
MILLISECONDS_PER_SECOND = 1000
MIN_NONLINEAR_INTERVALS = 64


def calculate_time_metrics(intervals: FloatArray) -> TimeMetrics:
    """Calculate mean, sample SDNN, RMSSD and CV from filtered intervals.

    Args:
        intervals: Filtered RR intervals in milliseconds.

    Returns:
        Time-domain metrics, with CV expressed as a percentage.
    """
    mean = float(np.mean(intervals))
    sdnn = math.sqrt(sum(math.pow(value - mean, 2) for value in intervals) / (len(intervals) - 1))
    rmssd = math.sqrt(
        sum(math.pow(value, 2) for value in np.diff(intervals)) / (len(intervals) - 1)
    )
    return TimeMetrics(mean, sdnn, rmssd, sdnn / mean * 100)


def calculate_stress_metrics(intervals: FloatArray) -> StressMetrics:
    """Calculate the original histogram-based stress index.

    Args:
        intervals: Filtered RR intervals in milliseconds.

    Returns:
        Legacy mode, occupied-bin range, amplitude and stress index.
    """
    counts, _ = np.histogram(intervals, bins=HISTOGRAM_BINS)
    amplitude = float(np.max(counts) / len(intervals) * 100)
    interval_range = float(np.count_nonzero(counts) * HISTOGRAM_BIN_WIDTH)
    # Keep the fixed mode and occupied-bin range until the separate bug-fix stage.
    stress_index = (
        float(np.divide(amplitude, 2 * LEGACY_MODE_MS * interval_range) * STRESS_SCALE)
        if interval_range
        else math.nan
    )
    return StressMetrics(amplitude, LEGACY_MODE_MS, interval_range, stress_index)


def calculate_acf(intervals: FloatArray) -> FloatArray:
    """Return the original normalized autocorrelation at nonnegative lags.

    Args:
        intervals: Filtered RR intervals in milliseconds.

    Returns:
        Normalized autocorrelation, including lag zero; NaNs for constant input.
    """
    centered = intervals - intervals.mean()
    energy = float(np.sum(centered**2))
    if not energy:
        return np.full(intervals.shape, math.nan, dtype=np.float64)
    return np.asarray(
        np.correlate(centered, centered, mode="full")[centered.size - 1 :] / energy,
        dtype=np.float64,
    )


def calculate_timestamps(intervals: FloatArray) -> FloatArray:
    """Return elapsed seconds at the start of each interval.

    Args:
        intervals: Filtered RR intervals in milliseconds.

    Returns:
        Cumulative timestamps starting at zero.
    """
    return np.concatenate(([0.0], np.cumsum(intervals[:-1]))) / MILLISECONDS_PER_SECOND


def calculate_spectrum(intervals: FloatArray) -> Spectrum:
    """Compute the original FFT on the beat-index grid, without resampling.

    Args:
        intervals: Filtered RR intervals in milliseconds.

    Returns:
        Original normalized spectral powers and frequency grid.
    """
    fft_values = np.fft.fft((intervals - intervals.mean()) / intervals.max())
    frequencies = np.asarray(np.fft.fftfreq(intervals.size), dtype=np.float64)
    power = np.asarray(np.abs(np.power(fft_values, 2)), dtype=np.float64)
    return Spectrum(frequencies, power)


def calculate_frequency_metrics(spectrum: Spectrum) -> FrequencyMetrics:
    """Sum the original band powers, preserving the legacy boundary overlap.

    Args:
        spectrum: Legacy FFT frequency grid and spectral powers.

    Returns:
        Four band powers in the original units.
    """
    frequencies = spectrum.frequencies
    power = spectrum.power
    hf = float(np.sum(power[(frequencies >= HF_MIN) & (frequencies < HF_MAX)]))
    lf = float(np.sum(power[(frequencies >= LF_MIN) & (frequencies < HF_MIN)]))
    vlf = float(np.sum(power[(frequencies >= VLF_MIN) & (frequencies < LF_MIN)]))
    ulf = float(np.sum(power[(frequencies >= 0) & (frequencies <= VLF_MIN)]))
    return FrequencyMetrics(hf, lf, vlf, ulf)


def calculate_nonlinear_metrics(intervals: FloatArray) -> NonlinearMetrics:
    """Calculate Hurst and DFA using the polynomial fit of the locked baseline.

    Args:
        intervals: Filtered RR intervals in milliseconds.

    Returns:
        Hurst and DFA exponents; NaNs for constant series or fewer than 64
        intervals (a technical guard, not a clinically validated cutoff).
    """
    if intervals.size < MIN_NONLINEAR_INTERVALS or not np.ptp(intervals):
        return NonlinearMetrics(math.nan, math.nan)
    hurst = float(nolds.hurst_rs(intervals, fit="poly"))
    dfa = float(nolds.dfa(intervals, fit_trend="poly", fit_exp="poly"))
    return NonlinearMetrics(hurst, dfa)


def classify_state(sdnn: float, stress_index: float) -> str:
    """Apply the original rule-based state labels, not clinical diagnoses.

    Args:
        sdnn: Sample standard deviation in milliseconds.
        stress_index: Legacy stress index.

    Returns:
        Original Russian state label.
    """
    if sdnn < SDNN_LOW:
        state = "сниженная вариабельность"
    elif sdnn < SDNN_HIGH:
        state = "нормальная вариабельность"
    else:
        state = "повышенная вариабельность"
    if stress_index > STRESS_HIGH:
        return state + ", напряжение"
    if stress_index < STRESS_LOW:
        return state + ", расслабление"
    return state
