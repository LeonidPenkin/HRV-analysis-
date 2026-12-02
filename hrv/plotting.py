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
POINCARE_SIZE = (8, 8)
POINCARE_ANGLE_DEG = 45
POINCARE_MARGIN_FRACTION = 0.05
POINCARE_MIN_MARGIN_MS = 1.0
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
    metrics = subject.poincare_metrics
    if metrics is None:
        raise ValueError("Poincare metrics have not been calculated")
    _, axes = plt.subplots(figsize=POINCARE_SIZE)
    intervals = subject.filtered_intervals
    axes.scatter(intervals[:-1], intervals[1:], s=12, alpha=0.6)
    radius = max(metrics.sd1, metrics.sd2)
    interval_min = min(intervals)
    interval_max = max(intervals)
    lower = min(interval_min, metrics.center_x - radius, metrics.center_y - radius)
    upper = max(interval_max, metrics.center_x + radius, metrics.center_y + radius)
    margin = max((upper - lower) * POINCARE_MARGIN_FRACTION, POINCARE_MIN_MARGIN_MS)
    bounds = (lower - margin, upper + margin)
    axes.plot(bounds, bounds, color="gray", linestyle="--", label="Identity")
    ellipse = Ellipse(
        xy=(metrics.center_x, metrics.center_y),
        width=2 * metrics.sd2,
        height=2 * metrics.sd1,
        angle=POINCARE_ANGLE_DEG,
        edgecolor="r",
        facecolor="none",
        linewidth=2,
        label="1 SD ellipse",
    )
    axes.add_patch(ellipse)
    axes.set(xlim=bounds, ylim=bounds, xlabel="RR(n), ms", ylabel="RR(n+1), ms")
    axes.set_aspect("equal", adjustable="box")
    axes.set_title(f"Poincare: SD1={metrics.sd1:.2f} ms, SD2={metrics.sd2:.2f} ms")
    axes.legend()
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
