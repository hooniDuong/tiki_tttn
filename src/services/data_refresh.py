"""Data Refresh Service module.

Orchestrates manual and automatic data refreshes, checks for newly
available observation files, and manages cache invalidation.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ingestion.file_discovery import FileDiscovery
from src.processing.pipeline import DataPipeline
from src.services.cache_manager import CacheManager
from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger

logger = get_logger("data_refresh_service")


class DataRefreshService:
    """Coordinates data synchronization and pipeline execution."""

    def __init__(
        self,
        pipeline: Optional[DataPipeline] = None,
        store: Optional[DuckDBStore] = None,
        cache_manager: Optional[CacheManager] = None,
    ) -> None:
        self.store = store or DuckDBStore()
        self.pipeline = pipeline or DataPipeline(db_store=self.store)
        self.cache_manager = cache_manager or CacheManager()
        self.file_discovery = FileDiscovery()

    def check_for_new_data(self) -> Dict[str, Any]:
        """Detects whether newly added files or changes exist compared to processed crawl runs."""
        discovered = self.file_discovery.discover_files()
        existing_runs = self.store.get_crawl_runs()

        processed_weeks = (
            set(existing_runs["week_number"].tolist())
            if not existing_runs.empty
            else set()
        )

        unprocessed_files = [
            f for f in discovered if not f.is_duplicate and f.week_number not in processed_weeks
        ]

        return {
            "has_new_data": len(unprocessed_files) > 0,
            "new_files_count": len(unprocessed_files),
            "new_weeks": [f.week_number for f in unprocessed_files],
            "total_discovered": len(discovered),
            "already_processed_weeks": sorted(list(processed_weeks)),
        }

    def trigger_manual_refresh(self, force_reprocess: bool = False) -> Dict[str, Any]:
        """Executes full pipeline and invalidates caches."""
        logger.info("Manual data refresh triggered (force_reprocess=%s)...", force_reprocess)
        try:
            result = self.pipeline.run_full_pipeline(force_reprocess=force_reprocess)
            # Invalidate all caches
            self.cache_manager.clear_all_caches()
            result["cache_cleared"] = True
            logger.info("Manual data refresh succeeded: %s", result)
            return result
        except Exception as e:
            logger.error("Data refresh failed: %s", e)
            return {
                "status": "error",
                "message": str(e),
                "processed_weeks": [],
            }
