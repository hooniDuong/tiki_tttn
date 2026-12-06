"""Category Analytics module.

Analyzes performance across 26 main categories and multi-level sub-categories (L2..L5),
BCG growth-share opportunity quadrants, multi-week dead-stock risk, and hierarchical treemap trees.
"""

from __future__ import annotations

from typing import Any, List, Optional

import pandas as pd

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger
from src.utils.query_helpers import append_category_filter, mid_price_expr

logger = get_logger("category_analysis")


class CategoryAnalyzer:
    """Provides deep-dive category, sub-category, BCG matrix, and dead-stock metrics."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()

    def get_category_summary_table(
        self,
        week_number: Optional[int] = None,
        official_only: bool = False,
        exclude_anomalies: bool = True,
    ) -> pd.DataFrame:
        """Retrieves category comparison metrics with mid-period revenue, WoW growth, dead-stock %, and BCG quadrant."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["category IS NOT NULL"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            if official_only:
                where.append("is_official_shop = TRUE")

            p_mid = mid_price_expr()
            valid_cond = (
                "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE"
                if exclude_anomalies
                else "is_negative_sales_anomaly = FALSE"
            )

            df = conn.execute(
                f"""
                SELECT
                    category,
                    CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue,
                    COUNT(DISTINCT product_key) as total_matched_products,
                    COUNT(DISTINCT CASE WHEN {valid_cond} AND sales_delta > 0 THEN product_key ELSE NULL END) as valid_sales_products,
                    COUNT(DISTINCT CASE WHEN {valid_cond} AND COALESCE(sales_delta, 0) = 0 THEN product_key ELSE NULL END) as zero_sales_products,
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
                ORDER BY estimated_revenue DESC
                """,
                params,
            ).df()

            if df.empty:
                return df

            df["sales_per_product"] = df["sales_per_product"].fillna(0.0)
            df["avg_daily_sales_rate"] = df["avg_daily_sales_rate"].fillna(0.0)
            df["zero_sales_ratio_pct"] = (
                df["zero_sales_products"] * 100.0 / df["total_matched_products"].replace(0, pd.NA)
            ).fillna(0.0).round(1)

            # Determine comparison period for WoW growth (if week_number is None, compare latest week vs latest-1!)
            comp_week = week_number
            if comp_week is None:
                max_w_row = conn.execute("SELECT MAX(curr_week) FROM product_period_metrics").fetchone()
                if max_w_row and max_w_row[0] and int(max_w_row[0]) >= 3:
                    comp_week = int(max_w_row[0])

            if comp_week is not None and comp_week >= 3:
                cur_where = ["category IS NOT NULL", "curr_week = ?"]
                prev_where = ["category IS NOT NULL", "curr_week = ?"]
                cur_p: List[Any] = [comp_week]
                prev_p: List[Any] = [comp_week - 1]
                if official_only:
                    cur_where.append("is_official_shop = TRUE")
                    prev_where.append("is_official_shop = TRUE")

                cur_w_df = conn.execute(
                    f"""
                    SELECT
                        category,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as cur_s,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as cur_r
                    FROM product_period_metrics
                    WHERE {' AND '.join(cur_where)}
                    GROUP BY category
                    """,
                    cur_p,
                ).df()
                prev_df = conn.execute(
                    f"""
                    SELECT
                        category,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as prev_sales,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as prev_rev
                    FROM product_period_metrics
                    WHERE {' AND '.join(prev_where)}
                    GROUP BY category
                    """,
                    prev_p,
                ).df()
                if not prev_df.empty and not cur_w_df.empty:
                    g_df = cur_w_df.merge(prev_df, on="category", how="left")
                    g_df["sales_growth_pct"] = g_df.apply(
                        lambda r: round(((r["cur_s"] - r["prev_sales"]) / r["prev_sales"]) * 100.0, 1)
                        if pd.notna(r.get("prev_sales")) and r["prev_sales"] > 0
                        else 0.0,
                        axis=1,
                    )
                    g_df["revenue_growth_pct"] = g_df.apply(
                        lambda r: round(((r["cur_r"] - r["prev_rev"]) / r["prev_rev"]) * 100.0, 1)
                        if pd.notna(r.get("prev_rev")) and r["prev_rev"] > 0
                        else 0.0,
                        axis=1,
                    )
                    df = df.merge(g_df[["category", "sales_growth_pct", "revenue_growth_pct"]], on="category", how="left")
                else:
                    df["sales_growth_pct"] = 0.0
                    df["revenue_growth_pct"] = 0.0
            else:
                df["sales_growth_pct"] = 0.0
                df["revenue_growth_pct"] = 0.0

            total_mkt_sales = df["total_sales_delta"].sum()
            total_mkt_rev = df["estimated_revenue"].sum()
            df["sales_share_pct"] = (
                (df["total_sales_delta"] / total_mkt_sales * 100.0).round(2) if total_mkt_sales > 0 else 0.0
            )
            df["revenue_share_pct"] = (
                (df["estimated_revenue"] / total_mkt_rev * 100.0).round(2) if total_mkt_rev > 0 else 0.0
            )

            # BCG Quadrant Classification (#3)
            med_rev = float(df["estimated_revenue"].median())
            med_growth = float(df["revenue_growth_pct"].fillna(0.0).median())

            def _assign_bcg(row: pd.Series) -> str:
                r = float(row.get("estimated_revenue") or 0.0)
                g = float(row.get("revenue_growth_pct") or 0.0)
                if r >= med_rev and g >= med_growth:
                    return "Ngôi sao (Quy mô lớn & Tăng nhanh)"
                if r >= med_rev and g < med_growth:
                    return "Bò sữa (Quy mô lớn & Ổn định)"
                if r < med_rev and g >= med_growth:
                    return "Ngách Tiềm năng (Quy mô nhỏ & Tăng nhanh)"
                return "Cần Tái cơ cấu (Quy mô nhỏ & Chậm)"

            df["bcg_quadrant"] = df.apply(_assign_bcg, axis=1)
            return df
        finally:
            conn.close()

    def get_category_price_distribution(
        self,
        week_number: Optional[int] = None,
        categories: Optional[List[str]] = None,
        official_only: bool = False,
    ) -> pd.DataFrame:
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
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["category IS NOT NULL"]
            if official_only:
                where.append("is_official_shop = TRUE")
            p_mid = mid_price_expr()
            valid_cond = (
                "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE"
                if exclude_anomalies
                else "is_negative_sales_anomaly = FALSE"
            )
            return conn.execute(
                f"""
                SELECT
                    category,
                    curr_week as week_number,
                    CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN {valid_cond} AND daily_sales_rate > 0 THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_sales_rate
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY category, curr_week
                ORDER BY category ASC, curr_week ASC
                """
            ).df()
        finally:
            conn.close()

    def get_subcategory_summary_table(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        top_n: int = 15,
        official_only: bool = False,
        exclude_anomalies: bool = True,
    ) -> pd.DataFrame:
        """Dynamically drills down into the next sub-category level below the currently selected `category` path!"""
        conn = self.store.get_connection(read_only=True)
        try:
            cols = {
                r[0]
                for r in conn.execute(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'product_period_metrics'"
                ).fetchall()
            }
            if "sub_category" not in cols:
                return pd.DataFrame()

            # Determine which child level to show based on depth of `category`!
            depth = len([p for p in str(category).split(">") if p.strip()]) if (category and category != "Tất cả") else 0
            level_col_map = {
                0: "sub_category",
                1: "sub_category",
                2: "cat_level_3",
                3: "cat_level_4",
                4: "cat_level_5",
            }
            child_col = level_col_map.get(depth, "cat_level_5")
            if child_col not in cols:
                child_col = "sub_category"

            where = [f"{child_col} IS NOT NULL", f"TRIM({child_col}) != ''"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            append_category_filter(where, params, category)
            if official_only:
                where.append("is_official_shop = TRUE")

            p_mid = mid_price_expr()
            valid_cond = (
                "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE"
                if exclude_anomalies
                else "is_negative_sales_anomaly = FALSE"
            )
            params.append(int(top_n))

            return conn.execute(
                f"""
                SELECT
                    category,
                    {child_col} as sub_category,
                    CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue,
                    COUNT(DISTINCT product_key) as product_count,
                    COUNT(DISTINCT CASE WHEN {valid_cond} AND COALESCE(sales_delta, 0) = 0 THEN product_key ELSE NULL END) as zero_sales_count,
                    ROUND(MEDIAN(price_curr), 0) as median_price
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY category, {child_col}
                HAVING COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) > 0
                ORDER BY estimated_revenue DESC
                LIMIT ?
                """,
                params,
            ).df()
        finally:
            conn.close()

    def get_hierarchy_treemap_data(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
        exclude_anomalies: bool = True,
    ) -> pd.DataFrame:
        """Builds multi-level hierarchy data (L1 -> L2 -> L3 -> L4 -> Top Product) for interactive Treemap drill-down."""
        conn = self.store.get_connection(read_only=True)
        try:
            cols = {
                r[0]
                for r in conn.execute(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'product_period_metrics'"
                ).fetchall()
            }
            if "sub_category" not in cols or "cat_level_3" not in cols:
                return pd.DataFrame()

            where = ["category IS NOT NULL"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            append_category_filter(where, params, category)
            if official_only:
                where.append("is_official_shop = TRUE")

            p_mid = mid_price_expr()
            valid_cond = (
                "is_negative_sales_anomaly = FALSE AND has_anomaly = FALSE"
                if exclude_anomalies
                else "is_negative_sales_anomaly = FALSE"
            )

            # When viewing a specific category/sub-category, drill all the way down to Top Products!
            if category and category != "Tất cả":
                df = conn.execute(
                    f"""
                    SELECT
                        category as level_1,
                        COALESCE(NULLIF(sub_category, ''), 'Nhóm chung') as level_2,
                        COALESCE(NULLIF(cat_level_3, ''), COALESCE(NULLIF(sub_category, ''), 'Nhánh chung')) as level_3,
                        COALESCE(NULLIF(cat_level_4, ''), COALESCE(NULLIF(cat_level_3, ''), 'Ngách chung')) as level_4,
                        SUBSTR(product_name, 1, 52) as product_leaf,
                        CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue
                    FROM product_period_metrics
                    WHERE {' AND '.join(where)}
                    GROUP BY 1, 2, 3, 4, 5
                    HAVING estimated_revenue > 0
                    ORDER BY estimated_revenue DESC
                    LIMIT 160
                    """,
                    params,
                ).df()
            else:
                df = conn.execute(
                    f"""
                    SELECT
                        category as level_1,
                        COALESCE(NULLIF(sub_category, ''), 'Nhóm chung') as level_2,
                        COALESCE(NULLIF(cat_level_3, ''), COALESCE(NULLIF(sub_category, ''), 'Nhánh chung')) as level_3,
                        CAST(COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                        COALESCE(SUM(CASE WHEN {valid_cond} AND sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue
                    FROM product_period_metrics
                    WHERE {' AND '.join(where)}
                    GROUP BY 1, 2, 3
                    HAVING estimated_revenue > 0
                    ORDER BY estimated_revenue DESC
                    LIMIT 180
                    """,
                    params,
                ).df()
            return df
        finally:
            conn.close()

    def get_dead_stock_by_category(self, official_only: bool = False) -> pd.DataFrame:
        """Computes multi-week dead-stock risk (#8): products tracked >=2 intervals with 0 cumulative sales_delta."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["category IS NOT NULL", "is_negative_sales_anomaly = FALSE"]
            if official_only:
                where.append("is_official_shop = TRUE")

            return conn.execute(
                f"""
                WITH prod_life AS (
                    SELECT
                        category,
                        product_key,
                        COUNT(*) as intervals_tracked,
                        SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END) as cum_sales,
                        AVG(price_curr) as avg_price
                    FROM product_period_metrics
                    WHERE {' AND '.join(where)}
                    GROUP BY category, product_key
                    HAVING COUNT(*) >= 2
                )
                SELECT
                    category,
                    COUNT(*) as tracked_multi_week_skus,
                    SUM(CASE WHEN cum_sales = 0 THEN 1 ELSE 0 END) as dead_stock_skus,
                    ROUND(SUM(CASE WHEN cum_sales = 0 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 1) as dead_stock_pct,
                    ROUND(AVG(CASE WHEN cum_sales = 0 THEN avg_price ELSE NULL END), 0) as dead_stock_avg_price
                FROM prod_life
                GROUP BY category
                ORDER BY dead_stock_pct DESC
                """
            ).df()
        finally:
            conn.close()
