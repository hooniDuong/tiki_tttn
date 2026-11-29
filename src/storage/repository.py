"""Repository pattern interface for data storage.

Allows seamless swapping between DuckDB, Parquet, and PostgreSQL in the future
without rewriting business or analytics logic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import pandas as pd


class AnalyticsRepository(ABC):
    """Abstract interface defining required storage operations for the analytics system."""

    @abstractmethod
    def save_crawl_run(self, run_metadata: Dict[str, Any]) -> None:
        """Saves a crawl run record."""
        pass

    @abstractmethod
    def get_crawl_runs(self) -> pd.DataFrame:
        """Retrieves all crawl runs."""
        pass

    @abstractmethod
    def save_clean_snapshots(self, df: pd.DataFrame, week_number: int) -> None:
        """Saves cleaned product snapshots for a given week (idempotent)."""
        pass

    @abstractmethod
    def get_clean_snapshots(
        self, week_number: Optional[int] = None, category: Optional[str] = None
    ) -> pd.DataFrame:
        """Retrieves clean snapshots with optional week and category filters."""
        pass

    @abstractmethod
    def save_product_period_metrics(
        self, df: pd.DataFrame, prev_week: int, curr_week: int
    ) -> None:
        """Saves calculated period-over-period product metrics (idempotent)."""
        pass

    @abstractmethod
    def get_product_period_metrics(
        self,
        curr_week: Optional[int] = None,
        category: Optional[str] = None,
        include_anomalies: bool = False,
    ) -> pd.DataFrame:
        """Retrieves product period metrics."""
        pass

    @abstractmethod
    def save_category_metrics(self, df: pd.DataFrame, week_number: int) -> None:
        """Saves aggregated category metrics for a week."""
        pass

    @abstractmethod
    def save_brand_metrics(self, df: pd.DataFrame, week_number: int) -> None:
        """Saves aggregated brand metrics for a week."""
        pass

    @abstractmethod
    def get_category_metrics(self, week_number: Optional[int] = None) -> pd.DataFrame:
        """Retrieves category metrics."""
        pass

    @abstractmethod
    def save_seller_metrics(self, df: pd.DataFrame, week_number: int) -> None:
        """Saves aggregated seller metrics."""
        pass

    @abstractmethod
    def get_seller_metrics(self, week_number: Optional[int] = None) -> pd.DataFrame:
        """Retrieves seller metrics."""
        pass

    @abstractmethod
    def save_quality_report(self, report_data: Dict[str, Any]) -> None:
        """Saves a data quality report."""
        pass

    @abstractmethod
    def get_quality_reports(self) -> pd.DataFrame:
        """Retrieves all data quality reports."""
        pass
