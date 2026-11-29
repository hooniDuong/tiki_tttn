"""Cache Manager module.

Manages in-memory and disk caches, with invalidation triggers on data updates.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("cache_manager")


class CacheManager:
    """Manages application caching."""

    def __init__(self, cache_dir: Optional[Path] = None) -> None:
        self.cache_dir = cache_dir or settings.cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def clear_all_caches(self) -> None:
        """Clears local cache files and notifies Streamlit to invalidate its cache."""
        try:
            for item in self.cache_dir.iterdir():
                if item.is_file():
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item)
            logger.info("Local disk cache cleared.")
        except Exception as e:
            logger.warning("Error clearing disk cache: %s", e)

        # Clear Streamlit cache if running in Streamlit context
        try:
            import streamlit as st

            if hasattr(st, "cache_data"):
                st.cache_data.clear()
            if hasattr(st, "cache_resource"):
                st.cache_resource.clear()
            logger.info("Streamlit in-memory cache cleared.")
        except Exception:
            pass
