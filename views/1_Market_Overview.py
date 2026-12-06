"""Page 1: Market Overview — Commercial E-Commerce Intelligence Report."""

from __future__ import annotations

from html import escape

import streamlit as st

from src.utils.formatters import format_vn_compact, format_vn_integer
from src.visualization.cached_queries import (
    cached_excel_pack,
    cached_market_kpis,
    cached_price_tiers,
    cached_sales_trend,
    cached_shop_type_share,
    cached_top_brands,
    cached_top_categories,
    cached_top_products,
    cached_top_sellers,
)
from src.visualization.chart_factory import CORAL_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.kpi_cards import render_kpi_card
from src.visualization.ui_components import (
    get_analytics_service,
    render_brand_leaderboard,
    render_card_header,
    render_concentration_footer,
    render_empty_state,
    render_executive_insights,
    render_footer,
    render_page_header,
    render_product_table,
    render_section_header,
    render_seller_leaderboard,
    render_sidebar_filters,
)

analytics_service = get_analytics_service()
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=True, show_keyword=True)

sel_week = filters.get("selected_week")
sel_cat = filters.get("selected_category")
pin_prod = filters.get("selected_product_key")
off_only = filters.get("official_only", False)
excl_anom = filters.get("exclude_anomalies", True)
kw = filters.get("search_keyword", "")

kpis = cached_market_kpis(
    week_number=sel_week,
    category=sel_cat,
    official_only=off_only,
    exclude_anomalies=excl_anom,
    all_periods=(sel_week is None),
)

if kpis["total_records"] == 0:
    render_empty_state("Không có dữ liệu phù hợp với điều kiện lọc hiện tại.")
    st.stop()

period_sub = kpis.get("period_label", "")
if kpis.get("date_range_label"):
    period_sub = f"Từ {kpis['date_range_label']} · {period_sub}"

hdr_col, dl_col = st.columns([4, 1.3])
with hdr_col:
    render_page_header(
        title="Báo cáo Phân tích Thị trường Tổng quan",
        subtitle="Bức tranh toàn cảnh về doanh số (tính theo giá bình quân 2 đầu kỳ), tầm giá khách hàng ưa chuộng và cấu trúc thị phần 1P / 3P",
        badge="Phân hệ 01",
        period_note=period_sub,
    )
with dl_col:
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    excel_bytes = cached_excel_pack(
        week_number=sel_week, category=sel_cat, official_only=off_only, exclude_anomalies=excl_anom
    )
    st.download_button(
        "Xuất Báo cáo (.xlsx)",
        data=excel_bytes,
        file_name=f"Bao_Cao_Thi_Truong_Tiki_W{sel_week or 'All'}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )

# ── Executive Insights (#6) ──────────────────────────────────────────────────
df_price_tiers = cached_price_tiers(
    week_number=sel_week, category=sel_cat, official_only=off_only, detailed_brackets=True
)
df_shop_type = cached_shop_type_share(
    week_number=sel_week, category=sel_cat, exclude_anomalies=excl_anom
)
top_p_tier = (
    str(df_price_tiers.sort_values("estimated_revenue", ascending=False).iloc[0]["price_tier"])
    if not df_price_tiers.empty
    else "N/A"
)
t1p_pct = 0.0
if not df_shop_type.empty and df_shop_type["estimated_revenue"].sum() > 0:
    t1p_r = df_shop_type[df_shop_type["shop_type"].str.contains("Tiki Trading", case=False, na=False)]
    t1p_pct = round(float(t1p_r["estimated_revenue"].sum() / df_shop_type["estimated_revenue"].sum() * 100.0), 1)

render_executive_insights(
    [
        f"<b>Phạm vi đang phân tích:</b> <b>{escape(sel_cat)}</b> ghi nhận doanh số ước tính <b>{format_vn_compact(kpis['estimated_revenue'], is_currency=True)}</b> (hiệu chỉnh làm tròn 1k+: <b>{format_vn_compact(kpis['adjusted_revenue'], is_currency=True)}</b>).",
        f"<b>Phân khúc giá chủ lực &amp; Kênh tự doanh:</b> Khoảng giá tạo dòng tiền lớn nhất là <b>{escape(top_p_tier)}</b>; riêng khối tự doanh <b>Tiki Trading (1P)</b> nắm giữ <b>{t1p_pct}%</b> tổng doanh số.",
        f"<b>Hiệu suất chuyển đổi danh mục:</b> Có <b>{format_vn_integer(kpis['active_sales_products'])}/{format_vn_integer(kpis['matched_products_count'])}</b> sản phẩm phát sinh lượt mua (tỷ lệ tồn đọng 0 đơn: <b>{kpis['zero_sales_ratio_pct']}%</b>).",
    ]
)

# ── 1. Executive KPI Strip ───────────────────────────────────────────────────
render_section_header("Tổng quan quy mô thị trường", f"Phạm vi: {sel_cat}")

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        title="Doanh số ước tính (VNĐ)",
        value=format_vn_compact(kpis["estimated_revenue"], is_currency=True),
        growth_pct=kpis.get("revenue_growth_pct"),
        subtext=f"Biên độ: {format_vn_compact(kpis['revenue_min'], is_currency=True)} – {format_vn_compact(kpis['revenue_max'], is_currency=True)}",
        icon_type="revenue",
    )
with c2:
    render_kpi_card(
        title="Lượt bán tăng thêm",
        value=format_vn_compact(kpis["total_sales_delta"]),
        growth_pct=kpis.get("sales_growth_pct"),
        subtext=f"Hiệu chỉnh 1k+: {format_vn_compact(kpis['adjusted_sales_delta'])} sp",
        icon_type="sales",
    )
with c3:
    render_kpi_card(
        title="Sản phẩm có lượt bán",
        value=format_vn_compact(kpis["active_sales_products"]),
        growth_pct=kpis.get("active_products_growth_pct"),
        subtext=f"Tỷ lệ 0 đơn: {kpis['zero_sales_ratio_pct']}% ({format_vn_integer(kpis['zero_sales_products'])} SP)",
        icon_type="products",
    )
with c4:
    render_kpi_card(
        title="Gian hàng có lượt bán",
        value=format_vn_compact(kpis["active_sales_shops"]),
        growth_pct=kpis.get("active_shops_growth_pct"),
        subtext=f"Tổng gian hàng: {format_vn_integer(kpis['shop_count'])}",
        icon_type="shops",
    )

# ── Metric Mode Switcher ─────────────────────────────────────────────────────
metric_mode = st.radio(
    "Chọn góc nhìn phân tích cho toàn bộ biểu đồ bên dưới",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)

is_rev_mode = metric_mode == "Doanh số ước tính"
metric_col = "estimated_revenue" if is_rev_mode else "total_sales_delta"
unit_label = "Doanh số ước tính (VNĐ)" if is_rev_mode else "Lượt bán (Sản phẩm)"
bar_palette_color = CORAL_COLOR if is_rev_mode else PRIMARY_COLOR

# ── 2. Category Breakdown Horizontal Bar Card (Row 1) ────────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Xếp hạng 12 Ngành hàng chính dẫn đầu về {metric_mode}",
        subtitle="So sánh trực tiếp những nhóm ngành hàng lớn đang mang lại dòng tiền hoặc lượng đơn hàng cao nhất trên sàn",
        right_text="Top 12 / 26 ngành chính",
        help_text=(
            "• Ý nghĩa: Cho biết trong 26 ngành hàng chính trên Tiki, ngành nào đang thu hút người mua mạnh nhất.\n"
            "• Cách đọc: Thanh ngang càng dài thì doanh số (hoặc số sản phẩm bán ra) của ngành đó càng lớn.\n"
            "• Ứng dụng: Giúp nhà bán hàng và nhà đầu tư chọn đúng ngành hàng chủ lực có dung lượng thị trường lớn để kinh doanh."
        ),
    )
    df_top_cats = cached_top_categories(
        week_number=sel_week,
        top_n=12,
        official_only=off_only,
        exclude_anomalies=excl_anom,
        sort_by=metric_col,
    )
    if not df_top_cats.empty and df_top_cats[metric_col].sum() > 0:
        fig_cats = ChartFactory.create_horizontal_bar_chart(
            df_top_cats,
            x_col=metric_col,
            y_col="category",
            x_label=unit_label,
            y_label="Ngành hàng chính",
            height=430,
            bar_color=bar_palette_color,
            is_currency=is_rev_mode,
        )
        st.plotly_chart(fig_cats, width="stretch")
    else:
        render_empty_state("Chưa có số liệu tiêu thụ theo ngành cho bộ lọc hiện tại.")

# ── 3. Price Brackets Vertical Bar Card (Row 2) ──────────────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Sức mua khách hàng phân bổ theo 8 Khoảng mức giá ({metric_mode})",
        subtitle="Cho biết khách hàng Tiki sẵn sàng chi tiền nhiều nhất ở tầm giá nào (từ dưới 50.000₫ đến trên 5.000.000₫)",
        right_text="8 phân khúc giá",
        help_text=(
            "• Ý nghĩa: Chia toàn bộ sản phẩm thành 8 nấc giá từ bình dân đến cao cấp để tìm 'điểm rơi giá vàng' dễ bán nhất.\n"
            "• Cách đọc: Cột nào cao nhất thể hiện tầm giá đó đang tạo ra nhiều doanh thu hoặc nhiều đơn hàng nhất.\n"
            "• Ứng dụng: Định giá sản phẩm mới hoặc thiết kế combo nằm đúng vào khoảng giá mà khách hàng dễ xuống tiền nhất."
        ),
    )
    if not df_price_tiers.empty and df_price_tiers[metric_col].sum() > 0:
        fig_prices = ChartFactory.create_vertical_bar_chart(
            df_price_tiers,
            x_col="price_tier",
            y_col=metric_col,
            x_label="Khoảng giá bán sản phẩm (VNĐ)",
            y_label=unit_label,
            height=370,
            bar_color=bar_palette_color,
            is_currency=is_rev_mode,
        )
        st.plotly_chart(fig_prices, width="stretch")
    else:
        render_empty_state("Chưa có dữ liệu phân khúc mức giá.")

# ── 4. Top 10 Brands Donut Card (Row 3) ──────────────────────────────────────
df_brands = cached_top_brands(
    week_number=sel_week, top_n=20, category=sel_cat, official_only=off_only, sort_by=metric_col
)
df_sellers = cached_top_sellers(
    week_number=sel_week, top_n=20, category=sel_cat, official_only=off_only, sort_by=metric_col
)

with st.container(border=True):
    render_card_header(
        title=f"Cơ cấu Thị phần Top 10 Thương hiệu dẫn đầu ({metric_mode})",
        subtitle="Đánh giá mức độ thống trị của các thương hiệu lớn so với phần còn lại của thị trường",
        right_text="Thị phần Thương hiệu",
        help_text=(
            "• Ý nghĩa: Cho biết miếng bánh thị trường đang nằm trong tay vài thương hiệu lớn hay phân mảnh cho nhiều hãng nhỏ.\n"
            "• Cách đọc: Xem tỷ lệ % từng hãng ở bên phải và đọc dòng tổng kết bên dưới để biết Top 10 chiếm bao nhiêu % toàn ngành.\n"
            "• Ứng dụng: Nếu Top 10 chiếm trên 60%, thị trường có rào cản thương hiệu cao; nếu dưới 30%, thương hiệu mới rất dễ thâm nhập."
        ),
    )
    top10_b = df_brands.head(10)
    if not top10_b.empty and top10_b[metric_col].sum() > 0:
        fig_b_donut = ChartFactory.create_donut_chart(
            top10_b, names_col="brand", values_col=metric_col, height=360, is_currency=is_rev_mode
        )
        st.plotly_chart(fig_b_donut, width="stretch")
        share_col = "revenue_share_pct" if is_rev_mode else "sales_share_pct"
        render_concentration_footer("Top 10 thương hiệu", float(top10_b[share_col].sum()))
    else:
        render_empty_state("Chưa đủ dữ liệu thương hiệu.")

# ── 5. Top 10 Sellers Donut Card (Row 4) ─────────────────────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Cơ cấu Thị phần Top 10 Gian hàng (Shop) dẫn đầu ({metric_mode})",
        subtitle="So sánh sức bán của 10 nhà bán hàng lớn nhất (bao gồm Tiki Trading và các đại lý chính hãng)",
        right_text="Thị phần Gian hàng",
        help_text=(
            "• Ý nghĩa: Phản ánh mức độ tập trung doanh thu vào các đại lý / gian hàng đầu bảng trên Tiki.\n"
            "• Cách đọc: Quan sát tỷ trọng của từng gian hàng ở chú thích bên phải và tổng thị phần của cả 10 shop ở dòng tóm tắt phía dưới.\n"
            "• Ứng dụng: Nhận diện đối thủ phân phối trực tiếp lớn nhất trong nhánh ngành hàng bạn đang lọc."
        ),
    )
    top10_s = df_sellers.head(10)
    if not top10_s.empty and top10_s[metric_col].sum() > 0:
        fig_s_donut = ChartFactory.create_donut_chart(
            top10_s, names_col="shop_name", values_col=metric_col, height=360, is_currency=is_rev_mode
        )
        st.plotly_chart(fig_s_donut, width="stretch")
        share_col = "revenue_share_pct" if is_rev_mode else "sales_share_pct"
        render_concentration_footer("Top 10 gian hàng", float(top10_s[share_col].sum()))
    else:
        render_empty_state("Chưa đủ dữ liệu gian hàng.")

# ── 6. 3-Tier Store Share: 1P Tiki Trading vs 3P Official vs 3P Standard (#5) ──
with st.container(border=True):
    render_card_header(
        title=f"Cấu trúc 3 Tầng Kênh bán: Tiki Trading (1P) · Official 3P · Gian hàng thường ({metric_mode})",
        subtitle="Tách riêng sức bán khối Tự doanh của sàn (Tiki Trading) với khối Nhãn hàng chính hãng (3P Mall) và Shop bán lẻ thường",
        right_text="Mô hình 1P vs 3P",
        help_text=(
            "• Ý nghĩa: Tách bạch rõ Tiki tự nhập hàng về bán (1P - Tiki Trading) chiếm bao nhiêu % so với các thương hiệu mở Mall (3P Official) và người bán nhỏ lẻ.\n"
            "• Cách đọc: Ba mảng màu thể hiện 3 mô hình vận hành trên sàn.\n"
            "• Ứng dụng: Giúp doanh nghiệp biết mình đang cạnh tranh với người bán khác hay cạnh tranh trực tiếp với kho tự doanh Tiki Trading."
        ),
    )
    if not df_shop_type.empty and df_shop_type[metric_col].sum() > 0:
        fig_stype = ChartFactory.create_donut_chart(
            df_shop_type,
            names_col="shop_type",
            values_col=metric_col,
            height=340,
            colors=["#D92D20", "#0B74E5", "#93C5FD"],
            is_currency=is_rev_mode,
        )
        st.plotly_chart(fig_stype, width="stretch")
        tot_val = float(df_shop_type[metric_col].sum())
        off_all = df_shop_type[~df_shop_type["shop_type"].str.contains("Gian hàng thường", case=False, na=False)]
        off_pct = (float(off_all[metric_col].sum()) / tot_val * 100.0) if (not off_all.empty and tot_val > 0) else 0.0
        render_concentration_footer("tổng khối Chính hãng (Tiki Trading 1P + Official 3P)", off_pct)
    else:
        render_empty_state("Chưa có dữ liệu phân loại gian hàng.")

# ── 7. Multi-Week Trend Line Card (Row 6) ────────────────────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Diễn biến {metric_mode} qua từng kỳ quan sát liên tiếp",
        subtitle="Theo dõi đà tăng trưởng hoặc chững lại của nhánh ngành hàng đang lọc từ Tuần 1 đến nay",
        right_text="Xu hướng đa kỳ",
        help_text=(
            "• Ý nghĩa: Thể hiện quỹ đạo biến động sức mua của nhánh ngành hàng qua thời gian.\n"
            "• Cách đọc: Mỗi điểm trên đường biểu diễn giá trị của một cặp tuần; độ dốc đi lên biểu thị thị trường đang mở rộng.\n"
            "• Ứng dụng: Kiểm chứng xem sức cầu của ngách hàng là xu hướng tăng bền vững hay chỉ bùng lên ngắn hạn."
        ),
    )
    df_trend = cached_sales_trend(
        category=sel_cat, official_only=off_only, exclude_anomalies=excl_anom
    )
    if not df_trend.empty and len(df_trend) >= 2:
        fig_tr = ChartFactory.create_line_chart(
            df_trend,
            x_col="observation_interval",
            y_col=metric_col,
            x_label="Khoảng quan sát (Tuần trước → Tuần sau)",
            y_label=unit_label,
            height=350,
            is_currency=is_rev_mode,
            color=bar_palette_color,
        )
        st.plotly_chart(fig_tr, width="stretch")
    else:
        render_empty_state("Cần tối thiểu 2 khoảng quan sát để vẽ đường xu hướng.")

# ── 8. Best-Selling Products Leaderboard (Filtered down to exact Product if pinned!) ──
with st.container(border=True):
    render_card_header(
        title="Bảng xếp hạng Sản phẩm bán chạy trong phạm vi đang lọc",
        subtitle=f"Xếp hạng theo {unit_label.lower()} (tự động lọc theo cây ngành con hoặc sản phẩm bạn chọn trên thanh công cụ)",
        right_text="Sản phẩm dẫn đầu",
        help_text="Danh sách các sản phẩm cụ thể trong nhánh ngành con đang chọn. Bấm vào tên sản phẩm để mở trang gốc trên Tiki.vn.",
    )
    df_top_prods = cached_top_products(
        week_number=sel_week,
        category=sel_cat,
        top_n=50,
        exclude_anomalies=excl_anom,
        official_only=off_only,
        search_keyword=kw,
        sort_by=metric_col,
        product_key_filter=pin_prod,
    )
    render_product_table(df_top_prods, max_rows=50, page_size=10, key_prefix="mkt_prods")

# ── 9. Top Sellers & Top Brands Leaderboards ─────────────────────────────────
tab_shops, tab_brands_tbl = st.tabs(["Gian hàng dẫn đầu doanh số", "Thương hiệu dẫn đầu doanh số"])

with tab_shops:
    with st.container(border=True):
        render_card_header(
            title="Bảng xếp hạng Gian hàng có Sản phẩm bán chạy",
            subtitle="Chỉ số người theo dõi và điểm đánh giá shop đã được khử trùng lặp chính xác theo từng nhà bán",
            right_text="Top 20 Gian hàng",
        )
        render_seller_leaderboard(df_sellers, key_prefix="mkt_sellers")

with tab_brands_tbl:
    with st.container(border=True):
        render_card_header(
            title="Bảng xếp hạng Thương hiệu dẫn đầu",
            subtitle="Thống kê số mã hàng có đơn, doanh số ước tính, độ phủ gian hàng phân phối và mức giá trung bình",
            right_text="Top 20 Thương hiệu",
        )
        render_brand_leaderboard(df_brands, key_prefix="mkt_brands")

render_footer()
