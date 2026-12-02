"""RR input validation and legacy interval filtering."""

import csv
import math
from pathlib import Path

MIN_INTERVAL_MS = 300
MAX_INTERVAL_MS = 2000
MAX_RELATIVE_CHANGE = 0.2
MIN_ANALYSIS_INTERVALS = 4


class InvalidRecordingError(ValueError):
    """Indicate malformed or insufficient input data for an RR recording."""


def validate_intervals(intervals: list[float]) -> None:
    """Require a nonempty sequence of finite RR values.

    Args:
        intervals: RR intervals in milliseconds before physiological filtering.

    Raises:
        InvalidRecordingError: If the recording is empty or nonfinite.
    """
    if not intervals:
        raise InvalidRecordingError("Empty RR recording")
    if any(not math.isfinite(value) for value in intervals):
        raise InvalidRecordingError("RR intervals must be finite")


def _parse_interval(row: list[str]) -> float:
    if len(row) != 1:
        raise InvalidRecordingError("Expected exactly one RR value per row")
    try:
        return float(row[0])
    except ValueError as error:
        raise InvalidRecordingError(f"Invalid RR value: {row[0]!r}") from error


def read_intervals(path: Path) -> list[float]:
    """Read a headerless single-column CSV without silently dropping rows.

    Args:
        path: Input UTF-8 CSV file.

    Returns:
        Finite RR intervals in milliseconds.

    Raises:
        InvalidRecordingError: If the recording is malformed, empty or nonfinite.
        OSError: If the file cannot be opened or read.
    """
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            intervals = [_parse_interval(row) for row in csv.reader(stream, strict=True)]
    except (csv.Error, UnicodeError) as error:
        raise InvalidRecordingError(f"Malformed CSV: {error}") from error
    validate_intervals(intervals)
    return intervals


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
    if not intervals:
        return []
    filtered = [intervals[0]]
    for value in intervals[1:]:
        if abs(value - filtered[-1]) / filtered[-1] < MAX_RELATIVE_CHANGE:
            filtered.append(value)
    return filtered
