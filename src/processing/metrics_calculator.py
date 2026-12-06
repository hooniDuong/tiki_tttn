"""Metrics Calculator module.

Computes consumption indicators, observation deltas, price variations,
and aggregates across categories, brands, and sellers.
Strictly respects rules on negative sales deltas, actual elapsed days,
and seller deduplication.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.utils.date_utils import calculate_actual_days_between
from src.utils.logger import get_logger

logger = get_logger("metrics_calculator")


class MetricsCalculator:
    """Calculates granular product deltas and higher-level aggregations."""

    def compute_product_period_metrics(
        self,
        matched_pairs_df: pd.DataFrame,
        prev_week: int,
        curr_week: int,
    ) -> pd.DataFrame:
        """Computes sales delta, daily sales rate, price change, and anomaly flags for matched products."""
        if matched_pairs_df.empty:
            return pd.DataFrame()

        # Filter strictly for valid matched pairs
        valid_pairs = matched_pairs_df[matched_pairs_df["match_status"] == "matched"].copy()
        if valid_pairs.empty:
            return pd.DataFrame()

        records = []
        for _, row in valid_pairs.iterrows():
            product_key = row["product_key"]
            name = row.get("product_name_curr") or row.get("product_name_prev")
            category = row.get("category_curr") or row.get("category_prev")
            sub_category = row.get("sub_category_curr") or row.get("sub_category_prev")
            cat_l3 = row.get("cat_level_3_curr") or row.get("cat_level_3_prev")
            cat_l4 = row.get("cat_level_4_curr") or row.get("cat_level_4_prev")
            cat_l5 = row.get("cat_level_5_curr") or row.get("cat_level_5_prev")
            cat_path = row.get("category_path_curr") or row.get("category_path_prev") or category
            is_approx_curr = bool(row.get("is_sold_count_approx_curr", False))
            brand = row.get("brand_curr") or row.get("brand_prev")
            shop_name = row.get("shop_name_curr") or row.get("shop_name_prev")
            seller_key = row.get("seller_key_curr") or row.get("seller_key_prev")
            is_official = row.get("is_official_shop_curr", False)

            # Sold counts
            sold_curr = row.get("sold_count_curr")
            sold_prev = row.get("sold_count_prev")

            # Prices
            price_curr = row.get("current_price_curr")
            price_prev = row.get("current_price_prev")
            orig_price_curr = row.get("original_price_curr")
            discount_pct_curr = row.get("discount_percent_curr")

            # Ratings & Reviews
            rating_curr = row.get("rating_score_curr")
            review_curr = row.get("review_count_curr")
            review_prev = row.get("review_count_prev")

            # Timestamps
            t_curr = row.get("collected_at_curr")
            t_prev = row.get("collected_at_prev")

            # 1. Actual days elapsed
            actual_days = calculate_actual_days_between(t_prev, t_curr, default_days=7.0)

            # 2. Sales Delta calculation
            sales_delta = None
            daily_sales_rate = None
            is_negative_sales_anomaly = False

            if sold_curr is not None and sold_prev is not None:
                delta = sold_curr - sold_prev
                if delta < 0:
                    # Flag negative delta as anomaly - do NOT force to 0!
                    is_negative_sales_anomaly = True
                    sales_delta = delta
                    daily_sales_rate = round(delta / actual_days, 2)
                else:
                    sales_delta = delta
                    daily_sales_rate = round(delta / actual_days, 2)

            # 3. Price change calculation
            price_change_vnd = None
            price_change_pct = None
            is_price_jump_anomaly = False

            if price_curr is not None and price_prev is not None and price_prev > 0:
                price_change_vnd = price_curr - price_prev
                price_change_pct = round(((price_curr - price_prev) / price_prev) * 100.0, 2)
                if abs(price_change_pct) > 150.0:
                    is_price_jump_anomaly = True

            # 4. Review change
            review_delta = None
            if review_curr is not None and review_prev is not None:
                review_delta = review_curr - review_prev

            # 5. Composite anomaly flag
            has_anomaly = is_negative_sales_anomaly or is_price_jump_anomaly

            # Adjustment for 1k+/5k+ approximate sold counts (Improvement #1)
            adjusted_sales_delta = sales_delta
            if (
                is_approx_curr
                and sales_delta == 0
                and review_delta is not None
                and review_delta > 0
            ):
                # Conservative empirical Tiki conversion: ~12 units sold per 1 written review
                adjusted_sales_delta = float(round(review_delta * 12.0))

            records.append(
                {
                    "product_key": product_key,
                    "product_name": name,
                    "category": category,
                    "sub_category": sub_category,
                    "cat_level_3": cat_l3,
                    "cat_level_4": cat_l4,
                    "cat_level_5": cat_l5,
                    "category_path": cat_path,
                    "brand": brand,
                    "shop_name": shop_name,
                    "seller_key": seller_key,
                    "is_official_shop": is_official,
                    "prev_week": prev_week,
                    "curr_week": curr_week,
                    "observation_interval": f"W{prev_week}->W{curr_week}",
                    "collected_at_prev": t_prev,
                    "collected_at_curr": t_curr,
                    "actual_days": actual_days,
                    "sold_count_prev": sold_prev,
                    "sold_count_curr": sold_curr,
                    "sales_delta": sales_delta,
                    "daily_sales_rate": daily_sales_rate,
                    "price_prev": price_prev,
                    "price_curr": price_curr,
                    "original_price_curr": orig_price_curr,
                    "discount_percent_curr": discount_pct_curr,
                    "price_change_vnd": price_change_vnd,
                    "price_change_pct": price_change_pct,
                    "rating_score_curr": rating_curr,
                    "review_count_curr": review_curr,
                    "review_delta": review_delta,
                    "image_url": row.get("image_url_curr"),
                    "product_url": row.get("product_url_curr"),
                    "is_negative_sales_anomaly": is_negative_sales_anomaly,
                    "is_price_jump_anomaly": is_price_jump_anomaly,
                    "has_anomaly": has_anomaly,
                    "is_sold_approx_curr": is_approx_curr,
                    "adjusted_sales_delta": adjusted_sales_delta,
                }
            )

        df_metrics = pd.DataFrame(records)
        return df_metrics

    def aggregate_category_metrics(
        self, product_metrics_df: pd.DataFrame, week_number: int
    ) -> pd.DataFrame:
        """Aggregates metrics by category for a specific observation interval.

        Excludes negative sales anomalies from valid total sales delta.
        """
        if product_metrics_df.empty:
            return pd.DataFrame()

        # Filter out negative sales anomalies for valid sales aggregation
        valid_sales = product_metrics_df[
            (product_metrics_df["sales_delta"].notna())
            & (~product_metrics_df["is_negative_sales_anomaly"])
        ]

        grouped = []
        for cat, group in product_metrics_df.groupby("category"):
            valid_group = valid_sales[valid_sales["category"] == cat]

            total_products = len(group)
            matched_products_with_sales = len(valid_group)
            total_sales_delta = valid_group["sales_delta"].sum() if not valid_group.empty else 0
            avg_daily_sales = (
                round(valid_group["daily_sales_rate"].mean(), 2)
                if not valid_group.empty
                else 0.0
            )
            median_price = (
                round(group["price_curr"].median(), 0)
                if group["price_curr"].notna().any()
                else 0.0
            )
            avg_rating = (
                round(group["rating_score_curr"].mean(), 2)
                if group["rating_score_curr"].notna().any()
                else None
            )
            anomaly_count = int(group["has_anomaly"].sum())

            grouped.append(
                {
                    "week_number": week_number,
                    "category": cat,
                    "total_matched_products": total_products,
                    "valid_sales_products": matched_products_with_sales,
                    "total_sales_delta": int(total_sales_delta),
                    "avg_daily_sales_rate": avg_daily_sales,
                    "median_price": median_price,
                    "avg_rating": avg_rating,
                    "anomaly_count": anomaly_count,
                }
            )

        df_cat = pd.DataFrame(grouped)
        if not df_cat.empty:
            df_cat.sort_values(by="total_sales_delta", ascending=False, inplace=True)
        return df_cat

    def aggregate_brand_metrics(
        self, product_metrics_df: pd.DataFrame, week_number: int
    ) -> pd.DataFrame:
        """Aggregates metrics by brand."""
        if product_metrics_df.empty:
            return pd.DataFrame()

        valid_sales = product_metrics_df[
            (product_metrics_df["sales_delta"].notna())
            & (~product_metrics_df["is_negative_sales_anomaly"])
            & (product_metrics_df["brand"].notna())
            & (product_metrics_df["brand"] != "")
        ]

        grouped = []
        for brand, group in valid_sales.groupby("brand"):
            total_sales = group["sales_delta"].sum()
            product_count = len(group)
            avg_daily = round(group["daily_sales_rate"].mean(), 2)

            grouped.append(
                {
                    "week_number": week_number,
                    "brand": brand,
                    "product_count": product_count,
                    "total_sales_delta": int(total_sales),
                    "avg_daily_sales_rate": avg_daily,
                }
            )

        df_brand = pd.DataFrame(grouped)
        if not df_brand.empty:
            df_brand.sort_values(by="total_sales_delta", ascending=False, inplace=True)
        return df_brand

    def aggregate_seller_metrics(
        self,
        clean_snapshot_df: pd.DataFrame,
        product_metrics_df: pd.DataFrame,
        week_number: int,
    ) -> pd.DataFrame:
        """Aggregates metrics by seller.

        CRITICAL REQUIREMENT: Deduplicates sellers so followers and shop stats
        are NOT summed repeatedly across multiple products from the same shop!
        """
        if clean_snapshot_df.empty:
            return pd.DataFrame()

        # Step 1: Deduplicate unique sellers from snapshot for follower counts & ratings
        unique_sellers = clean_snapshot_df.drop_duplicates(subset=["shop_name"]).copy()

        # Step 2: Sum sales delta from product metrics for each seller
        sales_by_shop = {}
        if not product_metrics_df.empty:
            valid_sales = product_metrics_df[
                (product_metrics_df["sales_delta"].notna())
                & (~product_metrics_df["is_negative_sales_anomaly"])
            ]
            for shop, grp in valid_sales.groupby("shop_name"):
                sales_by_shop[shop] = {
                    "total_sales_delta": int(grp["sales_delta"].sum()),
                    "matched_products": len(grp),
                }

        results = []
        for _, row in unique_sellers.iterrows():
            shop = row.get("shop_name")
            if not shop:
                continue

            shop_stats = sales_by_shop.get(shop, {"total_sales_delta": 0, "matched_products": 0})
            results.append(
                {
                    "week_number": week_number,
                    "shop_name": shop,
                    "is_official_shop": bool(row.get("is_official_shop", False)),
                    "shop_rating": row.get("shop_rating"),
                    "shop_followers": row.get("shop_followers"),  # deduplicated, single shop count!
                    "shop_review_count": row.get("shop_review_count"),
                    "shop_age_days": row.get("shop_age_days"),
                    "matched_products_count": shop_stats["matched_products"],
                    "total_sales_delta": shop_stats["total_sales_delta"],
                }
            )

        df_sellers = pd.DataFrame(results)
        if not df_sellers.empty:
            df_sellers.sort_values(by="total_sales_delta", ascending=False, inplace=True)
        return df_sellers
