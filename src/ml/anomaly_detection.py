"""Anomaly Detection module.

Detects data abnormalities, platform glitches, and outlier events
using explainable rule-based statistical checks and Scikit-learn Isolation Forest.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from src.utils.logger import get_logger

logger = get_logger("ml_anomaly")


class AnomalyDetector:
    """Detects statistical and multivariate anomalies in product metrics."""

    def __init__(
        self,
        contamination: float = 0.02,
        price_jump_pct: float = 150.0,
        random_state: int = 42,
    ) -> None:
        self.contamination = contamination
        self.price_jump_pct = price_jump_pct
        self.random_state = random_state

    def detect_rule_based_anomalies(self, df: pd.DataFrame) -> pd.DataFrame:
        """Applies clear, explainable heuristic checks.

        Rules:
        1. Negative sales delta (reported cumulative sold count dropped!).
        2. Extreme price jump (> +150% or < -70%).
        3. Excessive daily sales rate (> 10,000 units/day).
        """
        out = df.copy()
        if out.empty:
            return out

        out["anomaly_reasons"] = [[] for _ in range(len(out))]

        for idx, row in out.iterrows():
            reasons = []

            # 1. Negative sales delta
            sales_delta = row.get("sales_delta")
            if sales_delta is not None and not pd.isna(sales_delta) and sales_delta < 0:
                reasons.append(f"Số bán giảm bất thường (delta={sales_delta:,.0f})")

            # 2. Extreme price change
            pct_change = row.get("price_change_pct")
            if pct_change is not None and not pd.isna(pct_change):
                if pct_change >= self.price_jump_pct:
                    reasons.append(f"Giá tăng đột biến (+{pct_change:.1f}%)")
                elif pct_change <= -70.0:
                    reasons.append(f"Giá giảm sâu ({pct_change:.1f}%)")

            # 3. Excessive daily sales
            daily_sales = row.get("daily_sales_rate")
            if daily_sales is not None and not pd.isna(daily_sales) and daily_sales > 10000.0:
                reasons.append(f"Lượng bán ngày quá cao ({daily_sales:,.0f}/ngày)")

            out.at[idx, "anomaly_reasons"] = reasons

        out["is_statistical_anomaly"] = out["anomaly_reasons"].apply(lambda r: len(r) > 0)
        return out

    def detect_isolation_forest_anomalies(
        self, df: pd.DataFrame, features: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """Fits an Isolation Forest model to detect multivariate outliers."""
        out = df.copy()
        target_features = features or ["current_price", "discount_percent", "daily_sales_rate"]
        valid_features = [f for f in target_features if f in out.columns]

        if len(out) < 50 or len(valid_features) < 2:
            out["is_ml_anomaly"] = False
            out["anomaly_score"] = 0.0
            return out

        subset = out[valid_features].fillna(0).copy()
        # Log1p non-negative features
        for f in valid_features:
            subset[f] = np.log1p(subset[f].clip(lower=0))

        try:
            iso = IsolationForest(
                contamination=self.contamination,
                random_state=self.random_state,
                n_estimators=100,
            )
            preds = iso.fit_predict(subset)
            scores = iso.decision_function(subset)

            out["is_ml_anomaly"] = preds == -1
            out["anomaly_score"] = np.round(scores, 4)
            logger.info("Isolation Forest flagged %d outliers.", int((preds == -1).sum()))
        except Exception as e:
            logger.warning("Isolation Forest failed: %s", e)
            out["is_ml_anomaly"] = False
            out["anomaly_score"] = 0.0

        return out
