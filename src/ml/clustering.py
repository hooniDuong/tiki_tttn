"""K-Means Clustering module.

Performs unsupervised product segmentation based on pricing, discounts,
ratings, reviews, and daily sales velocity. Includes feature scaling,
Silhouette evaluation, PCA 2D coordinates, and cluster profiling.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.utils.logger import get_logger

logger = get_logger("ml_clustering")


@dataclass
class ClusterProfile:
    """Statistical summary of a single discovered cluster."""

    cluster_id: int
    product_count: int
    pct_of_total: float
    avg_price: float
    avg_discount: float
    avg_rating: float
    avg_reviews: float
    avg_daily_sales: float
    top_categories: List[str] = field(default_factory=list)
    top_brands: List[str] = field(default_factory=list)
    cluster_label: str = ""


@dataclass
class ClusteringResult:
    """Complete clustering experiment results."""

    k: int
    silhouette: float
    inertia: float
    profiles: List[ClusterProfile]
    clustered_df: pd.DataFrame
    pca_explained_variance: List[float] = field(default_factory=list)


class ProductClusterer:
    """Manages K-Means clustering pipeline."""

    def __init__(
        self,
        features: Optional[List[str]] = None,
        min_samples: int = 50,
        random_state: int = 42,
    ) -> None:
        self.features = features or [
            "current_price",
            "discount_percent",
            "rating_score",
            "review_count",
            "daily_sales_rate",
        ]
        self.min_samples = min_samples
        self.random_state = random_state

    def prepare_data(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, np.ndarray, StandardScaler]:
        """Prepares and scales feature matrix."""
        # Ensure required feature columns exist
        available_features = [f for f in self.features if f in df.columns]

        # Filter valid records
        subset = df.dropna(subset=available_features).copy()
        # Drop rows with non-positive price
        if "current_price" in subset.columns:
            subset = subset[subset["current_price"] > 0]

        if len(subset) < self.min_samples:
            return subset, np.empty((0, len(available_features))), StandardScaler()

        # Handle extreme skewness with log1p on price, reviews, sales
        X_df = pd.DataFrame(index=subset.index)
        for col in available_features:
            if col in ("current_price", "review_count", "daily_sales_rate"):
                # Ensure non-negative before log
                vals = subset[col].clip(lower=0)
                X_df[col] = np.log1p(vals)
            else:
                X_df[col] = subset[col]

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X_df)
        return subset, X_scaled, scaler

    def fit_optimal_clusters(
        self, df: pd.DataFrame, k_range: Tuple[int, int] = (2, 6)
    ) -> Optional[ClusteringResult]:
        """Fits K-Means and selects optimal K using Silhouette Score."""
        subset, X_scaled, _ = self.prepare_data(df)
        if len(subset) < self.min_samples or X_scaled.shape[0] == 0:
            logger.warning(
                "Not enough valid samples (%d < %d) for K-Means clustering.",
                len(subset),
                self.min_samples,
            )
            return None

        best_k = k_range[0]
        best_score = -1.0
        best_kmeans = None

        min_k, max_k = k_range
        max_k = min(max_k, len(subset) - 1)

        for k in range(min_k, max_k + 1):
            km = KMeans(n_clusters=k, random_state=self.random_state, n_init=10)
            labels = km.fit_predict(X_scaled)
            sample_sz = min(1500, len(X_scaled)) if len(X_scaled) > 2000 else None
            score = float(silhouette_score(X_scaled, labels, sample_size=sample_sz, random_state=self.random_state))
            logger.info("K=%d: Silhouette Score = %.4f", k, score)
            if score > best_score:
                best_score = score
                best_k = k
                best_kmeans = km

        if best_kmeans is None:
            return None

        # Predict cluster labels
        cluster_labels = best_kmeans.labels_
        subset["cluster"] = cluster_labels

        # Calculate PCA for 2D visualization
        pca = PCA(n_components=2, random_state=self.random_state)
        pca_coords = pca.fit_transform(X_scaled)
        subset["pca_x"] = pca_coords[:, 0]
        subset["pca_y"] = pca_coords[:, 1]
        exp_var = [float(v) for v in pca.explained_variance_ratio_]

        # Build Cluster Profiles
        profiles = []
        total_len = len(subset)
        for c_id in range(best_k):
            c_group = subset[subset["cluster"] == c_id]
            pct = round((len(c_group) / total_len) * 100.0, 1)

            # Top categories and brands
            top_cats = (
                c_group["category"].value_counts().head(3).index.tolist()
                if "category" in c_group.columns
                else []
            )
            top_brands = (
                c_group["brand"].dropna().value_counts().head(3).index.tolist()
                if "brand" in c_group.columns
                else []
            )

            avg_p = float(c_group["current_price"].mean()) if "current_price" in c_group.columns else 0.0
            avg_d = float(c_group["discount_percent"].mean()) if "discount_percent" in c_group.columns else 0.0
            avg_r = float(c_group["rating_score"].mean()) if "rating_score" in c_group.columns else 0.0
            avg_rev = float(c_group["review_count"].mean()) if "review_count" in c_group.columns else 0.0
            avg_s = float(c_group["daily_sales_rate"].mean()) if "daily_sales_rate" in c_group.columns else 0.0

            # Descriptive heuristic label
            label = f"Cụm {c_id + 1}: "
            if avg_p > subset["current_price"].median() * 1.5:
                label += "Cao cấp"
            elif avg_p < subset["current_price"].median() * 0.7:
                label += "Giá rẻ"
            else:
                label += "Phổ thông"

            if avg_s > subset["daily_sales_rate"].median() * 1.5:
                label += " - Bán chạy"

            profiles.append(
                ClusterProfile(
                    cluster_id=c_id,
                    product_count=len(c_group),
                    pct_of_total=pct,
                    avg_price=round(avg_p, 0),
                    avg_discount=round(avg_d, 1),
                    avg_rating=round(avg_r, 2),
                    avg_reviews=round(avg_rev, 1),
                    avg_daily_sales=round(avg_s, 2),
                    top_categories=top_cats,
                    top_brands=top_brands,
                    cluster_label=label,
                )
            )

        return ClusteringResult(
            k=best_k,
            silhouette=round(best_score, 4),
            inertia=round(best_kmeans.inertia_, 2),
            profiles=profiles,
            clustered_df=subset,
            pca_explained_variance=exp_var,
        )
