"""Data Cleaner module.

Handles Vietnamese Unicode normalization, whitespace trimming, currency (VND) parsing,
discount percentage conversion, boolean shop status, datetime parsing,
and flags approximate numbers ('1k+', '10k+'). Never replaces missing values with 0
when that would distort statistical meaning.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import numpy as np
import pandas as pd
import yaml

from config.settings import settings
from src.utils.date_utils import parse_timestamp
from src.utils.logger import get_logger

logger = get_logger("data_cleaner")

CURRENCY_REMOVE_REGEX = re.compile(r"[₫đVNDvnd\s]", re.IGNORECASE)
APPROX_SOLD_REGEX = re.compile(r"^([0-9]+(\.[0-9]+)?)\s*k\+?$", re.IGNORECASE)
APPROX_MILLION_REGEX = re.compile(r"^([0-9]+(\.[0-9]+)?)\s*m\+?$", re.IGNORECASE)


def _load_category_alias_map() -> Dict[str, str]:
    """Loads lowercase NFC alias -> canonical main category name from categories.yaml."""
    alias_map: Dict[str, str] = {}
    cfg_path: Path = settings.config_dir / "categories.yaml"
    if not cfg_path.exists():
        return alias_map
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        for item in data.get("categories", []):
            canonical = unicodedata.normalize("NFC", str(item.get("name", "")).strip())
            if not canonical:
                continue
            alias_map[canonical.lower()] = canonical
            for al in item.get("aliases", []):
                al_norm = unicodedata.normalize("NFC", str(al).strip()).lower()
                if al_norm:
                    alias_map[al_norm] = canonical
    except Exception as exc:
        logger.warning("Could not load category aliases in data_cleaner: %s", exc)
    return alias_map


_CATEGORY_ALIAS_MAP: Dict[str, str] = _load_category_alias_map()


def resolve_canonical_category(cat_text: Optional[str]) -> Optional[str]:
    """Maps a category name or root breadcrumb segment to its canonical 26-category name."""
    cleaned = clean_text(cat_text)
    if not cleaned:
        return None
    return _CATEGORY_ALIAS_MAP.get(cleaned.lower(), cleaned)


def extract_full_category_hierarchy(
    raw_cat: Any,
    product_name: Optional[str] = None,
    fallback_main_cat: Optional[str] = None,
) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str], Optional[str], Optional[str]]:
    """Extracts (main_category, sub_cat_l2, cat_l3, cat_l4, cat_l5, category_path) from '>' breadcrumbs.

    Strips trailing product title from Tiki breadcrumbs while preserving every intermediate
    sub-category level (con -> cháu -> chắt -> chút) for deep cascading filtering.
    """
    cleaned = clean_text(raw_cat)
    canon_fallback = resolve_canonical_category(fallback_main_cat) if fallback_main_cat else None

    if not cleaned:
        return canon_fallback, None, None, None, None, canon_fallback

    if ">" not in cleaned:
        main_cat = canon_fallback or resolve_canonical_category(cleaned)
        return main_cat, None, None, None, None, main_cat

    parts = [p.strip() for p in cleaned.split(">") if p.strip()]
    if not parts:
        return canon_fallback, None, None, None, None, canon_fallback

    pname = (clean_text(product_name) or "").lower()
    if len(parts) >= 2 and pname:
        last_low = parts[-1].lower()
        if (
            last_low == pname
            or (len(pname) >= 12 and (last_low.startswith(pname[:12]) or pname.startswith(last_low[:12])))
        ):
            cat_nodes = parts[:-1]
        elif len(parts) >= 3 and len(parts[-1]) > 48:
            cat_nodes = parts[:-1]
        else:
            cat_nodes = parts
    elif len(parts) >= 3:
        cat_nodes = parts[:-1]
    else:
        cat_nodes = parts

    root_raw = cat_nodes[0] if cat_nodes else parts[0]
    main_cat = canon_fallback or resolve_canonical_category(root_raw)
    l2 = cat_nodes[1] if len(cat_nodes) >= 2 else None
    l3 = cat_nodes[2] if len(cat_nodes) >= 3 else None
    l4 = cat_nodes[3] if len(cat_nodes) >= 4 else None
    l5 = " > ".join(cat_nodes[4:]) if len(cat_nodes) >= 5 else None

    path_parts = [p for p in [main_cat] + cat_nodes[1:] if p]
    cat_path = " > ".join(path_parts) if path_parts else main_cat
    return main_cat, l2, l3, l4, l5, cat_path


def parse_category_hierarchy(
    raw_cat: Any,
    product_name: Optional[str] = None,
    fallback_main_cat: Optional[str] = None,
) -> Tuple[Optional[str], Optional[str]]:
    """Backward-compatible wrapper returning (main_category, sub_category_l2)."""
    main_cat, l2, _, _, _, _ = extract_full_category_hierarchy(
        raw_cat, product_name=product_name, fallback_main_cat=fallback_main_cat
    )
    return main_cat, l2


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
        for col in ["product_name", "product_url", "image_url", "brand", "category", "sub_category", "shop_name"]:
            if col in cleaned.columns:
                cleaned[col] = cleaned[col].apply(clean_text)

        # Normalize category breadcrumbs ('Main > Sub L2 > L3 > L4 > L5 > Product')
        if "category" in cleaned.columns:
            sheet_fb_col = "_sheet_category" if "_sheet_category" in cleaned.columns else None
            main_cats, sub_l2, sub_l3, sub_l4, sub_l5, cat_paths = [], [], [], [], [], []
            pnames = cleaned["product_name"].tolist() if "product_name" in cleaned.columns else [None] * len(cleaned)
            ex_l2 = cleaned["sub_category"].tolist() if "sub_category" in cleaned.columns else [None] * len(cleaned)
            fb_cats = cleaned[sheet_fb_col].tolist() if sheet_fb_col else [None] * len(cleaned)

            for raw_c, pname, prev_l2, fb_c in zip(cleaned["category"].tolist(), pnames, ex_l2, fb_cats):
                m_c, l2, l3, l4, l5, c_path = extract_full_category_hierarchy(
                    raw_c, product_name=pname, fallback_main_cat=fb_c
                )
                main_cats.append(m_c)
                sub_l2.append(prev_l2 or l2)
                sub_l3.append(l3)
                sub_l4.append(l4)
                sub_l5.append(l5)
                cat_paths.append(c_path)

            cleaned["category"] = main_cats
            cleaned["sub_category"] = sub_l2
            cleaned["cat_level_3"] = sub_l3
            cleaned["cat_level_4"] = sub_l4
            cleaned["cat_level_5"] = sub_l5
            cleaned["category_path"] = cat_paths
            if sheet_fb_col:
                cleaned.drop(columns=[sheet_fb_col], inplace=True)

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
