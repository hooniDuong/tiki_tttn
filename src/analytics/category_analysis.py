"""Category Analytics module.

Analyzes performance across all 26 e-commerce product categories:
sales rankings, estimated revenue, WoW growth, price variations, and multi-period heatmaps.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger

logger = get_logger("category_analysis")


class CategoryAnalyzer:
    """Provides deep-dive category performance metrics."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()

    def get_category_summary_table(
        self,
        week_number: Optional[int] = None,
        official_only: bool = False,
        exclude_anomalies: bool = True,
    ) -> pd.DataFrame:
        """Retrieves comprehensive category comparison metrics including estimated revenue and WoW growth."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["category IS NOT NULL"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            if official_only:
                where.append("is_official_shop = TRUE")

            valid_cond = "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE" if exclude_anomalies else "is_negative_sales_anomaly = FALSE"

            df = conn.execute(
                f"""
                SELECT
                    category,
                    CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                    COUNT(DISTINCT product_key) as total_matched_products,
                    COUNT(DISTINCT CASE WHEN {valid_cond} AND sales_delta > 0 THEN product_key ELSE NULL END) as valid_sales_products,
                    ROUND(AVG(CASE WHEN {valid_cond} AND daily_sales_rate > 0 THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_sales_rate,
                    ROUND(
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) * 1.0
                        / NULLIF(COUNT(DISTINCT CASE WHEN {valid_cond} AND sales_delta > 0 THEN product_key ELSE NULL END), 0),
                        1
                    ) as sales_per_product,
                    ROUND(MEDIAN(price_curr), 0) as median_price,
                    ROUND(AVG(NULLIF(rating_score_curr, 0)), 2) as avg_rating,
                    COUNT(DISTINCT shop_name) as shop_count,
                    CAST(SUM(CASE WHEN has_anomaly THEN 1 ELSE 0 END) AS BIGINT) as anomaly_count
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY category
                ORDER BY total_sales_delta DESC
                """,
                params,
            ).df()

            if df.empty:
                return df

            df["sales_per_product"] = df["sales_per_product"].fillna(0.0)
            df["avg_daily_sales_rate"] = df["avg_daily_sales_rate"].fillna(0.0)

            # Add WoW growth % if specific week >= 3
            if week_number is not None and week_number >= 3:
                prev_where = ["category IS NOT NULL", "curr_week = ?"]
                prev_params: List[Any] = [week_number - 1]
                if official_only:
                    prev_where.append("is_official_shop = TRUE")
                prev_df = conn.execute(
                    f"""
                    SELECT
                        category,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as prev_sales,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as prev_rev
                    FROM product_period_metrics
                    WHERE {' AND '.join(prev_where)}
                    GROUP BY category
                    """,
                    prev_params,
                ).df()
                if not prev_df.empty:
                    df = df.merge(prev_df, on="category", how="left")
                    df["sales_growth_pct"] = df.apply(
                        lambda r: round(((r["total_sales_delta"] - r["prev_sales"]) / r["prev_sales"]) * 100.0, 1)
                        if pd.notna(r.get("prev_sales")) and r["prev_sales"] > 0
                        else None,
                        axis=1,
                    )
                    df["revenue_growth_pct"] = df.apply(
                        lambda r: round(((r["estimated_revenue"] - r["prev_rev"]) / r["prev_rev"]) * 100.0, 1)
                        if pd.notna(r.get("prev_rev")) and r["prev_rev"] > 0
                        else None,
                        axis=1,
                    )
                    df.drop(columns=["prev_sales", "prev_rev"], inplace=True)
                else:
                    df["sales_growth_pct"] = None
                    df["revenue_growth_pct"] = None
            else:
                df["sales_growth_pct"] = None
                df["revenue_growth_pct"] = None

            total_mkt_sales = df["total_sales_delta"].sum()
            total_mkt_rev = df["estimated_revenue"].sum()
            df["sales_share_pct"] = (
                (df["total_sales_delta"] / total_mkt_sales * 100.0).round(2) if total_mkt_sales > 0 else 0.0
            )
            df["revenue_share_pct"] = (
                (df["estimated_revenue"] / total_mkt_rev * 100.0).round(2) if total_mkt_rev > 0 else 0.0
            )

            return df
        finally:
            conn.close()

    def get_category_price_distribution(
        self,
        week_number: Optional[int] = None,
        categories: Optional[List[str]] = None,
        official_only: bool = False,
    ) -> pd.DataFrame:
        """Retrieves price data by category for box plots and price distribution."""
        conn = self.store.get_connection(read_only=True)
        try:
            query = """
                SELECT
                    category,
                    current_price,
                    discount_percent,
                    rating_score
                FROM clean_product_snapshots
                WHERE current_price > 0 AND data_quality_status != 'INVALID'
            """
            params: List[Any] = []
            if week_number is not None:
                query += " AND week_number = ?"
                params.append(week_number)
            if official_only:
                query += " AND is_official_shop = TRUE"
            if categories:
                placeholders = ", ".join(["?"] * len(categories))
                query += f" AND category IN ({placeholders})"
                params.extend(categories)
            return conn.execute(query, params).df()
        finally:
            conn.close()

    def get_category_growth_matrix(
        self, official_only: bool = False, exclude_anomalies: bool = True
    ) -> pd.DataFrame:
        """Retrieves multi-week category sales & revenue data for heatmaps."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["category IS NOT NULL"]
            if official_only:
                where.append("is_official_shop = TRUE")
            valid_cond = "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE" if exclude_anomalies else "is_negative_sales_anomaly = FALSE"

            return conn.execute(
                f"""
                SELECT
                    category,
                    curr_week as week_number,
                    CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN {valid_cond} AND daily_sales_rate > 0 THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_sales_rate
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY category, curr_week
                ORDER BY category ASC, curr_week ASC
                """
            ).df()
        finally:
            conn.close()
