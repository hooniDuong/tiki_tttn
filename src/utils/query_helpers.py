"""SQL filter and formula helpers for multi-level category hierarchy and enterprise metrics."""

from __future__ import annotations

from typing import Any, List, Optional


def append_category_filter(
    where_clauses: List[str],
    params: List[Any],
    category: Optional[str],
    table_alias: str = "",
) -> None:
    """Appends a main-category or arbitrary-depth '>' category_path prefix filter.

    - If category is None or 'Tất cả': no filter added.
    - If '>' not in category: matches exact Level-1 canonical `category = ?`.
    - If '>' in category (e.g. 'Nhà Sách Tiki > Sách tiếng Việt > Sách văn học'):
      matches exact node OR any deeper child (`category_path = ? OR category_path LIKE ?`).
    """
    if not category or category == "Tất cả":
        return

    prefix = f"{table_alias}." if table_alias else ""
    cat_clean = category.strip()
    if ">" in cat_clean:
        where_clauses.append(f"({prefix}category_path = ? OR {prefix}category_path LIKE ?)")
        params.extend([cat_clean, f"{cat_clean} > %"])
    else:
        where_clauses.append(f"{prefix}category = ?")
        params.append(cat_clean)


def mid_price_expr(table_alias: str = "") -> str:
    """Returns SQL expression for average price across start and end of period: (P_prev + P_curr)/2."""
    p = f"{table_alias}." if table_alias else ""
    return (
        f"CASE WHEN {p}price_prev IS NOT NULL AND {p}price_prev > 0 AND {p}price_curr IS NOT NULL AND {p}price_curr > 0 "
        f"THEN ({p}price_prev + {p}price_curr) / 2.0 "
        f"ELSE COALESCE({p}price_curr, {p}price_prev, 0) END"
    )


def effective_sales_expr(use_approx_Interop: bool = True, table_alias: str = "") -> str:
    """Returns SQL expression for unit sales delta (optionally adjusted for 1k+/5k+ rounding)."""
    p = f"{table_alias}." if table_alias else ""
    if use_approx_Interop:
        return f"COALESCE({p}adjusted_sales_delta, {p}sales_delta, 0)"
    return f"COALESCE({p}sales_delta, 0)"
