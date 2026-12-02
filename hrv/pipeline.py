"""Cohort-level orchestration of the legacy HRV workflow."""

import logging
from pathlib import Path

from hrv import plotting, reporting
from hrv.preprocessing import InvalidRecordingError
from hrv.sources import CSVSource, RRSource
from hrv.subject import HRVSubject

LOGGER = logging.getLogger(__name__)

DEFAULT_INPUT_DIR = Path("hrv/data")
DEFAULT_OUTPUT_DIR = Path("output")
DEFAULT_SUBJECT_IDS = ("subject_01", "subject_02", "subject_03", "subject_04")


class HRVPipeline:
    """Coordinate reading, individual analyses, plotting and cohort reports."""

    def __init__(
        self, input_dir: Path, output_dir: Path, *, source: RRSource | None = None
    ) -> None:
        """Initialize the original four-subject workflow.

        Args:
            input_dir: Directory containing subject recordings.
            output_dir: Destination for plots and the summary.
            source: Recording reader; defaults to the original CSV format.
        """
        self._input_dir = input_dir
        self._output_dir = output_dir
        self._source: RRSource = CSVSource() if source is None else source
        self._subjects: list[HRVSubject] = []
        self._failed_files: list[Path] = []

    def __repr__(self) -> str:
        """Describe the cohort configuration and current processing counts."""
        return (
            f"{type(self).__name__}(input_dir={self.input_dir!r}, "
            f"output_dir={self.output_dir!r}, processed_count={self.processed_count}, "
            f"failed_count={self.failed_count})"
        )

    @property
    def input_dir(self) -> Path:
        """Return the input directory."""
        return self._input_dir

    @property
    def output_dir(self) -> Path:
        """Return the destination directory."""
        return self._output_dir

    @property
    def subjects(self) -> list[HRVSubject]:
        """Return a shallow copy of the successfully analyzed cohort."""
        return self._subjects.copy()

    @property
    def failed_files(self) -> list[Path]:
        """Return a copy of failed input paths."""
        return self._failed_files.copy()

    @property
    def processed_count(self) -> int:
        """Return the number of successfully analyzed subjects."""
        return len(self._subjects)

    @property
    def failed_count(self) -> int:
        """Return the number of rejected input recordings."""
        return len(self._failed_files)

    def run(self) -> None:
        """Run the complete workflow and regenerate the cohort summary."""
        LOGGER.info("Starting HRV analysis: input=%s output=%s", self.input_dir, self.output_dir)
        self._subjects.clear()
        self._failed_files.clear()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        for subject_id in DEFAULT_SUBJECT_IDS:
            self._process_subject(self.input_dir / f"{subject_id}{self._source.suffix}")
        reporting.save_summary(self._subjects, self.output_dir)
        LOGGER.info(
            "Cohort complete: processed=%d failed=%d total=%d",
            self.processed_count,
            self.failed_count,
            len(DEFAULT_SUBJECT_IDS),
        )
        if not self.processed_count:
            LOGGER.critical("ALERT: no valid recordings; analysis unsuccessful")

    def _process_subject(self, path: Path) -> None:
        LOGGER.info("Processing %s", path)
        display_path = str(path) if path.is_absolute() else f"./{path.as_posix()}"
        print("=====", display_path, "=====")
        try:
            subject = self._source.load(path)
        except (OSError, InvalidRecordingError) as error:
            self._record_failure(path, f"Не удалось прочитать файл: {error}")
            return
        LOGGER.debug("Loaded %s: %d RR intervals", subject.subject_id, subject.interval_count)
        try:
            subject.run()
        except InvalidRecordingError as error:
            self._record_failure(path, f"Некорректная запись: {error}")
            return
        reporting.print_subject_report(subject)
        plotting.generate_plots(subject, self.output_dir)
        self._subjects.append(subject)
        LOGGER.info("Completed %s", subject.subject_id)

    def _record_failure(self, path: Path, reason: str) -> None:
        LOGGER.warning("%s: %s", path, reason)
        self._failed_files.append(path)
