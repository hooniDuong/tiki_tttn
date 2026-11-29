"""Parquet Storage module.

Provides partitioned storage and retrieval using Apache Parquet
for long-term storage and analytical queries.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("parquet_store")


class ParquetStore:
    """Manages Parquet partitioned files."""

    def __init__(self, base_dir: Optional[Path] = None) -> None:
        self.base_dir = base_dir or settings.processed_data_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save_snapshot(self, df: pd.DataFrame, week_number: int) -> Path:
        """Saves a weekly snapshot DataFrame to Parquet format."""
        target_dir = self.base_dir / f"week_{week_number}"
        target_dir.mkdir(parents=True, exist_ok=True)
        file_path = target_dir / "snapshots.parquet"

        try:
            df.to_parquet(file_path, engine="pyarrow", index=False)
            logger.info("Saved Parquet snapshot to %s", file_path)
            return file_path
        except Exception as e:
            logger.error("Failed to save Parquet snapshot to %s: %s", file_path, e)
            raise

    def load_snapshot(self, week_number: int) -> Optional[pd.DataFrame]:
        """Loads a weekly snapshot from Parquet format."""
        file_path = self.base_dir / f"week_{week_number}" / "snapshots.parquet"
        if not file_path.exists():
            return None
        try:
            return pd.read_parquet(file_path, engine="pyarrow")
        except Exception as e:
            logger.error("Failed to load Parquet snapshot from %s: %s", file_path, e)
            return None
