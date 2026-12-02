"""Command-line entry point for the HRV workflow."""

import argparse
import logging
import sys
from pathlib import Path

# Keep the original direct-script invocation as well as package imports.
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hrv.pipeline import (
    DEFAULT_INPUT_DIR,
    DEFAULT_OUTPUT_DIR,
    HRVPipeline,
)
from hrv.sources import CSVSource, JSONSource, RRSource

LOGGER = logging.getLogger("hrv.cli")


def main() -> None:
    """Select a local recording source and run the HRV pipeline."""
    parser = argparse.ArgumentParser(description="Analyze local HRV recordings")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--input-format", choices=("csv", "json"), default="csv")
    parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"),
        default="INFO",
        help="Minimum severity of diagnostic messages sent to stderr",
    )
    args = parser.parse_args()
    logging.basicConfig(
        level=args.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )
    source: RRSource = CSVSource() if args.input_format == "csv" else JSONSource()
    pipeline = HRVPipeline(args.input_dir, args.output_dir, source=source)
    try:
        pipeline.run()
    except Exception as error:
        LOGGER.critical("ALERT: fatal workflow failure", exc_info=True)
        raise SystemExit(1) from error
    if not pipeline.processed_count:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
