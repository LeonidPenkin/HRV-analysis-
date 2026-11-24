"""Typed results of individual HRV calculations."""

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
    """Legacy histogram-based stress metrics."""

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
        return float(np.divide(self.lf, self.hf))


@dataclass(frozen=True)
class Spectrum:
    """Frequency grid and power values for the original FFT."""

    frequencies: FloatArray
    power: FloatArray


@dataclass(frozen=True)
class NonlinearMetrics:
    """Hurst exponent and DFA scaling exponent."""

    hurst: float
    dfa: float
