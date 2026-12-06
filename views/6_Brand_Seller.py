"""Page 6: Brand & Seller Analytics — HHI Concentration, 1P/3P Ecosystem & Brand MAP Protection (#5, #7)."""

from __future__ import annotations

from html import escape

import streamlit as st

from src.utils.formatters import format_currency_vnd, format_vn_compact, format_vn_integer
from src.visualization.cached_queries import (
    cached_hhi_concentration,
    cached_official_comparison,
    cached_top_brands,
    cached_top_sellers,
)
from src.visualization.chart_factory import ACCENT_COLOR, CORAL_COLOR, PRIMARY_COLOR, ChartFactory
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
    render_seller_leaderboard,
    render_sidebar_filters,
)

analytics_service = get_analytics_service()
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=True, show_keyword=False)

sel_week = filters.get("selected_week")
sel_cat = filters.get("selected_category")
off_only = filters.get("official_only", False)

render_page_header(
    title="Thương hiệu, Chỉ số Độc quyền HHI & Bảo vệ Giá Nhãn hàng (MAP)",
    subtitle="Đo lường sức mạnh độc quyền thị trường (HHI & CR4), tách riêng Tiki Trading (1P) với 3P Official Mall và cảnh báo đại lý bán phá giá",
    badge="Phân hệ 06",
)

bs_mode = st.radio(
    "Chọn chỉ tiêu xếp hạng thương hiệu và gian hàng",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)
is_rev = bs_mode == "Doanh số ước tính"
m_col = "estimated_revenue" if is_rev else "total_sales_delta"
unit_label = "Doanh số ước tính (VNĐ)" if is_rev else "Lượt bán (Sản phẩm)"
share_col = "revenue_share_pct" if is_rev else "sales_share_pct"

df_brands = cached_top_brands(
    week_number=sel_week, top_n=25, category=sel_cat, official_only=off_only, sort_by=m_col
)
df_sellers = cached_top_sellers(
    week_number=sel_week, top_n=25, category=sel_cat, official_only=off_only, sort_by=m_col
)
df_comp = cached_official_comparison(week_number=sel_week, category=sel_cat)
hhi_data = cached_hhi_concentration(week_number=sel_week, category=sel_cat)

top_b = df_brands.iloc[0] if not df_brands.empty else None
top10_b_share = float(df_brands.head(10)[share_col].sum()) if not df_brands.empty else 0.0
top10_s_share = float(df_sellers.head(10)[share_col].sum()) if not df_sellers.empty else 0.0

render_executive_insights(
    [
        f"<b>Chỉ số độc quyền HHI (0–10.000):</b> Khu vực đang lọc đạt <b>HHI = {hhi_data['seller_hhi']:.0f}</b> — thuộc trạng thái <b>{escape(hhi_data['regime_label'])}</b>; Top 4 gian hàng lớn nhất (CR4) nắm giữ <b>{hhi_data['seller_cr4']}%</b> doanh số.",
        f"<b>Sức mạnh tự doanh Tiki Trading (1P):</b> Riêng gian hàng tự doanh <b>Tiki Trading</b> chiếm <b>{hhi_data['tiki_1p_share']}%</b> tổng doanh thu toàn phạm vi lọc.",
        f"<b>Thương hiệu dẫn dắt:</b> <b>{escape(str(top_b['brand'])) if top_b is not None else 'N/A'}</b> đứng số 1, cùng nhóm Top 10 thương hiệu chiếm <b>{top10_b_share:.1f}%</b> thị phần.",
    ]
)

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
        title="Chỉ số Tập trung HHI",
        value=f"{hhi_data['seller_hhi']:.0f} điểm",
        subtext=f"Top 4 shop (CR4) nắm {hhi_data['seller_cr4']}%",
        icon_type="trend",
    )
with k3:
    render_kpi_card(
        title="Thị phần Tiki Trading (1P)",
        value=f"{hhi_data['tiki_1p_share']}%",
        subtext="Tỷ trọng khối tự doanh của sàn",
        icon_type="shops",
    )
with k4:
    render_kpi_card(
        title="Tập trung Top 10 Thương hiệu",
        value=f"{top10_b_share:.1f}%",
        subtext="Tỷ trọng 10 hãng lớn nhất",
        icon_type="revenue",
    )

tab_brands, tab_sellers, tab_hhi_1p, tab_map = st.tabs(
    [
        "Top Thương hiệu",
        "Top Gian hàng",
        "Độc quyền HHI & Mô hình 1P vs 3P",
        "Bảo vệ Giá Thương hiệu (MAP Alert)",
    ]
)

# ── Tab 1: Brands ─────────────────────────────────────────────────────────────
with tab_brands:
    if df_brands.empty:
        render_empty_state("Chưa có dữ liệu thương hiệu cho kỳ quan sát này.")
    else:
        with st.container(border=True):
            render_card_header(
                title=f"Xếp hạng 10 Thương hiệu dẫn đầu theo {bs_mode}",
                subtitle="So sánh trực tiếp quy mô doanh thu hoặc sản lượng bán ra giữa 10 thương hiệu mạnh nhất",
                right_text="Top 10 Thương hiệu",
                help_text="Nhận diện đối thủ thương hiệu trực tiếp hoặc tìm nhãn hàng tiềm năng để hợp tác phân phối.",
            )
            fig_b = ChartFactory.create_horizontal_bar_chart(
                df_brands.head(10), x_col=m_col, y_col="brand",
                x_label=unit_label, y_label="Thương hiệu", height=390,
                bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR, is_currency=is_rev,
            )
            st.plotly_chart(fig_b, width="stretch")

        with st.container(border=True):
            render_card_header(
                title=f"Cơ cấu Thị phần nội bộ nhóm Top 10 Thương hiệu ({bs_mode})",
                subtitle="Tỷ lệ đóng góp của từng hãng lớn và mức độ thâu tóm thị trường của cả nhóm Top 10",
                right_text="Thị phần %",
                help_text="Xem xét trong nhóm dẫn đầu có 1 hãng độc tôn bỏ xa phần còn lại hay các hãng chia đều thị phần.",
            )
            fig_bd = ChartFactory.create_donut_chart(
                df_brands.head(10), names_col="brand", values_col=m_col, height=360, is_currency=is_rev
            )
            st.plotly_chart(fig_bd, width="stretch")
            render_concentration_footer("Top 10 thương hiệu", top10_b_share)

        with st.container(border=True):
            render_card_header(
                title="Bảng xếp hạng 25 Thương hiệu hàng đầu",
                subtitle="Đầy đủ doanh số, sản lượng, số gian hàng đang phân phối và mức giá trung bình của từng hãng",
            )
            render_brand_leaderboard(df_brands, key_prefix="p6_brands")

# ── Tab 2: Sellers ────────────────────────────────────────────────────────────
with tab_sellers:
    if df_sellers.empty:
        render_empty_state("Chưa có dữ liệu gian hàng cho kỳ quan sát này.")
    else:
        with st.container(border=True):
            render_card_header(
                title=f"Xếp hạng 10 Gian hàng (Shop) dẫn đầu theo {bs_mode}",
                subtitle="Tổng hợp doanh thu / lượt bán thực tế của từng nhà bán hàng duy nhất trên Tiki",
                right_text="Top 10 Gian hàng",
                help_text="Mỗi thanh đại diện cho 1 gian hàng độc lập (đã khử trùng lặp chỉ số shop).",
            )
            fig_s = ChartFactory.create_horizontal_bar_chart(
                df_sellers.head(10), x_col=m_col, y_col="shop_name",
                x_label=unit_label, y_label="Tên gian hàng", height=390,
                bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR, is_currency=is_rev,
            )
            st.plotly_chart(fig_s, width="stretch")

        with st.container(border=True):
            render_card_header(
                title=f"Cơ cấu Thị phần nhóm Top 10 Gian hàng ({bs_mode})",
                subtitle="Đo lường sức ảnh hưởng của các đại gian hàng (Tiki Trading / Mega Official) so với phần còn lại",
                right_text="Thị phần Shop %",
                help_text="Tránh đối đầu trực diện về giá với Tiki Trading ở những ngành họ nắm trên 60% thị phần.",
            )
            fig_sd = ChartFactory.create_donut_chart(
                df_sellers.head(10), names_col="shop_name", values_col=m_col, height=360, is_currency=is_rev
            )
            st.plotly_chart(fig_sd, width="stretch")
            render_concentration_footer("Top 10 gian hàng", top10_s_share)

        with st.container(border=True):
            render_card_header(
                title="Bảng xếp hạng 25 Gian hàng nổi bật",
                subtitle="Chỉ số người theo dõi và điểm uy tín shop đã được khử trùng lặp chính xác",
            )
            render_seller_leaderboard(df_sellers, key_prefix="p6_sellers")

# ── Tab 3: HHI & 3-Tier 1P/3P Ecosystem (#5) ──────────────────────────────────
with tab_hhi_1p:
    if not df_comp.empty:
        with st.container(border=True):
            render_card_header(
                title=f"So sánh 3 Tầng Sinh thái Nhà bán: Tiki Trading (1P) · Official 3P · Gian hàng thường ({bs_mode})",
                subtitle="Tách riêng doanh số tự doanh của sàn Tiki với các nhãn hàng chính hãng mở Mall và người bán lẻ",
                right_text="1P vs 3P Mall vs 3P Thường",
                help_text=(
                    "• Tiki Trading (1P): Hàng do chính Tiki nhập kho và tự bán.\n"
                    "• Official Store 3P: Gian hàng chính hãng của các thương hiệu / nhà phân phối độc quyền.\n"
                    "• Gian hàng thường: Các hộ kinh doanh và shop thương mại thông thường."
                ),
            )
            fig_c = ChartFactory.create_donut_chart(
                df_comp, names_col="shop_type", values_col=m_col, height=350,
                colors=["#D92D20", "#0B74E5", "#93C5FD"], is_currency=is_rev,
            )
            st.plotly_chart(fig_c, width="stretch")
            st.dataframe(df_comp, width="stretch", hide_index=True)

    cat_hhi_df = hhi_data.get("category_hhi_table")
    if cat_hhi_df is not None and not cat_hhi_df.empty:
        with st.container(border=True):
            render_card_header(
                title="Xếp hạng Mức độ Độc quyền Thị trường (Chỉ số HHI) của 26 Ngành hàng chính",
                subtitle="HHI dưới 1.500: Thị trường mở dễ gia nhập · 1.500–2.500: Tập trung vừa · Trên 2.500: Độc quyền nhóm cao",
                right_text="Chuẩn Kinh tế học HHI",
                help_text=(
                    "• Ý nghĩa: HHI (Herfindahl-Hirschman Index, thang 0–10.000) là chuẩn quốc tế đo mức độ độc quyền.\n"
                    "• Cách đọc: Thanh càng dài (trên 2.500 điểm) nghĩa là ngành đó bị 1–2 ông lớn (thường là Tiki Trading) thâu tóm gần hết doanh số; các ngành dưới 1.500 điểm ở phía dưới là vùng đất rộng mở cho nhà bán mới!"
                ),
            )
            fig_hhi = ChartFactory.create_horizontal_bar_chart(
                cat_hhi_df.head(16),
                x_col="seller_hhi",
                y_col="category",
                x_label="Điểm tập trung thị trường HHI (0 – 10.000)",
                y_label="Ngành hàng chính",
                height=460,
                bar_color=ACCENT_COLOR,
                is_currency=False,
            )
            st.plotly_chart(fig_hhi, width="stretch")
            st.dataframe(
                cat_hhi_df,
                width="stretch",
                hide_index=True,
                column_config={
                    "category": st.column_config.TextColumn("Ngành hàng chính"),
                    "active_shops": st.column_config.NumberColumn("Số shop có đơn", format="%d"),
                    "seller_hhi": st.column_config.NumberColumn("Chỉ số HHI", format="%.0f"),
                    "cr4_share_pct": st.column_config.NumberColumn("Thị phần Top 4 - CR4 (%)", format="%.1f%%"),
                    "tiki_1p_share_pct": st.column_config.NumberColumn("Tiki Trading 1P (%)", format="%.1f%%"),
                    "top_1_shop": st.column_config.TextColumn("Gian hàng số 1"),
                    "competition_regime": st.column_config.TextColumn("Đánh giá mức độ cạnh tranh", width="large"),
                },
            )

# ── Tab 4: Brand Protection & MAP Undercut Alert (#7) ─────────────────────────
with tab_map:
    with st.container(border=True):
        render_card_header(
            title="Công cụ Bảo vệ Giá Tối thiểu (MAP Alert) & Rà soát Đại lý Bán Phá Giá",
            subtitle="Dành cho Giám đốc Nhãn hàng: Chọn thương hiệu để phát hiện các shop không chính hãng đang bán thấp hơn mặt bằng giá Official",
            right_text="Brand Protection",
            help_text=(
                "• Ý nghĩa: Các thương hiệu lớn luôn cần kiểm soát Giá bán tối thiểu (MAP) để tránh việc hàng xách tay/trôi nổi phá nát mặt bằng giá đại lý chính thức.\n"
                "• Cách dùng: Chọn tên thương hiệu và ngưỡng % lệch giá cho phép; hệ thống sẽ đối chiếu các shop thường với giá chuẩn của Official Store trong cùng ngành con."
            ),
        )
        brand_candidates = df_brands["brand"].tolist() if not df_brands.empty else ["Samsung", "Elmich", "Deli", "Lock&Lock"]
        mc1, mc2 = st.columns([2, 2])
        with mc1:
            chosen_brand = st.selectbox("Chọn Thương hiệu cần kiểm soát giá", brand_candidates)
        with mc2:
            map_tol = st.slider("Ngưỡng cảnh báo bán thấp hơn giá chuẩn Official (%)", min_value=5, max_value=50, value=20, step=5)

        map_res = analytics_service.seller.get_brand_map_alerts(
            brand_name=chosen_brand, week_number=sel_week, min_undercut_pct=float(map_tol)
        )
        alerts_df = map_res["alerts"]
        st.caption(
            f"Thương hiệu **{chosen_brand}**: Tổng **{map_res['total_listings']}** bài đăng "
            f"(trong đó **{map_res.get('non_official_listings', 0)}** bài đăng từ shop ngoài Official · "
            f"Giá chuẩn trung vị: **{format_currency_vnd(map_res['official_median_price'])}**)."
        )
        if alerts_df.empty:
            st.success(f"Không phát hiện gian hàng ngoài luồng nào bán thấp hơn {map_tol}% so với mức chuẩn của thương hiệu {chosen_brand}.")
        else:
            st.dataframe(
                alerts_df[
                    [
                        "product_name", "sub_category", "shop_name", "benchmark_price",
                        "current_price", "undercut_pct", "sold_count", "product_url",
                    ]
                ],
                width="stretch",
                hide_index=True,
                column_config={
                    "product_name": st.column_config.TextColumn("Sản phẩm nghi vấn phá giá", width="large"),
                    "sub_category": st.column_config.TextColumn("Ngành con"),
                    "shop_name": st.column_config.TextColumn("Gian hàng ngoài Official"),
                    "benchmark_price": st.column_config.NumberColumn("Giá chuẩn nhánh", format="%.0f ₫"),
                    "current_price": st.column_config.NumberColumn("Giá đang rao bán", format="%.0f ₫"),
                    "undercut_pct": st.column_config.NumberColumn("Mức phá giá (%)", format="%.1f%%"),
                    "sold_count": st.column_config.NumberColumn("Đã bán", format="%d"),
                    "product_url": st.column_config.LinkColumn("Kiểm tra", display_text="Mở Tiki"),
                },
            )

render_footer()
