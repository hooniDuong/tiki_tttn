"""Cached query wrappers for Streamlit UI responsiveness."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st

from src.ingestion.file_discovery import FileDiscovery
from src.services.report_exporter import ExecutiveReportExporter
from src.visualization.ui_components import get_analytics_service


@st.cache_data(ttl=600, show_spinner=False)
def cached_available_weeks() -> List[int]:
    return get_analytics_service().get_available_weeks()


@st.cache_data(ttl=600, show_spinner=False)
def cached_available_categories() -> List[str]:
    return get_analytics_service().get_available_categories()


@st.cache_data(ttl=600, show_spinner=False)
def cached_child_categories(parent_path: str, level: int) -> List[str]:
    return get_analytics_service().get_child_categories(parent_path=parent_path, level=level)


@st.cache_data(ttl=600, show_spinner=False)
def cached_products_in_path(
    category_path: str,
    week_number: Optional[int],
    limit: int = 80,
) -> List[Dict[str, Any]]:
    return get_analytics_service().get_products_in_category_path(
        category_path=category_path, week_number=week_number, limit=limit
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_market_kpis(
    week_number: Optional[int],
    category: Optional[str],
    official_only: bool,
    exclude_anomalies: bool,
    all_periods: bool,
) -> Dict[str, Any]:
    return get_analytics_service().market.get_market_overview_kpis(
        week_number=week_number,
        category=category,
        official_only=official_only,
        exclude_anomalies=exclude_anomalies,
        all_periods=all_periods,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_sales_trend(
    category: Optional[str],
    official_only: bool,
    exclude_anomalies: bool,
) -> pd.DataFrame:
    return get_analytics_service().market.get_sales_trend_by_week(
        category=category,
        official_only=official_only,
        exclude_anomalies=exclude_anomalies,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_top_categories(
    week_number: Optional[int],
    top_n: int,
    official_only: bool,
    exclude_anomalies: bool,
    sort_by: str,
) -> pd.DataFrame:
    return get_analytics_service().market.get_top_categories_by_sales(
        week_number=week_number,
        top_n=top_n,
        official_only=official_only,
        exclude_anomalies=exclude_anomalies,
        sort_by=sort_by,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_shop_type_share(
    week_number: Optional[int],
    category: Optional[str],
    exclude_anomalies: bool,
) -> pd.DataFrame:
    return get_analytics_service().market.get_shop_type_share(
        week_number=week_number,
        category=category,
        exclude_anomalies=exclude_anomalies,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_category_summary(
    week_number: Optional[int],
    official_only: bool,
    exclude_anomalies: bool,
) -> pd.DataFrame:
    return get_analytics_service().category.get_category_summary_table(
        week_number=week_number,
        official_only=official_only,
        exclude_anomalies=exclude_anomalies,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_category_price_dist(
    week_number: Optional[int],
    categories: tuple[str, ...],
    official_only: bool,
) -> pd.DataFrame:
    return get_analytics_service().category.get_category_price_distribution(
        week_number=week_number,
        categories=list(categories),
        official_only=official_only,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_category_growth_matrix(
    official_only: bool,
    exclude_anomalies: bool,
) -> pd.DataFrame:
    return get_analytics_service().category.get_category_growth_matrix(
        official_only=official_only,
        exclude_anomalies=exclude_anomalies,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_subcategory_summary(
    week_number: Optional[int],
    category: Optional[str],
    top_n: int,
    official_only: bool,
    exclude_anomalies: bool,
) -> pd.DataFrame:
    return get_analytics_service().category.get_subcategory_summary_table(
        week_number=week_number,
        category=category,
        top_n=top_n,
        official_only=official_only,
        exclude_anomalies=exclude_anomalies,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_hierarchy_treemap(
    week_number: Optional[int],
    category: Optional[str],
    official_only: bool,
    exclude_anomalies: bool,
) -> pd.DataFrame:
    return get_analytics_service().category.get_hierarchy_treemap_data(
        week_number=week_number,
        category=category,
        official_only=official_only,
        exclude_anomalies=exclude_anomalies,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_dead_stock(official_only: bool) -> pd.DataFrame:
    return get_analytics_service().category.get_dead_stock_by_category(official_only=official_only)


@st.cache_data(ttl=600, show_spinner=False)
def cached_top_products(
    week_number: Optional[int],
    category: Optional[str],
    top_n: int,
    exclude_anomalies: bool,
    official_only: bool,
    search_keyword: Optional[str],
    sort_by: str,
    product_key_filter: Optional[str] = None,
) -> pd.DataFrame:
    return get_analytics_service().product.get_top_products_by_sales_delta(
        week_number=week_number,
        category=category,
        top_n=top_n,
        exclude_anomalies=exclude_anomalies,
        official_only=official_only,
        search_keyword=search_keyword,
        sort_by=sort_by,
        product_key_filter=product_key_filter,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_lifecycle_entrants_exits(
    week_number: Optional[int],
    category: Optional[str],
    official_only: bool,
) -> Dict[str, Any]:
    return get_analytics_service().product.get_lifecycle_entrants_and_exits(
        week_number=week_number,
        category=category,
        official_only=official_only,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_price_tiers(
    week_number: Optional[int],
    category: Optional[str],
    official_only: bool,
    detailed_brackets: bool = True,
) -> pd.DataFrame:
    return get_analytics_service().pricing.get_price_tiers_summary(
        week_number=week_number,
        category=category,
        official_only=official_only,
        detailed_brackets=detailed_brackets,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_fake_discount_audit(
    week_number: Optional[int],
    category: Optional[str],
    official_only: bool,
) -> Dict[str, Any]:
    return get_analytics_service().pricing.get_fake_discount_audit(
        week_number=week_number,
        category=category,
        official_only=official_only,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_top_brands(
    week_number: Optional[int],
    top_n: int,
    category: Optional[str],
    official_only: bool,
    sort_by: str,
) -> pd.DataFrame:
    return get_analytics_service().seller.get_top_brands(
        week_number=week_number,
        top_n=top_n,
        category=category,
        official_only=official_only,
        sort_by=sort_by,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_top_sellers(
    week_number: Optional[int],
    top_n: int,
    category: Optional[str],
    official_only: bool,
    sort_by: str,
) -> pd.DataFrame:
    return get_analytics_service().seller.get_top_sellers(
        week_number=week_number,
        top_n=top_n,
        category=category,
        official_only=official_only,
        sort_by=sort_by,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_official_comparison(
    week_number: Optional[int],
    category: Optional[str],
) -> pd.DataFrame:
    return get_analytics_service().seller.get_official_vs_non_official_comparison(
        week_number=week_number,
        category=category,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_hhi_concentration(
    week_number: Optional[int],
    category: Optional[str],
) -> Dict[str, Any]:
    return get_analytics_service().seller.get_market_concentration_hhi(
        week_number=week_number,
        category=category,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_excel_pack(
    week_number: Optional[int],
    category: Optional[str],
    official_only: bool,
    exclude_anomalies: bool,
) -> bytes:
    return ExecutiveReportExporter.build_excel_pack(
        service=get_analytics_service(),
        week_number=week_number,
        category=category,
        official_only=official_only,
        exclude_anomalies=exclude_anomalies,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_quality_audit() -> Dict[str, Any]:
    svc = get_analytics_service()
    return {
        "stats": svc.quality.get_system_audit_stats(),
        "summary": svc.quality.get_quality_summary_table(),
        "matrix": svc.quality.get_missing_values_matrix(),
    }


@st.cache_data(ttl=600, show_spinner=False)
def cached_discovered_files() -> List[Dict[str, Any]]:
    files = FileDiscovery().discover_files(use_drive_if_available=False)
    return [
        {
            "Tuần": f"Tuần {f.week_number}",
            "Tên File": f.file_name,
            "Nguồn dữ liệu": "Google Drive" if f.source_type == "google_drive" else "Local Excel (.xlsx)",
            "Dung lượng (MB)": f"{f.size / (1024 * 1024):.2f} MB" if f.size else "N/A",
            "Trạng thái": "Trùng lặp" if f.is_duplicate else "Duy nhất (Hợp lệ)",
            "Ghi chú": f.status_note,
        }
        for f in files
    ]
