"""Formatting helpers for display and presentation."""

from __future__ import annotations

import math
from typing import Optional, Union


def _is_missing(val: Optional[Union[int, float, str]]) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        return True
    if str(val).strip().lower() in ("nan", "none", ""):
        return True
    return False


def format_currency_vnd(amount: Optional[Union[int, float]]) -> str:
    """Formats a number as Vietnamese Dong (VND).

    Example: 81250 -> '81.250 ₫'
    """
    if _is_missing(amount):
        return "N/A"
    try:
        val = float(amount)
        return f"{int(round(val)):,}".replace(",", ".") + " ₫"
    except (ValueError, TypeError):
        return str(amount)


def format_number(val: Optional[Union[int, float]], precision: int = 0) -> str:
    """Formats numbers with thousand separators."""
    if _is_missing(val):
        return "N/A"
    try:
        num = float(val)
        if precision == 0:
            return f"{int(round(num)):,}"
        return f"{num:,.{precision}f}"
    except (ValueError, TypeError):
        return str(val)


def format_vn_integer(val: Optional[Union[int, float]]) -> str:
    """Formats an integer using Vietnamese dot thousand separators (e.g. 49.230)."""
    if _is_missing(val):
        return "0"
    try:
        return f"{int(round(float(val))):,}".replace(",", ".")
    except (ValueError, TypeError):
        return str(val)


def format_vn_compact(val: Optional[Union[int, float]], is_currency: bool = False) -> str:
    """Formats large numbers in commercial Vietnamese BI units (nghìn, triệu, tỷ).

    Examples:
        33_720_000_000 -> '33,7 tỷ' (or '33,7 tỷ ₫' if is_currency=False/True)
        573_500_000    -> '573,5 triệu'
        90_120         -> '90,1 nghìn'
        2_600          -> '2.600'
    """
    if _is_missing(val):
        return "0 ₫" if is_currency else "0"
    try:
        num = float(val)
        sign = "-" if num < 0 else ""
        abs_num = abs(num)
        suffix_curr = " ₫" if is_currency and abs_num < 1_000_000 else ""

        if abs_num >= 1_000_000_000:
            formatted = f"{abs_num / 1_000_000_000:.2f}".rstrip("0").rstrip(".").replace(".", ",")
            return f"{sign}{formatted} tỷ"
        if abs_num >= 1_000_000:
            formatted = f"{abs_num / 1_000_000:.1f}".replace(".", ",")
            return f"{sign}{formatted} triệu"
        if abs_num >= 10_000 and not is_currency:
            formatted = f"{abs_num / 1_000:.1f}".replace(".", ",")
            return f"{sign}{formatted} nghìn"
        base = f"{int(round(abs_num)):,}".replace(",", ".")
        return f"{sign}{base}{suffix_curr}"
    except (ValueError, TypeError):
        return str(val)


def format_percent(val: Optional[Union[int, float]], show_sign: bool = True) -> str:
    """Formats a decimal or percentage number as a formatted percent string."""
    if _is_missing(val):
        return "N/A"
    try:
        num = float(val)
        sign = "+" if (show_sign and num > 0) else ""
        return f"{sign}{num:.1f}%"
    except (ValueError, TypeError):
        return str(val)


def format_compact_number(val: Optional[Union[int, float]]) -> str:
    """Formats large numbers in compact readable form (K, M, B)."""
    if _is_missing(val):
        return "0"
    try:
        num = float(val)
        if abs(num) >= 1_000_000_000:
            return f"{num / 1_000_000_000:.1f}B"
        if abs(num) >= 1_000_000:
            return f"{num / 1_000_000:.1f}M"
        if abs(num) >= 1_000:
            return f"{num / 1_000:.1f}K"
        return str(int(round(num)))
    except (ValueError, TypeError):
        return str(val)
