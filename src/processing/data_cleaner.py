"""Data Cleaner module.

Handles Vietnamese Unicode normalization, whitespace trimming, currency (VND) parsing,
discount percentage conversion, boolean shop status, datetime parsing,
and flags approximate numbers ('1k+', '10k+'). Never replaces missing values with 0
when that would distort statistical meaning.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Optional, Tuple, Union

import numpy as np
import pandas as pd

from src.utils.date_utils import parse_timestamp
from src.utils.logger import get_logger

logger = get_logger("data_cleaner")

CURRENCY_REMOVE_REGEX = re.compile(r"[₫đVNDvnd\s]", re.IGNORECASE)
APPROX_SOLD_REGEX = re.compile(r"^([0-9]+(\.[0-9]+)?)\s*k\+?$", re.IGNORECASE)
APPROX_MILLION_REGEX = re.compile(r"^([0-9]+(\.[0-9]+)?)\s*m\+?$", re.IGNORECASE)


def clean_text(val: Any) -> Optional[str]:
    """Cleans string values: NFC Unicode normalization, whitespace trimming."""
    if val is None or pd.isna(val):
        return None
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "null", "undefined"):
        return None
    # Normalize Unicode (NFC)
    s = unicodedata.normalize("NFC", s)
    # Collapse multiple whitespaces
    return " ".join(s.split())


def clean_numeric(val: Any, allow_float: bool = True) -> Optional[float]:
    """Cleans numeric values from strings, currency formats, or numbers.

    Does NOT replace null with 0.
    """
    if val is None or pd.isna(val):
        return None

    if isinstance(val, (int, float, np.integer, np.floating)):
        if np.isnan(val) or np.isinf(val):
            return None
        return float(val) if allow_float else float(int(val))

    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "null", "-", "n/a"):
        return None

    # Strip currency symbols and whitespace
    s = CURRENCY_REMOVE_REGEX.sub("", s)

    # Check approximate notation like 1k+ or 10k+
    k_match = APPROX_SOLD_REGEX.match(s)
    if k_match:
        return float(k_match.group(1)) * 1000.0

    m_match = APPROX_MILLION_REGEX.match(s)
    if m_match:
        return float(m_match.group(1)) * 1_000_000.0

    # Handle Vietnamese number formatting: e.g. 125.000 or 125,000 or 125.000,50
    # If both . and , exist:
    if "." in s and "," in s:
        # If dot appears before comma (125.000,50 -> 125000.50)
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    else:
        # Only dot or only comma
        if "," in s:
            # If comma is followed by 3 digits at the end or multiple parts, it is thousands separator
            parts = s.split(",")
            if len(parts) > 1 and all(len(p) == 3 for p in parts[1:]):
                s = "".join(parts)
            else:
                s = s.replace(",", ".")
        elif "." in s:
            # E.g. "125.000" (Vietnamese thousands separator)
            parts = s.split(".")
            if len(parts) > 1 and all(len(p) == 3 for p in parts[1:]):
                s = "".join(parts)

    try:
        num = float(s)
        return num if allow_float else float(int(num))
    except (ValueError, TypeError):
        return None


def clean_discount_percent(val: Any) -> Optional[float]:
    """Cleans discount percentage into a standard 0-100 float scale."""
    if val is None or pd.isna(val):
        return None

    if isinstance(val, (int, float, np.number)):
        num = float(val)
        if 0 < num < 1.0:  # e.g., 0.35 -> 35%
            return round(num * 100.0, 1)
        return round(num, 1)

    s = str(val).replace("%", "").strip()
    clean_num = clean_numeric(s)
    if clean_num is None:
        return None
    if 0 < clean_num < 1.0:
        return round(clean_num * 100.0, 1)
    return round(clean_num, 1)


def clean_is_official_shop(val: Any) -> bool:
    """Normalizes boolean official shop indicator."""
    if val is None or pd.isna(val):
        return False
    s = str(val).strip().lower()
    true_tokens = {"có", "co", "true", "1", "yes", "chính hãng", "chinh hang", "tiki trading", "official"}
    return s in true_tokens


def detect_approximate_sold_flag(val: Any) -> bool:
    """Detects whether sold count was recorded as an approximate tier (1k+, 10k+, etc.)."""
    if val is None or pd.isna(val):
        return False
    s = str(val).strip()
    return bool(APPROX_SOLD_REGEX.match(s) or APPROX_MILLION_REGEX.match(s) or "+" in s)


class DataCleaner:
    """Cleans and standardizes product snapshot records."""

    def clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Applies robust cleaning across all 18 semantic fields."""
        cleaned = df.copy()

        # Text fields
        for col in ["product_name", "product_url", "image_url", "brand", "category", "shop_name"]:
            if col in cleaned.columns:
                cleaned[col] = cleaned[col].apply(clean_text)

        # Flag approximate sold counts before converting to numeric
        if "sold_count" in cleaned.columns:
            cleaned["is_sold_count_approx"] = cleaned["sold_count"].apply(detect_approximate_sold_flag)
            cleaned["sold_count"] = cleaned["sold_count"].apply(lambda v: clean_numeric(v, allow_float=False))
        else:
            cleaned["is_sold_count_approx"] = False

        # Price fields
        if "current_price" in cleaned.columns:
            cleaned["current_price"] = cleaned["current_price"].apply(lambda v: clean_numeric(v, allow_float=True))
        if "original_price" in cleaned.columns:
            cleaned["original_price"] = cleaned["original_price"].apply(lambda v: clean_numeric(v, allow_float=True))

        # Discount percent
        if "discount_percent" in cleaned.columns:
            cleaned["discount_percent"] = cleaned["discount_percent"].apply(clean_discount_percent)

        # Ratings & Reviews
        if "rating_score" in cleaned.columns:
            cleaned["rating_score"] = cleaned["rating_score"].apply(lambda v: clean_numeric(v, allow_float=True))
            # Clip ratings between 0 and 5
            cleaned["rating_score"] = cleaned["rating_score"].apply(
                lambda v: None if v is None else (round(min(max(v, 0.0), 5.0), 2))
            )
        if "review_count" in cleaned.columns:
            cleaned["review_count"] = cleaned["review_count"].apply(lambda v: clean_numeric(v, allow_float=False))

        # Shop metrics
        if "shop_rating" in cleaned.columns:
            cleaned["shop_rating"] = cleaned["shop_rating"].apply(lambda v: clean_numeric(v, allow_float=True))
            cleaned["shop_rating"] = cleaned["shop_rating"].apply(
                lambda v: None if v is None else round(min(max(v, 0.0), 5.0), 4)
            )
        if "shop_review_count" in cleaned.columns:
            cleaned["shop_review_count"] = cleaned["shop_review_count"].apply(lambda v: clean_numeric(v, allow_float=False))
        if "shop_followers" in cleaned.columns:
            cleaned["shop_followers"] = cleaned["shop_followers"].apply(lambda v: clean_numeric(v, allow_float=False))
        if "shop_age_days" in cleaned.columns:
            cleaned["shop_age_days"] = cleaned["shop_age_days"].apply(lambda v: clean_numeric(v, allow_float=False))

        # Official shop flag
        if "is_official_shop" in cleaned.columns:
            cleaned["is_official_shop"] = cleaned["is_official_shop"].apply(clean_is_official_shop)

        # Datetime
        if "collected_at" in cleaned.columns:
            cleaned["collected_at"] = cleaned["collected_at"].apply(parse_timestamp)

        return cleaned
