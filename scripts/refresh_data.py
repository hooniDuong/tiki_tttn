"""Script to check for new observation files and run incremental refresh."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.services.data_refresh import DataRefreshService
from src.utils.logger import get_logger

logger = get_logger("refresh_script")


def main() -> None:
    service = DataRefreshService()
    status = service.check_for_new_data()
    print("New data check:", status)

    if status["has_new_data"]:
        print(f"Discovered {status['new_files_count']} new file(s) for weeks: {status['new_weeks']}. Starting refresh...")
        result = service.trigger_manual_refresh(force_reprocess=False)
        print("Refresh result:", result)
    else:
        print("No new data files detected. System is up to date.")


if __name__ == "__main__":
    main()
