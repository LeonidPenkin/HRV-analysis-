"""Rendering of the six original per-subject HRV plots."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse
from scipy.interpolate import CubicSpline

from hrv.metrics import HISTOGRAM_BINS
from hrv.subject import HRVSubject

STANDARD_SIZE = (20, 8)
ACF_SIZE = (60, 30)
ACF_LAG_COUNT = 129
POINCARE_PAIR_COUNT = 299
POINCARE_REFERENCE_CENTER_MS = 975.0
PLOT_MIN = 400
PLOT_MAX = 1300
INTERPOLATION_STEP_SECONDS = 3


def _save(output_dir: Path, subject_id: str, plot_type: str) -> None:
    try:
        plt.savefig(output_dir / f"hrv_{plot_type}_{subject_id}.png")
    finally:
        plt.close()


def _histogram(subject: HRVSubject, output_dir: Path) -> None:
    plt.figure(figsize=STANDARD_SIZE)
    plt.hist(subject.filtered_intervals, bins=HISTOGRAM_BINS)
    _save(output_dir, subject.subject_id, "hist")


def _acf(subject: HRVSubject, output_dir: Path) -> None:
    _, axes = plt.subplots(1, figsize=ACF_SIZE)
    values = subject.acf[:ACF_LAG_COUNT]
    if np.any(np.isfinite(values)):
        axes.stem(range(len(values)), values)
    else:
        axes.set_title("ACF undefined for constant RR intervals")
    _save(output_dir, subject.subject_id, "acf")


def _scatter(subject: HRVSubject, output_dir: Path) -> None:
    plt.figure(figsize=STANDARD_SIZE)
    plt.xlim(PLOT_MIN, PLOT_MAX)
    plt.ylim(PLOT_MIN, PLOT_MAX)
    intervals = subject.filtered_intervals
    pair_count = min(POINCARE_PAIR_COUNT, len(intervals) - 1)
    plt.scatter(intervals[:pair_count], intervals[1 : pair_count + 1])
    diagonal = range(PLOT_MIN, PLOT_MAX)
    plt.plot(diagonal, diagonal)
    ellipse = Ellipse(
        xy=(POINCARE_REFERENCE_CENTER_MS, POINCARE_REFERENCE_CENTER_MS),
        width=300,
        height=110,
        edgecolor="r",
        fc="None",
        ls="solid",
        lw=3,
        angle=45,
    )
    plt.gca().add_patch(ellipse)
    _save(output_dir, subject.subject_id, "scatter")


def _rhythmogram(subject: HRVSubject, output_dir: Path) -> None:
    plt.figure(figsize=STANDARD_SIZE)
    plt.scatter(subject.timestamps, subject.filtered_intervals)
    plt.plot(subject.timestamps, subject.filtered_intervals)
    plt.title("Кардиоритмограмма")
    _save(output_dir, subject.subject_id, "rhythmogram")


def _pulsogram(subject: HRVSubject, output_dir: Path) -> None:
    timestamps = np.arange(0, subject.timestamps[-1], INTERPOLATION_STEP_SECONDS)
    spline = CubicSpline(subject.timestamps, subject.filtered_intervals)
    interpolated = spline(timestamps)
    plt.figure(figsize=STANDARD_SIZE)
    plt.plot(timestamps, interpolated)
    plt.scatter(timestamps, interpolated)
    plt.title("Пульсограмма")
    _save(output_dir, subject.subject_id, "pulsogram")


def _spectrum(subject: HRVSubject, output_dir: Path) -> None:
    spectrum = subject.spectrum
    if spectrum is None:
        raise ValueError("Spectrum has not been calculated")
    half = len(spectrum.frequencies) // 2
    plt.figure(figsize=STANDARD_SIZE)
    plt.plot(spectrum.frequencies[:half], 2 * spectrum.power[:half])
    _save(output_dir, subject.subject_id, "spectrum")


def generate_plots(subject: HRVSubject, output_dir: Path) -> None:
    """Save the six legacy plots for an analyzed subject.

    Args:
        subject: Subject with completed calculations.
        output_dir: Directory for PNG output.
    """
    plt.switch_backend("Agg")
    _histogram(subject, output_dir)
    _acf(subject, output_dir)
    _scatter(subject, output_dir)
    _rhythmogram(subject, output_dir)
    _pulsogram(subject, output_dir)
    _spectrum(subject, output_dir)
