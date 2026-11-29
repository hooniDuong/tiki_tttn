"""Unified Analytics Service.

Main service layer consumed by the Streamlit application and CLI scripts.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from src.analytics.category_analysis import CategoryAnalyzer
from src.analytics.market_analysis import MarketAnalyzer
from src.analytics.pricing_analysis import PricingAnalyzer
from src.analytics.product_analysis import ProductAnalyzer
from src.analytics.rating_analysis import RatingAnalyzer
from src.analytics.seller_analysis import SellerAnalyzer
from src.services.quality_service import QualityService
from src.storage.duckdb_store import DuckDBStore


class AnalyticsService:
    """Consolidated service providing analytics and reporting across all domains."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()
        self.market = MarketAnalyzer(self.store)
        self.category = CategoryAnalyzer(self.store)
        self.product = ProductAnalyzer(self.store)
        self.pricing = PricingAnalyzer(self.store)
        self.rating = RatingAnalyzer(self.store)
        self.seller = SellerAnalyzer(self.store)
        self.quality = QualityService(self.store)

    def get_available_weeks(self) -> List[int]:
        """Returns sorted list of all available observation weeks."""
        conn = self.store.get_connection(read_only=True)
        try:
            df = conn.execute(
                "SELECT DISTINCT week_number FROM clean_product_snapshots ORDER BY week_number ASC"
            ).df()
            return [int(w) for w in df["week_number"].tolist()] if not df.empty else []
        finally:
            conn.close()

    def get_available_categories(self) -> List[str]:
        """Returns sorted list of available canonical product categories."""
        conn = self.store.get_connection(read_only=True)
        try:
            df = conn.execute(
                "SELECT DISTINCT category FROM clean_product_snapshots WHERE category IS NOT NULL ORDER BY category ASC"
            ).df()
            return df["category"].tolist() if not df.empty else []
        finally:
            conn.close()
