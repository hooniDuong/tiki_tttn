"""Trend Classifier module.

Classifies products and categories into growth trends based on
velocity rates across observation intervals.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger("ml_trend")


class TrendClassifier:
    """Classifies consumption trends across observation periods."""

    def __init__(
        self,
        growth_threshold_pct: float = 20.0,
        decline_threshold_pct: float = -20.0,
    ) -> None:
        self.growth_threshold_pct = growth_threshold_pct
        self.decline_threshold_pct = decline_threshold_pct

    def classify_products(
        self,
        current_metrics_df: pd.DataFrame,
        previous_metrics_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        """Classifies individual products based on sales velocity changes.

        If previous_metrics_df is provided, compares velocity between consecutive intervals.
        Otherwise, classifies based on absolute velocity and sales volume.
        """
        df = current_metrics_df.copy()
        if df.empty:
            return df

        if previous_metrics_df is not None and not previous_metrics_df.empty:
            # Merge on product_key to compare daily sales rates
            prev_sub = previous_metrics_df[
                ["product_key", "daily_sales_rate"]
            ].rename(columns={"daily_sales_rate": "daily_sales_rate_prev"})

            merged = pd.merge(df, prev_sub, on="product_key", how="left")

            def _get_trend(row: pd.Series) -> Tuple[str, Optional[float]]:
                curr_rate = row.get("daily_sales_rate")
                prev_rate = row.get("daily_sales_rate_prev")

                if curr_rate is None or pd.isna(curr_rate):
                    return "Chưa đủ dữ liệu", None

                if prev_rate is None or pd.isna(prev_rate):
                    if curr_rate > 5.0:
                        return "Mới nổi", None
                    return "Sản phẩm mới", None

                if prev_rate <= 0:
                    if curr_rate > 0:
                        return "Tăng trưởng mạnh", None
                    return "Ổn định (không bán được)", 0.0

                pct_change = ((curr_rate - prev_rate) / prev_rate) * 100.0
                if pct_change >= self.growth_threshold_pct:
                    return "Tăng trưởng mạnh", round(pct_change, 1)
                elif pct_change <= self.decline_threshold_pct:
                    return "Suy giảm", round(pct_change, 1)
                else:
                    return "Ổn định", round(pct_change, 1)

            results = [_get_trend(row) for _, row in merged.iterrows()]
            df["trend_label"] = [r[0] for r in results]
            df["velocity_change_pct"] = [r[1] for r in results]

        else:
            # Single period: classify by absolute velocity quantile
            median_rate = df["daily_sales_rate"].median() if df["daily_sales_rate"].notna().any() else 0.0
            q75 = df["daily_sales_rate"].quantile(0.75) if df["daily_sales_rate"].notna().any() else 0.0

            def _single_period_trend(row: pd.Series) -> str:
                rate = row.get("daily_sales_rate")
                if rate is None or pd.isna(rate):
                    return "Chưa đủ dữ liệu"
                if rate >= q75 and rate > 0:
                    return "Bán chạy (Top 25%)"
                elif rate >= median_rate and rate > 0:
                    return "Bán ổn định"
                elif rate > 0:
                    return "Bán chậm"
                else:
                    return "Không phát sinh bán"

            df["trend_label"] = df.apply(_single_period_trend, axis=1)
            df["velocity_change_pct"] = None

        return df
