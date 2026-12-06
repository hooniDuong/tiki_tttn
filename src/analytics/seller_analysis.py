"""Brand and Seller Analytics module.

Analyzes market concentration (CR4 & HHI), 3-tier merchant ecosystem (1P Tiki Trading vs 3P Official vs 3P Standard),
Brand Protection / MAP price-undercut alerts (#7), and strictly deduplicated seller rankings.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger
from src.utils.query_helpers import append_category_filter, mid_price_expr

logger = get_logger("seller_analysis")


def _classify_hhi(hhi_val: float) -> str:
    if hhi_val >= 2500:
        return "Tập trung rất cao / Độc quyền nhóm (HHI ≥ 2.500)"
    if hhi_val >= 1500:
        return "Tập trung trung bình (1.500 ≤ HHI < 2.500)"
    return "Cạnh tranh phân tán / Thị trường mở (HHI < 1.500)"


class SellerAnalyzer:
    """Analyzes brands, retail merchants, HHI concentration, and MAP brand protection."""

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
            append_category_filter(where, params, category)
            if official_only:
                where.append("is_official_shop = TRUE")

            p_mid = mid_price_expr()
            order_col = "estimated_revenue" if sort_by == "estimated_revenue" else "total_sales_delta"

            df = conn.execute(
                f"""
                SELECT
                    brand,
                    COUNT(DISTINCT product_key) as product_count,
                    COUNT(DISTINCT CASE WHEN sales_delta > 0 THEN product_key ELSE NULL END) as active_product_count,
                    COUNT(DISTINCT CASE WHEN sales_delta > 0 THEN shop_name ELSE NULL END) as shop_count,
                    CAST(COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue,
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

            tot_row = conn.execute(
                f"""
                SELECT
                    COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as mkt_sales,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as mkt_rev
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                """,
                params,
            ).df().iloc[0]

            mkt_sales = float(tot_row["mkt_sales"] or 0)
            mkt_rev = float(tot_row["mkt_rev"] or 0)
            df["sales_share_pct"] = (df["total_sales_delta"] / mkt_sales * 100.0).round(2) if mkt_sales > 0 else 0.0
            df["revenue_share_pct"] = (df["estimated_revenue"] / mkt_rev * 100.0).round(2) if mkt_rev > 0 else 0.0

            if week_number is not None and week_number >= 3:
                prev_where = [w for w in where if w != "curr_week = ?"] + ["curr_week = ?"]
                prev_params = [p for p in params if p != week_number] + [week_number - 1]
                prev_df = conn.execute(
                    f"""
                    SELECT
                        brand,
                        COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END), 0) as prev_sales,
                        COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as prev_rev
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
            append_category_filter(m_where, params, category, table_alias="m")
            if official_only:
                m_where.append("m.is_official_shop = TRUE")

            p_mid = mid_price_expr("m")
            order_col = "estimated_revenue" if sort_by == "estimated_revenue" else "total_sales_delta"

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
                        COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue,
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
                    COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta * ({p_mid}) ELSE 0 END), 0) as mkt_rev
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
                        COALESCE(SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta * ({p_mid}) ELSE 0 END), 0) as prev_rev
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
        """Improvement #5: 3-Tier Ecosystem Comparison (1P Tiki Trading vs 3P Official Store vs 3P Standard Shop)."""
        conn = self.store.get_connection(read_only=True)
        try:
            m_where = ["m.shop_name IS NOT NULL", "m.is_negative_sales_anomaly = FALSE", "m.has_anomaly = FALSE"]
            params: List[Any] = []
            if week_number is not None:
                m_where.append("m.curr_week = ?")
                params.append(week_number)
            append_category_filter(m_where, params, category, table_alias="m")

            p_mid = mid_price_expr("m")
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
                        SUM(CASE WHEN m.sales_delta > 0 THEN m.sales_delta * ({p_mid}) ELSE 0 END) as est_rev
                    FROM product_period_metrics m
                    WHERE {' AND '.join(m_where)}
                    GROUP BY m.shop_name
                )
                SELECT
                    CASE
                        WHEN LOWER(TRIM(ps.shop_name)) = 'tiki trading' THEN 'Tiki Trading (Tự doanh 1P)'
                        WHEN COALESCE(ds.is_official_shop, ps.is_official_m) THEN 'Official Store 3P (Chính hãng)'
                        ELSE 'Gian hàng thường (Marketplace 3P)'
                    END as shop_type,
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

    def get_market_concentration_hhi(
        self, week_number: Optional[int] = None, category: Optional[str] = None
    ) -> Dict[str, Any]:
        """Improvement #5: Computes HHI (Herfindahl-Hirschman Index 0–10,000) & CR4 across Sellers and Categories."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["shop_name IS NOT NULL", "sales_delta > 0", "has_anomaly = FALSE", "is_negative_sales_anomaly = FALSE"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            append_category_filter(where, params, category)

            p_mid = mid_price_expr()
            shop_rev = conn.execute(
                f"""
                SELECT shop_name, SUM(sales_delta * ({p_mid})) as rev
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY shop_name
                ORDER BY rev DESC
                """,
                params,
            ).df()

            seller_hhi = 0.0
            seller_cr4 = 0.0
            tiki_1p_share = 0.0
            if not shop_rev.empty and shop_rev["rev"].sum() > 0:
                tot = float(shop_rev["rev"].sum())
                shares = (shop_rev["rev"] / tot) * 100.0
                seller_hhi = round(float((shares ** 2).sum()), 0)
                seller_cr4 = round(float(shares.head(4).sum()), 1)
                t1p = shop_rev[shop_rev["shop_name"].str.lower().str.strip() == "tiki trading"]
                tiki_1p_share = round(float(t1p["rev"].sum() / tot * 100.0), 1) if not t1p.empty else 0.0

            # Category-level HHI table so merchants know which categories are monopolized vs open
            cat_where = ["category IS NOT NULL", "shop_name IS NOT NULL", "sales_delta > 0", "has_anomaly = FALSE", "is_negative_sales_anomaly = FALSE"]
            cat_params: List[Any] = []
            if week_number is not None:
                cat_where.append("curr_week = ?")
                cat_params.append(week_number)

            cat_hhi_df = conn.execute(
                f"""
                WITH cat_shop AS (
                    SELECT
                        category,
                        shop_name,
                        SUM(sales_delta * ({p_mid})) as rev
                    FROM product_period_metrics
                    WHERE {' AND '.join(cat_where)}
                    GROUP BY category, shop_name
                ),
                cat_tot AS (
                    SELECT category, SUM(rev) as total_rev, COUNT(DISTINCT shop_name) as active_shops
                    FROM cat_shop
                    GROUP BY category
                    HAVING SUM(rev) > 0
                ),
                ranked AS (
                    SELECT
                        cs.category,
                        cs.shop_name,
                        (cs.rev / ct.total_rev) * 100.0 as share_pct,
                        ROW_NUMBER() OVER (PARTITION BY cs.category ORDER BY cs.rev DESC) as rn
                    FROM cat_shop cs
                    JOIN cat_tot ct ON cs.category = ct.category
                )
                SELECT
                    r.category,
                    MAX(ct.active_shops) as active_shops,
                    ROUND(SUM(r.share_pct * r.share_pct), 0) as seller_hhi,
                    ROUND(SUM(CASE WHEN r.rn <= 4 THEN r.share_pct ELSE 0 END), 1) as cr4_share_pct,
                    ROUND(SUM(CASE WHEN LOWER(TRIM(r.shop_name)) = 'tiki trading' THEN r.share_pct ELSE 0 END), 1) as tiki_1p_share_pct,
                    MAX(CASE WHEN r.rn = 1 THEN r.shop_name ELSE NULL END) as top_1_shop
                FROM ranked r
                JOIN cat_tot ct ON r.category = ct.category
                GROUP BY r.category
                ORDER BY seller_hhi DESC
                """,
                cat_params,
            ).df()
            if not cat_hhi_df.empty:
                cat_hhi_df["competition_regime"] = cat_hhi_df["seller_hhi"].apply(_classify_hhi)

            return {
                "seller_hhi": seller_hhi,
                "seller_cr4": seller_cr4,
                "tiki_1p_share": tiki_1p_share,
                "regime_label": _classify_hhi(seller_hhi),
                "category_hhi_table": cat_hhi_df,
            }
        finally:
            conn.close()

    def get_brand_map_alerts(
        self,
        brand_name: str,
        week_number: Optional[int] = None,
        min_undercut_pct: float = 15.0,
    ) -> Dict[str, Any]:
        """Improvement #7: Brand Protection & Minimum Advertised Price (MAP) Alert for non-official sellers."""
        if not brand_name:
            return {"alerts": pd.DataFrame(), "official_median_price": 0.0, "total_listings": 0}
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["LOWER(TRIM(brand)) = LOWER(TRIM(?))", "current_price > 0"]
            params: List[Any] = [brand_name]
            if week_number is not None:
                where.append("week_number = ?")
                params.append(week_number)
            else:
                max_w = conn.execute("SELECT MAX(week_number) FROM clean_product_snapshots").fetchone()[0]
                if max_w:
                    where.append("week_number = ?")
                    params.append(int(max_w))

            df_b = conn.execute(
                f"""
                SELECT
                    product_name,
                    category,
                    sub_category,
                    shop_name,
                    is_official_shop,
                    current_price,
                    original_price,
                    discount_percent,
                    sold_count,
                    rating_score,
                    product_url
                FROM clean_product_snapshots
                WHERE {' AND '.join(where)}
                """,
                params,
            ).df()

            if df_b.empty:
                return {"alerts": pd.DataFrame(), "official_median_price": 0.0, "total_listings": 0}

            # Benchmark price per sub_category (from Official shops if present, else brand median)
            bench_rows = []
            for sub_key, grp in df_b.groupby(df_b["sub_category"].fillna("Chung")):
                off_grp = grp[grp["is_official_shop"] == True]
                ref_price = float(off_grp["current_price"].median()) if not off_grp.empty else float(grp["current_price"].median())
                map_floor = ref_price * (1.0 - min_undercut_pct / 100.0)
                violators = grp[(grp["is_official_shop"] == False) & (grp["current_price"] <= map_floor)].copy()
                if not violators.empty:
                    violators["benchmark_price"] = round(ref_price, 0)
                    violators["undercut_pct"] = ((violators["current_price"] - ref_price) / ref_price * 100.0).round(1)
                    bench_rows.append(violators)

            alerts_df = pd.concat(bench_rows, ignore_index=True).sort_values("undercut_pct") if bench_rows else pd.DataFrame()
            off_all = df_b[df_b["is_official_shop"] == True]
            overall_ref = float(off_all["current_price"].median()) if not off_all.empty else float(df_b["current_price"].median())

            return {
                "alerts": alerts_df,
                "official_median_price": round(overall_ref, 0),
                "total_listings": len(df_b),
                "non_official_listings": int((df_b["is_official_shop"] == False).sum()),
            }
        finally:
            conn.close()
