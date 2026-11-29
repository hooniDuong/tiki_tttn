"""Page 4: Pricing and Promotion Analytics — Price Elasticity & Discount Depth."""

from __future__ import annotations

import streamlit as st

from src.utils.formatters import format_vn_compact, format_vn_integer
from src.visualization.chart_factory import CORAL_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.kpi_cards import render_kpi_card
from src.visualization.ui_components import (
    get_analytics_service,
    render_card_header,
    render_empty_state,
    render_footer,
    render_page_header,
    render_sidebar_filters,
)

analytics_service = get_analytics_service()
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=True, show_keyword=False)

sel_week = filters.get("selected_week")
sel_cat = filters.get("selected_category")
off_only = filters.get("official_only", False)

render_page_header(
    title="Phân tích Mức giá & Chính sách Khuyến mại",
    subtitle="Đánh giá sức tiêu thụ theo 8 phân khúc giá thương mại điện tử, độ sâu chiết khấu và kiểm định tương quan thống kê",
    badge="Phân hệ 04",
)

df_tiers_8 = analytics_service.pricing.get_price_tiers_summary(
    week_number=sel_week, category=sel_cat, official_only=off_only, detailed_brackets=True
)

if df_tiers_8.empty:
    render_empty_state("Chưa có dữ liệu giá và sản lượng cho bộ lọc hiện tại.")
    st.stop()

# ── Top KPI Highlights ───────────────────────────────────────────────────────
best_rev_tier = df_tiers_8.sort_values("estimated_revenue", ascending=False).iloc[0]
best_vol_tier = df_tiers_8.sort_values("total_sales_delta", ascending=False).iloc[0]
discount_data = analytics_service.pricing.get_discount_impact_summary(
    week_number=sel_week, category=sel_cat, official_only=off_only
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Phân khúc dẫn đầu Doanh số",
        value=str(best_rev_tier["price_tier"]),
        subtext=f"Chiếm {best_rev_tier['revenue_share_pct']}% tổng doanh số",
        icon_type="revenue",
    )
with k2:
    render_kpi_card(
        title="Phân khúc dẫn đầu Lượt bán",
        value=str(best_vol_tier["price_tier"]),
        subtext=f"Chiếm {best_vol_tier['sales_share_pct']}% tổng sản lượng",
        icon_type="sales",
    )
with k3:
    render_kpi_card(
        title="Tương quan Giảm giá – Tốc độ bán",
        value=f"r = {discount_data['pearson_r']}",
        subtext=f"Spearman ρ = {discount_data['spearman_rho']} (p = {discount_data['p_value']})",
        icon_type="trend",
    )
with k4:
    render_kpi_card(
        title="Mẫu kiểm định hợp lệ",
        value=format_vn_compact(discount_data["sample_size"]),
        subtext="Sản phẩm có giá > 0 & phát sinh bán",
        icon_type="products",
    )

# ── Metric Mode Switcher ─────────────────────────────────────────────────────
p_mode = st.radio(
    "Chỉ tiêu hiển thị trên biểu đồ phân khúc giá",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)
is_rev = p_mode == "Doanh số ước tính"
m_col = "estimated_revenue" if is_rev else "total_sales_delta"

# ── Section 1: 8-Bracket Price Tier Column Chart & Product Count Donut ───────
c_col_chart, c_donut_chart = st.columns([3, 2])

with c_col_chart:
    with st.container(border=True):
        render_card_header(
            f"Phân bổ {p_mode} theo 8 khoảng mức giá",
            "Cấu trúc đóng góp thực tế của từng tầm giá trên Tiki",
            "8 phân khúc",
        )
        fig_vbar = ChartFactory.create_vertical_bar_chart(
            df_tiers_8,
            x_col="price_tier",
            y_col=m_col,
            x_label="Khoảng giá bán (VNĐ)",
            y_label="Doanh số (VNĐ)" if is_rev else "Lượt bán",
            height=360,
            bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR,
            is_currency=is_rev,
        )
        st.plotly_chart(fig_vbar, width="stretch")

with c_donut_chart:
    with st.container(border=True):
        render_card_header(
            "Cơ cấu nguồn cung sản phẩm",
            "Tỷ trọng số lượng mã sản phẩm niêm yết ở mỗi tầm giá",
            "Số lượng SP",
        )
        fig_donut = ChartFactory.create_donut_chart(
            df_tiers_8,
            names_col="price_tier",
            values_col="product_count",
            height=360,
        )
        st.plotly_chart(fig_donut, width="stretch")

with st.container(border=True):
    render_card_header("Bảng tổng hợp chi tiết theo 8 phân khúc giá", "Đầy đủ chỉ số doanh số, sản lượng, tỷ trọng, chiết khấu bình quân và điểm sao")
    st.dataframe(
        df_tiers_8,
        width="stretch",
        hide_index=True,
        column_config={
            "price_tier": st.column_config.TextColumn("Khoảng mức giá"),
            "product_count": st.column_config.NumberColumn("Số sản phẩm", format="%d"),
            "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính", format="%.0f ₫"),
            "revenue_share_pct": st.column_config.NumberColumn("Tỷ trọng DS (%)", format="%.1f%%"),
            "total_sales_delta": st.column_config.NumberColumn("Lượt bán tăng thêm", format="%d"),
            "sales_share_pct": st.column_config.NumberColumn("Tỷ trọng LB (%)", format="%.1f%%"),
            "avg_daily_rate": st.column_config.NumberColumn("Bán TB / ngày", format="%.2f"),
            "avg_discount": st.column_config.NumberColumn("Giảm giá TB (%)", format="%.1f%%"),
            "avg_rating": st.column_config.NumberColumn("Điểm sao TB", format="%.2f"),
        },
    )

# ── Section 2: Promotional Discount Depth Bands & Correlation ────────────────
df_disc_bands = analytics_service.pricing.get_discount_bands_summary(
    week_number=sel_week, category=sel_cat, official_only=off_only
)

c_d1, c_d2 = st.columns([1.4, 1])

with c_d1:
    with st.container(border=True):
        render_card_header(
            "Tác động của Độ sâu Chiết khấu (Discount Depth)",
            f"So sánh {p_mode.lower()} giữa 5 bậc giảm giá từ 0% đến trên 50%",
            "5 bậc khuyến mại",
        )
        if not df_disc_bands.empty:
            fig_db = ChartFactory.create_horizontal_bar_chart(
                df_disc_bands,
                x_col=m_col,
                y_col="discount_band",
                x_label="Doanh số (VNĐ)" if is_rev else "Lượt bán",
                height=310,
                bar_color=PRIMARY_COLOR,
                is_currency=is_rev,
            )
            st.plotly_chart(fig_db, width="stretch")

with c_d2:
    with st.container(border=True):
        render_card_header(
            "Kiểm định Tương quan Thống kê",
            "Đánh giá mối liên hệ giữa % giảm giá niêm yết và tốc độ bán hàng ngày",
            "SciPy Stats",
        )
        df_status = discount_data["summary_table"]
        if not df_status.empty:
            st.dataframe(
                df_status[["discount_status", "count", "avg_price", "avg_daily_rate", "avg_rating"]],
                width="stretch",
                hide_index=True,
                column_config={
                    "discount_status": st.column_config.TextColumn("Nhóm SP"),
                    "count": st.column_config.NumberColumn("Số SP", format="%d"),
                    "avg_price": st.column_config.NumberColumn("Giá TB", format="%.0f ₫"),
                    "avg_daily_rate": st.column_config.NumberColumn("Bán/ngày", format="%.2f"),
                    "avg_rating": st.column_config.NumberColumn("Sao TB", format="%.2f"),
                },
            )

        r_val = discount_data["pearson_r"]
        interp = (
            "Tương quan dương có ý nghĩa: mức giảm giá sâu hơn đi kèm tốc độ tiêu thụ cao hơn."
            if r_val > 0.1
            else (
                "Tương quan âm nhẹ: chiết khấu cao tập trung ở nhóm hàng xả tồn hoặc giá trị nhỏ."
                if r_val < -0.1
                else "Tương quan tuyến tính yếu: người tiêu dùng Tiki cân nhắc đồng thời thương hiệu, uy tín shop và review thay vì chỉ nhìn % giảm giá ảo."
            )
        )
        st.markdown(
            f"""
            <div style="background:#F8FAFC;border:1px solid #EAECF0;border-radius:8px;padding:12px;margin-top:8px;font-size:12.5px;color:#344054;line-height:1.55;">
                <div><b>Pearson r:</b> <code>{discount_data['pearson_r']}</code> &nbsp;|&nbsp; <b>Spearman ρ:</b> <code>{discount_data['spearman_rho']}</code> &nbsp;|&nbsp; <b>p-value:</b> <code>{discount_data['p_value']}</code></div>
                <div style="margin-top:6px;color:#475467;"><b>Nhận định:</b> {interp}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

render_footer()
