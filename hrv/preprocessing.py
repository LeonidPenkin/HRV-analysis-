"""Legacy RR interval filtering."""

from pathlib import Path

import pandas as pd

MIN_INTERVAL_MS = 300
MAX_INTERVAL_MS = 2000
MAX_RELATIVE_CHANGE = 0.2


def read_intervals(path: Path) -> list[float]:
    """Read the first column of a headerless RR interval CSV.

    Args:
        path: Input CSV file.

    Returns:
        RR intervals in milliseconds.
    """
    return [float(value) for value in pd.read_csv(path, header=None)[0]]


def remove_outliers(intervals: list[float]) -> list[float]:
    """Keep intervals within the inclusive legacy physiological bounds.

    Args:
        intervals: Original RR intervals in milliseconds.

    Returns:
        Intervals between the configured minimum and maximum.
    """
    return [value for value in intervals if MIN_INTERVAL_MS <= value <= MAX_INTERVAL_MS]


def remove_extrasystoles(intervals: list[float]) -> list[float]:
    """Apply the legacy sequential relative-change filter.

    Args:
        intervals: Intervals after outlier removal.

    Returns:
        Intervals passing the comparison with the last accepted value.
    """
    filtered = [intervals[0]]
    for value in intervals[1:]:
        if abs(value - filtered[-1]) / filtered[-1] < MAX_RELATIVE_CHANGE:
            filtered.append(value)
    return filtered
