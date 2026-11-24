"""Cohort-level orchestration of the legacy HRV workflow."""

from pathlib import Path

from hrv import plotting, preprocessing, reporting
from hrv.subject import HRVSubject

DEFAULT_INPUT_DIR = Path("hrv/data")
DEFAULT_OUTPUT_DIR = Path("output")
DEFAULT_SUBJECT_IDS = ("subject_01", "subject_02", "subject_03", "subject_04")


class HRVPipeline:
    """Coordinate reading, individual analyses, plotting and cohort reports."""

    def __init__(self, input_dir: Path, output_dir: Path) -> None:
        """Initialize the original four-subject workflow.

        Args:
            input_dir: Directory containing subject CSV files.
            output_dir: Destination for plots and the summary.
        """
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.subjects: list[HRVSubject] = []
        self.failed_files: list[Path] = []

    def run(self) -> None:
        """Run the complete workflow and regenerate the cohort summary."""
        self.subjects.clear()
        self.failed_files.clear()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        for subject_id in DEFAULT_SUBJECT_IDS:
            self._process_subject(self.input_dir / f"{subject_id}.csv")
        reporting.save_summary(self.subjects, self.output_dir)

    def _process_subject(self, path: Path) -> None:
        display_path = str(path) if path.is_absolute() else f"./{path.as_posix()}"
        print("=====", display_path, "=====")
        try:
            intervals = preprocessing.read_intervals(path)
        except (OSError, ValueError):
            print("Не удалось прочитать файл", display_path)
            self.failed_files.append(path)
            return
        subject = HRVSubject(path.stem, intervals)
        subject.run()
        reporting.print_subject_report(subject)
        plotting.generate_plots(subject, self.output_dir)
        self.subjects.append(subject)
