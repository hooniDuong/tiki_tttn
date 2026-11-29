"""Page 0: Control Center (Home Executive Summary & Module Directory)."""

from __future__ import annotations

import streamlit as st

from config.settings import settings
from src.utils.formatters import format_vn_compact, format_vn_integer
from src.visualization.cached_queries import cached_market_kpis, cached_sales_trend
from src.visualization.chart_factory import CORAL_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.kpi_cards import render_kpi_card
from src.visualization.ui_components import (
    get_analytics_service,
    render_card_header,
    render_empty_state,
    render_footer,
    render_page_header,
    render_section_header,
    render_sidebar_filters,
)

analytics_service = get_analytics_service()
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=True, show_keyword=False)

sel_week = filters.get("selected_week")
sel_cat = filters.get("selected_category")
off_only = filters.get("official_only", False)
excl_anom = filters.get("exclude_anomalies", True)

kpis = cached_market_kpis(
    week_number=sel_week,
    category=sel_cat,
    official_only=off_only,
    exclude_anomalies=excl_anom,
    all_periods=(sel_week is None),
)

period_info = kpis.get("period_label", "")
if kpis.get("date_range_label"):
    period_info = f"{period_info} · Thu thập: {kpis['date_range_label']}"

render_page_header(
    title="Trung tâm Điều hành Phân tích Thị trường Tiki",
    subtitle="Hệ thống tự động thu thập, chuẩn hóa và phân tích xu hướng tiêu dùng thương mại điện tử đa kỳ quan sát",
    badge="Enterprise BI v2.0",
    period_note=period_info,
)

# ── System Sync & Operational Bar ────────────────────────────────────────────
with st.container(border=True):
    bar_c1, bar_c2, bar_c3 = st.columns([2.2, 2.2, 1.3])
    with bar_c1:
        conn_mode = (
            "Google Drive & Sheets API (Service Account)"
            if settings.has_google_credentials
            else "Chế độ Local Storage — Đọc trực tiếp các file xuất từ Google Sheets (.xlsx)"
        )
        dot_color = "#12B76A" if settings.has_google_credentials else "#0B74E5"
        st.markdown(
            f"""
            <div style="font-size:12.5px;color:#344054;">
                <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:{dot_color};margin-right:6px;"></span>
                <b>Nguồn dữ liệu:</b> {conn_mode}
            </div>
            <div style="font-size:11.5px;color:#667085;margin-top:3px;">
                Đồng bộ gần nhất: <b>{kpis['last_sync_time'][:19].replace('T', ' ')}</b> · Độ tin cậy bản ghi: <b>{kpis['validity_rate_pct']}%</b> ({format_vn_integer(kpis['valid_records'])}/{format_vn_integer(kpis['total_records'])})
            </div>
            """,
            unsafe_allow_html=True,
        )
    with bar_c2:
        st.markdown(
            f"""
            <div style="font-size:12.5px;color:#344054;">
                <b>Quy mô kho OLAP (DuckDB & Parquet):</b> {kpis['total_periods']} kỳ tuần · {kpis['category_count']} ngành hàng
            </div>
            <div style="font-size:11.5px;color:#667085;margin-top:3px;">
                Định danh duy nhất: <b>{format_vn_integer(kpis['unique_product_count'])}</b> sản phẩm · <b>{format_vn_integer(kpis['brand_count'])}</b> thương hiệu · <b>{format_vn_integer(kpis['shop_count'])}</b> gian hàng
            </div>
            """,
            unsafe_allow_html=True,
        )
    with bar_c3:
        if st.button("Quét & Đồng bộ tuần mới", type="primary", width="stretch"):
            from src.services.data_refresh import DataRefreshService

            with st.spinner("Đang quét nguồn dữ liệu và chạy pipeline chuẩn hóa..."):
                refresh_service = DataRefreshService(store=analytics_service.store)
                res = refresh_service.trigger_manual_refresh()
                if res.get("status") == "success":
                    st.cache_data.clear()
                    st.success(
                        f"Đã đồng bộ {len(res.get('processed_weeks', []))} kỳ dữ liệu trong {res.get('elapsed_seconds')}s."
                    )
                    st.rerun()
                elif res.get("status") == "empty":
                    st.info(res.get("message"))
                else:
                    st.error(f"Lỗi đồng bộ: {res.get('message')}")

if kpis["total_records"] == 0:
    render_empty_state("Kho dữ liệu DuckDB hiện đang trống. Nhấn 'Quét & Đồng bộ tuần mới' để nạp dữ liệu.")
    st.stop()

# ── Executive KPI Strip ──────────────────────────────────────────────────────
render_section_header("Chỉ số toàn cảnh thị trường", kpis.get("period_label", ""))

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Doanh số ước tính (VNĐ)",
        value=format_vn_compact(kpis["estimated_revenue"], is_currency=True),
        growth_pct=kpis.get("revenue_growth_pct"),
        subtext="Ước tính từ lượt bán tăng thêm × giá bán",
        icon_type="revenue",
    )
with k2:
    render_kpi_card(
        title="Lượt bán tăng thêm",
        value=format_vn_compact(kpis["total_sales_delta"]),
        growth_pct=kpis.get("sales_growth_pct"),
        subtext=f"Trung bình {kpis['avg_daily_sales_rate']:,.2f} sp/ngày",
        icon_type="sales",
    )
with k3:
    render_kpi_card(
        title="Sản phẩm có lượt bán",
        value=format_vn_compact(kpis["active_sales_products"]),
        growth_pct=kpis.get("active_products_growth_pct"),
        subtext=f"Trên {format_vn_integer(kpis['matched_products_count'])} SP ghép cặp thành công",
        icon_type="products",
    )
with k4:
    render_kpi_card(
        title="Gian hàng có lượt bán",
        value=format_vn_compact(kpis["active_sales_shops"]),
        growth_pct=kpis.get("active_shops_growth_pct"),
        subtext=f"Trên tổng số {format_vn_integer(kpis['shop_count'])} gian hàng khảo sát",
        icon_type="shops",
    )

# ── Quick Executive Trend Preview ────────────────────────────────────────────
df_trend = cached_sales_trend(
    category=sel_cat, official_only=off_only, exclude_anomalies=excl_anom
)
if not df_trend.empty and len(df_trend) >= 2:
    c_tr_left, c_tr_right = st.columns(2)
    with c_tr_left:
        with st.container(border=True):
            render_card_header(
                "Xu hướng Doanh số ước tính đa kỳ",
                "Biến động quy mô tiêu thụ (VNĐ) qua các khoảng quan sát liên tiếp",
                f"{len(df_trend)} khoảng quan sát",
            )
            fig_rev = ChartFactory.create_line_chart(
                df_trend,
                x_col="observation_interval",
                y_col="estimated_revenue",
                x_label="Khoảng quan sát",
                y_label="Doanh số ước tính (VNĐ)",
                height=290,
                is_currency=True,
                color=CORAL_COLOR,
            )
            st.plotly_chart(fig_rev, width="stretch")

    with c_tr_right:
        with st.container(border=True):
            render_card_header(
                "Xu hướng Lượt bán tăng thêm đa kỳ",
                "Tổng sản phẩm tiêu thụ tăng thêm (đã loại trừ nhiễu âm)",
                "Sản phẩm",
            )
            fig_vol = ChartFactory.create_line_chart(
                df_trend,
                x_col="observation_interval",
                y_col="total_sales_delta",
                x_label="Khoảng quan sát",
                y_label="Lượt bán (sản phẩm)",
                height=290,
                is_currency=False,
                color=PRIMARY_COLOR,
            )
            st.plotly_chart(fig_vol, width="stretch")

# ── 8 Analytical Modules Directory ───────────────────────────────────────────
render_section_header("Hệ thống 8 Phân hệ Phân tích Chuyên sâu", "Chọn trực tiếp phân hệ bên dưới hoặc từ thanh điều hướng bên trái")

_MODULES = [
    ("01", "Báo cáo Thị trường Tổng quan", "Toàn cảnh doanh số, lượt bán, phân khúc mức giá, thị phần Top thương hiệu, gian hàng và sản phẩm bán chạy.", "views/1_Market_Overview.py"),
    ("02", "Phân tích Chi tiết Ngành hàng", "Xếp hạng 26 ngành hàng chuẩn hóa, hiệu suất bình quân/SP, phân tán giá (Box Plot) và Heatmap tăng trưởng.", "views/2_Category_Analytics.py"),
    ("03", "Phân tích Sản phẩm & Lịch sử Giá", "Bảng xếp hạng sản phẩm chủ lực, phát hiện điều chỉnh giá mạnh và tra cứu đường cong lịch sử từng mã SP.", "views/3_Product_Analytics.py"),
    ("04", "Chiến lược Giá & Khuyến mại", "Phân tích 8 dải mức giá thương mại điện tử, độ sâu chiết khấu và kiểm định tương quan Pearson / Spearman.", "views/4_Pricing_Promotion.py"),
    ("05", "Đánh giá Sao & Nhận xét (Social Proof)", "Đo lường tác động của điểm xếp hạng sao và quy mô nhận xét tích lũy đến tốc độ tiêu thụ hàng ngày.", "views/5_Rating_Review.py"),
    ("06", "Thương hiệu & Hệ sinh thái Gian hàng", "Độ tập trung thị phần thương hiệu, bảng xếp hạng shop khử trùng lặp và đối sánh Official vs Gian hàng thường.", "views/6_Brand_Seller.py"),
    ("07", "Phân tích Nâng cao & Học máy (ML)", "Phân cụm K-Means 5 chiều + giảm chiều PCA, phân loại động lượng xu hướng đa kỳ và Isolation Forest.", "views/7_Advanced_Analytics.py"),
    ("08", "Kiểm toán Chất lượng & Dữ liệu Nguồn", "Giám sát tỷ lệ bản ghi hợp lệ, bản đồ nhiệt khuyết thiếu trường dữ liệu và quản trị lịch sử nạp tuần.", "views/8_Data_Quality.py"),
]

for row_items in (_MODULES[:4], _MODULES[4:]):
    cols = st.columns(4)
    for col, (code, m_title, m_desc, m_path) in zip(cols, row_items):
        with col:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="min-height:118px;">
                        <div style="display:inline-block;background:#F2F4F7;color:#475467;font-size:10.5px;font-weight:700;padding:2px 8px;border-radius:4px;letter-spacing:0.5px;margin-bottom:8px;">
                            PHÂN HỆ {code}
                        </div>
                        <div style="font-size:14px;font-weight:700;color:#101828;margin-bottom:6px;line-height:1.3;">{m_title}</div>
                        <div style="font-size:12px;color:#667085;line-height:1.5;">{m_desc}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.page_link(m_path, label=f"Mở phân hệ {code} →")

render_footer()
