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
from src.utils.query_helpers import append_category_filter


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
        """Returns sorted list of available 26 canonical main product categories."""
        conn = self.store.get_connection(read_only=True)
        try:
            df = conn.execute(
                "SELECT DISTINCT category FROM clean_product_snapshots WHERE category IS NOT NULL ORDER BY category ASC"
            ).df()
            return df["category"].tolist() if not df.empty else []
        finally:
            conn.close()

    def get_child_categories(
        self,
        parent_path: str,
        level: int,
    ) -> List[str]:
        """Returns sorted child category nodes at `level` (2, 3, 4, or 5) under `parent_path`."""
        if not parent_path or parent_path == "Tất cả":
            return []
        col_map = {2: "sub_category", 3: "cat_level_3", 4: "cat_level_4", 5: "cat_level_5"}
        target_col = col_map.get(level)
        if not target_col:
            return []

        conn = self.store.get_connection(read_only=True)
        try:
            cols = {
                r[0]
                for r in conn.execute(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'clean_product_snapshots'"
                ).fetchall()
            }
            if target_col not in cols:
                return []

            where = [f"{target_col} IS NOT NULL", f"TRIM({target_col}) != ''"]
            params: List[Any] = []
            append_category_filter(where, params, parent_path)

            df = conn.execute(
                f"""
                SELECT DISTINCT {target_col} as child_name
                FROM clean_product_snapshots
                WHERE {' AND '.join(where)}
                ORDER BY child_name ASC
                """,
                params,
            ).df()
            return df["child_name"].tolist() if not df.empty else []
        finally:
            conn.close()

    def get_products_in_category_path(
        self,
        category_path: str,
        week_number: Optional[int] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Returns top products inside a selected category/sub-category path for direct product drill-down."""
        if not category_path or category_path == "Tất cả":
            return []
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["product_name IS NOT NULL"]
            params: List[Any] = []
            if week_number is not None:
                where.append("week_number = ?")
                params.append(week_number)
            append_category_filter(where, params, category_path)
            params.append(int(limit))

            df = conn.execute(
                f"""
                SELECT
                    product_key,
                    ARG_MAX(product_name, week_number) as product_name,
                    MAX(COALESCE(sold_count, 0)) as sold_count,
                    ARG_MAX(current_price, week_number) as current_price
                FROM clean_product_snapshots
                WHERE {' AND '.join(where)}
                GROUP BY product_key
                ORDER BY sold_count DESC
                LIMIT ?
                """,
                params,
            ).df()
            return df.to_dict("records") if not df.empty else []
        finally:
            conn.close()
