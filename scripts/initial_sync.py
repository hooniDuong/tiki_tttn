"""Script to execute initial full sync of all available weekly observation data."""

import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.processing.pipeline import DataPipeline
from src.utils.logger import get_logger

logger = get_logger("initial_sync_script")


def main() -> None:
    logger.info("Executing initial full sync...")
    pipeline = DataPipeline()
    result = pipeline.run_full_pipeline(force_reprocess=True)
    logger.info("Initial sync completed: %s", result)
    print("\n" + "=" * 50)
    print("INITIAL SYNC RESULTS:")
    for k, v in result.items():
        print(f"  {k}: {v}")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
