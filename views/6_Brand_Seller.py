"""Page 6: Brand & Seller Analytics — Market Concentration & Merchant Ecosystem."""

from __future__ import annotations

import streamlit as st

from src.utils.formatters import format_vn_compact, format_vn_integer
from src.visualization.cached_queries import (
    cached_official_comparison,
    cached_top_brands,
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
    render_seller_leaderboard,
    render_sidebar_filters,
)

analytics_service = get_analytics_service()
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=True, show_keyword=False)

sel_week = filters.get("selected_week")
sel_cat = filters.get("selected_category")
off_only = filters.get("official_only", False)

render_page_header(
    title="Phân tích Thương hiệu & Hệ sinh thái Gian hàng",
    subtitle="Khảo sát mức độ tập trung thị phần thương hiệu, bảng xếp hạng gian hàng khử trùng lặp và hiệu quả Official Store",
    badge="Phân hệ 06",
)

# ── Metric Mode Switcher ──────────────────────────────────────────────────────
bs_mode = st.radio(
    "Chỉ tiêu xếp hạng thương hiệu và gian hàng",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)
is_rev = bs_mode == "Doanh số ước tính"
m_col = "estimated_revenue" if is_rev else "total_sales_delta"
unit_label = "Doanh số (VNĐ)" if is_rev else "Lượt bán"
share_col = "revenue_share_pct" if is_rev else "sales_share_pct"

df_brands = cached_top_brands(
    week_number=sel_week, top_n=25, category=sel_cat, official_only=off_only, sort_by=m_col
)
df_sellers = cached_top_sellers(
    week_number=sel_week, top_n=25, category=sel_cat, official_only=off_only, sort_by=m_col
)
df_comp = cached_official_comparison(
    week_number=sel_week, category=sel_cat
)

# ── Top KPI Strip ─────────────────────────────────────────────────────────────
top_b = df_brands.iloc[0] if not df_brands.empty else None
top_s = df_sellers.iloc[0] if not df_sellers.empty else None
top10_b_share = float(df_brands.head(10)[share_col].sum()) if not df_brands.empty else 0.0
top10_s_share = float(df_sellers.head(10)[share_col].sum()) if not df_sellers.empty else 0.0

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Thương hiệu dẫn đầu",
        value=str(top_b["brand"]) if top_b is not None else "N/A",
        growth_pct=top_b.get("revenue_growth_pct" if is_rev else "sales_growth_pct") if (top_b is not None and sel_week) else None,
        subtext=f"Chiếm {top_b[share_col]:.1f}% thị phần" if top_b is not None else "",
        icon_type="products",
    )
with k2:
    render_kpi_card(
        title="Mức độ tập trung Top 10 TH",
        value=f"{top10_b_share:.1f}%",
        subtext="Tỷ trọng trong tổng thị trường lọc",
        icon_type="trend",
    )
with k3:
    render_kpi_card(
        title="Gian hàng dẫn đầu",
        value=str(top_s["shop_name"])[:24] if top_s is not None else "N/A",
        growth_pct=top_s.get("revenue_growth_pct" if is_rev else "sales_growth_pct") if (top_s is not None and sel_week) else None,
        subtext=f"Chiếm {top_s[share_col]:.1f}% thị phần" if top_s is not None else "",
        icon_type="shops",
    )
with k4:
    render_kpi_card(
        title="Mức độ tập trung Top 10 Shop",
        value=f"{top10_s_share:.1f}%",
        subtext="Tỷ trọng 10 gian hàng lớn nhất",
        icon_type="revenue",
    )

tab_brands, tab_sellers, tab_official = st.tabs(
    ["Top Thương hiệu dẫn đầu", "Gian hàng có Sản phẩm bán chạy", "Đối sánh Official vs Gian hàng thường"]
)

# ── Tab 1: Brands ─────────────────────────────────────────────────────────────
with tab_brands:
    if df_brands.empty:
        render_empty_state("Chưa có dữ liệu thương hiệu cho kỳ quan sát này.")
    else:
        c_b1, c_b2 = st.columns([1.2, 1])
        with c_b1:
            with st.container(border=True):
                render_card_header(
                    f"Top 10 Thương hiệu theo {bs_mode}",
                    "Xếp hạng quy mô đóng góp thực tế",
                    "Top 10",
                )
                fig_b = ChartFactory.create_horizontal_bar_chart(
                    df_brands.head(10),
                    x_col=m_col,
                    y_col="brand",
                    x_label=unit_label,
                    height=370,
                    bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR,
                    is_currency=is_rev,
                )
                st.plotly_chart(fig_b, width="stretch")

        with c_b2:
            with st.container(border=True):
                render_card_header("Cơ cấu thị phần Top 10 Thương hiệu", unit_label, "Donut Share")
                fig_bd = ChartFactory.create_donut_chart(
                    df_brands.head(10),
                    names_col="brand",
                    values_col=m_col,
                    height=340,
                )
                st.plotly_chart(fig_bd, width="stretch")
                render_concentration_footer("Top 10 thương hiệu", top10_b_share)

        with st.container(border=True):
            render_card_header("Bảng xếp hạng 25 Thương hiệu hàng đầu", "Chỉ số doanh số, sản lượng, số gian hàng phân phối và giá trung bình")
            render_brand_leaderboard(df_brands, key_prefix="p6_brands")

# ── Tab 2: Sellers ────────────────────────────────────────────────────────────
with tab_sellers:
    if df_sellers.empty:
        render_empty_state("Chưa có dữ liệu gian hàng cho kỳ quan sát này.")
    else:
        c_s1, c_s2 = st.columns([1.2, 1])
        with c_s1:
            with st.container(border=True):
                render_card_header(
                    f"Top 10 Gian hàng theo {bs_mode}",
                    "Chỉ số của từng gian hàng duy nhất (đã khử trùng lặp)",
                    "Top 10",
                )
                fig_s = ChartFactory.create_horizontal_bar_chart(
                    df_sellers.head(10),
                    x_col=m_col,
                    y_col="shop_name",
                    x_label=unit_label,
                    height=370,
                    bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR,
                    is_currency=is_rev,
                )
                st.plotly_chart(fig_s, width="stretch")

        with c_s2:
            with st.container(border=True):
                render_card_header("Cơ cấu thị phần Top 10 Gian hàng", unit_label, "Donut Share")
                fig_sd = ChartFactory.create_donut_chart(
                    df_sellers.head(10),
                    names_col="shop_name",
                    values_col=m_col,
                    height=340,
                )
                st.plotly_chart(fig_sd, width="stretch")
                render_concentration_footer("Top 10 gian hàng", top10_s_share)

        with st.container(border=True):
            render_card_header("Bảng xếp hạng 25 Gian hàng nổi bật", "Tích hợp điểm đánh giá shop, người theo dõi khử trùng lặp và thương hiệu chủ lực")
            render_seller_leaderboard(df_sellers, key_prefix="p6_sellers")

# ── Tab 3: Official vs Standard Comparison ────────────────────────────────────
with tab_official:
    if df_comp.empty:
        render_empty_state("Chưa có số liệu so sánh loại hình gian hàng.")
    else:
        c_left, c_right = st.columns([1, 1.3])
        with c_left:
            with st.container(border=True):
                render_card_header("Tỷ trọng kiểu gian hàng", unit_label, "Official vs Thường")
                fig_c = ChartFactory.create_donut_chart(
                    df_comp,
                    names_col="shop_type",
                    values_col=m_col,
                    height=320,
                    colors=["#D92D20", "#C7D7FE"],
                )
                st.plotly_chart(fig_c, width="stretch")

        with c_right:
            col_a, col_b = st.columns(2)
            for _, row in df_comp.iterrows():
                stype = str(row["shop_type"])
                target_col = col_a if "Chính Hãng" in stype else col_b
                with target_col:
                    with st.container(border=True):
                        badge_bg = "#FEF3F2" if "Chính Hãng" in stype else "#F2F4F7"
                        badge_fg = "#D92D20" if "Chính Hãng" in stype else "#344054"
                        st.markdown(
                            f'<span style="background:{badge_bg};color:{badge_fg};font-size:11px;font-weight:700;padding:3px 9px;border-radius:6px;">{stype}</span>',
                            unsafe_allow_html=True,
                        )
                        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                        st.metric("Doanh số ước tính", format_vn_compact(row["estimated_revenue"], is_currency=True))
                        st.metric("Tổng lượt bán", format_vn_integer(row["total_sales_delta"]))
                        st.metric("Số gian hàng tham gia", f"{format_vn_integer(row['seller_count'])} shop")
                        st.metric("Doanh số TB / gian hàng", format_vn_compact(row["revenue_per_seller"], is_currency=True))
                        st.metric("Điểm shop TB", f"{row['avg_shop_rating'] or 0:.2f} ★")

        with st.container(border=True):
            render_card_header("Bảng đối sánh chi tiết Official Store và Gian hàng thường")
            st.dataframe(
                df_comp,
                width="stretch",
                hide_index=True,
                column_config={
                    "shop_type": st.column_config.TextColumn("Loại hình gian hàng"),
                    "seller_count": st.column_config.NumberColumn("Số gian hàng", format="%d"),
                    "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính (₫)", format="%.0f ₫"),
                    "total_sales_delta": st.column_config.NumberColumn("Tổng lượt bán", format="%d"),
                    "revenue_per_seller": st.column_config.NumberColumn("Doanh số TB / shop", format="%.0f ₫"),
                    "sales_per_seller": st.column_config.NumberColumn("Lượt bán TB / shop", format="%.1f"),
                    "avg_shop_rating": st.column_config.NumberColumn("Điểm shop TB", format="%.2f"),
                    "avg_followers": st.column_config.NumberColumn("Người theo dõi TB", format="%d"),
                },
            )

render_footer()
