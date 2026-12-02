"""Individual subject and their derived HRV measurements."""

from pathlib import Path
from typing import Self

import numpy as np

from hrv import metrics, preprocessing
from hrv.models import FrequencyMetrics, NonlinearMetrics, Spectrum, StressMetrics, TimeMetrics


class HRVSubject:
    """Own individual RR data and its analysis, independent of the cohort."""

    def __init__(self, subject_id: str, raw_intervals: list[float]) -> None:
        """Initialize an unprocessed subject.

        Args:
            subject_id: Identifier derived from the input file name.
            raw_intervals: Original RR intervals in milliseconds.
        """
        self._subject_id = subject_id
        self._raw_intervals = raw_intervals.copy()
        self._clean_intervals: list[float] = []
        self._filtered_intervals: list[float] = []
        self._acf: list[float] = []
        self._timestamps: list[float] = []
        self._time_metrics: TimeMetrics | None = None
        self._stress_metrics: StressMetrics | None = None
        self._spectrum: Spectrum | None = None
        self._frequency_metrics: FrequencyMetrics | None = None
        self._nonlinear_metrics: NonlinearMetrics | None = None
        self._state: str | None = None

    @classmethod
    def from_csv(cls, path: Path) -> Self:
        """Construct an unprocessed subject from a headerless RR file.

        Args:
            path: Input CSV file named after the subject.

        Returns:
            Subject with the file stem as its identifier.
        """
        return cls(path.stem, preprocessing.read_intervals(path))

    @property
    def subject_id(self) -> str:
        """Return the identifier supplied at construction."""
        return self._subject_id

    @property
    def raw_intervals(self) -> list[float]:
        """Return a defensive copy of the original intervals."""
        return self._raw_intervals.copy()

    @property
    def clean_intervals(self) -> list[float]:
        """Return a copy of intervals after outlier removal."""
        return self._clean_intervals.copy()

    @property
    def filtered_intervals(self) -> list[float]:
        """Return a copy of intervals after both filters."""
        return self._filtered_intervals.copy()

    @property
    def acf(self) -> list[float]:
        """Return a copy of the calculated autocorrelation."""
        return self._acf.copy()

    @property
    def timestamps(self) -> list[float]:
        """Return a copy of the reconstructed timestamps."""
        return self._timestamps.copy()

    @property
    def time_metrics(self) -> TimeMetrics | None:
        """Return immutable time metrics when calculated."""
        return self._time_metrics

    @property
    def stress_metrics(self) -> StressMetrics | None:
        """Return immutable stress metrics when calculated."""
        return self._stress_metrics

    @property
    def spectrum(self) -> Spectrum | None:
        """Return independent arrays, not the internally owned spectrum."""
        spectrum = self._spectrum
        if spectrum is None:
            return None
        return Spectrum(spectrum.frequencies.copy(), spectrum.power.copy())

    @property
    def frequency_metrics(self) -> FrequencyMetrics | None:
        """Return immutable frequency metrics when calculated."""
        return self._frequency_metrics

    @property
    def nonlinear_metrics(self) -> NonlinearMetrics | None:
        """Return immutable nonlinear metrics when calculated."""
        return self._nonlinear_metrics

    @property
    def state(self) -> str | None:
        """Return the legacy state label when analysis has completed."""
        return self._state

    @property
    def interval_count(self) -> int:
        """Return the number of original intervals without copying the list."""
        return len(self._raw_intervals)

    @property
    def is_analyzed(self) -> bool:
        """Indicate whether a complete analysis is available."""
        return self._state is not None

    def run(self) -> None:
        """Calculate individual results and publish them only after success.

        The original input stays unchanged. A failed calculation leaves the
        previous complete result (or the initial unprocessed state) intact.
        """
        clean = preprocessing.remove_outliers(self._raw_intervals)
        filtered = preprocessing.remove_extrasystoles(clean)
        intervals = np.asarray(filtered, dtype=np.float64)
        time = metrics.calculate_time_metrics(intervals)
        stress = metrics.calculate_stress_metrics(intervals)
        acf = metrics.calculate_acf(intervals).tolist()
        timestamps = metrics.calculate_timestamps(intervals).tolist()
        spectrum = metrics.calculate_spectrum(intervals)
        frequency = metrics.calculate_frequency_metrics(spectrum)
        nonlinear = metrics.calculate_nonlinear_metrics(intervals)
        state = metrics.classify_state(time.sdnn, stress.stress_index)

        self._clean_intervals = clean
        self._filtered_intervals = filtered
        self._time_metrics = time
        self._stress_metrics = stress
        self._acf = acf
        self._timestamps = timestamps
        self._spectrum = spectrum
        self._frequency_metrics = frequency
        self._nonlinear_metrics = nonlinear
        self._state = state
