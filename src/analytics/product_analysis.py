"""Product Analytics module.

Analyzes individual product performance: top performers by volume or estimated revenue,
velocity leaders, WoW growth deltas, price shocks, and historical drill-downs.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger

logger = get_logger("product_analysis")


class ProductAnalyzer:
    """Analyzes product-level consumption and trends."""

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
    ) -> pd.DataFrame:
        """Retrieves top products by sales delta, estimated revenue, or daily velocity.

        Deduplicates across periods when week_number is None ('Tất cả các kỳ').
        Computes period-over-period growth % when comparing consecutive weeks.
        """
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

                if category and category != "Tất cả":
                    where.append("m.category = ?")
                    params.append(category)
                if official_only:
                    where.append("m.is_official_shop = TRUE")
                if exclude_anomalies:
                    where.append("m.has_anomaly = FALSE AND m.is_negative_sales_anomaly = FALSE AND m.sales_delta > 0")
                if search_keyword and search_keyword.strip():
                    kw = f"%{search_keyword.strip().lower()}%"
                    where.append("(LOWER(m.product_name) LIKE ? OR LOWER(COALESCE(m.brand, '')) LIKE ? OR LOWER(COALESCE(m.shop_name, '')) LIKE ?)")
                    params.extend([kw, kw, kw])

                prev_w = week_number - 1
                sql = f"""
                    SELECT
                        m.product_key,
                        m.product_name,
                        m.category,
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
                        (CASE WHEN m.sales_delta > 0 THEN m.sales_delta * COALESCE(m.price_curr, 0) ELSE 0 END) as estimated_revenue,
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
                # Aggregate across all intervals per unique product_key
                where = ["sales_delta IS NOT NULL"]
                params = []
                if category and category != "Tất cả":
                    where.append("category = ?")
                    params.append(category)
                if official_only:
                    where.append("is_official_shop = TRUE")
                if exclude_anomalies:
                    where.append("has_anomaly = FALSE AND is_negative_sales_anomaly = FALSE AND sales_delta > 0")
                if search_keyword and search_keyword.strip():
                    kw = f"%{search_keyword.strip().lower()}%"
                    where.append("(LOWER(product_name) LIKE ? OR LOWER(COALESCE(brand, '')) LIKE ? OR LOWER(COALESCE(shop_name, '')) LIKE ?)")
                    params.extend([kw, kw, kw])

                params.append(top_n)
                sql = f"""
                    SELECT
                        product_key,
                        ARG_MAX(product_name, curr_week) as product_name,
                        ARG_MAX(category, curr_week) as category,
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
                        SUM(CASE WHEN sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END) as estimated_revenue,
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
        """Retrieves products with the largest price shifts between periods."""
        conn = self.store.get_connection(read_only=True)
        try:
            query = """
                SELECT
                    product_key,
                    product_name,
                    category,
                    brand,
                    shop_name,
                    is_official_shop,
                    price_prev,
                    price_curr,
                    price_change_vnd,
                    price_change_pct,
                    sales_delta,
                    (CASE WHEN sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END) as estimated_revenue,
                    daily_sales_rate,
                    rating_score_curr as rating_score,
                    review_count_curr as review_count,
                    observation_interval,
                    image_url,
                    product_url
                FROM product_period_metrics
                WHERE price_change_pct IS NOT NULL
                  AND ABS(price_change_pct) >= ?
            """
            params: List[Any] = [min_abs_change_pct]
            if week_number is not None:
                query += " AND curr_week = ?"
                params.append(week_number)
            if category and category != "Tất cả":
                query += " AND category = ?"
                params.append(category)
            if official_only:
                query += " AND is_official_shop = TRUE"
            if search_keyword and search_keyword.strip():
                kw = f"%{search_keyword.strip().lower()}%"
                query += " AND (LOWER(product_name) LIKE ? OR LOWER(COALESCE(brand, '')) LIKE ?)"
                params.extend([kw, kw])
            query += " ORDER BY ABS(price_change_pct) DESC LIMIT ?"
            params.append(top_n)
            return conn.execute(query, params).df()
        finally:
            conn.close()

    def get_product_detail_history(self, product_key: str) -> Dict[str, Any]:
        """Fetches the complete historical trajectory of a specific product."""
        conn = self.store.get_connection(read_only=True)
        try:
            snapshots = conn.execute(
                """
                SELECT
                    week_number,
                    product_name,
                    brand,
                    category,
                    shop_name,
                    current_price,
                    original_price,
                    discount_percent,
                    sold_count,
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

            metrics = conn.execute(
                """
                SELECT
                    curr_week as week_number,
                    observation_interval,
                    sales_delta,
                    (CASE WHEN sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END) as estimated_revenue,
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
