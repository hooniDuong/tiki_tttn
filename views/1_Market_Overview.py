"""Page 1: Market Overview — Commercial E-Commerce Intelligence Report.

Modeled directly after Metric.vn Market Analysis Report:
- Top Filter Panel (Observation Period, Category, Keyword, Anomaly & Official Toggles)
- 4-Card Executive KPI Strip with WoW % Deltas
- Metric Mode Switcher: Doanh số ước tính (VNĐ) | Lượt bán
- Category Ranking Bar Card & 8-Bracket Price Tier Column Card
- Top 10 Brands Donut, Top 10 Sellers Donut, Official vs Standard Store Donut, Multi-week Trend
- Rich Product, Seller & Brand Leaderboards with Pagination & CSV Export
"""

from __future__ import annotations

import streamlit as st

from src.utils.formatters import format_vn_compact, format_vn_integer
from src.visualization.cached_queries import (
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

render_page_header(
    title="Báo cáo Phân tích Thị trường",
    subtitle="Tổng hợp quy mô doanh số ước tính, sản lượng tiêu thụ, cấu trúc mức giá và thị phần cạnh tranh trên Tiki",
    badge="Báo cáo Thị trường",
    period_note=period_sub,
)

# ── 1. Executive KPI Strip (4 Main Metric Cards) ─────────────────────────────
render_section_header("Tổng quan thị trường", f"Ngành hàng: {sel_cat}")

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        title="Doanh số ước tính (VNĐ)",
        value=format_vn_compact(kpis["estimated_revenue"], is_currency=True),
        growth_pct=kpis.get("revenue_growth_pct"),
        subtext="Tính trên lượt bán hợp lệ trong kỳ",
        icon_type="revenue",
    )
with c2:
    render_kpi_card(
        title="Lượt bán",
        value=format_vn_compact(kpis["total_sales_delta"]),
        growth_pct=kpis.get("sales_growth_pct"),
        subtext=f"Tốc độ TB: {kpis['avg_daily_sales_rate']:,.2f} sp/ngày",
        icon_type="sales",
    )
with c3:
    render_kpi_card(
        title="Sản phẩm có lượt bán",
        value=format_vn_compact(kpis["active_sales_products"]),
        growth_pct=kpis.get("active_products_growth_pct"),
        subtext=f"Tổng SP khảo sát: {format_vn_integer(kpis['unique_product_count'])}",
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

# ── Metric Mode Switcher (Doanh số | Lượt bán) ───────────────────────────────
sw_col1, sw_col2 = st.columns([2, 3])
with sw_col1:
    metric_mode = st.radio(
        "Phân tích thị trường theo chỉ tiêu",
        options=["Doanh số ước tính", "Lượt bán"],
        horizontal=True,
    )

is_rev_mode = metric_mode == "Doanh số ước tính"
metric_col = "estimated_revenue" if is_rev_mode else "total_sales_delta"
unit_label = "Doanh số (VNĐ)" if is_rev_mode else "Lượt bán (Sản phẩm)"
bar_palette_color = CORAL_COLOR if is_rev_mode else PRIMARY_COLOR

# ── 2. Category Breakdown Horizontal Bar Card ────────────────────────────────
with st.container(border=True):
    render_card_header(
        title="Ngành hàng",
        subtitle=unit_label,
        right_text="Top 12 ngành dẫn đầu",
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
            y_label="Ngành hàng",
            height=410,
            bar_color=bar_palette_color,
            is_currency=is_rev_mode,
        )
        st.plotly_chart(fig_cats, width="stretch")
    else:
        render_empty_state("Chưa có số liệu tiêu thụ theo ngành cho bộ lọc hiện tại.")

# ── 3. Price Brackets Vertical Bar Card (Metric 8-Tier Standard) ─────────────
with st.container(border=True):
    render_card_header(
        title="Mức giá",
        subtitle=f"{unit_label} phân bổ theo 8 phân khúc giá thương mại điện tử",
        right_text="Phân khúc giá",
    )
    df_price_tiers = cached_price_tiers(
        week_number=sel_week,
        category=sel_cat,
        official_only=off_only,
        detailed_brackets=True,
    )
    if not df_price_tiers.empty and df_price_tiers[metric_col].sum() > 0:
        fig_prices = ChartFactory.create_vertical_bar_chart(
            df_price_tiers,
            x_col="price_tier",
            y_col=metric_col,
            x_label="Khoảng giá bán (VNĐ)",
            y_label=unit_label,
            height=350,
            bar_color=bar_palette_color,
            is_currency=is_rev_mode,
        )
        st.plotly_chart(fig_prices, width="stretch")
    else:
        render_empty_state("Chưa có dữ liệu phân khúc mức giá.")

# ── 4. Top 10 Brands & Top 10 Sellers Donut Cards ────────────────────────────
d_col1, d_col2 = st.columns(2)

df_brands = cached_top_brands(
    week_number=sel_week,
    top_n=20,
    category=sel_cat,
    official_only=off_only,
    sort_by=metric_col,
)
df_sellers = cached_top_sellers(
    week_number=sel_week,
    top_n=20,
    category=sel_cat,
    official_only=off_only,
    sort_by=metric_col,
)

with d_col1:
    with st.container(border=True):
        render_card_header("Top 10 thương hiệu", unit_label, "Thị phần TH")
        top10_b = df_brands.head(10)
        if not top10_b.empty and top10_b[metric_col].sum() > 0:
            fig_b_donut = ChartFactory.create_donut_chart(
                top10_b,
                names_col="brand",
                values_col=metric_col,
                height=330,
            )
            st.plotly_chart(fig_b_donut, width="stretch")
            share_col = "revenue_share_pct" if is_rev_mode else "sales_share_pct"
            render_concentration_footer("Top 10 thương hiệu", float(top10_b[share_col].sum()))
        else:
            render_empty_state("Chưa đủ dữ liệu thương hiệu.")

with d_col2:
    with st.container(border=True):
        render_card_header("Top 10 gian hàng", unit_label, "Thị phần Shop")
        top10_s = df_sellers.head(10)
        if not top10_s.empty and top10_s[metric_col].sum() > 0:
            fig_s_donut = ChartFactory.create_donut_chart(
                top10_s,
                names_col="shop_name",
                values_col=metric_col,
                height=330,
            )
            st.plotly_chart(fig_s_donut, width="stretch")
            share_col = "revenue_share_pct" if is_rev_mode else "sales_share_pct"
            render_concentration_footer("Top 10 gian hàng", float(top10_s[share_col].sum()))
        else:
            render_empty_state("Chưa đủ dữ liệu gian hàng.")

# ── 5. Store Type Share & Multi-Week Trend ───────────────────────────────────
st_col1, st_col2 = st.columns(2)

with st_col1:
    with st.container(border=True):
        render_card_header("Kiểu gian hàng", f"Cơ cấu {unit_label.lower()} giữa Official và Gian hàng thường", "Loại hình")
        df_shop_type = cached_shop_type_share(
            week_number=sel_week,
            category=sel_cat,
            exclude_anomalies=excl_anom,
        )
        if not df_shop_type.empty and df_shop_type[metric_col].sum() > 0:
            fig_stype = ChartFactory.create_donut_chart(
                df_shop_type,
                names_col="shop_type",
                values_col=metric_col,
                height=320,
                colors=["#D92D20", "#C7D7FE"],
            )
            st.plotly_chart(fig_stype, width="stretch")
            tot_val = float(df_shop_type[metric_col].sum())
            off_rows = df_shop_type[df_shop_type["shop_type"] == "Gian hàng chính hãng"]
            off_pct = (float(off_rows[metric_col].sum()) / tot_val * 100.0) if (not off_rows.empty and tot_val > 0) else 0.0
            render_concentration_footer("Gian hàng chính hãng (Official)", off_pct)
        else:
            render_empty_state("Chưa có dữ liệu phân loại gian hàng.")

with st_col2:
    with st.container(border=True):
        render_card_header("Diễn biến qua các kỳ quan sát", f"Xu hướng {unit_label.lower()} từ Tuần 1 đến nay", "Đa kỳ")
        df_trend = cached_sales_trend(
            category=sel_cat, official_only=off_only, exclude_anomalies=excl_anom
        )
        if not df_trend.empty and len(df_trend) >= 2:
            fig_tr = ChartFactory.create_line_chart(
                df_trend,
                x_col="observation_interval",
                y_col=metric_col,
                x_label="Khoảng quan sát",
                y_label=unit_label,
                height=345,
                is_currency=is_rev_mode,
                color=bar_palette_color,
            )
            st.plotly_chart(fig_tr, width="stretch")
        else:
            render_empty_state("Cần tối thiểu 2 khoảng quan sát để vẽ đường xu hướng.")

# ── 6. Best-Selling Products Leaderboard ─────────────────────────────────────
with st.container(border=True):
    render_card_header(
        title="Sản phẩm bán chạy",
        subtitle=f"Xếp hạng theo {unit_label.lower()} kết hợp chỉ báo tăng trưởng kỳ trước",
        right_text="Top 50 SP",
    )
    df_top_prods = cached_top_products(
        week_number=sel_week,
        category=sel_cat,
        top_n=50,
        exclude_anomalies=excl_anom,
        official_only=off_only,
        search_keyword=kw,
        sort_by=metric_col,
    )
    render_product_table(df_top_prods, max_rows=50, page_size=10, key_prefix="mkt_prods")

# ── 7. Top Sellers & Top Brands Leaderboards ─────────────────────────────────
tab_shops, tab_brands_tbl = st.tabs(["Gian hàng có Sản phẩm bán chạy", "Top Thương hiệu"])

with tab_shops:
    with st.container(border=True):
        render_card_header(
            "Gian hàng có Sản phẩm bán chạy",
            "Xếp hạng nhà bán hàng (đã khử trùng lặp chỉ số người theo dõi và điểm đánh giá shop)",
            "Top 20 Gian hàng",
        )
        render_seller_leaderboard(df_sellers, key_prefix="mkt_sellers")

with tab_brands_tbl:
    with st.container(border=True):
        render_card_header(
            "Top Thương hiệu dẫn đầu",
            "Thống kê sản phẩm phát sinh lượt bán, doanh số ước tính, độ phủ gian hàng và giá trung bình",
            "Top 20 Thương hiệu",
        )
        render_brand_leaderboard(df_brands, key_prefix="mkt_brands")

render_footer()
