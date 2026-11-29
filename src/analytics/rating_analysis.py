"""Rating and Review Analytics module.

Analyzes product customer satisfaction metrics: ratings distribution,
review count tiers, estimated revenue per rating group, and statistical correlations.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd
from scipy import stats

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger

logger = get_logger("rating_analysis")


class RatingAnalyzer:
    """Analyzes ratings and customer feedback influence on sales."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()

    def get_rating_brackets_summary(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
    ) -> pd.DataFrame:
        """Groups products into rating brackets and summarizes sales & estimated revenue."""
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
            if official_only:
                where.append("is_official_shop = TRUE")

            query = f"""
                SELECT
                    CASE
                        WHEN rating_score_curr IS NULL OR rating_score_curr = 0 THEN 1
                        WHEN rating_score_curr < 4.0 THEN 2
                        WHEN rating_score_curr < 4.5 THEN 3
                        WHEN rating_score_curr < 4.8 THEN 4
                        ELSE 5
                    END as bracket_order,
                    CASE
                        WHEN rating_score_curr IS NULL OR rating_score_curr = 0 THEN 'Chưa có đánh giá'
                        WHEN rating_score_curr < 4.0 THEN 'Dưới 4.0 sao'
                        WHEN rating_score_curr < 4.5 THEN '4.0 - 4.4 sao'
                        WHEN rating_score_curr < 4.8 THEN '4.5 - 4.7 sao'
                        ELSE '4.8 - 5.0 sao'
                    END as rating_bracket,
                    COUNT(*) as product_count,
                    CAST(COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN daily_sales_rate > 0 AND has_anomaly = FALSE THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_rate,
                    ROUND(AVG(review_count_curr), 0) as avg_reviews
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY bracket_order, rating_bracket
                ORDER BY bracket_order ASC
            """
            return conn.execute(query, params).df().drop(columns=["bracket_order"], errors="ignore")
        finally:
            conn.close()

    def get_review_volume_tiers(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
    ) -> pd.DataFrame:
        """Analyzes sales performance by cumulative review volume brackets."""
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
            if official_only:
                where.append("is_official_shop = TRUE")

            return conn.execute(
                f"""
                SELECT
                    CASE
                        WHEN COALESCE(review_count_curr, 0) = 0 THEN 1
                        WHEN review_count_curr <= 10 THEN 2
                        WHEN review_count_curr <= 50 THEN 3
                        WHEN review_count_curr <= 200 THEN 4
                        ELSE 5
                    END as r_order,
                    CASE
                        WHEN COALESCE(review_count_curr, 0) = 0 THEN '0 nhận xét'
                        WHEN review_count_curr <= 10 THEN '1 - 10 nhận xét'
                        WHEN review_count_curr <= 50 THEN '11 - 50 nhận xét'
                        WHEN review_count_curr <= 200 THEN '51 - 200 nhận xét'
                        ELSE 'Trên 200 nhận xét'
                    END as review_tier,
                    COUNT(*) as product_count,
                    CAST(COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta ELSE 0 END), 0) AS BIGINT) as total_sales_delta,
                    COALESCE(SUM(CASE WHEN sales_delta > 0 AND has_anomaly = FALSE THEN sales_delta * COALESCE(price_curr, 0) ELSE 0 END), 0) as estimated_revenue,
                    ROUND(AVG(CASE WHEN daily_sales_rate > 0 AND has_anomaly = FALSE THEN daily_sales_rate ELSE NULL END), 2) as avg_daily_rate
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                GROUP BY r_order, review_tier
                ORDER BY r_order ASC
                """,
                params,
            ).df().drop(columns=["r_order"], errors="ignore")
        finally:
            conn.close()

    def get_rating_correlation_stats(
        self,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
    ) -> Dict[str, Any]:
        """Calculates statistical correlations between reviews/ratings and daily sales."""
        conn = self.store.get_connection(read_only=True)
        try:
            where = [
                "rating_score_curr > 0",
                "review_count_curr IS NOT NULL",
                "daily_sales_rate > 0",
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

            df = conn.execute(
                f"""
                SELECT
                    rating_score_curr,
                    review_count_curr,
                    daily_sales_rate
                FROM product_period_metrics
                WHERE {' AND '.join(where)}
                """,
                params,
            ).df()
            n = len(df)

            if n < 30 or df["rating_score_curr"].nunique() < 2:
                return {
                    "is_sufficient": False,
                    "sample_size": n,
                    "message": f"Kích thước mẫu ({n}) chưa đủ lớn (yêu cầu >= 30) để kết luận tương quan tin cậy.",
                }

            r_rating, p_rating = stats.pearsonr(df["rating_score_curr"], df["daily_sales_rate"])
            rho_rating, sp_rating = stats.spearmanr(df["rating_score_curr"], df["daily_sales_rate"])

            r_review, p_review = stats.pearsonr(df["review_count_curr"], df["daily_sales_rate"])
            rho_review, sp_review = stats.spearmanr(df["review_count_curr"], df["daily_sales_rate"])

            return {
                "is_sufficient": True,
                "sample_size": n,
                "rating_pearson_r": round(float(r_rating), 4),
                "rating_pearson_p": round(float(p_rating), 4),
                "rating_spearman_rho": round(float(rho_rating), 4),
                "review_pearson_r": round(float(r_review), 4),
                "review_spearman_rho": round(float(rho_review), 4),
                "df_sample": df,
            }
        finally:
            conn.close()
