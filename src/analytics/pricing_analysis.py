"""Pricing and Promotion Analytics module.

Analyzes commercial e-commerce price tiers, mid-period revenue, dead-stock risk by price tier,
promotional discount depth, statistical correlations, and Fake vs True Historical Discount Detection (#4).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd
from scipy import stats

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger
from src.utils.query_helpers import append_category_filter, mid_price_expr

logger = get_logger("pricing_analysis")


class PricingAnalyzer:
    """Analyzes pricing, promotional mechanics, and fake discount practices."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()

    def get_price_tiers_summary(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
        detailed_brackets: bool = False,
    ) -> pd.DataFrame:
        conn = self.store.get_connection(read_only=True)
        try:
            if detailed_brackets:
                tier_case = """
                    CASE
                        WHEN price_curr < 50000 THEN 1
                        WHEN price_curr < 100000 THEN 2
                        WHEN price_curr < 200000 THEN 3
                        WHEN price_curr < 500000 THEN 4
                        WHEN price_curr < 1000000 THEN 5
                        WHEN price_curr < 2000000 THEN 6
                        WHEN price_curr < 5000000 THEN 7
                        ELSE 8
                    END as tier_order,
                    CASE
                        WHEN price_curr < 50000 THEN '< 50.000₫'
                        WHEN price_curr < 100000 THEN '50.000₫ - 100.000₫'
                        WHEN price_curr < 200000 THEN '100.000₫ - 200.000₫'
                        WHEN price_curr < 500000 THEN '200.000₫ - 500.000₫'
                        WHEN price_curr < 1000000 THEN '500.000₫ - 1.000.000₫'
                        WHEN price_curr < 2000000 THEN '1.000.000₫ - 2.000.000₫'
                        WHEN price_curr < 5000000 THEN '2.000.000₫ - 5.000.000₫'
                        ELSE '> 5.000.000₫'
                    END as price_tier
                """
            else:
                tier_case = """
                    CASE
                        WHEN price_curr < 100000 THEN 1
                        WHEN price_curr < 300000 THEN 2
                        WHEN price_curr < 1000000 THEN 3
                        WHEN price_curr < 5000000 THEN 4
                        ELSE 5
                    END as tier_order,
                    CASE
                        WHEN price_curr < 100000 THEN 'Dưới 100.000₫'
                        WHEN price_curr < 300000 THEN '100.000₫ - 300.000₫'
                        WHEN price_curr < 1000000 THEN '300.000₫ - 1.000.000₫'
                        WHEN price_curr < 5000000 THEN '1.000.000₫ - 5.000.000₫'
                        ELSE 'Trên 5.000.000₫'
                    END as price_tier
                """

            where = ["price_curr > 0"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            append_category_filter(where, params, category)
            if official_only:
                where.append("is_official_shop = TRUE")

            p_mid = mid_price_expr()
            query = f"""
                SELECT
                    {tier_case},
                    COUNT(*) as product_count,
                    SUM(CASE WHEN COALESCE(sales_delta, 0) = 0 AND has_anomaly = FALSE THEN 1 ELSE 0 END) as zero_sales_count,
                    CAST(COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN daily_sales_rate > 0 AND has_anomaly = FALSE THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_rate,
                    ROUND(AVG(discount_percent_curr), 1) as avg_discount,
                    ROUND(AVG(NULLIF(rating_score_curr, 0)), 2) as avg_rating
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY tier_order, price_tier
                ORDER BY tier_order ASC
            """
            df = conn.execute(query, params).df()
            if not df.empty:
                tot_s = df["total_sales_delta"].sum()
                tot_r = df["estimated_revenue"].sum()
                df["sales_share_pct"] = (df["total_sales_delta"] / tot_s * 100.0).round(1) if tot_s > 0 else 0.0
                df["revenue_share_pct"] = (df["estimated_revenue"] / tot_r * 100.0).round(1) if tot_r > 0 else 0.0
                df["zero_sales_ratio_pct"] = (df["zero_sales_count"] * 100.0 / df["product_count"].replace(0, pd.NA)).fillna(0.0).round(1)
                df.drop(columns=["tier_order"], inplace=True)
            return df
        finally:
            conn.close()

    def get_discount_bands_summary(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
    ) -> pd.DataFrame:
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["price_curr > 0"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            append_category_filter(where, params, category)
            if official_only:
                where.append("is_official_shop = TRUE")

            p_mid = mid_price_expr()
            return conn.execute(
                f"""
                SELECT
                    CASE
                        WHEN COALESCE(discount_percent_curr, 0) <= 0 THEN 1
                        WHEN discount_percent_curr <= 15 THEN 2
                        WHEN discount_percent_curr <= 30 THEN 3
                        WHEN discount_percent_curr <= 50 THEN 4
                        ELSE 5
                    END as band_order,
                    CASE
                        WHEN COALESCE(discount_percent_curr, 0) <= 0 THEN 'Không giảm giá (0%)'
                        WHEN discount_percent_curr <= 15 THEN 'Giảm nhẹ (1% - 15%)'
                        WHEN discount_percent_curr <= 30 THEN 'Giảm vừa (16% - 30%)'
                        WHEN discount_percent_curr <= 50 THEN 'Giảm sâu (31% - 50%)'
                        ELSE 'Siêu giảm giá (> 50%)'
                    END as discount_band,
                    COUNT(*) as product_count,
                    CAST(COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN daily_sales_rate > 0 AND has_anomaly = FALSE THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_rate
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY band_order, discount_band
                ORDER BY band_order ASC
                """,
                params,
            ).df().drop(columns=["band_order"], errors="ignore")
        finally:
            conn.close()

    def get_discount_impact_summary(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
    ) -> Dict[str, Any]:
        conn = self.store.get_connection(read_only=True)
        try:
            where = ["price_curr > 0"]
            params: List[Any] = []
            if week_number is not None:
                where.append("curr_week = ?")
                params.append(week_number)
            append_category_filter(where, params, category)
            if official_only:
                where.append("is_official_shop = TRUE")

            p_mid = mid_price_expr()
            query = f"""
                SELECT
                    CASE WHEN discount_percent_curr > 0 THEN 'Có giảm giá' ELSE 'Không giảm giá' END as discount_status,
                    COUNT(*) as count,
                    ROUND(AVG(price_curr), 0) as avg_price,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta ELSE 0 END), 0) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta * ({p_mid}) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta ELSE NULL END), 1) as avg_sales_delta,
                    ROUND(AVG(CASE WHEN daily_sales_rate > 0 AND has_anomaly = FALSE THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_rate,
                    ROUND(AVG(NULLIF(rating_score_curr, 0)), 2) as avg_rating
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY discount_status
            """
            df_status = conn.execute(query, params).df()

            corr_query = f"""
                SELECT discount_percent_curr, daily_sales_rate
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                  AND discount_percent_curr IS NOT NULL
                  AND daily_sales_rate > 0 AND has_anomaly = FALSE
            """
            df_corr = conn.execute(corr_query, params).df()

            pearson_r = 0.0
            spearman_rho = 0.0
            p_val = 1.0
            sample_size = len(df_corr)

            if sample_size >= 30 and df_corr["discount_percent_curr"].nunique() > 1:
                p_res = stats.pearsonr(df_corr["discount_percent_curr"], df_corr["daily_sales_rate"])
                s_res = stats.spearmanr(df_corr["discount_percent_curr"], df_corr["daily_sales_rate"])
                pearson_r = round(float(p_res.statistic), 4)
                spearman_rho = round(float(s_res.statistic), 4)
                p_val = round(float(p_res.pvalue), 4)

            return {
                "summary_table": df_status,
                "pearson_r": pearson_r,
                "spearman_rho": spearman_rho,
                "p_value": p_val,
                "sample_size": sample_size,
            }
        finally:
            conn.close()

    def get_fake_discount_audit(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
        top_n: int = 40,
    ) -> Dict[str, Any]:
        """Improvement #4: Audits Claimed Discount % vs Real Price Drop against Historical Average Selling Price."""
        conn = self.store.get_connection(read_only=True)
        try:
            cols = {
                r[0]
                for r in conn.execute(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'product_period_metrics'"
                ).fetchall()
            }
            ref_expr = "COALESCE(hist_avg_price, price_prev)" if "hist_avg_price" in cols else "price_prev"

            where = [
                "price_curr > 0",
                f"{ref_expr} IS NOT NULL",
                f"{ref_expr} > 0",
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
            real_disc_expr = f"ROUND((({ref_expr} - price_curr) / ({ref_expr})) * 100.0, 1)"

            summary_df = conn.execute(
                f"""
                WITH base AS (
                    SELECT
                        COALESCE(discount_percent_curr, 0) as claimed_disc,
                        ({real_disc_expr}) as real_disc,
                        sales_delta,
                        daily_sales_rate,
                        ({p_mid}) as p_mid_val
                    FROM product_period_metrics
                    WHERE {' AND '.join(where)}
                )
                SELECT
                    CASE
                        WHEN real_disc >= 5.0 THEN 'Khuyến mại thật (Giá giảm thực ≥5% so với lịch sử)'
                        WHEN claimed_disc >= 25.0 AND real_disc < 1.0 THEN 'Nghi vấn Giảm giá ảo (Treo giảm ≥25% nhưng giá thực không hạ)'
                        WHEN claimed_disc > 0 THEN 'Chiết khấu neo cố định (Treo giảm nhẹ, giá bán giữ nguyên)'
                        ELSE 'Niêm yết đúng giá (Không treo giảm giá)'
                    END as promo_authenticity,
                    COUNT(*) as product_count,
                    CAST(COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 THEN sales_delta * p_mid_val ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN daily_sales_rate > 0 THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_rate
                FROM base
                GROUP BY promo_authenticity
                ORDER BY product_count DESC
                """,
                params,
            ).df()

            flagged_df = conn.execute(
                f"""
                SELECT
                    product_name,
                    category,
                    shop_name,
                    is_official_shop,
                    original_price_curr as claimed_original_price,
                    ROUND({ref_expr}, 0) as hist_avg_price,
                    price_curr as current_price,
                    discount_percent_curr as claimed_discount_pct,
                    ({real_disc_expr}) as real_discount_pct,
                    sales_delta,
                    product_url
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                  AND COALESCE(discount_percent_curr, 0) >= 30
                  AND ({real_disc_expr}) <= 0
                ORDER BY discount_percent_curr DESC, COALESCE(sales_delta, 0) DESC
                LIMIT ?
                """,
                params + [top_n],
            ).df()

            # Compute correlation of REAL discount vs daily velocity!
            real_corr_df = conn.execute(
                f"""
                SELECT ({real_disc_expr}) as real_disc, daily_sales_rate
                FROM product_period_metrics
                WHERE {' AND '.join(where)} AND daily_sales_rate > 0
                """,
                params,
            ).df()
            real_rho = 0.0
            if len(real_corr_df) >= 30 and real_corr_df["real_disc"].nunique() > 1:
                real_rho = round(float(stats.spearmanr(real_corr_df["real_disc"], real_corr_df["daily_sales_rate"]).statistic), 4)

            return {
                "summary": summary_df,
                "flagged_fake_discounts": flagged_df,
                "real_discount_spearman_rho": real_rho,
            }
        finally:
            conn.close()
