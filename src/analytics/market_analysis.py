"""Market Analysis module.

Computes overarching market KPIs, macro trends across observation periods,
estimated GMV/revenue, period-over-period growth rates, and aggregated consumption indicators.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger

logger = get_logger("market_analysis")


def _calc_growth_pct(curr_val: float, prev_val: float) -> Optional[float]:
    if prev_val is None or prev_val <= 0:
        return None
    return round(((curr_val - prev_val) / prev_val) * 100.0, 1)


class MarketAnalyzer:
    """Analyzes high-level e-commerce market trends."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()

    def get_market_overview_kpis(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
        exclude_anomalies: bool = True,
        all_periods: bool = False,
    ) -> Dict[str, Any]:
        """Calculates macro KPIs, estimated revenue, and WoW growth for Market Overview."""
        conn = self.store.get_connection(read_only=True)
        try:
            weeks_df = conn.execute(
                "SELECT DISTINCT week_number FROM clean_product_snapshots ORDER BY week_number"
            ).df()
            total_weeks = len(weeks_df)
            if total_weeks == 0:
                return {
                    "total_periods": 0,
                    "selected_week": 0,
                    "period_label": "Chưa có dữ liệu",
                    "date_range_label": "",
                    "category_count": 0,
                    "unique_product_count": 0,
                    "brand_count": 0,
                    "shop_count": 0,
                    "total_records": 0,
                    "valid_records": 0,
                    "validity_rate_pct": 0.0,
                    "total_sales_delta": 0,
                    "estimated_revenue": 0.0,
                    "active_sales_products": 0,
                    "active_sales_shops": 0,
                    "matched_products_count": 0,
                    "avg_daily_sales_rate": 0.0,
                    "sales_growth_pct": None,
                    "revenue_growth_pct": None,
                    "active_products_growth_pct": None,
                    "active_shops_growth_pct": None,
                    "last_sync_time": "Chưa có",
                }

            min_week = int(weeks_df["week_number"].min())
            latest_week = int(weeks_df["week_number"].max())
            use_all = all_periods and (week_number is None)
            selected_week = latest_week if (week_number is None and not use_all) else week_number

            # Build snapshot filter
            snap_where = ["1=1"]
            snap_params: List[Any] = []
            if selected_week is not None:
                snap_where.append("week_number = ?")
                snap_params.append(selected_week)
            if category and category != "Tất cả":
                snap_where.append("category = ?")
                snap_params.append(category)
            if official_only:
                snap_where.append("is_official_shop = TRUE")

            snap_sql = f"""
                SELECT
                    COUNT(DISTINCT category) as cat_count,
                    COUNT(DISTINCT product_key) as prod_count,
                    COUNT(DISTINCT NULLIF(brand, '')) as brand_count,
                    COUNT(DISTINCT shop_name) as shop_count,
                    COUNT(*) as total_records,
                    SUM(CASE WHEN data_quality_status = 'VALID' THEN 1 ELSE 0 END) as valid_records,
                    MIN(collected_at) as min_ts,
                    MAX(collected_at) as max_ts
                FROM clean_product_snapshots
                WHERE {' AND '.join(snap_where)}
            """
            snap_kpis = conn.execute(snap_sql, snap_params).df()

            cat_count = int(snap_kpis["cat_count"].iloc[0] or 0)
            prod_count = int(snap_kpis["prod_count"].iloc[0] or 0)
            brand_count = int(snap_kpis["brand_count"].iloc[0] or 0)
            shop_count = int(snap_kpis["shop_count"].iloc[0] or 0)
            total_records = int(snap_kpis["total_records"].iloc[0] or 0)
            valid_records = int(snap_kpis["valid_records"].iloc[0] or 0)
            validity_rate = round(float(valid_records / total_records * 100.0), 1) if total_records > 0 else 0.0

            min_ts = snap_kpis["min_ts"].iloc[0]
            max_ts = snap_kpis["max_ts"].iloc[0]
            date_range_label = ""
            if pd.notna(min_ts) and pd.notna(max_ts):
                d1 = pd.to_datetime(min_ts).strftime("%d/%m/%Y")
                d2 = pd.to_datetime(max_ts).strftime("%d/%m/%Y")
                date_range_label = f"{d1} – {d2}" if d1 != d2 else d2

            # Helper to query period metrics for a given week (or all weeks)
            def _query_period_agg(target_week: Optional[int]) -> Dict[str, float]:
                m_where = ["1=1"]
                m_params: List[Any] = []
                if target_week is not None:
                    m_where.append("curr_week = ?")
                    m_params.append(target_week)
                if category and category != "Tất cả":
                    m_where.append("category = ?")
                    m_params.append(category)
                if official_only:
                    m_where.append("is_official_shop = TRUE")

                valid_cond = "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE" if exclude_anomalies else "is_negative_sales_anomaly = FALSE"
                m_sql = f"""
                    SELECT
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as total_sales_delta,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                        AVG(CASE WHEN {valid_cond} AND daily_sales_rate > 0 THEN daily_sales_rate ELSE NULL END) as avg_daily_rate,
                        COUNT(DISTINCT CASE WHEN {valid_cond} AND sales_delta > 0 THEN product_key ELSE NULL END) as active_products,
                        COUNT(DISTINCT CASE WHEN {valid_cond} AND sales_delta > 0 THEN shop_name ELSE NULL END) as active_shops,
                        COUNT(DISTINCT product_key) as matched_products_count
                    FROM product_period_metrics
                    WHERE {' AND '.join(m_where)}
                """
                row = conn.execute(m_sql, m_params).df().iloc[0]
                return {
                    "total_sales_delta": int(round(float(row["total_sales_delta"] or 0))),
                    "estimated_revenue": float(row["estimated_revenue"] or 0.0),
                    "avg_daily_rate": round(float(row["avg_daily_rate"]), 2) if pd.notna(row["avg_daily_rate"]) else 0.0,
                    "active_products": int(row["active_products"] or 0),
                    "active_shops": int(row["active_shops"] or 0),
                    "matched_products_count": int(row["matched_products_count"] or 0),
                }

            curr_agg = _query_period_agg(selected_week)

            # Calculate WoW growth if viewing a specific week >= 3
            sales_growth_pct = None
            revenue_growth_pct = None
            active_products_growth_pct = None
            active_shops_growth_pct = None

            if selected_week is not None and selected_week >= 3:
                prev_agg = _query_period_agg(selected_week - 1)
                if prev_agg["matched_products_count"] > 0:
                    sales_growth_pct = _calc_growth_pct(curr_agg["total_sales_delta"], prev_agg["total_sales_delta"])
                    revenue_growth_pct = _calc_growth_pct(curr_agg["estimated_revenue"], prev_agg["estimated_revenue"])
                    active_products_growth_pct = _calc_growth_pct(curr_agg["active_products"], prev_agg["active_products"])
                    active_shops_growth_pct = _calc_growth_pct(curr_agg["active_shops"], prev_agg["active_shops"])

            if selected_week is None:
                period_label = f"Toàn kỳ (Tuần {min_week} → Tuần {latest_week})"
            elif selected_week > 1:
                period_label = f"Tuần {selected_week - 1} → Tuần {selected_week}"
            else:
                period_label = f"Tuần {selected_week} (Kỳ gốc)"

            latest_time_df = conn.execute(
                "SELECT MAX(completed_at) as last_sync FROM crawl_runs WHERE status = 'COMPLETED'"
            ).df()
            last_sync = (
                str(latest_time_df["last_sync"].iloc[0])
                if not latest_time_df.empty and pd.notna(latest_time_df["last_sync"].iloc[0])
                else "Chưa có"
            )

            return {
                "total_periods": total_weeks,
                "selected_week": selected_week if selected_week is not None else latest_week,
                "is_all_periods": use_all,
                "period_label": period_label,
                "date_range_label": date_range_label,
                "category_count": cat_count,
                "unique_product_count": prod_count,
                "brand_count": brand_count,
                "shop_count": shop_count,
                "total_records": total_records,
                "valid_records": valid_records,
                "validity_rate_pct": validity_rate,
                "total_sales_delta": int(curr_agg["total_sales_delta"]),
                "estimated_revenue": float(curr_agg["estimated_revenue"]),
                "active_sales_products": int(curr_agg["active_products"]),
                "active_sales_shops": int(curr_agg["active_shops"]),
                "matched_products_count": int(curr_agg["matched_products_count"]),
                "avg_daily_sales_rate": float(curr_agg["avg_daily_rate"]),
                "sales_growth_pct": sales_growth_pct,
                "revenue_growth_pct": revenue_growth_pct,
                "active_products_growth_pct": active_products_growth_pct,
                "active_shops_growth_pct": active_shops_growth_pct,
                "last_sync_time": last_sync,
            }
        finally:
            conn.close()

    def get_sales_trend_by_week(
        self,
        category: Optional[str] = None,
        official_only: bool = False,
        exclude_anomalies: bool = True,
    ) -> pd.DataFrame:
        """Retrieves total valid sales delta, estimated revenue, and daily rate per interval."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["1=1"]
            params: List[Any] = []
            if category and category != "Tất cả":
                where.append("category = ?")
                params.append(category)
            if official_only:
                where.append("is_official_shop = TRUE")

            valid_cond = "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE" if exclude_anomalies else "is_negative_sales_anomaly = FALSE"
            return conn.execute(
                f"""
                SELECT
                    curr_week as week_number,
                    observation_interval,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN {valid_cond} AND daily_sales_rate > 0 THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_rate,
                    COUNT(DISTINCT CASE WHEN {valid_cond} AND sales_delta > 0 THEN product_key ELSE NULL END) as active_products,
                    COUNT(DISTINCT product_key) as matched_count
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY curr_week, observation_interval
                ORDER BY curr_week ASC
                """,
                params,
            ).df()
        finally:
            conn.close()

    def get_top_categories_by_sales(
        self,
        week_number: Optional[int] = None,
        top_n: int = 10,
        official_only: bool = False,
        exclude_anomalies: bool = True,
        sort_by: str = "sales_delta",
    ) -> pd.DataFrame:
        """Retrieves top categories with both sales volume and estimated revenue."""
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
            order_col = "estimated_revenue" if sort_by == "estimated_revenue" else "total_sales_delta"
            params.append(top_n)

            return conn.execute(
                f"""
                SELECT
                    category,
                    CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN {valid_cond} AND daily_sales_rate > 0 THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_sales_rate,
                    COUNT(DISTINCT product_key) as total_matched_products,
                    ROUND(MEDIAN(price_curr), 0) as median_price
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY category
                ORDER BY {order_col} DESC
                LIMIT ?
                """,
                params,
            ).df()
        finally:
            conn.close()

    def get_product_distribution_by_category(
        self, week_number: Optional[int] = None, official_only: bool = False
    ) -> pd.DataFrame:
        """Retrieves number of products per category in a specific snapshot or across all snapshots."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["category IS NOT NULL"]
            params: List[Any] = []
            if week_number is not None:
                where.append("week_number = ?")
                params.append(week_number)
            if official_only:
                where.append("is_official_shop = TRUE")

            count_expr = "COUNT(*)" if week_number is not None else "COUNT(DISTINCT product_key)"
            return conn.execute(
                f"""
                SELECT
                    category,
                    {count_expr} as product_count,
                    ROUND(AVG(current_price), 0) as avg_price,
                    ROUND(AVG(rating_score), 2) as avg_rating
                FROM clean_product_snapshots
                WHERE {' AND '.join(where)}
                GROUP BY category
                ORDER BY product_count DESC
                """,
                params,
            ).df()
        finally:
            conn.close()

    def get_shop_type_share(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        exclude_anomalies: bool = True,
    ) -> pd.DataFrame:
        """Breaks down sales and estimated revenue between Official Stores and Marketplace Shops."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["1=1"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            if category and category != "Tất cả":
                where.append("category = ?")
                params.append(category)

            valid_cond = "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE" if exclude_anomalies else "is_negative_sales_anomaly = FALSE"
            return conn.execute(
                f"""
                SELECT
                    CASE WHEN is_official_shop THEN 'Gian hàng chính hãng' ELSE 'Gian hàng thường' END as shop_type,
                    COUNT(DISTINCT shop_name) as seller_count,
                    COUNT(DISTINCT product_key) as product_count,
                    CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY shop_type
                ORDER BY estimated_revenue DESC
                """,
                params,
            ).df()
        finally:
            conn.close()
