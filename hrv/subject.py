"""Individual subject and their derived HRV measurements."""

from pathlib import Path
from typing import Self

import numpy as np

from hrv import metrics, preprocessing
from hrv.models import (
    FrequencyMetrics,
    NonlinearMetrics,
    PoincareMetrics,
    Spectrum,
    StressMetrics,
    SubjectAnalysis,
    TimeMetrics,
)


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
        self._analysis: SubjectAnalysis | None = None

    def __repr__(self) -> str:
        """Describe the subject without printing its data or measurements."""
        return (
            f"{type(self).__name__}(subject_id={self.subject_id!r}, "
            f"interval_count={self.interval_count}, is_analyzed={self.is_analyzed})"
        )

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
        return list(self._analysis.clean_intervals) if self._analysis is not None else []

    @property
    def filtered_intervals(self) -> list[float]:
        """Return a copy of intervals after both filters."""
        return list(self._analysis.filtered_intervals) if self._analysis is not None else []

    @property
    def acf(self) -> list[float]:
        """Return a copy of the calculated autocorrelation."""
        return list(self._analysis.acf) if self._analysis is not None else []

    @property
    def timestamps(self) -> list[float]:
        """Return a copy of the reconstructed timestamps."""
        return list(self._analysis.timestamps) if self._analysis is not None else []

    @property
    def time_metrics(self) -> TimeMetrics | None:
        """Return immutable time metrics when calculated."""
        return self._analysis.time_metrics if self._analysis is not None else None

    @property
    def stress_metrics(self) -> StressMetrics | None:
        """Return immutable stress metrics when calculated."""
        return self._analysis.stress_metrics if self._analysis is not None else None

    @property
    def spectrum(self) -> Spectrum | None:
        """Return independent arrays, not the internally owned spectrum."""
        if self._analysis is None:
            return None
        spectrum = self._analysis.spectrum
        return Spectrum(spectrum.frequencies.copy(), spectrum.power.copy())

    @property
    def frequency_metrics(self) -> FrequencyMetrics | None:
        """Return immutable frequency metrics when calculated."""
        return self._analysis.frequency_metrics if self._analysis is not None else None

    @property
    def nonlinear_metrics(self) -> NonlinearMetrics | None:
        """Return immutable nonlinear metrics when calculated."""
        return self._analysis.nonlinear_metrics if self._analysis is not None else None

    @property
    def poincare_metrics(self) -> PoincareMetrics | None:
        """Return immutable Poincare metrics when calculated."""
        return self._analysis.poincare_metrics if self._analysis is not None else None

    @property
    def state(self) -> str | None:
        """Return the legacy state label when analysis has completed."""
        return self._analysis.state if self._analysis is not None else None

    @property
    def interval_count(self) -> int:
        """Return the number of original intervals without copying the list."""
        return len(self._raw_intervals)

    @property
    def is_analyzed(self) -> bool:
        """Indicate whether a complete analysis is available."""
        return self._analysis is not None

    def run(self) -> None:
        """Calculate individual results and publish them only after success.

        The original input stays unchanged. A failed calculation leaves the
        previous complete result (or the initial unprocessed state) intact.

        Raises:
            InvalidRecordingError: If input is empty, nonfinite or too short
                after filtering.
        """
        preprocessing.validate_intervals(self._raw_intervals)
        clean = preprocessing.remove_outliers(self._raw_intervals)
        filtered = preprocessing.remove_extrasystoles(clean)
        if len(filtered) < preprocessing.MIN_ANALYSIS_INTERVALS:
            raise preprocessing.InvalidRecordingError(
                f"Need at least {preprocessing.MIN_ANALYSIS_INTERVALS} filtered RR intervals; "
                f"got {len(filtered)}"
            )
        intervals = np.asarray(filtered, dtype=np.float64)
        time = metrics.calculate_time_metrics(intervals)
        stress = metrics.calculate_stress_metrics(intervals)
        acf = metrics.calculate_acf(intervals).tolist()
        timestamps = metrics.calculate_timestamps(intervals).tolist()
        spectrum = metrics.calculate_spectrum(intervals)
        frequency = metrics.calculate_frequency_metrics(spectrum)
        nonlinear = metrics.calculate_nonlinear_metrics(intervals)
        poincare = metrics.calculate_poincare_metrics(intervals)
        state = metrics.classify_state(time.sdnn, stress.stress_index)

        self._analysis = SubjectAnalysis(
            clean_intervals=tuple(clean),
            filtered_intervals=tuple(filtered),
            acf=tuple(acf),
            timestamps=tuple(timestamps),
            time_metrics=time,
            stress_metrics=stress,
            spectrum=spectrum,
            frequency_metrics=frequency,
            nonlinear_metrics=nonlinear,
            poincare_metrics=poincare,
            state=state,
        )
