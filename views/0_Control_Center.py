"""Page 0: Control Center (Home Executive Summary, Auto-Insights, Excel Pack & Module Directory)."""

from __future__ import annotations

from html import escape

import streamlit as st

from config.settings import settings
from src.utils.formatters import format_vn_compact, format_vn_integer
from src.visualization.cached_queries import (
    cached_excel_pack,
    cached_market_kpis,
    cached_sales_trend,
)
from src.visualization.chart_factory import CORAL_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.kpi_cards import render_kpi_card
from src.visualization.ui_components import (
    get_analytics_service,
    render_card_header,
    render_empty_state,
    render_executive_insights,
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
    subtitle="Tổng hợp sức khỏe toàn sàn, lọc sâu đa tầng tới từng sản phẩm và xuất báo cáo quản trị định kỳ (di chuột vào biểu tượng ? cạnh tên sơ đồ để xem giải thích)",
    badge="Enterprise BI v3.0",
    period_note=period_info,
)

# ── System Sync & Executive Excel Export Bar (#10) ───────────────────────────
with st.container(border=True):
    bar_c1, bar_c2, bar_c3, bar_c4 = st.columns([2.0, 2.0, 1.25, 1.25])
    with bar_c1:
        conn_mode = (
            "Google Drive & Sheets API"
            if settings.has_google_credentials
            else "Local Storage — Đọc trực tiếp file .xlsx"
        )
        dot_color = "#12B76A" if settings.has_google_credentials else "#0B74E5"
        src_html = (
            f'<div style="font-size:12.5px;color:#344054;">'
            f'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:{dot_color};margin-right:6px;"></span>'
            f'<b>Nguồn:</b> {conn_mode}</div>'
            f'<div style="font-size:11.5px;color:#667085;margin-top:3px;">'
            f'Độ tin cậy bản ghi: <b>{kpis["validity_rate_pct"]}%</b> ({format_vn_integer(kpis["valid_records"])}/{format_vn_integer(kpis["total_records"])})</div>'
        )
        st.markdown(src_html, unsafe_allow_html=True)
    with bar_c2:
        wh_html = (
            f'<div style="font-size:12.5px;color:#344054;">'
            f'<b>Kho OLAP:</b> {kpis["total_periods"]} tuần · <b>{kpis["category_count"]} ngành chính</b> · <b>{kpis.get("sub_category_count", 0)} ngành con</b></div>'
            f'<div style="font-size:11.5px;color:#667085;margin-top:3px;">'
            f'<b>{format_vn_integer(kpis["unique_product_count"])}</b> SP · '
            f'<b>{format_vn_integer(kpis["brand_count"])}</b> thương hiệu · <b>{format_vn_integer(kpis["shop_count"])}</b> gian hàng</div>'
        )
        st.markdown(wh_html, unsafe_allow_html=True)
    with bar_c3:
        if kpis["total_records"] > 0:
            excel_bytes = cached_excel_pack(
                week_number=sel_week,
                category=sel_cat,
                official_only=off_only,
                exclude_anomalies=excl_anom,
            )
            st.download_button(
                "Xuất Báo cáo (.xlsx 6 Sheet)",
                data=excel_bytes,
                file_name=f"Bao_Cao_Quan_Tri_Tiki_W{sel_week or 'All'}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )
    with bar_c4:
        if st.button("Quét & Đồng bộ mới", type="primary", width="stretch"):
            from src.services.data_refresh import DataRefreshService

            with st.spinner("Đang quét nguồn dữ liệu và chạy pipeline chuẩn hóa..."):
                refresh_service = DataRefreshService(store=analytics_service.store)
                res = refresh_service.trigger_manual_refresh()
                if res.get("status") == "success":
                    st.cache_data.clear()
                    st.success(f"Đã đồng bộ {len(res.get('processed_weeks', []))} kỳ dữ liệu.")
                    st.rerun()
                elif res.get("status") == "empty":
                    st.info(res.get("message"))
                else:
                    st.error(f"Lỗi đồng bộ: {res.get('message')}")

if kpis["total_records"] == 0:
    render_empty_state("Kho dữ liệu DuckDB hiện đang trống. Nhấn 'Quét & Đồng bộ mới' để nạp dữ liệu.")
    st.stop()

# ── Executive Auto-Insights (#6, #1, #2, #8) ─────────────────────────────────
scope_txt = escape(sel_cat) if (sel_cat and sel_cat != "Tất cả") else "toàn sàn (26 ngành hàng chính)"
growth_note = (
    f"biến động <b>{kpis['revenue_growth_pct']:+.1f}%</b> so với kỳ liền trước"
    if kpis.get("revenue_growth_pct") is not None
    else "tổng hợp xuyên suốt các kỳ thu thập"
)
render_executive_insights(
    [
        f"<b>Quy mô doanh số ({kpis['period_label']}):</b> Phạm vi <b>{scope_txt}</b> đạt ước tính <b>{format_vn_compact(kpis['estimated_revenue'], is_currency=True)}</b> ({growth_note}), tính theo giá bình quân hai đầu kỳ (biên độ từ {format_vn_compact(kpis['revenue_min'], is_currency=True)} đến {format_vn_compact(kpis['revenue_max'], is_currency=True)}).",
        f"<b>Hiệu chỉnh sai số làm tròn 1k+/5k+:</b> Lượt bán ghi nhận trực tiếp đạt <b>{format_vn_integer(kpis['total_sales_delta'])}</b> sp; sau khi cộng bù lượng bán ẩn từ biến động nhận xét mới của nhóm Best-seller bị làm tròn <code>1k+</code>, sản lượng thực ước đạt <b>{format_vn_integer(kpis['adjusted_sales_delta'])}</b> sp (~{format_vn_compact(kpis['adjusted_revenue'], is_currency=True)}).",
        f"<b>Cảnh báo hiệu quả danh mục (Dead-Stock):</b> Có <b>{format_vn_integer(kpis['active_sales_products'])}</b> SP phát sinh đơn hàng, trong khi <b>{kpis['zero_sales_ratio_pct']}%</b> số mã theo dõi ({format_vn_integer(kpis['zero_sales_products'])} SP) không phát sinh thêm lượt mua nào trong kỳ.",
    ]
)

# ── Executive KPI Strip ──────────────────────────────────────────────────────
render_section_header("Chỉ số toàn cảnh thị trường", kpis.get("period_label", ""))

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Doanh số ước tính (Giá TB 2 đầu kỳ)",
        value=format_vn_compact(kpis["estimated_revenue"], is_currency=True),
        growth_pct=kpis.get("revenue_growth_pct"),
        subtext=f"Biên độ: {format_vn_compact(kpis['revenue_min'], is_currency=True)} – {format_vn_compact(kpis['revenue_max'], is_currency=True)}",
        icon_type="revenue",
    )
with k2:
    render_kpi_card(
        title="Lượt bán tăng thêm",
        value=format_vn_compact(kpis["total_sales_delta"]),
        growth_pct=kpis.get("sales_growth_pct"),
        subtext=f"Hiệu chỉnh 1k+: {format_vn_compact(kpis['adjusted_sales_delta'])} sp",
        icon_type="sales",
    )
with k3:
    render_kpi_card(
        title="Sản phẩm có lượt bán",
        value=format_vn_compact(kpis["active_sales_products"]),
        growth_pct=kpis.get("active_products_growth_pct"),
        subtext=f"Tỷ lệ 0 đơn (tồn đọng): {kpis['zero_sales_ratio_pct']}%",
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

# ── Executive Trend Charts (Strictly 1 Chart Per Row) ────────────────────────
render_section_header("Diễn biến sức mua qua các tuần", "Mỗi sơ đồ hiển thị độc lập trên một hàng để dễ quan sát")

df_trend = cached_sales_trend(
    category=sel_cat, official_only=off_only, exclude_anomalies=excl_anom
)
if not df_trend.empty and len(df_trend) >= 2:
    with st.container(border=True):
        render_card_header(
            title="Biểu đồ 1: Xu hướng Doanh số ước tính qua từng tuần (VNĐ)",
            subtitle="Tính theo công thức chuẩn: Lượt bán tăng thêm × Giá bán trung bình giữa đầu tuần và cuối tuần",
            right_text=f"{len(df_trend)} kỳ liên tiếp",
            help_text=(
                "• Ý nghĩa: Cho biết tổng doanh thu ước tính toàn thị trường (hoặc nhánh ngành đang chọn) tăng hay giảm qua từng tuần.\n"
                "• Cách đọc: Trục ngang là các cặp tuần (ví dụ W1->W2 là hàng bán được từ Tuần 1 sang Tuần 2); trục dọc là tổng tiền (tỷ/triệu VNĐ).\n"
                "• Ứng dụng: Nhận diện ngay tuần cao điểm mua sắm hoặc tuần sức mua chững lại để điều chỉnh ngân sách quảng cáo & tồn kho."
            ),
        )
        fig_rev = ChartFactory.create_line_chart(
            df_trend,
            x_col="observation_interval",
            y_col="estimated_revenue",
            x_label="Khoảng thời gian giữa 2 lần thu thập (Tuần trước → Tuần sau)",
            y_label="Doanh số ước tính (VNĐ)",
            height=340,
            is_currency=True,
            color=CORAL_COLOR,
        )
        st.plotly_chart(fig_rev, width="stretch")

    with st.container(border=True):
        render_card_header(
            title="Biểu đồ 2: Xu hướng Số lượng sản phẩm bán ra qua từng tuần",
            subtitle="Tổng số đơn vị hàng hóa người mua đã đặt thành công trong từng khoảng tuần (đã loại bỏ nhiễu âm)",
            right_text="Sản lượng tiêu thụ",
            help_text=(
                "• Ý nghĩa: Đo lường tổng số lượng món hàng thực tế bán thêm được giữa các tuần, không bị ảnh hưởng bởi giá đắt hay rẻ.\n"
                "• Cách đọc: Nếu đường Doanh số (Biểu đồ 1) tăng nhưng đường Lượt bán này đi ngang, nghĩa là khách đang mua hàng giá trị cao hơn.\n"
                "• Ứng dụng: Giúp bộ phận vận hành & kho vận ước tính khối lượng đơn hàng cần đóng gói theo từng giai đoạn."
            ),
        )
        fig_vol = ChartFactory.create_line_chart(
            df_trend,
            x_col="observation_interval",
            y_col="total_sales_delta",
            x_label="Khoảng thời gian giữa 2 lần thu thập (Tuần trước → Tuần sau)",
            y_label="Số lượng bán thêm (sản phẩm)",
            height=340,
            is_currency=False,
            color=PRIMARY_COLOR,
        )
        st.plotly_chart(fig_vol, width="stretch")

# ── 8 Analytical Modules Directory ───────────────────────────────────────────
render_section_header("Danh mục 8 Phân hệ Phân tích Chuyên sâu", "Chọn trực tiếp phân hệ bên dưới hoặc từ thanh điều hướng bên trái")

_MODULES = [
    ("01", "Báo cáo Thị trường Tổng quan", "Toàn cảnh doanh số bình quân 2 đầu kỳ, phân khúc giá, thị phần 3 tầng (1P Tiki Trading / 3P Official / Shop thường) và Top SP.", "views/1_Market_Overview.py"),
    ("02", "Ngành hàng, Cây Đa tầng & BCG", "Cây phân cấp Ngành chính → Con → Nhánh → Ngách → SP, Ma trận cơ hội BCG 4 góc phần tư và Cảnh báo tồn kho Dead-Stock.", "views/2_Category_Analytics.py"),
    ("03", "Sản phẩm, Vòng đời & Lịch sử Giá", "Bảng xếp hạng Hero SKU, theo dõi Sản phẩm mới chào sân vs Rời kệ/Đứt hàng và tra cứu đường cong lịch sử từng SP.", "views/3_Product_Analytics.py"),
    ("04", "Chiến lược Giá & Kiểm toán Giá Ảo", "Phân tích 8 dải mức giá, phát hiện Nâng giá gốc giảm giá ảo so với lịch sử bán và kiểm định hiệu quả khuyến mại thật.", "views/4_Pricing_Promotion.py"),
    ("05", "Đánh giá Sao & Nhận xét (Social Proof)", "Đo lường tác động của điểm xếp hạng sao và các cột mốc nhận xét (10, 50, 200+ review) đến tốc độ ra đơn hàng ngày.", "views/5_Rating_Review.py"),
    ("06", "Thương hiệu, HHI & Cảnh báo Phá giá", "Chỉ số độc quyền HHI / CR4, tách biệt Tiki Trading 1P vs 3P Mall và công cụ Bảo vệ giá tối thiểu (MAP Alert) cho nhãn hàng.", "views/6_Brand_Seller.py"),
    ("07", "Phân tích Nâng cao & Học máy (ML)", "Phân nhóm tự động K-Means, nhận diện sản phẩm đang bứt phá xu hướng và lọc dữ liệu bất thường bằng AI.", "views/7_Advanced_Analytics.py"),
    ("08", "Kiểm toán Chất lượng & Dữ liệu Nguồn", "Giám sát tỷ lệ bản ghi hợp lệ, tỷ lệ khuyết thiếu trường dữ liệu và độ phủ của 26 ngành hàng chính qua các tuần.", "views/8_Data_Quality.py"),
]

for row_items in (_MODULES[:4], _MODULES[4:]):
    cols = st.columns(4)
    for col, (code, m_title, m_desc, m_path) in zip(cols, row_items):
        with col:
            with st.container(border=True):
                card_mod_html = (
                    f'<div style="min-height:118px;">'
                    f'<div style="display:inline-block;background:#F2F4F7;color:#475467;font-size:10.5px;font-weight:700;padding:2px 8px;border-radius:4px;letter-spacing:0.5px;margin-bottom:8px;">PHÂN HỆ {code}</div>'
                    f'<div style="font-size:14px;font-weight:700;color:#101828;margin-bottom:6px;line-height:1.3;">{m_title}</div>'
                    f'<div style="font-size:12px;color:#667085;line-height:1.5;">{m_desc}</div>'
                    f'</div>'
                )
                st.markdown(card_mod_html, unsafe_allow_html=True)
                st.page_link(m_path, label=f"Mở phân hệ {code} →")

render_footer()
