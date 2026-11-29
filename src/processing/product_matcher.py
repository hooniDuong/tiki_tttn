"""Product Matcher module.

Identifies and matches the same product across different observation periods.
Extracts stable Tiki product IDs and SPIDs from URLs, applies strict criteria,
and assigns match statuses ('matched', 'unmatched', 'ambiguous').
Only valid matched pairs are permitted for Sales Delta calculations.
"""

from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger("product_matcher")

# Tiki URL regex patterns
TIKI_PID_PATTERN = re.compile(r"-p([0-9]+)\.html", re.IGNORECASE)
TIKI_BARE_PID_PATTERN = re.compile(r"/p([0-9]+)", re.IGNORECASE)
TIKI_SPID_PATTERN = re.compile(r"[?&]spid=([0-9]+)", re.IGNORECASE)


def extract_tiki_product_keys(url: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Extracts (product_key, seller_key) from a Tiki product URL.

    Example URL:
    https://tiki.vn/sach-cay-cam-ngot-cua-toi-p74021317.html?spid=74021318
    Returns: ('tiki_74021317', 'spid_74021318')
    """
    if not url or not isinstance(url, str):
        return None, None

    url_str = url.strip()
    pid_match = TIKI_PID_PATTERN.search(url_str) or TIKI_BARE_PID_PATTERN.search(url_str)
    spid_match = TIKI_SPID_PATTERN.search(url_str)

    pid = pid_match.group(1) if pid_match else None
    spid = spid_match.group(1) if spid_match else None

    if pid:
        # If spid is present, combine them for true unique SKU/variant matching
        product_key = f"tiki_{pid}"
        seller_key = f"spid_{spid}" if spid else None
        return product_key, seller_key

    return None, None


class ProductMatcher:
    """Matches products across observation periods."""

    def assign_keys_to_snapshot(self, df: pd.DataFrame) -> pd.DataFrame:
        """Assigns stable `product_key` and `seller_key` to each record in a snapshot."""
        df_out = df.copy()

        def _get_keys(row: pd.Series) -> Tuple[str, str]:
            url = row.get("product_url")
            pid, spid = extract_tiki_product_keys(url)

            if pid:
                # Primary key based on Tiki product ID + optional variant spid
                product_key = f"{pid}_{spid}" if spid else pid
            else:
                # Fallback: controlled combination of normalized name and brand/shop
                name = str(row.get("product_name") or "").strip().lower()
                shop = str(row.get("shop_name") or "").strip().lower()
                if name and shop:
                    product_key = f"fallback_{hash((name, shop)) & 0xffffffff:x}"
                else:
                    product_key = f"unidentified_{hash(str(row.name)) & 0xffffffff:x}"

            seller_key = spid or str(row.get("shop_name") or "unknown_shop").strip().lower()
            return product_key, seller_key

        keys = [_get_keys(row) for _, row in df_out.iterrows()]
        df_out["product_key"] = [k[0] for k in keys]
        df_out["seller_key"] = [k[1] for k in keys]

        return df_out

    def match_consecutive_periods(
        self,
        prev_df: pd.DataFrame,
        curr_df: pd.DataFrame,
        prev_week: int,
        curr_week: int,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Matches products between two observation weeks.

        Returns:
        - matched_df: dataframe with pairs of (prev_record, curr_record)
        - stats: summary dictionary with match counts and rates
        """
        # Ensure keys are populated
        if "product_key" not in prev_df.columns or prev_df["product_key"].isna().all():
            prev_df = self.assign_keys_to_snapshot(prev_df)
        if "product_key" not in curr_df.columns or curr_df["product_key"].isna().all():
            curr_df = self.assign_keys_to_snapshot(curr_df)

        # Filter out invalid records before matching
        prev_valid = prev_df[prev_df["data_quality_status"] != "INVALID"].copy()
        curr_valid = curr_df[curr_df["data_quality_status"] != "INVALID"].copy()

        # Deduplicate keys within the same period (keep first)
        prev_dedup = prev_valid.drop_duplicates(subset=["product_key"]).copy()
        curr_dedup = curr_valid.drop_duplicates(subset=["product_key"]).copy()

        # Merge on product_key
        merged = pd.merge(
            curr_dedup,
            prev_dedup,
            on="product_key",
            suffixes=("_curr", "_prev"),
            how="inner",
        )

        # Evaluate match confidence
        def _classify_match(row: pd.Series) -> Tuple[str, float, str]:
            key = str(row["product_key"])
            if not key.startswith("fallback_") and not key.startswith("unidentified_"):
                # Exact Tiki ID match
                return "exact_id", 1.0, "matched"
            elif key.startswith("fallback_"):
                # Check name similarity
                name_curr = str(row.get("product_name_curr", "")).lower()
                name_prev = str(row.get("product_name_prev", "")).lower()
                if name_curr == name_prev:
                    return "name_shop_fallback", 0.85, "matched"
                return "ambiguous_name", 0.40, "ambiguous"
            else:
                return "unidentified", 0.0, "unmatched"

        if not merged.empty:
            match_eval = [_classify_match(row) for _, row in merged.iterrows()]
            merged["match_type"] = [m[0] for m in match_eval]
            merged["match_confidence"] = [m[1] for m in match_eval]
            merged["match_status"] = [m[2] for m in match_eval]
        else:
            merged["match_type"] = []
            merged["match_confidence"] = []
            merged["match_status"] = []

        total_curr = len(curr_dedup)
        total_prev = len(prev_dedup)
        matched_count = int((merged["match_status"] == "matched").sum()) if not merged.empty else 0
        ambiguous_count = int((merged["match_status"] == "ambiguous").sum()) if not merged.empty else 0

        match_rate = round(float(matched_count / total_curr * 100.0), 2) if total_curr > 0 else 0.0

        stats = {
            "prev_week": prev_week,
            "curr_week": curr_week,
            "prev_total": total_prev,
            "curr_total": total_curr,
            "matched_pairs": matched_count,
            "ambiguous_pairs": ambiguous_count,
            "unmatched_curr": total_curr - matched_count - ambiguous_count,
            "match_rate_pct": match_rate,
        }

        logger.info(
            "Product Matching Week %d -> %d: %d matched pairs (%.1f%% match rate)",
            prev_week,
            curr_week,
            matched_count,
            match_rate,
        )

        return merged, stats
