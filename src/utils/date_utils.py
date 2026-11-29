"""Date and time utilities for observation period calculations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional, Tuple, Union

import pandas as pd


def parse_timestamp(val: Any) -> Optional[datetime]:
    """Parses various timestamp representations into a Python datetime object.

    Handles datetime objects, strings, unix timestamps, and pd.Timestamp.
    """
    if val is None or pd.isna(val):
        return None

    if isinstance(val, datetime):
        return val

    if isinstance(val, pd.Timestamp):
        return val.to_pydatetime()

    val_str = str(val).strip()
    if not val_str or val_str.lower() in ("nan", "nat", "none", "null"):
        return None

    # Try common formats
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(val_str, fmt)
        except ValueError:
            continue

    try:
        # Fallback to dateutil or pandas parser
        parsed = pd.to_datetime(val_str, errors="coerce")
        if pd.notna(parsed):
            return parsed.to_pydatetime()
    except Exception:
        pass

    return None


def calculate_actual_days_between(
    t_start: Optional[datetime], t_end: Optional[datetime], default_days: float = 7.0
) -> float:
    """Calculates the actual elapsed time between two observations in decimal days.

    Returns actual days based on exact timestamps.
    If timestamps are missing, returns default_days (typically 7.0) with an indication.
    """
    if t_start is None or t_end is None:
        return default_days

    delta = t_end - t_start
    total_seconds = delta.total_seconds()

    if total_seconds <= 0:
        # If timestamps are identical or reversed, prevent division by zero or negative days
        return default_days

    days = total_seconds / 86400.0
    return round(days, 4)
