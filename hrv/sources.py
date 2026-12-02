"""Interchangeable local sources of RR recordings."""

import json
import math
from pathlib import Path
from typing import Protocol

from hrv.subject import HRVSubject


class RRSource(Protocol):
    """Structural contract for loading one subject from a local file."""

    @property
    def suffix(self) -> str:
        """Return the file extension, including the leading dot."""
        ...

    def load(self, path: Path) -> HRVSubject:
        """Load an unprocessed subject or raise an input error."""
        ...


class CSVSource:
    """Read the original headerless CSV format."""

    suffix = ".csv"

    def load(self, path: Path) -> HRVSubject:
        """Delegate CSV parsing to the existing alternative constructor."""
        return HRVSubject.from_csv(path)


def _numeric_interval(value: object) -> float:
    """Convert a JSON number into a finite RR interval."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("RR intervals must be numbers")
    try:
        interval = float(value)
    except OverflowError as error:
        raise ValueError("RR interval exceeds the float range") from error
    if not math.isfinite(interval):
        raise ValueError("RR intervals must be finite")
    return interval


class JSONSource:
    """Read a JSON object containing an array of RR intervals in milliseconds."""

    suffix = ".json"

    def load(self, path: Path) -> HRVSubject:
        """Load a recording with the file stem as the subject identifier.

        Args:
            path: UTF-8 JSON file containing the rr_intervals_ms array.

        Returns:
            Unprocessed subject with the decoded RR intervals.

        Raises:
            OSError: If the file cannot be read.
            ValueError: If the JSON or its recording schema is invalid.
        """
        document: object = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(document, dict) or set(document) != {"rr_intervals_ms"}:
            raise ValueError("Expected an object with the rr_intervals_ms key")
        values: object = document["rr_intervals_ms"]
        if not isinstance(values, list) or not values:
            raise ValueError("rr_intervals_ms must be a non-empty array")
        return HRVSubject(path.stem, [_numeric_interval(value) for value in values])
