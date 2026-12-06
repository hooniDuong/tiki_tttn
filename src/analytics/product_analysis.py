"""Product Analytics module.

Analyzes individual product performance, multi-level category filtering, direct product pin,
1k+ adjusted sales, mid-period revenue, price shocks, historical trajectories, and SKU lifecycle (New Entrants vs Delisted).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger
from src.utils.query_helpers import append_category_filter, mid_price_expr

logger = get_logger("product_analysis")


class ProductAnalyzer:
    """Analyzes product-level consumption, price shifts, and assortment lifecycle."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()

    def get_top_products_by_sales_delta(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        top_n: int = 50,
        exclude_anomalies: bool = True,
        official_only: bool = False,
        search_keyword: Optional[str] = None,
        sort_by: str = "sales_delta",
        product_key_filter: Optional[str] = None,
    ) -> pd.DataFrame:
        """Retrieves top products supporting multi-level '>' category_path and direct product_key filtering."""
        conn = self.store.get_connection(read_only=True)
        try:
            order_map = {
                "sales_delta": "sales_delta DESC",
                "estimated_revenue": "estimated_revenue DESC",
                "daily_sales_rate": "daily_sales_rate DESC",
            }
            order_clause = order_map.get(sort_by, "sales_delta DESC")

            if week_number is not None:
                where = ["m.sales_delta IS NOT NULL", "m.curr_week = ?"]
                params: List[Any] = [week_number]

                append_category_filter(where, params, category, table_alias="m")
                if product_key_filter:
                    where.append("m.product_key = ?")
                    params.append(product_key_filter)
                if official_only:
                    where.append("m.is_official_shop = TRUE")
                if exclude_anomalies and not product_key_filter:
                    where.append("m.has_anomaly = FALSE AND m.is_negative_sales_anomaly = FALSE AND m.sales_delta > 0")
                if search_keyword and search_keyword.strip():
                    kw = f"%{search_keyword.strip().lower()}%"
                    where.append("(LOWER(m.product_name) LIKE ? OR LOWER(COALESCE(m.brand, '')) LIKE ? OR LOWER(COALESCE(m.shop_name, '')) LIKE ?)")
                    params.extend([kw, kw, kw])

                p_mid = mid_price_expr("m")
                prev_w = week_number - 1
                sql = f"""
                    SELECT
                        m.product_key,
                        m.product_name,
                        m.category,
                        m.sub_category,
                        m.category_path,
                        m.brand,
                        m.shop_name,
                        m.is_official_shop,
                        m.price_curr as current_price,
                        m.price_prev,
                        m.original_price_curr as original_price,
                        m.discount_percent_curr as discount_percent,
                        m.rating_score_curr as rating_score,
                        m.review_count_curr as review_count,
                        m.sold_count_curr as sold_count,
                        m.sales_delta,
                        COALESCE(m.adjusted_sales_delta, m.sales_delta) as adjusted_sales_delta,
                        (CASE WHEN m.sales_delta > 0 THEN m.sales_delta * ({p_mid}) ELSE 0 END) as estimated_revenue,
                        m.daily_sales_rate,
                        m.price_change_pct,
                        CASE
                            WHEN p.sales_delta IS NOT NULL AND p.sales_delta > 0
                                THEN ROUND(((m.sales_delta - p.sales_delta) * 100.0) / p.sales_delta, 1)
                            ELSE NULL
                        END as sales_growth_pct,
                        m.observation_interval,
                        m.image_url,
                        m.product_url,
                        m.has_anomaly
                    FROM product_period_metrics m
                    LEFT JOIN (
                        SELECT product_key, sales_delta
                        FROM product_period_metrics
                        WHERE curr_week = ? AND has_anomaly = FALSE
                    ) p ON m.product_key = p.product_key
                    WHERE {' AND '.join(where)}
                    ORDER BY {order_clause}
                    LIMIT ?
                """
                full_params = [prev_w] + params + [top_n]
                return conn.execute(sql, full_params).df()
            else:
                where = ["sales_delta IS NOT NULL"]
                params = []
                append_category_filter(where, params, category)
                if product_key_filter:
                    where.append("product_key = ?")
                    params.append(product_key_filter)
                if official_only:
                    where.append("is_official_shop = TRUE")
                if exclude_anomalies and not product_key_filter:
                    where.append("has_anomaly = FALSE AND is_negative_sales_anomaly = FALSE AND sales_delta > 0")
                if search_keyword and search_keyword.strip():
                    kw = f"%{search_keyword.strip().lower()}%"
                    where.append("(LOWER(product_name) LIKE ? OR LOWER(COALESCE(brand, '')) LIKE ? OR LOWER(COALESCE(shop_name, '')) LIKE ?)")
                    params.extend([kw, kw, kw])

                p_mid = mid_price_expr()
                params.append(top_n)
                sql = f"""
                    SELECT
                        product_key,
                        ARG_MAX(product_name, curr_week) as product_name,
                        ARG_MAX(category, curr_week) as category,
                        ARG_MAX(sub_category, curr_week) as sub_category,
                        ARG_MAX(category_path, curr_week) as category_path,
                        ARG_MAX(brand, curr_week) as brand,
                        ARG_MAX(shop_name, curr_week) as shop_name,
                        BOOL_OR(is_official_shop) as is_official_shop,
                        ARG_MAX(price_curr, curr_week) as current_price,
                        ARG_MIN(price_prev, curr_week) as price_prev,
                        ARG_MAX(original_price_curr, curr_week) as original_price,
                        ARG_MAX(discount_percent_curr, curr_week) as discount_percent,
                        ARG_MAX(rating_score_curr, curr_week) as rating_score,
                        MAX(review_count_curr) as review_count,
                        MAX(sold_count_curr) as sold_count,
                        SUM(sales_delta) as sales_delta,
                        SUM(COALESCE(adjusted_sales_delta, sales_delta)) as adjusted_sales_delta,
                        SUM(CASE WHEN sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END) as estimated_revenue,
                        ROUND(AVG(daily_sales_rate), 2) as daily_sales_rate,
                        ARG_MAX(price_change_pct, curr_week) as price_change_pct,
                        NULL as sales_growth_pct,
                        'Toàn kỳ' as observation_interval,
                        ARG_MAX(image_url, curr_week) as image_url,
                        ARG_MAX(product_url, curr_week) as product_url,
                        BOOL_OR(has_anomaly) as has_anomaly
                    FROM product_period_metrics
                    WHERE {' AND '.join(where)}
                    GROUP BY product_key
                    ORDER BY {order_clause}
                    LIMIT ?
                """
                return conn.execute(sql, params).df()
        finally:
            conn.close()

    def get_price_jump_products(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        min_abs_change_pct: float = 30.0,
        top_n: int = 50,
        official_only: bool = False,
        search_keyword: Optional[str] = None,
    ) -> pd.DataFrame:
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["price_change_pct IS NOT NULL", "ABS(price_change_pct) >= ?"]
            params: List[Any] = [min_abs_change_pct]
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            append_category_filter(where, params, category)
            if official_only:
                where.append("is_official_shop = TRUE")
            if search_keyword and search_keyword.strip():
                kw = f"%{search_keyword.strip().lower()}%"
                where.append("(LOWER(product_name) LIKE ? OR LOWER(COALESCE(brand, '')) LIKE ?)")
                params.extend([kw, kw])
            params.append(top_n)

            p_mid = mid_price_expr()
            query = f"""
                SELECT
                    product_key,
                    product_name,
                    category,
                    sub_category,
                    brand,
                    shop_name,
                    is_official_shop,
                    price_prev,
                    price_curr,
                    price_change_vnd,
                    price_change_pct,
                    sales_delta,
                    (CASE WHEN sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END) as estimated_revenue,
                    daily_sales_rate,
                    rating_score_curr as rating_score,
                    review_count_curr as review_count,
                    observation_interval,
                    image_url,
                    product_url
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                ORDER BY ABS(price_change_pct) DESC
                LIMIT ?
            """
            return conn.execute(query, params).df()
        finally:
            conn.close()

    def get_lifecycle_entrants_and_exits(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
        top_n: int = 30,
    ) -> Dict[str, Any]:
        """Improvement #9: Tracks Newly Listed SKUs (New Entrants) vs Delisted/Out-of-Stock SKUs between W(t-1) and W(t)."""
        conn = self.store.get_connection(read_only=True)
        try:
            weeks_df = conn.execute(
                "SELECT DISTINCT week_number FROM clean_product_snapshots ORDER BY week_number"
            ).df()
            weeks = [int(w) for w in weeks_df["week_number"].tolist()] if not weeks_df.empty else []
            if len(weeks) < 2:
                return {"new_entrants": pd.DataFrame(), "delisted": pd.DataFrame(), "summary": {}}

            curr_w = week_number if (week_number in weeks and week_number > weeks[0]) else weeks[-1]
            prev_w = curr_w - 1

            c_where = ["c.week_number = ?"]
            c_params: List[Any] = [curr_w]
            append_category_filter(c_where, c_params, category, table_alias="c")
            if official_only:
                c_where.append("c.is_official_shop = TRUE")

            p_where = ["p.week_number = ?"]
            p_params: List[Any] = [prev_w]
            append_category_filter(p_where, p_params, category, table_alias="p")
            if official_only:
                p_where.append("p.is_official_shop = TRUE")

            # Count totals
            cnt_new = conn.execute(
                f"""
                SELECT COUNT(DISTINCT c.product_key)
                FROM clean_product_snapshots c
                LEFT JOIN (SELECT DISTINCT product_key FROM clean_product_snapshots WHERE week_number = ?) p
                  ON c.product_key = p.product_key
                WHERE {' AND '.join(c_where)} AND p.product_key IS NULL
                """,
                [prev_w] + c_params,
            ).fetchone()[0]

            cnt_delisted = conn.execute(
                f"""
                SELECT COUNT(DISTINCT p.product_key)
                FROM clean_product_snapshots p
                LEFT JOIN (SELECT DISTINCT product_key FROM clean_product_snapshots WHERE week_number = ?) c
                  ON p.product_key = c.product_key
                WHERE {' AND '.join(p_where)} AND c.product_key IS NULL
                """,
                [curr_w] + p_params,
            ).fetchone()[0]

            cnt_curr_total = conn.execute(
                f"SELECT COUNT(DISTINCT c.product_key) FROM clean_product_snapshots c WHERE {' AND '.join(c_where)}",
                c_params,
            ).fetchone()[0]

            df_new = conn.execute(
                f"""
                SELECT
                    c.product_name,
                    c.category,
                    c.sub_category,
                    c.brand,
                    c.shop_name,
                    c.is_official_shop,
                    c.current_price,
                    c.discount_percent,
                    c.sold_count,
                    c.rating_score,
                    c.review_count,
                    c.product_url
                FROM clean_product_snapshots c
                LEFT JOIN (SELECT DISTINCT product_key FROM clean_product_snapshots WHERE week_number = ?) p
                  ON c.product_key = p.product_key
                WHERE {' AND '.join(c_where)} AND p.product_key IS NULL
                ORDER BY COALESCE(c.sold_count, 0) DESC
                LIMIT ?
                """,
                [prev_w] + c_params + [top_n],
            ).df()

            df_exit = conn.execute(
                f"""
                SELECT
                    p.product_name,
                    p.category,
                    p.sub_category,
                    p.brand,
                    p.shop_name,
                    p.is_official_shop,
                    p.current_price as last_price,
                    p.sold_count as last_sold_count,
                    p.rating_score,
                    p.product_url
                FROM clean_product_snapshots p
                LEFT JOIN (SELECT DISTINCT product_key FROM clean_product_snapshots WHERE week_number = ?) c
                  ON p.product_key = c.product_key
                WHERE {' AND '.join(p_where)} AND c.product_key IS NULL
                ORDER BY COALESCE(p.sold_count, 0) DESC
                LIMIT ?
                """,
                [curr_w] + p_params + [top_n],
            ).df()

            return {
                "curr_week": curr_w,
                "prev_week": prev_w,
                "new_count": int(cnt_new or 0),
                "delisted_count": int(cnt_delisted or 0),
                "curr_total": int(cnt_curr_total or 0),
                "churn_rate_pct": round(int(cnt_delisted or 0) * 100.0 / max(1, int(cnt_curr_total or 1)), 1),
                "new_entrants": df_new,
                "delisted": df_exit,
            }
        finally:
            conn.close()

    def get_product_detail_history(self, product_key: str) -> Dict[str, Any]:
        conn = self.store.get_connection(read_only=True)
        try:
            snapshots = conn.execute(
                """
                SELECT
                    week_number,
                    product_name,
                    brand,
                    category,
                    sub_category,
                    category_path,
                    shop_name,
                    current_price,
                    original_price,
                    discount_percent,
                    sold_count,
                    is_sold_count_approx,
                    rating_score,
                    review_count,
                    is_official_shop,
                    collected_at,
                    image_url,
                    product_url,
                    data_quality_status
                FROM clean_product_snapshots
                WHERE product_key = ?
                ORDER BY week_number ASC
                """,
                [product_key],
            ).df()

            p_mid = mid_price_expr()
            metrics = conn.execute(
                f"""
                SELECT
                    curr_week as week_number,
                    observation_interval,
                    sales_delta,
                    COALESCE(adjusted_sales_delta, sales_delta) as adjusted_sales_delta,
                    (CASE WHEN sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END) as estimated_revenue,
                    daily_sales_rate,
                    price_prev,
                    price_curr,
                    price_change_pct,
                    review_delta,
                    has_anomaly,
                    is_negative_sales_anomaly
                FROM product_period_metrics
                WHERE product_key = ?
                ORDER BY curr_week ASC
                """,
                [product_key],
            ).df()

            return {
                "product_key": product_key,
                "snapshots": snapshots,
                "metrics": metrics,
            }
        finally:
            conn.close()
