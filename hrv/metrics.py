"""Numerical HRV calculations, including documented legacy methods."""

import math

import nolds
import numpy as np
from scipy.signal import correlate

from hrv.models import (
    FloatArray,
    FrequencyMetrics,
    NonlinearMetrics,
    PoincareMetrics,
    Spectrum,
    StressMetrics,
    TimeMetrics,
)
from hrv.preprocessing import MAX_INTERVAL_MS, MIN_INTERVAL_MS

HISTOGRAM_BIN_WIDTH = 50
HISTOGRAM_BINS = range(MIN_INTERVAL_MS, MAX_INTERVAL_MS + HISTOGRAM_BIN_WIDTH, HISTOGRAM_BIN_WIDTH)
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
MIN_POINCARE_INTERVALS = 3
ACF_FFT_THRESHOLD = 2048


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
    """Calculate the untransformed histogram-based Baevsky stress index.

    Args:
        intervals: Finite filtered RR intervals in milliseconds.

    Returns:
        Modal-bin midpoint, percentage in that bin, exact RR range and stress
        index. Ties select the lowest bin; zero range yields NaN.

    Raises:
        ValueError: If the input is not a nonempty one-dimensional series
            of finite values within the filter bounds.
    """
    if (
        intervals.ndim != 1
        or not intervals.size
        or not np.all((intervals >= MIN_INTERVAL_MS) & (intervals <= MAX_INTERVAL_MS))
    ):
        raise ValueError("Stress index requires nonempty finite intervals within filter bounds")
    counts, edges = np.histogram(intervals, bins=HISTOGRAM_BINS)
    modal_index = int(np.argmax(counts))
    mode = float((edges[modal_index] + edges[modal_index + 1]) / 2)
    amplitude = float(counts[modal_index] / intervals.size * 100)
    interval_range = float(np.ptp(intervals))
    stress_index = (
        amplitude * STRESS_SCALE / (2 * mode * interval_range) if interval_range else math.nan
    )
    return StressMetrics(amplitude, mode, interval_range, stress_index)


def calculate_acf(intervals: FloatArray) -> FloatArray:
    """Return normalized autocorrelation at nonnegative lags.

    Use direct correlation for short series and FFT for longer series.

    Args:
        intervals: Filtered RR intervals in milliseconds.

    Returns:
        Normalized autocorrelation, including lag zero; NaNs for constant input.
    """
    centered = intervals - intervals.mean()
    energy = float(np.sum(centered**2))
    if not energy:
        return np.full(intervals.shape, math.nan, dtype=np.float64)
    if centered.size < ACF_FFT_THRESHOLD:
        correlation = np.correlate(centered, centered, mode="full")
    else:
        correlation = correlate(centered, centered, mode="full", method="fft")
    return np.asarray(correlation[centered.size - 1 :] / energy, dtype=np.float64)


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


def calculate_poincare_metrics(intervals: FloatArray) -> PoincareMetrics:
    """Calculate the lag-one Poincare centroid and projected deviations.

    Args:
        intervals: Finite positive filtered RR intervals in milliseconds.

    Returns:
        Pair centroid and sample SD perpendicular (SD1) and parallel (SD2)
        to the identity line, using all consecutive pairs.

    Raises:
        ValueError: If fewer than three intervals or invalid values are supplied.
    """
    if (
        intervals.ndim != 1
        or intervals.size < MIN_POINCARE_INTERVALS
        or not np.all(np.isfinite(intervals) & (intervals > 0))
    ):
        raise ValueError("Poincare metrics require at least three finite positive RR intervals")
    previous = intervals[:-1]
    following = intervals[1:]
    scale = math.sqrt(2.0)
    sd1 = float(np.std(following - previous, ddof=1) / scale)
    sd2 = float(np.std(following + previous, ddof=1) / scale)
    return PoincareMetrics(float(np.mean(previous)), float(np.mean(following)), sd1, sd2)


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
        stress_index: Stress index; NaN omits the stress-related suffix.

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
