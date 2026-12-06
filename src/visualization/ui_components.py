"""UI Components module.

Implements the Enterprise Analytics UI Design System (Metric.vn SaaS reference):
- Cached singleton AnalyticsService
- Native Streamlit st.navigation sidebar styling + brand wordmark + connection status
- Structured Top Filter Panel with global session_state synchronization
- Section & Chart Card headers with vertical accent bars
- Rich HTML Leaderboards for Products, Sellers, and Brands with pagination & CSV export
- Clean corporate/academic footer
"""

from __future__ import annotations

import math
from html import escape
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st

from config.settings import settings
from src.services.analytics_service import AnalyticsService
from src.utils.formatters import (
    format_currency_vnd,
    format_vn_compact,
    format_vn_integer,
)

_AVATAR_COLORS = [
    ("#EFF8FF", "#175CD3"),
    ("#FFF6ED", "#C4320A"),
    ("#ECFDF3", "#027A48"),
    ("#F4F3FF", "#5925DC"),
    ("#FDF2FA", "#C11574"),
    ("#F0F9FF", "#026AA2"),
]

_STAR_SVG = (
    '<svg width="12" height="12" viewBox="0 0 24 24" fill="#F79009" '
    'style="vertical-align:-1.5px;margin-right:2px;">'
    '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'
)

_PLACEHOLDER_IMG_SVG = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' width='48' height='48' viewBox='0 0 48 48'>"
    "<rect width='48' height='48' rx='8' fill='%23F2F4F7'/>"
    "<path d='M16 30l5-6 4 5 3-4 4 5H16z' fill='%2398A2B3'/>"
    "<circle cx='19' cy='19' r='2.5' fill='%2398A2B3'/></svg>"
)


@st.cache_resource(show_spinner=False)
def get_analytics_service() -> AnalyticsService:
    """Returns a process-cached AnalyticsService singleton for fast page loads."""
    return AnalyticsService()


def inject_custom_css() -> None:
    """Injects commercial BI CSS following the enterprise-analytics-ui skill."""
    st.markdown(
        """
        <style>
        /* ── Global Typography & Canvas ── */
        html, body, [class*="css"], .stMarkdown, .stSelectbox,
        .stButton, .stTextInput, .stDataFrame, .stRadio {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI',
                         Roboto, 'Helvetica Neue', Arial, sans-serif !important;
        }
        .stApp {
            background-color: #F4F6F9 !important;
        }
        .main .block-container {
            padding-top: 1.25rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 97% !important;
        }

        /* ── Sidebar & Native st.navigation Styling ── */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF !important;
            border-right: 1px solid #EAECF0 !important;
            min-width: 256px !important;
            max-width: 272px !important;
        }
        section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {
            padding-top: 0.25rem !important;
        }
        section[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {
            font-size: 10.5px !important;
            font-weight: 700 !important;
            color: #98A2B3 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.7px !important;
            margin-top: 8px !important;
        }
        section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"] {
            border-radius: 8px !important;
            padding: 7px 12px !important;
            margin: 1px 8px !important;
            font-size: 13px !important;
            font-weight: 500 !important;
            color: #344054 !important;
        }
        section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"]:hover {
            background-color: #F2F4F7 !important;
            color: #101828 !important;
        }
        section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"][aria-current="page"] {
            background-color: #EFF6FF !important;
            color: #0B74E5 !important;
            font-weight: 700 !important;
            border-left: 3px solid #0B74E5 !important;
        }

        /* ── Elevated White Cards (st.container(border=True)) ── */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF !important;
            border: 1px solid #EAECF0 !important;
            border-radius: 12px !important;
            padding: 20px 22px !important;
            box-shadow: 0 1px 3px rgba(16, 24, 40, 0.04) !important;
            margin-bottom: 18px !important;
            overflow: visible !important;
        }

        /* ── Interactive Chart Hint Icon & Hover Popover ── */
        .bi-hint-wrap {
            position: relative;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #EFF6FF;
            border: 1px solid #B2DDFF;
            color: #0B74E5;
            cursor: help;
            vertical-align: middle;
            margin-left: 7px;
            transition: all 0.15s ease;
            flex-shrink: 0;
        }
        .bi-hint-wrap:hover, .bi-hint-wrap:focus {
            background: #0B74E5;
            border-color: #0B74E5;
            color: #FFFFFF;
            outline: none;
        }
        .bi-hint-tooltip {
            visibility: hidden;
            opacity: 0;
            pointer-events: none;
            position: absolute;
            top: calc(100% + 8px);
            left: -6px;
            width: min(430px, 78vw);
            background: #101828;
            color: #F9FAFB;
            font-size: 12.5px;
            font-weight: 400;
            line-height: 1.6;
            padding: 12px 14px;
            border-radius: 10px;
            box-shadow: 0 12px 28px rgba(16, 24, 40, 0.28);
            border: 1px solid #344054;
            z-index: 99999;
            text-align: left;
            transition: opacity 0.16s ease, visibility 0.16s ease;
        }
        .bi-hint-tooltip::before {
            content: "";
            position: absolute;
            bottom: 100%;
            left: 11px;
            border-width: 6px;
            border-style: solid;
            border-color: transparent transparent #101828 transparent;
        }
        .bi-hint-wrap:hover .bi-hint-tooltip,
        .bi-hint-wrap:focus .bi-hint-tooltip {
            visibility: visible;
            opacity: 1;
        }
        .bi-hint-title {
            display: block;
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: #93C5FD;
            margin-bottom: 5px;
        }

        /* ── Compact Form Labels inside Filter Bar ── */
        .stSelectbox label p, .stTextInput label p, .stSlider label p {
            font-size: 12px !important;
            font-weight: 600 !important;
            color: #344054 !important;
        }
        .stCheckbox label p {
            font-size: 12.5px !important;
            font-weight: 500 !important;
            color: #344054 !important;
        }

        /* ── Native st.metric Cards ── */
        div[data-testid="stMetric"] {
            background: #FFFFFF !important;
            border: 1px solid #EAECF0 !important;
            border-radius: 10px !important;
            padding: 14px 16px !important;
            box-shadow: 0 1px 2px rgba(16, 24, 40, 0.03) !important;
        }
        div[data-testid="stMetricLabel"] > div {
            font-size: 12px !important;
            font-weight: 600 !important;
            color: #475467 !important;
        }
        div[data-testid="stMetricValue"] > div {
            font-size: 21px !important;
            font-weight: 800 !important;
            color: #101828 !important;
            font-variant-numeric: tabular-nums !important;
        }

        /* ── Segmented Tabs ── */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px !important;
            background-color: #EAECF0 !important;
            padding: 4px !important;
            border-radius: 9px !important;
            border-bottom: none !important;
            width: fit-content !important;
        }
        .stTabs [data-baseweb="tab"] {
            height: 34px !important;
            padding: 0 16px !important;
            border-radius: 6px !important;
            color: #475467 !important;
            font-weight: 600 !important;
            font-size: 12.5px !important;
            border: none !important;
            background-color: transparent !important;
        }
        .stTabs [aria-selected="true"] {
            background-color: #FFFFFF !important;
            color: #0B74E5 !important;
            box-shadow: 0 1px 3px rgba(16, 24, 40, 0.1) !important;
        }
        .stTabs [data-baseweb="tab-highlight"] { display: none !important; }

        /* ── Radio Pills (Metric Mode Switcher) ── */
        div[role="radiogroup"] {
            gap: 6px !important;
            background: #F2F4F7 !important;
            padding: 4px 6px !important;
            border-radius: 8px !important;
            width: fit-content !important;
        }
        div[role="radiogroup"] label {
            background: transparent !important;
            padding: 4px 12px !important;
            border-radius: 6px !important;
            margin: 0 !important;
            font-size: 12.5px !important;
            font-weight: 600 !important;
        }
        div[role="radiogroup"] label:has(input:checked) {
            background: #F26522 !important;
            color: #FFFFFF !important;
            box-shadow: 0 1px 2px rgba(242, 101, 34, 0.3) !important;
        }
        div[role="radiogroup"] label:has(input:checked) p {
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }
        div[role="radiogroup"] label > div:first-child {
            display: none !important;
        }

        /* ── Buttons ── */
        button[kind="primary"] {
            background-color: #0B74E5 !important;
            border: 1px solid #0B74E5 !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 12.5px !important;
            color: #FFFFFF !important;
        }
        button[kind="primary"]:hover {
            background-color: #095EC0 !important;
            border-color: #095EC0 !important;
        }
        button[kind="secondary"] {
            background-color: #FFFFFF !important;
            border: 1px solid #D0D5DD !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 12.5px !important;
            color: #344054 !important;
        }

        /* ── DataFrames ── */
        div[data-testid="stDataFrame"] {
            border: 1px solid #EAECF0 !important;
            border-radius: 10px !important;
            overflow: hidden !important;
        }

        /* ── Rich BI Leaderboard HTML Table ── */
        .bi-table-wrap {
            width: 100%;
            overflow-x: auto;
            border: 1px solid #EAECF0;
            border-radius: 10px;
            background: #FFFFFF;
        }
        table.bi-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 12.5px;
            color: #344054;
        }
        table.bi-table thead tr {
            background-color: #F4F5FA;
            border-bottom: 1px solid #EAECF0;
        }
        table.bi-table th {
            padding: 11px 14px;
            font-size: 11.5px;
            font-weight: 700;
            color: #475467;
            text-align: left;
            white-space: nowrap;
        }
        table.bi-table th.num, table.bi-table td.num {
            text-align: right;
            font-variant-numeric: tabular-nums;
        }
        table.bi-table td {
            padding: 12px 14px;
            border-bottom: 1px solid #F2F4F7;
            vertical-align: middle;
        }
        table.bi-table tbody tr:hover {
            background-color: #F9FAFB;
        }
        .bi-badge-official {
            display: inline-block;
            background: #D92D20;
            color: #FFFFFF;
            font-size: 9.5px;
            font-weight: 800;
            padding: 1.5px 5px;
            border-radius: 3px;
            letter-spacing: 0.3px;
            margin-right: 5px;
            vertical-align: middle;
            text-transform: uppercase;
        }
        .bi-prod-link {
            color: #101828 !important;
            font-weight: 600;
            text-decoration: none !important;
            line-height: 1.35;
        }
        .bi-prod-link:hover {
            color: #0B74E5 !important;
            text-decoration: underline !important;
        }
        .bi-delta-up {
            color: #027A48;
            font-size: 11px;
            font-weight: 700;
            display: block;
            margin-top: 2px;
        }
        .bi-delta-down {
            color: #B42318;
            font-size: 11px;
            font-weight: 700;
            display: block;
            margin-top: 2px;
        }
        .bi-delta-flat {
            color: #667085;
            font-size: 11px;
            display: block;
            margin-top: 2px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    """Renders the crisp SaaS brand wordmark at the top of the sidebar."""
    html = (
        '<div style="display:flex;align-items:center;gap:10px;padding:6px 10px 14px 10px;border-bottom:1px solid #EAECF0;margin-bottom:6px;">'
        '<div style="width:32px;height:32px;border-radius:8px;background:linear-gradient(135deg,#0B74E5 0%,#0652A8 100%);display:flex;align-items:flex-end;justify-content:center;gap:2.5px;padding:6px;">'
        '<span style="width:4px;height:9px;background:#93C5FD;border-radius:1px;"></span>'
        '<span style="width:4px;height:14px;background:#FDBA74;border-radius:1px;"></span>'
        '<span style="width:4px;height:19px;background:#FFFFFF;border-radius:1px;"></span>'
        '</div>'
        '<div>'
        '<div style="font-size:15px;font-weight:800;color:#101828;letter-spacing:-0.2px;line-height:1.15;">Tiki Intelligence</div>'
        '<div style="font-size:11px;color:#667085;font-weight:500;">E-Commerce Trend Analytics</div>'
        '</div>'
        '</div>'
    )
    st.sidebar.markdown(html, unsafe_allow_html=True)


def render_sidebar_status(analytics_service: AnalyticsService) -> None:
    """Renders connection mode badge and sync button at the bottom of the sidebar."""
    from src.visualization.cached_queries import cached_available_categories, cached_available_weeks

    mode_label = "Google Sheets API" if settings.has_google_credentials else "Local Excel (.xlsx)"
    mode_dot = "#12B76A" if settings.has_google_credentials else "#F79009"
    weeks = cached_available_weeks()
    cats = cached_available_categories()
    weeks_txt = f"{len(weeks)} tuần (W1–W{max(weeks)}) · {len(cats)} ngành" if weeks else "Chưa nạp"

    status_html = (
        f'<div style="background:#F8FAFC;border:1px solid #EAECF0;border-radius:8px;padding:10px 12px;margin:12px 0 8px 0;">'
        f'<div style="display:flex;align-items:center;gap:6px;font-size:11.5px;font-weight:600;color:#344054;">'
        f'<span style="width:7px;height:7px;border-radius:50%;background:{mode_dot};display:inline-block;"></span>'
        f'Nguồn: {mode_label}'
        f'</div>'
        f'<div style="font-size:11px;color:#667085;margin-top:3px;">Kho DuckDB: <b>{weeks_txt}</b></div>'
        f'</div>'
    )
    st.sidebar.markdown(status_html, unsafe_allow_html=True)

    if st.sidebar.button("Đồng bộ dữ liệu mới", width="stretch"):
        from src.services.data_refresh import DataRefreshService

        with st.sidebar.status("Đang đồng bộ pipeline...", expanded=True) as status_box:
            refresh_svc = DataRefreshService(store=analytics_service.store)
            res = refresh_svc.trigger_manual_refresh()
            if res.get("status") == "success":
                status_box.update(label="Đồng bộ hoàn tất", state="complete")
                st.cache_data.clear()
                st.rerun()
            else:
                status_box.update(label=f"Thông báo: {res.get('message')}", state="error")


def render_sidebar_filters(
    analytics_service: AnalyticsService,
    show_top_filter_bar: bool = True,
    show_keyword: bool = False,
) -> Dict[str, Any]:
    """Renders the Top Filter Panel with full cascading L1 -> L2 -> L3 -> L4 -> L5 -> Product drill-down."""
    from src.visualization.cached_queries import (
        cached_available_categories,
        cached_available_weeks,
        cached_child_categories,
        cached_products_in_path,
    )

    inject_custom_css()

    weeks = cached_available_weeks()
    categories = cached_available_categories()

    default_week_label = f"Tuần {weeks[-1]}" if weeks else "Tất cả các kỳ"
    for k_st, def_v in [
        ("flt_week_label", default_week_label),
        ("flt_category", "Tất cả"),
        ("flt_cat_l2", "Tất cả"),
        ("flt_cat_l3", "Tất cả"),
        ("flt_cat_l4", "Tất cả"),
        ("flt_cat_l5", "Tất cả"),
        ("flt_prod_pin", "Tất cả"),
        ("flt_official_only", False),
        ("flt_exclude_anomalies", True),
        ("flt_keyword", ""),
    ]:
        if k_st not in st.session_state:
            st.session_state[k_st] = def_v

    week_options = ["Tất cả các kỳ"] + [f"Tuần {w}" for w in weeks]
    if st.session_state["flt_week_label"] not in week_options:
        st.session_state["flt_week_label"] = default_week_label

    cat_options = ["Tất cả"] + categories
    if st.session_state["flt_category"] not in cat_options:
        st.session_state["flt_category"] = "Tất cả"

    selected_week: Optional[int] = None
    if st.session_state["flt_week_label"] != "Tất cả các kỳ":
        selected_week = int(st.session_state["flt_week_label"].replace("Tuần ", ""))

    effective_cat_path = st.session_state["flt_category"]
    pinned_product_key: Optional[str] = None
    pinned_product_meta: Optional[Dict[str, Any]] = None

    if show_top_filter_bar and weeks:
        with st.container(border=True):
            flt_hdr_html = (
                '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;padding-bottom:8px;border-bottom:1px solid #F2F4F7;">'
                '<div style="display:flex;align-items:center;gap:8px;">'
                '<span style="background:#EFF6FF;color:#0B74E5;font-size:11px;font-weight:700;padding:3px 9px;border-radius:12px;">Kênh: Tiki.vn</span>'
                '<span style="font-size:12px;color:#667085;">Bộ lọc phân cấp đa tầng: Ngành chính (26) → Ngành con → Nhánh → Ngách → Sản phẩm</span>'
                '</div>'
                '<span style="font-size:11.5px;color:#98A2B3;">Tự động áp dụng trên toàn bộ biểu đồ &amp; bảng xếp hạng</span>'
                '</div>'
            )
            st.markdown(flt_hdr_html, unsafe_allow_html=True)

            if show_keyword:
                c1, c2, c3, c4 = st.columns([1.2, 1.5, 1.6, 1.5])
            else:
                c1, c2, c4 = st.columns([1.3, 1.8, 2.0])
                c3 = None

            with c1:
                chosen_w = st.selectbox(
                    "Kỳ quan sát",
                    week_options,
                    index=week_options.index(st.session_state["flt_week_label"]),
                    format_func=lambda x: (
                        f"{x} (Kỳ W{int(x.split()[-1])-1} → W{x.split()[-1]})"
                        if x != "Tất cả các kỳ" and int(x.split()[-1]) > 1
                        else ("Toàn bộ các kỳ (W1 → W" + str(weeks[-1]) + ")" if x == "Tất cả các kỳ" else f"{x} (Kỳ gốc)")
                    ),
                )
                st.session_state["flt_week_label"] = chosen_w
                selected_week = None if chosen_w == "Tất cả các kỳ" else int(chosen_w.replace("Tuần ", ""))

            with c2:
                prev_l1 = st.session_state["flt_category"]
                chosen_cat = st.selectbox(
                    "Cấp 1: Ngành hàng chính (26 ngành)",
                    cat_options,
                    index=cat_options.index(st.session_state["flt_category"]),
                    format_func=lambda c: f"Tất cả ngành hàng chính ({len(categories)} ngành)" if c == "Tất cả" else c,
                )
                if chosen_cat != prev_l1:
                    st.session_state["flt_cat_l2"] = "Tất cả"
                    st.session_state["flt_cat_l3"] = "Tất cả"
                    st.session_state["flt_cat_l4"] = "Tất cả"
                    st.session_state["flt_cat_l5"] = "Tất cả"
                    st.session_state["flt_prod_pin"] = "Tất cả"
                st.session_state["flt_category"] = chosen_cat

            if c3 is not None:
                with c3:
                    kw = st.text_input(
                        "Từ khóa (tên sản phẩm / thương hiệu / gian hàng)",
                        value=st.session_state["flt_keyword"],
                        placeholder="Nhập từ khóa cần lọc...",
                    )
                    st.session_state["flt_keyword"] = kw

            with c4:
                st.markdown(
                    "<div style='font-size:12px;font-weight:600;color:#344054;margin-bottom:6px;'>Chuẩn hóa &amp; Kiểm soát dữ liệu</div>",
                    unsafe_allow_html=True,
                )
                chk1, chk2 = st.columns(2)
                with chk1:
                    excl = st.checkbox(
                        "Lọc SP bất thường",
                        value=st.session_state["flt_exclude_anomalies"],
                        help="Loại bỏ bản ghi có lượt bán âm hoặc nhảy giá sốc >150% khỏi thống kê tổng",
                    )
                    st.session_state["flt_exclude_anomalies"] = excl
                with chk2:
                    off = st.checkbox(
                        "Chỉ Official / Chính hãng",
                        value=st.session_state["flt_official_only"],
                        help="Chỉ phân tích gian hàng chính hãng (Tiki Trading & Official Stores)",
                    )
                    st.session_state["flt_official_only"] = off

            # ── Cascading Multi-Level Sub-Category Drill-down (L2 -> L3 -> L4 -> L5 -> Product) ──
            if st.session_state["flt_category"] != "Tất cả":
                effective_cat_path = st.session_state["flt_category"]
                l2_opts = cached_child_categories(effective_cat_path, 2)

                if l2_opts:
                    st.markdown(
                        '<div style="border-top:1px dashed #EAECF0;margin:8px 0 8px 0;padding-top:8px;font-size:11.5px;font-weight:600;color:#0B74E5;">Lọc sâu phân cấp Ngành hàng con → Nhánh con → Ngách → Sản phẩm cụ thể:</div>',
                        unsafe_allow_html=True,
                    )
                    dc1, dc2, dc3, dc4 = st.columns(4)

                    with dc1:
                        l2_all = ["Tất cả"] + l2_opts
                        if st.session_state["flt_cat_l2"] not in l2_all:
                            st.session_state["flt_cat_l2"] = "Tất cả"
                        prev_l2 = st.session_state["flt_cat_l2"]
                        sel_l2 = st.selectbox(
                            f"Cấp 2: Ngành con ({len(l2_opts)})",
                            l2_all,
                            index=l2_all.index(st.session_state["flt_cat_l2"]),
                            format_func=lambda v: f"Tất cả ngành con ({len(l2_opts)})" if v == "Tất cả" else v,
                        )
                        if sel_l2 != prev_l2:
                            st.session_state["flt_cat_l3"] = "Tất cả"
                            st.session_state["flt_cat_l4"] = "Tất cả"
                            st.session_state["flt_cat_l5"] = "Tất cả"
                            st.session_state["flt_prod_pin"] = "Tất cả"
                        st.session_state["flt_cat_l2"] = sel_l2

                    if st.session_state["flt_cat_l2"] != "Tất cả":
                        effective_cat_path = f"{effective_cat_path} > {st.session_state['flt_cat_l2']}"
                        l3_opts = cached_child_categories(effective_cat_path, 3)
                    else:
                        l3_opts = []

                    with dc2:
                        l3_all = ["Tất cả"] + l3_opts
                        if st.session_state["flt_cat_l3"] not in l3_all:
                            st.session_state["flt_cat_l3"] = "Tất cả"
                        prev_l3 = st.session_state["flt_cat_l3"]
                        sel_l3 = st.selectbox(
                            f"Cấp 3: Nhánh con ({len(l3_opts)})",
                            l3_all,
                            index=l3_all.index(st.session_state["flt_cat_l3"]),
                            disabled=(len(l3_opts) == 0),
                            format_func=lambda v: ("Chọn Cấp 2 trước" if not l3_opts else f"Tất cả nhánh ({len(l3_opts)})") if v == "Tất cả" else v,
                        )
                        if sel_l3 != prev_l3:
                            st.session_state["flt_cat_l4"] = "Tất cả"
                            st.session_state["flt_cat_l5"] = "Tất cả"
                            st.session_state["flt_prod_pin"] = "Tất cả"
                        st.session_state["flt_cat_l3"] = sel_l3

                    if st.session_state["flt_cat_l3"] != "Tất cả":
                        effective_cat_path = f"{effective_cat_path} > {st.session_state['flt_cat_l3']}"
                        l4_opts = cached_child_categories(effective_cat_path, 4)
                    else:
                        l4_opts = []

                    with dc3:
                        l4_all = ["Tất cả"] + l4_opts
                        if st.session_state["flt_cat_l4"] not in l4_all:
                            st.session_state["flt_cat_l4"] = "Tất cả"
                        prev_l4 = st.session_state["flt_cat_l4"]
                        sel_l4 = st.selectbox(
                            f"Cấp 4: Ngách chi tiết ({len(l4_opts)})",
                            l4_all,
                            index=l4_all.index(st.session_state["flt_cat_l4"]),
                            disabled=(len(l4_opts) == 0),
                            format_func=lambda v: ("Chọn Cấp 3 trước" if not l4_opts else f"Tất cả ngách ({len(l4_opts)})") if v == "Tất cả" else v,
                        )
                        if sel_l4 != prev_l4:
                            st.session_state["flt_cat_l5"] = "Tất cả"
                            st.session_state["flt_prod_pin"] = "Tất cả"
                        st.session_state["flt_cat_l4"] = sel_l4

                    if st.session_state["flt_cat_l4"] != "Tất cả":
                        effective_cat_path = f"{effective_cat_path} > {st.session_state['flt_cat_l4']}"
                        l5_opts = cached_child_categories(effective_cat_path, 5)
                    else:
                        l5_opts = []

                    with dc4:
                        if l5_opts:
                            l5_all = ["Tất cả"] + l5_opts
                            if st.session_state["flt_cat_l5"] not in l5_all:
                                st.session_state["flt_cat_l5"] = "Tất cả"
                            sel_l5 = st.selectbox(
                                f"Cấp 5+: Ngách sâu ({len(l5_opts)})",
                                l5_all,
                                index=l5_all.index(st.session_state["flt_cat_l5"]),
                                format_func=lambda v: f"Tất cả ngách sâu ({len(l5_opts)})" if v == "Tất cả" else v,
                            )
                            st.session_state["flt_cat_l5"] = sel_l5
                            if sel_l5 != "Tất cả":
                                effective_cat_path = f"{effective_cat_path} > {sel_l5}"

                        # Final leaf drill-down: directly pick an individual Product inside the current path!
                        prods_in_leaf = cached_products_in_path(effective_cat_path, selected_week, limit=60)
                        prod_map = {
                            f"{str(p['product_name'])[:54]} ({format_vn_compact(p['sold_count'])} đã bán)": p
                            for p in prods_in_leaf
                        }
                        prod_labels = ["Tất cả"] + list(prod_map.keys())
                        if st.session_state["flt_prod_pin"] not in prod_labels:
                            st.session_state["flt_prod_pin"] = "Tất cả"
                        sel_prod_lbl = st.selectbox(
                            f"Tới tận Sản phẩm ({len(prods_in_leaf)} SP tiêu biểu)",
                            prod_labels,
                            index=prod_labels.index(st.session_state["flt_prod_pin"]),
                            format_func=lambda v: f"Tất cả sản phẩm trong nhánh" if v == "Tất cả" else v,
                        )
                        st.session_state["flt_prod_pin"] = sel_prod_lbl
                        if sel_prod_lbl != "Tất cả" and sel_prod_lbl in prod_map:
                            pinned_product_meta = prod_map[sel_prod_lbl]
                            pinned_product_key = str(pinned_product_meta["product_key"])

                    # Live Breadcrumb Trail Bar
                    crumb_trail = "  ›  ".join(escape(seg.strip()) for seg in effective_cat_path.split(">"))
                    pin_txt = f"  ›  <b style='color:#D92D20;'>SP: {escape(str(pinned_product_meta['product_name'])[:65])}</b>" if pinned_product_meta else ""
                    st.markdown(
                        f'<div style="background:#F8FAFC;border:1px solid #EAECF0;border-radius:6px;padding:6px 11px;margin-top:6px;font-size:12px;color:#344054;">'
                        f'<b>Đường dẫn phân cấp đang lọc:</b> <span style="color:#0B74E5;font-weight:600;">{crumb_trail}</span>{pin_txt}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
    else:
        # Reconstruct effective_cat_path from session_state even if filter bar hidden
        if st.session_state["flt_category"] != "Tất cả":
            parts_ss = [st.session_state["flt_category"]]
            for lk in ["flt_cat_l2", "flt_cat_l3", "flt_cat_l4", "flt_cat_l5"]:
                if st.session_state.get(lk) and st.session_state[lk] != "Tất cả":
                    parts_ss.append(st.session_state[lk])
                else:
                    break
            effective_cat_path = " > ".join(parts_ss)

    return {
        "selected_week": selected_week,
        "selected_category": effective_cat_path,
        "selected_main_category": st.session_state["flt_category"],
        "selected_product_key": pinned_product_key,
        "official_only": st.session_state["flt_official_only"],
        "exclude_anomalies": st.session_state["flt_exclude_anomalies"],
        "search_keyword": st.session_state["flt_keyword"],
    }


def render_executive_insights(insights: List[str], title: str = "Tóm tắt Nhận định Quản trị Tự động") -> None:
    """Improvement #6: Renders plain-language, data-driven executive bullet takeaways at the top of a report."""
    clean_items = [i for i in insights if i and i.strip()]
    if not clean_items:
        return
    bullets_html = "".join(
        f'<li style="margin-bottom:4px;line-height:1.55;">{item}</li>' for item in clean_items
    )
    html = (
        f'<div style="background:linear-gradient(90deg,#EFF6FF 0%,#F8FAFC 100%);border:1px solid #B2DDFF;'
        f'border-left:4px solid #0B74E5;border-radius:10px;padding:13px 18px;margin-bottom:16px;">'
        f'<div style="font-size:12.5px;font-weight:800;color:#0B74E5;text-transform:uppercase;letter-spacing:0.4px;margin-bottom:6px;">'
        f'{escape(title)}</div>'
        f'<ul style="margin:0;padding-left:18px;font-size:13px;color:#101828;">{bullets_html}</ul>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_page_header(
    title: str,
    subtitle: Optional[str] = None,
    badge: Optional[str] = None,
    period_note: Optional[str] = None,
) -> None:
    """Renders a clean commercial BI page title header with zero CommonMark indentation bugs."""
    badge_html = (
        f'<span style="background:#EFF6FF;color:#0B74E5;font-size:11px;font-weight:700;'
        f'padding:3px 9px;border-radius:6px;margin-left:10px;vertical-align:middle;'
        f'letter-spacing:0.3px;">{escape(badge)}</span>'
        if badge
        else ""
    )
    period_html = (
        f'<div style="font-size:12px;font-weight:600;color:#F26522;margin-top:4px;">{escape(period_note)}</div>'
        if period_note
        else ""
    )
    sub_html = (
        f'<p style="font-size:13px;color:#475467;margin:5px 0 0 0;line-height:1.5;">{escape(subtitle)}</p>'
        if subtitle
        else ""
    )
    html = (
        f'<div style="margin-bottom:14px;">'
        f'<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;">'
        f'<div>'
        f'<h1 style="font-size:21px;font-weight:800;color:#101828;margin:0;display:inline-block;letter-spacing:-0.2px;">{escape(title)}</h1>'
        f'{badge_html}'
        f'{period_html}'
        f'{sub_html}'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_section_header(title: str, subtitle: str = "") -> None:
    """Renders a Metric-style section heading with a 4px coral-orange vertical accent bar."""
    sub_html = (
        f'<span style="font-size:12.5px;color:#667085;margin-left:10px;">{escape(subtitle)}</span>'
        if subtitle
        else ""
    )
    html = (
        f'<div style="display:flex;align-items:center;gap:10px;margin:20px 0 10px 0;">'
        f'<span style="width:4px;height:18px;background:#F26522;border-radius:2px;display:inline-block;"></span>'
        f'<div><span style="font-size:16px;font-weight:700;color:#101828;">{escape(title)}</span>{sub_html}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


_HINT_ICON_SVG = (
    '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="10"/>'
    '<path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>'
    '<line x1="12" y1="17" x2="12.01" y2="17"/>'
    '</svg>'
)


def render_card_header(
    title: str,
    subtitle: str = "",
    right_text: str = "",
    help_text: str = "",
) -> None:
    """Renders a chart/table card header with an interactive hover hint icon explaining the visual."""
    right_html = (
        f'<span style="font-size:11.5px;font-weight:600;color:#0B74E5;background:#EFF6FF;padding:3px 9px;border-radius:6px;white-space:nowrap;">{escape(right_text)}</span>'
        if right_text
        else ""
    )
    hint_html = ""
    if help_text:
        formatted_lines = "<br/>".join(escape(line.strip()) for line in help_text.strip().split("\n") if line.strip())
        plain_title_attr = escape(help_text.strip().replace("\n", " "))
        hint_html = (
            f'<span class="bi-hint-wrap" tabindex="0" aria-label="{plain_title_attr}">'
            f'{_HINT_ICON_SVG}'
            f'<span class="bi-hint-tooltip">'
            f'<span class="bi-hint-title">Ý nghĩa &amp; Cách đọc sơ đồ</span>'
            f'{formatted_lines}'
            f'</span>'
            f'</span>'
        )
    sub_html = (
        f'<div style="font-size:12.5px;color:#475467;margin-top:3px;line-height:1.45;">{escape(subtitle)}</div>'
        if subtitle
        else ""
    )
    html = (
        f'<div style="display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:10px;">'
        f'<div style="display:flex;align-items:flex-start;gap:9px;">'
        f'<span style="width:4px;height:18px;background:#FBD5C0;border-left:3px solid #F26522;border-radius:2px;margin-top:2px;display:inline-block;flex-shrink:0;"></span>'
        f'<div>'
        f'<div style="display:flex;align-items:center;flex-wrap:wrap;font-size:15.5px;font-weight:700;color:#101828;line-height:1.3;">'
        f'<span>{escape(title)}</span>{hint_html}'
        f'</div>'
        f'{sub_html}'
        f'</div>'
        f'</div>'
        f'{right_html}'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_concentration_footer(label: str, top_share_pct: float) -> None:
    """Renders Metric-style market share concentration line below a Donut chart."""
    top_s = max(0.0, min(100.0, float(top_share_pct)))
    rest_s = round(100.0 - top_s, 2)
    top_txt = f"{top_s:.2f}%".replace(".", ",")
    rest_txt = f"{rest_s:.2f}%".replace(".", ",")
    html = (
        f'<div style="font-size:12.5px;color:#475467;padding-top:8px;border-top:1px solid #F2F4F7;margin-top:6px;">'
        f'Tỷ trọng {escape(label)} chiếm <b style="color:#F26522;">{top_txt}</b> tổng thị trường đang lọc, phần còn lại chiếm <b>{rest_txt}</b>.'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_empty_state(message: str = "Không có dữ liệu phù hợp với điều kiện lọc hiện tại.") -> None:
    """Renders a clean, non-emoji SVG empty state box."""
    html = (
        f'<div style="text-align:center;padding:34px 20px;background:#F9FAFB;border:1px dashed #D0D5DD;border-radius:10px;margin:12px 0;">'
        f'<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#98A2B3" stroke-width="1.6" style="margin-bottom:8px;">'
        f'<rect x="3" y="3" width="18" height="18" rx="3"/><line x1="9" y1="9" x2="15" y2="9"/><line x1="9" y1="13" x2="13" y2="13"/>'
        f'</svg>'
        f'<div style="font-size:13.5px;font-weight:500;color:#667085;">{escape(message)}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _delta_badge_html(pct: Any) -> str:
    if pct is None or (isinstance(pct, float) and math.isnan(pct)):
        return '<span class="bi-delta-flat">—</span>'
    try:
        v = float(pct)
        txt = f"{abs(v):.0f}%" if abs(v) >= 10 else f"{abs(v):.1f}%".replace(".", ",")
        if v > 0.5:
            return f'<span class="bi-delta-up">&#9650; {txt}</span>'
        if v < -0.5:
            return f'<span class="bi-delta-down">&#9660; {txt}</span>'
        return '<span class="bi-delta-flat">~ 0%</span>'
    except Exception:
        return '<span class="bi-delta-flat">—</span>'


def render_product_table(
    df: pd.DataFrame,
    max_rows: int = 50,
    page_size: int = 10,
    key_prefix: str = "prod_tbl",
) -> None:
    """Renders a rich Metric-grade HTML product leaderboard with thumbnails, badges, deltas, pagination & CSV export."""
    if df is None or df.empty:
        render_empty_state("Không tìm thấy sản phẩm nào khớp với bộ lọc.")
        return

    work_df = df.head(max_rows).reset_index(drop=True)
    total_items = len(work_df)

    ctrl_l, ctrl_m, ctrl_r = st.columns([2.2, 1.2, 1.2])
    with ctrl_m:
        ps = st.selectbox(
            "Hiển thị",
            options=[10, 20, 50],
            index=0 if page_size <= 10 else (1 if page_size <= 20 else 2),
            format_func=lambda x: f"{x} sản phẩm / trang",
            key=f"{key_prefix}_ps",
            label_visibility="collapsed",
        )
    total_pages = max(1, math.ceil(total_items / ps))
    with ctrl_l:
        if total_pages > 1:
            page = st.number_input(
                f"Trang (1–{total_pages})",
                min_value=1,
                max_value=total_pages,
                value=1,
                step=1,
                key=f"{key_prefix}_pg",
                label_visibility="collapsed",
            )
        else:
            page = 1
        start_i = (page - 1) * ps
        end_i = min(total_items, start_i + ps)
        st.caption(f"Hiển thị **{start_i + 1}–{end_i}** trong tổng số **{total_items}** sản phẩm dẫn đầu")

    with ctrl_r:
        csv_bytes = work_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Tải về danh sách (CSV)",
            data=csv_bytes,
            file_name=f"tiki_top_products_{key_prefix}.csv",
            mime="text/csv",
            width="stretch",
            key=f"{key_prefix}_dl",
        )

    slice_df = work_df.iloc[start_i:end_i]

    rows_html: List[str] = []
    for _, row in slice_df.iterrows():
        name = escape(str(row.get("product_name") or "Sản phẩm chưa rõ tên"))
        url = str(row.get("product_url") or "")
        safe_url = escape(url) if url.startswith("http") else "#"
        img_raw = str(row.get("image_url") or "")
        safe_img = escape(img_raw) if img_raw.startswith("http") else _PLACEHOLDER_IMG_SVG

        is_off = bool(row.get("is_official_shop", False))
        off_badge = '<span class="bi-badge-official">Official</span>' if is_off else ""

        rating = float(row.get("rating_score") or 0.0)
        reviews = int(row.get("review_count") or 0) if pd.notna(row.get("review_count")) else 0
        sold_cum = format_vn_compact(row.get("sold_count"))
        shop_name = escape(str(row.get("shop_name") or "Gian hàng Tiki"))

        price_str = format_currency_vnd(row.get("current_price"))
        disc = row.get("discount_percent")
        disc_html = (
            f'<span style="font-size:11px;color:#D92D20;background:#FEF3F2;padding:1px 5px;border-radius:4px;margin-left:4px;font-weight:600;">-{int(round(float(disc)))}%</span>'
            if pd.notna(disc) and float(disc) > 0
            else ""
        )

        est_rev = row.get("estimated_revenue")
        if est_rev is None or (isinstance(est_rev, float) and math.isnan(est_rev)):
            est_rev = float(row.get("sales_delta") or 0) * float(row.get("current_price") or 0)
        rev_str = format_vn_compact(est_rev, is_currency=True)

        s_delta = format_vn_integer(row.get("sales_delta"))
        d_rate = row.get("daily_sales_rate")
        rate_str = f"{float(d_rate):.1f}/ngày" if pd.notna(d_rate) else ""

        growth_html = _delta_badge_html(row.get("sales_growth_pct"))

        cat = escape(str(row.get("category") or "—"))
        brand_val = str(row.get("brand") or "").strip()
        brand = escape(brand_val) if brand_val and brand_val.lower() not in ("nan", "none") else "—"

        rating_html = (
            f"{_STAR_SVG}<b>{rating:.1f}</b>/5 · {format_vn_integer(reviews)} đánh giá"
            if rating > 0
            else "Chưa có đánh giá"
        )

        rows_html.append(
            f"<tr>"
            f"<td style='min-width:300px;max-width:410px;'>"
            f"  <div style='display:flex;align-items:flex-start;gap:11px;'>"
            f"    <img src='{safe_img}' onerror=\"this.onerror=null;this.src='{_PLACEHOLDER_IMG_SVG}';\" "
            f"         style='width:46px;height:46px;min-width:46px;border-radius:6px;object-fit:cover;border:1px solid #EAECF0;background:#F9FAFB;'/>"
            f"    <div style='min-width:0;'>"
            f"      <div style='line-height:1.35;margin-bottom:3px;'>{off_badge}<a class='bi-prod-link' href='{safe_url}' target='_blank' rel='noopener'>{name}</a></div>"
            f"      <div style='font-size:11px;color:#667085;'>{rating_html}</div>"
            f"      <div style='font-size:11px;color:#0B74E5;margin-top:2px;font-weight:500;'>{shop_name}</div>"
            f"    </div>"
            f"  </div>"
            f"</td>"
            f"<td class='num' style='white-space:nowrap;'><div style='font-weight:700;color:#101828;'>{price_str}</div>{disc_html}</td>"
            f"<td class='num' style='white-space:nowrap;'><div style='font-weight:700;color:#101828;'>{rev_str}</div>{growth_html}</td>"
            f"<td class='num' style='white-space:nowrap;'><div style='font-weight:700;color:#101828;'>{s_delta}</div><span style='font-size:11px;color:#667085;'>{rate_str}</span></td>"
            f"<td class='num' style='white-space:nowrap;color:#344054;font-weight:600;'>{sold_cum}</td>"
            f"<td style='max-width:170px;'><div style='font-size:12px;color:#344054;font-weight:500;'>{cat}</div><div style='font-size:11px;color:#667085;'>TH: {brand}</div></td>"
            f"</tr>"
        )

    table_html = (
        "<div class='bi-table-wrap'>"
        "<table class='bi-table'>"
        "<thead><tr>"
        "<th>Sản phẩm</th>"
        "<th class='num'>Giá bán</th>"
        "<th class='num'>Doanh số trong kỳ</th>"
        "<th class='num'>Lượt bán trong kỳ</th>"
        "<th class='num'>Tổng đã bán</th>"
        "<th>Ngành hàng / Thương hiệu</th>"
        "</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        "</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def render_seller_leaderboard(df: pd.DataFrame, key_prefix: str = "seller_tbl") -> None:
    """Renders a Metric-style Shop leaderboard (strictly deduplicated seller followers/ratings)."""
    if df is None or df.empty:
        render_empty_state("Chưa có dữ liệu gian hàng cho kỳ quan sát này.")
        return

    top_l, top_r = st.columns([3, 1])
    with top_l:
        st.caption(f"Danh sách **{len(df)}** gian hàng dẫn đầu (Chỉ số người theo dõi và đánh giá đã được khử trùng lặp theo từng shop).")
    with top_r:
        st.download_button(
            "Tải về danh sách (CSV)",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name="tiki_top_sellers.csv",
            mime="text/csv",
            width="stretch",
            key=f"{key_prefix}_dl",
        )

    rows_html: List[str] = []
    for idx, row in df.reset_index(drop=True).iterrows():
        sname = str(row.get("shop_name") or "Gian hàng")
        initials = "".join([w[0].upper() for w in sname.split()[:2] if w]) or "TK"
        bg_c, fg_c = _AVATAR_COLORS[idx % len(_AVATAR_COLORS)]
        is_off = bool(row.get("is_official_shop", False))
        off_badge = '<span class="bi-badge-official">Official</span>' if is_off else ""

        s_rating = row.get("shop_rating")
        s_foll = row.get("shop_followers")
        meta_parts = []
        if pd.notna(s_rating) and float(s_rating) > 0:
            meta_parts.append(f"{float(s_rating):.2f}/5")
        if pd.notna(s_foll) and float(s_foll) > 0:
            meta_parts.append(f"{format_vn_compact(s_foll)} theo dõi")
        meta_txt = " · ".join(meta_parts) if meta_parts else "Gian hàng trên Tiki"

        active_p = int(row.get("active_products_count") or row.get("matched_products_count") or 0)
        rev_str = format_vn_compact(row.get("estimated_revenue"), is_currency=True)
        sales_str = format_vn_compact(row.get("total_sales_delta"))
        rev_delta = _delta_badge_html(row.get("revenue_growth_pct"))
        sales_delta_h = _delta_badge_html(row.get("sales_growth_pct"))
        top_brand = escape(str(row.get("top_brand") or "Đa thương hiệu"))
        avg_p = format_currency_vnd(row.get("avg_price"))

        rows_html.append(
            f"<tr>"
            f"<td style='min-width:240px;'>"
            f"  <div style='display:flex;align-items:center;gap:10px;'>"
            f"    <div style='width:38px;height:38px;min-width:38px;border-radius:8px;background:{bg_c};color:{fg_c};"
            f"                display:flex;align-items:center;justify-content:center;font-weight:800;font-size:12.5px;'>{escape(initials)}</div>"
            f"    <div>"
            f"      <div style='font-weight:600;color:#101828;'>{off_badge}{escape(sname)}</div>"
            f"      <div style='font-size:11px;color:#667085;margin-top:2px;'>{escape(meta_txt)}</div>"
            f"    </div>"
            f"  </div>"
            f"</td>"
            f"<td class='num' style='font-weight:600;'>{active_p}</td>"
            f"<td class='num'><div style='font-weight:700;color:#101828;'>{rev_str}</div>{rev_delta}</td>"
            f"<td class='num'><div style='font-weight:700;color:#101828;'>{sales_str}</div>{sales_delta_h}</td>"
            f"<td><span style='background:#F2F4F7;color:#344054;padding:3px 8px;border-radius:6px;font-size:11.5px;font-weight:500;'>{top_brand}</span></td>"
            f"<td class='num' style='font-weight:600;color:#344054;'>{avg_p}</td>"
            f"</tr>"
        )

    st.markdown(
        "<div class='bi-table-wrap'><table class='bi-table'>"
        "<thead><tr>"
        "<th>Tên gian hàng</th>"
        "<th class='num'>Số SP có lượt bán</th>"
        "<th class='num'>Doanh số trong kỳ</th>"
        "<th class='num'>Lượt bán trong kỳ</th>"
        "<th>Top Thương hiệu</th>"
        "<th class='num'>Giá trung bình</th>"
        f"</tr></thead><tbody>{''.join(rows_html)}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def render_brand_leaderboard(df: pd.DataFrame, key_prefix: str = "brand_tbl") -> None:
    """Renders a Metric-style Brand leaderboard."""
    if df is None or df.empty:
        render_empty_state("Chưa có dữ liệu thương hiệu cho kỳ quan sát này.")
        return

    top_l, top_r = st.columns([3, 1])
    with top_l:
        st.caption(f"Bảng xếp hạng **{len(df)}** thương hiệu dẫn đầu về quy mô tiêu thụ.")
    with top_r:
        st.download_button(
            "Tải về danh sách (CSV)",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name="tiki_top_brands.csv",
            mime="text/csv",
            width="stretch",
            key=f"{key_prefix}_dl",
        )

    rows_html: List[str] = []
    for _, row in df.reset_index(drop=True).iterrows():
        bname = escape(str(row.get("brand") or "—"))
        act_p = int(row.get("active_product_count") or row.get("product_count") or 0)
        shops = int(row.get("shop_count") or 1)
        rev_str = format_vn_compact(row.get("estimated_revenue"), is_currency=True)
        sales_str = format_vn_compact(row.get("total_sales_delta"))
        rev_delta = _delta_badge_html(row.get("revenue_growth_pct"))
        sales_delta_h = _delta_badge_html(row.get("sales_growth_pct"))
        avg_p = format_currency_vnd(row.get("avg_price"))
        share_r = float(row.get("revenue_share_pct") or 0.0)

        rows_html.append(
            f"<tr>"
            f"<td style='font-weight:700;color:#101828;'>{bname} <span style='font-weight:500;font-size:11px;color:#667085;'>({share_r:.1f}% thị phần)</span></td>"
            f"<td class='num' style='font-weight:600;'>{act_p}</td>"
            f"<td class='num'><div style='font-weight:700;color:#101828;'>{rev_str}</div>{rev_delta}</td>"
            f"<td class='num'><div style='font-weight:700;color:#101828;'>{sales_str}</div>{sales_delta_h}</td>"
            f"<td class='num' style='font-weight:600;'>{shops}</td>"
            f"<td class='num' style='font-weight:600;color:#344054;'>{avg_p}</td>"
            f"</tr>"
        )

    st.markdown(
        "<div class='bi-table-wrap'><table class='bi-table'>"
        "<thead><tr>"
        "<th>Tên Thương hiệu</th>"
        "<th class='num'>Số sản phẩm có lượt bán</th>"
        "<th class='num'>Doanh số trong kỳ</th>"
        "<th class='num'>Lượt bán trong kỳ</th>"
        "<th class='num'>Gian hàng phân phối</th>"
        "<th class='num'>Giá trung bình</th>"
        f"</tr></thead><tbody>{''.join(rows_html)}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Renders a clean enterprise/academic footer inspired by Metric.vn."""
    html = (
        '<div style="margin-top:36px;padding:22px 24px;background:#FFFFFF;border:1px solid #EAECF0;border-radius:12px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:20px;">'
        '<div style="max-width:460px;">'
        '<div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">'
        '<span style="width:10px;height:18px;background:#F26522;border-radius:2px;display:inline-block;"></span>'
        '<span style="font-size:16px;font-weight:800;color:#101828;">Tiki Intelligence</span>'
        '</div>'
        '<div style="font-size:12px;color:#667085;line-height:1.5;">'
        'Hệ thống tự động thu thập, chuẩn hóa 26 ngành hàng chính &amp; ngành hàng con và phân tích xu hướng tiêu dùng trên nền tảng thương mại điện tử Tiki.vn. '
        'Dữ liệu đối sánh đa kỳ (Product Matching) trên DuckDB OLAP &amp; Parquet.'
        '</div>'
        '</div>'
        '<div style="font-size:12px;color:#475467;line-height:1.7;">'
        '<div style="font-weight:700;color:#101828;text-transform:uppercase;font-size:11px;letter-spacing:0.5px;">Thông tin Đề tài Nghiên cứu</div>'
        '<div>Thực tập Tốt nghiệp ngành Hệ thống Thông tin — Đại học Thăng Long (2026)</div>'
        '<div>Sinh viên thực hiện: <b>Dương Hữu Hưng</b> (Mã SV: A48162)</div>'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)
