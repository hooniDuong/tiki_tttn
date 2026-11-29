"""Brand and Seller Analytics module.

Analyzes market concentration, top merchant and manufacturer shares,
estimated revenue, WoW growth, and official vs marketplace merchant performance.
Strictly guarantees deduplication of merchant follower/rating metrics.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger

logger = get_logger("seller_analysis")


class SellerAnalyzer:
    """Analyzes brands and retail merchants."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()

    def get_top_brands(
        self,
        week_number: Optional[int] = None,
        top_n: int = 20,
        category: Optional[str] = None,
        official_only: bool = False,
        sort_by: str = "sales_delta",
    ) -> pd.DataFrame:
        """Retrieves top brands with sales delta, estimated revenue, shop count, avg price, and WoW growth."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = [
                "brand IS NOT NULL",
                "TRIM(brand) != ''",
                "LOWER(TRIM(brand)) NOT IN ('oem', 'no brand', 'unknown', 'khác')",
                "is_negative_sales_anomaly = FALSE",
                "has_anomaly = FALSE",
            ]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            if category and category != "Tất cả":
                where.append("category = ?")
                params.append(category)
            if official_only:
                where.append("is_official_shop = TRUE")

            order_col = "estimated_revenue" if sort_by == "estimated_revenue" else "total_sales_delta"

            df = conn.execute(
                f"""
                SELECT
                    brand,
                    COUNT(DISTINCT product_key) as product_count,
                    COUNT(DISTINCT CASE WHEN sales_delta > 0 THEN product_key ELSE NULL END) as active_product_count,
                    COUNT(DISTINCT CASE WHEN sales_delta > 0 THEN shop_name ELSE NULL END) as shop_count,
                    CAST(COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN daily_sales_rate > 0 THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_sales_rate,
                    ROUND(AVG(price_curr), 0) as avg_price
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY brand
                HAVING COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END), 0) > 0
                ORDER BY {order_col} DESC
                LIMIT ?
                """,
                params + [top_n],
            ).df()

            if df.empty:
                return df

            # Market total for concentration share
            tot_row = conn.execute(
                f"""
                SELECT
                    COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as mkt_sales,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as mkt_rev
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                """,
                params,
            ).df().iloc[0]

            mkt_sales = float(tot_row["mkt_sales"] or 0)
            mkt_rev = float(tot_row["mkt_rev"] or 0)
            df["sales_share_pct"] = (df["total_sales_delta"] / mkt_sales * 100.0).round(2) if mkt_sales > 0 else 0.0
            df["revenue_share_pct"] = (df["estimated_revenue"] / mkt_rev * 100.0).round(2) if mkt_rev > 0 else 0.0

            # WoW growth when week_number >= 3
            if week_number is not None and week_number >= 3:
                prev_where = [w for w in where if w != "curr_week = ?"] + ["curr_week = ?"]
                prev_params = [p for p in params if p != week_number] + [week_number - 1]
                prev_df = conn.execute(
                    f"""
                    SELECT
                        brand,
                        COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as prev_sales,
                        COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as prev_rev
                    FROM product_period_metrics
                    WHERE {' AND '.join(prev_where)}
                    GROUP BY brand
                    """,
                    prev_params,
                ).df()
                if not prev_df.empty:
                    df = df.merge(prev_df, on="brand", how="left")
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

            return df
        finally:
            conn.close()

    def get_top_sellers(
        self,
        week_number: Optional[int] = None,
        top_n: int = 20,
        category: Optional[str] = None,
        official_only: bool = False,
        sort_by: str = "sales_delta",
    ) -> pd.DataFrame:
        """Retrieves top merchants by sales delta or estimated revenue (strictly deduplicated shop stats)."""
        conn = self.store.get_connection(read_only=True)
        try:
            m_where = [
                "m.shop_name IS NOT NULL",
                "TRIM(m.shop_name) != ''",
                "m.is_negative_sales_anomaly = FALSE",
                "m.has_anomaly = FALSE",
            ]
            params: List[Any] = []
            if week_number is not None:
                m_where.append("m.curr_week = ?")
                params.append(week_number)
            if category and category != "Tất cả":
                m_where.append("m.category = ?")
                params.append(category)
            if official_only:
                m_where.append("m.is_official_shop = TRUE")

            order_col = "estimated_revenue" if sort_by == "estimated_revenue" else "total_sales_delta"

            # Strictly deduplicate seller metadata from seller_metrics via MAX/BOOL_OR per shop_name
            seller_meta_cte = """
                SELECT
                    shop_name,
                    BOOL_OR(is_official_shop) as is_official_meta,
                    ROUND(AVG(NULLIF(shop_rating, 0)), 2) as shop_rating,
                    MAX(shop_followers) as shop_followers,
                    MAX(shop_review_count) as shop_review_count,
                    MAX(shop_age_days) as shop_age_days
                FROM seller_metrics
                GROUP BY shop_name
            """

            df = conn.execute(
                f"""
                WITH seller_meta AS ({seller_meta_cte}),
                shop_agg AS (
                    SELECT
                        m.shop_name,
                        BOOL_OR(m.is_official_shop) as is_official_shop,
                        COUNT(DISTINCT m.product_key) as matched_products_count,
                        COUNT(DISTINCT CASE WHEN m.sales_delta > 0 THEN m.product_key ELSE NULL END) as active_products_count,
                        CAST(COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                        COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta * COALESCE(m.price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                        ROUND(AVG(m.price_curr), 0) as avg_price,
                        MODE(NULLIF(TRIM(m.brand), '')) as top_brand
                    FROM product_period_metrics m
                    WHERE {' AND '.join(m_where)}
                    GROUP BY m.shop_name
                    HAVING COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta ELSE 0 END), 0) > 0
                )
                SELECT
                    a.shop_name,
                    COALESCE(sm.is_official_meta, a.is_official_shop) as is_official_shop,
                    sm.shop_rating,
                    sm.shop_followers,
                    sm.shop_review_count,
                    sm.shop_age_days,
                    a.matched_products_count,
                    a.active_products_count,
                    a.total_sales_delta,
                    a.estimated_revenue,
                    a.avg_price,
                    COALESCE(a.top_brand, 'Đa thương hiệu') as top_brand
                FROM shop_agg a
                LEFT JOIN seller_meta sm ON a.shop_name = sm.shop_name
                ORDER BY {order_col} DESC
                LIMIT ?
                """,
                params + [top_n],
            ).df()

            if df.empty:
                return df

            tot_row = conn.execute(
                f"""
                SELECT
                    COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta ELSE 0 END), 0) as mkt_sales,
                    COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta * COALESCE(m.price_curr, 0) ELSE 0 END), 0) as mkt_rev
                FROM product_period_metrics m
                WHERE {' AND '.join(m_where)}
                """,
                params,
            ).df().iloc[0]

            mkt_sales = float(tot_row["mkt_sales"] or 0)
            mkt_rev = float(tot_row["mkt_rev"] or 0)
            df["sales_share_pct"] = (df["total_sales_delta"] / mkt_sales * 100.0).round(2) if mkt_sales > 0 else 0.0
            df["revenue_share_pct"] = (df["estimated_revenue"] / mkt_rev * 100.0).round(2) if mkt_rev > 0 else 0.0

            if week_number is not None and week_number >= 3:
                prev_where = [w for w in m_where if w != "m.curr_week = ?"] + ["m.curr_week = ?"]
                prev_params = [p for p in params if p != week_number] + [week_number - 1]
                prev_df = conn.execute(
                    f"""
                    SELECT
                        m.shop_name,
                        COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta ELSE 0 END), 0) as prev_sales,
                        COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta * COALESCE(m.price_curr, 0) ELSE 0 END), 0) as prev_rev
                    FROM product_period_metrics m
                    WHERE {' AND '.join(prev_where)}
                    GROUP BY m.shop_name
                    """,
                    prev_params,
                ).df()
                if not prev_df.empty:
                    df = df.merge(prev_df, on="shop_name", how="left")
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

            return df
        finally:
            conn.close()

    def get_official_vs_non_official_comparison(
        self, week_number: Optional[int] = None, category: Optional[str] = None
    ) -> pd.DataFrame:
        """Compares official merchants (Tiki Trading, Official Stores) vs standard sellers."""
        conn = self.store.get_connection(read_only=True)
        try:
            m_where = ["m.shop_name IS NOT NULL", "m.is_negative_sales_anomaly = FALSE", "m.has_anomaly = FALSE"]
            params: List[Any] = []
            if week_number is not None:
                m_where.append("m.curr_week = ?")
                params.append(week_number)
            if category and category != "Tất cả":
                m_where.append("m.category = ?")
                params.append(category)

            query = f"""
                WITH dedup_sellers AS (
                    SELECT
                        shop_name,
                        BOOL_OR(is_official_shop) as is_official_shop,
                        AVG(NULLIF(shop_rating, 0)) as shop_rating,
                        MAX(shop_followers) as shop_followers
                    FROM seller_metrics
                    GROUP BY shop_name
                ),
                period_shops AS (
                    SELECT
                        m.shop_name,
                        BOOL_OR(m.is_official_shop) as is_official_m,
                        SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta ELSE 0 END) as sales_delta,
                        SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta * COALESCE(m.price_curr, 0) ELSE 0 END) as est_rev
                    FROM product_period_metrics m
                    WHERE {' AND '.join(m_where)}
                    GROUP BY m.shop_name
                )
                SELECT
                    CASE WHEN COALESCE(ds.is_official_shop, ps.is_official_m) THEN 'Shop Chính Hãng' ELSE 'Shop Thường' END as shop_type,
                    COUNT(DISTINCT ps.shop_name) as seller_count,
                    CAST(COALESCE(SUM(ps.sales_delta), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(ps.est_rev), 0) as estimated_revenue,
                    ROUND(AVG(ds.shop_rating), 2) as avg_shop_rating,
                    ROUND(AVG(ds.shop_followers), 0) as avg_followers,
                    ROUND(COALESCE(SUM(ps.sales_delta), 0) * 1.0 / NULLIF(COUNT(DISTINCT ps.shop_name), 0), 1) as sales_per_seller,
                    ROUND(COALESCE(SUM(ps.est_rev), 0) * 1.0 / NULLIF(COUNT(DISTINCT ps.shop_name), 0), 0) as revenue_per_seller
                FROM period_shops ps
                LEFT JOIN dedup_sellers ds ON ps.shop_name = ds.shop_name
                GROUP BY shop_type
                ORDER BY estimated_revenue DESC
            """
            return conn.execute(query, params).df()
        finally:
            conn.close()
