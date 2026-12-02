"""Interchangeable local sources of RR recordings."""

import json
from pathlib import Path
from typing import Protocol

from hrv.preprocessing import InvalidRecordingError, validate_intervals
from hrv.subject import HRVSubject


class RRSource(Protocol):
    """Structural contract for loading one subject from a local file."""

    @property
    def suffix(self) -> str:
        """Return the file extension, including the leading dot."""
        ...

    def load(self, path: Path) -> HRVSubject:
        """Load a subject, raising OSError or InvalidRecordingError on input failure."""
        ...


class CSVSource:
    """Read the original headerless CSV format."""

    suffix = ".csv"

    def load(self, path: Path) -> HRVSubject:
        """Delegate CSV parsing to the existing alternative constructor."""
        return HRVSubject.from_csv(path)


def _numeric_interval(value: object) -> float:
    """Convert a JSON number to a float before shared validation."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidRecordingError("RR intervals must be numbers")
    try:
        return float(value)
    except OverflowError as error:
        raise InvalidRecordingError("RR interval exceeds the float range") from error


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
            InvalidRecordingError: If the JSON or its recording schema is invalid.
        """
        try:
            document: object = json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError as error:
            raise InvalidRecordingError(f"Malformed JSON: {error}") from error
        if not isinstance(document, dict) or set(document) != {"rr_intervals_ms"}:
            raise InvalidRecordingError("Expected an object with the rr_intervals_ms key")
        values: object = document["rr_intervals_ms"]
        if not isinstance(values, list) or not values:
            raise InvalidRecordingError("rr_intervals_ms must be a non-empty array")
        intervals = [_numeric_interval(value) for value in values]
        validate_intervals(intervals)
        return HRVSubject(path.stem, intervals)
