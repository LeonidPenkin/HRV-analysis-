"""Individual subject and their derived HRV measurements."""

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
        self.subject_id = subject_id
        self.raw_intervals = raw_intervals.copy()
        self.clean_intervals: list[float] = []
        self.filtered_intervals: list[float] = []
        self.acf: list[float] = []
        self.timestamps: list[float] = []
        self.time_metrics: TimeMetrics | None = None
        self.stress_metrics: StressMetrics | None = None
        self.spectrum: Spectrum | None = None
        self.frequency_metrics: FrequencyMetrics | None = None
        self.nonlinear_metrics: NonlinearMetrics | None = None
        self.state: str | None = None

    def run(self) -> None:
        """Calculate all individual results without reading or writing files."""
        self.clean_intervals = preprocessing.remove_outliers(self.raw_intervals)
        self.filtered_intervals = preprocessing.remove_extrasystoles(self.clean_intervals)
        intervals = np.asarray(self.filtered_intervals, dtype=np.float64)
        self.time_metrics = metrics.calculate_time_metrics(intervals)
        self.stress_metrics = metrics.calculate_stress_metrics(intervals)
        self.acf = metrics.calculate_acf(intervals).tolist()
        self.timestamps = metrics.calculate_timestamps(intervals).tolist()
        self.spectrum = metrics.calculate_spectrum(intervals)
        self.frequency_metrics = metrics.calculate_frequency_metrics(self.spectrum)
        self.nonlinear_metrics = metrics.calculate_nonlinear_metrics(intervals)
        self.state = metrics.classify_state(
            self.time_metrics.sdnn, self.stress_metrics.stress_index
        )
