"""Typed results of individual HRV calculations."""

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class TimeMetrics:
    """Time-domain metrics in milliseconds and percent."""

    mean: float
    sdnn: float
    rmssd: float
    cv: float


@dataclass(frozen=True)
class StressMetrics:
    """Histogram-based stress metrics in milliseconds, percent and index units."""

    mode_amplitude: float
    mode: float
    interval_range: float
    stress_index: float


@dataclass(frozen=True)
class FrequencyMetrics:
    """Legacy spectral powers and their sum."""

    hf: float
    lf: float
    vlf: float
    ulf: float

    @property
    def total_power(self) -> float:
        """Return the sum of legacy frequency-band powers."""
        return self.hf + self.lf + self.vlf + self.ulf

    @property
    def lf_hf(self) -> float:
        """Return the ratio of low to high frequency power."""
        return float(np.divide(self.lf, self.hf)) if self.hf else math.nan


@dataclass(frozen=True, eq=False)
class Spectrum:
    """Frequency grid and power values for the original FFT.

    Compare values explicitly with NumPy; arrays are mutable and not hashable.
    """

    frequencies: FloatArray
    power: FloatArray

    # Mutable arrays require an unhashable value object.
    __hash__ = None  # type: ignore[assignment]

    def __eq__(self, other: object) -> bool:
        """Compare both arrays by value, including coincident NaNs."""
        if not isinstance(other, Spectrum):
            return NotImplemented
        return bool(
            np.array_equal(self.frequencies, other.frequencies, equal_nan=True)
            and np.array_equal(self.power, other.power, equal_nan=True)
        )


@dataclass(frozen=True)
class NonlinearMetrics:
    """Hurst exponent and DFA scaling exponent."""

    hurst: float
    dfa: float


@dataclass(frozen=True)
class PoincareMetrics:
    """Lag-one pair centroid and projected sample deviations in milliseconds."""

    center_x: float
    center_y: float
    sd1: float
    sd2: float


@dataclass(frozen=True, eq=False)
class SubjectAnalysis:
    """Group the results of one complete analysis, owned by its subject.

    Tuples and scalar metrics are immutable. The spectrum arrays remain mutable
    internally and must not be exposed directly by the owning subject.
    """

    clean_intervals: tuple[float, ...]
    filtered_intervals: tuple[float, ...]
    acf: tuple[float, ...]
    timestamps: tuple[float, ...]
    time_metrics: TimeMetrics
    stress_metrics: StressMetrics
    spectrum: Spectrum
    frequency_metrics: FrequencyMetrics
    nonlinear_metrics: NonlinearMetrics
    poincare_metrics: PoincareMetrics
    state: str
