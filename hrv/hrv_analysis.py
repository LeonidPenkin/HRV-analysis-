"""Command-line entry point for the HRV workflow."""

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


def main() -> None:
    """Run the HRV pipeline with the original input and output directories."""
    HRVPipeline(DEFAULT_INPUT_DIR, DEFAULT_OUTPUT_DIR).run()


if __name__ == "__main__":
    main()
