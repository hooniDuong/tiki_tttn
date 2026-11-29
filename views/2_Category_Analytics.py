"""Page 2: Category Analytics — Deep-Dive Across 26 Canonical Categories."""

from __future__ import annotations

import streamlit as st

from src.utils.formatters import format_currency_vnd, format_vn_compact
from src.visualization.cached_queries import (
    cached_category_growth_matrix,
    cached_category_price_dist,
    cached_category_summary,
    cached_top_products,
)
from src.visualization.chart_factory import CORAL_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.kpi_cards import render_kpi_card
from src.visualization.ui_components import (
    get_analytics_service,
    render_card_header,
    render_empty_state,
    render_footer,
    render_page_header,
    render_product_table,
    render_section_header,
    render_sidebar_filters,
)

analytics_service = get_analytics_service()
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=True, show_keyword=False)

sel_week = filters.get("selected_week")
sel_cat = filters.get("selected_category")
off_only = filters.get("official_only", False)
excl_anom = filters.get("exclude_anomalies", True)

render_page_header(
    title="Phân tích Chi tiết Ngành hàng",
    subtitle="Đối sánh quy mô doanh số, sản lượng tiêu thụ, hiệu suất trên mỗi sản phẩm và biến động đa kỳ giữa 26 ngành hàng",
    badge="Phân hệ 02",
)

df_cat = cached_category_summary(
    week_number=sel_week,
    official_only=off_only,
    exclude_anomalies=excl_anom,
)

if df_cat.empty:
    render_empty_state("Chưa có số liệu phân tích ngành hàng. Cần tối thiểu 2 kỳ dữ liệu để đối sánh.")
    st.stop()

# Methodological note callout (clean, zero emoji)
st.markdown(
    """
    <div style="background:#FFFAEB;border:1px solid #FEDF89;border-left:4px solid #F79009;border-radius:8px;padding:11px 16px;margin-bottom:16px;font-size:12.5px;color:#7A2E0E;">
        <b>Lưu ý phương pháp luận:</b> Quy mô mẫu thu thập giữa các ngành hàng có thể khác nhau theo độ rộng danh mục trên Tiki.
        Bên cạnh chỉ tiêu <b>Tổng doanh số / Tổng lượt bán</b>, hãy kết hợp chỉ tiêu <b>Lượt bán bình quân / Sản phẩm có lượt bán</b> để đánh giá chính xác sức hút thực tế.
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Top KPIs ─────────────────────────────────────────────────────────────────
top_vol_row = df_cat.sort_values("total_sales_delta", ascending=False).iloc[0]
top_rev_row = df_cat.sort_values("estimated_revenue", ascending=False).iloc[0]

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Ngành dẫn đầu Doanh số",
        value=str(top_rev_row["category"]),
        growth_pct=top_rev_row.get("revenue_growth_pct") if sel_week else None,
        subtext=f"Doanh số: {format_vn_compact(top_rev_row['estimated_revenue'], is_currency=True)}",
        icon_type="revenue",
    )
with k2:
    render_kpi_card(
        title="Ngành dẫn đầu Lượt bán",
        value=str(top_vol_row["category"]),
        growth_pct=top_vol_row.get("sales_growth_pct") if sel_week else None,
        subtext=f"Lượt bán: {format_vn_compact(top_vol_row['total_sales_delta'])} sp",
        icon_type="sales",
    )
with k3:
    render_kpi_card(
        title="Giá trung vị toàn thị trường",
        value=format_currency_vnd(df_cat["median_price"].median()),
        subtext="Trung vị của 26 ngành hàng",
        icon_type="products",
    )
with k4:
    render_kpi_card(
        title="Số ngành hàng ghi nhận",
        value=f"{len(df_cat)} ngành",
        subtext=f"Tốc độ bán cao nhất: {df_cat['avg_daily_sales_rate'].max():.1f} sp/ngày",
        icon_type="shops",
    )

# ── Metric Mode Switcher ─────────────────────────────────────────────────────
mode_choice = st.radio(
    "Chế độ xếp hạng ngành hàng",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)
is_rev = mode_choice == "Doanh số ước tính"
m_col = "estimated_revenue" if is_rev else "total_sales_delta"

# ── Row 1: Total Volume/Revenue vs Efficiency Per Product ────────────────────
c_left, c_right = st.columns(2)

with c_left:
    with st.container(border=True):
        render_card_header(
            f"Top 12 Ngành hàng theo {mode_choice}",
            "Xếp hạng quy mô tiêu thụ tuyệt đối trong kỳ",
            "Top 12",
        )
        ranked_df = df_cat.sort_values(by=m_col, ascending=False).head(12)
        fig_bar = ChartFactory.create_horizontal_bar_chart(
            ranked_df,
            x_col=m_col,
            y_col="category",
            x_label="Doanh số (VNĐ)" if is_rev else "Lượt bán tăng thêm",
            height=430,
            bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR,
            is_currency=is_rev,
        )
        st.plotly_chart(fig_bar, width="stretch")

with c_right:
    with st.container(border=True):
        render_card_header(
            "Hiệu suất tiêu thụ bình quân / Sản phẩm",
            "Số lượng bán tăng thêm trung bình trên mỗi sản phẩm có phát sinh giao dịch",
            "Lượt bán / SP",
        )
        sorted_eff = df_cat.sort_values(by="sales_per_product", ascending=False).head(12)
        fig_eff = ChartFactory.create_horizontal_bar_chart(
            sorted_eff,
            x_col="sales_per_product",
            y_col="category",
            x_label="Lượt bán bình quân / SP",
            height=430,
            bar_color=PRIMARY_COLOR,
            is_currency=False,
        )
        st.plotly_chart(fig_eff, width="stretch")

# ── Row 2: Price Dispersion Box Plot ─────────────────────────────────────────
with st.container(border=True):
    render_card_header(
        "Phân bố khoảng giá bán theo Ngành hàng (Box Plot)",
        "Biểu diễn trung vị, khoảng tứ phân vị (IQR: Q1–Q3) và độ phân tán mức giá của 10 ngành dẫn đầu (lọc phân vị 95% để khử nhiễu cực đại)",
        "Phân tán giá",
    )
    top10_cats = df_cat.sort_values(by=m_col, ascending=False).head(10)["category"].tolist()
    df_prices = cached_category_price_dist(
        week_number=sel_week, categories=tuple(top10_cats), official_only=off_only
    )
    if not df_prices.empty:
        p95 = df_prices["current_price"].quantile(0.95)
        filtered_prices = df_prices[df_prices["current_price"] <= p95]
        fig_box = ChartFactory.create_box_plot(
            filtered_prices,
            x_col="category",
            y_col="current_price",
            x_label="Ngành hàng",
            y_label="Giá bán hiện hành (VNĐ)",
            height=410,
        )
        st.plotly_chart(fig_box, width="stretch")
    else:
        render_empty_state("Chưa đủ dữ liệu giá sản phẩm.")

# ── Row 3: Multi-Period Growth Heatmap ───────────────────────────────────────
with st.container(border=True):
    render_card_header(
        f"Ma trận biến động 26 Ngành hàng đa kỳ ({mode_choice})",
        "Đối chiếu trực quan diễn biến tiêu thụ của toàn bộ ngành hàng qua từng cặp tuần liên tiếp",
        "Heatmap đa kỳ",
    )
    df_growth = cached_category_growth_matrix(
        official_only=off_only, exclude_anomalies=excl_anom
    )
    if not df_growth.empty:
        pivot_df = df_growth.pivot(index="category", columns="week_number", values=m_col).fillna(0)
        col_labels = [f"Tuần {int(c)-1} → {int(c)}" for c in pivot_df.columns]
        fig_heat = ChartFactory.create_heatmap(
            df=pivot_df,
            x_labels=col_labels,
            y_labels=pivot_df.index.tolist(),
            z_values=pivot_df.values,
            height=640,
            is_currency=is_rev,
        )
        st.plotly_chart(fig_heat, width="stretch")

# ── Row 4: Full Category Summary Table ───────────────────────────────────────
with st.container(border=True):
    hdr_l, hdr_r = st.columns([3.5, 1])
    with hdr_l:
        render_card_header(
            "Bảng tổng hợp chỉ số 26 Ngành hàng",
            "Bao gồm doanh số ước tính, tỷ trọng thị phần, tốc độ tăng trưởng kỳ trước và số bản ghi cảnh báo",
        )
    with hdr_r:
        st.download_button(
            "Tải bảng ngành hàng (CSV)",
            data=df_cat.to_csv(index=False).encode("utf-8-sig"),
            file_name="tiki_category_summary.csv",
            mime="text/csv",
            width="stretch",
        )

    st.dataframe(
        df_cat.sort_values(by=m_col, ascending=False),
        width="stretch",
        hide_index=True,
        column_config={
            "category": st.column_config.TextColumn("Ngành hàng", width="medium"),
            "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính (₫)", format="%.0f ₫"),
            "revenue_share_pct": st.column_config.NumberColumn("Thị phần DS (%)", format="%.2f%%"),
            "total_sales_delta": st.column_config.NumberColumn("Lượt bán trong kỳ", format="%d"),
            "sales_growth_pct": st.column_config.NumberColumn("Tăng trưởng LB (%)", format="%+.1f%%"),
            "valid_sales_products": st.column_config.NumberColumn("SP có lượt bán", format="%d"),
            "total_matched_products": st.column_config.NumberColumn("Tổng SP ghép", format="%d"),
            "sales_per_product": st.column_config.NumberColumn("Bán TB / SP", format="%.1f"),
            "avg_daily_sales_rate": st.column_config.NumberColumn("Tốc độ / ngày", format="%.2f"),
            "median_price": st.column_config.NumberColumn("Giá trung vị", format="%.0f ₫"),
            "avg_rating": st.column_config.NumberColumn("Điểm sao TB", format="%.2f"),
            "shop_count": st.column_config.NumberColumn("Số gian hàng", format="%d"),
            "anomaly_count": st.column_config.NumberColumn("Bất thường", format="%d"),
        },
    )

# ── Row 5: Drill-down Products if Category Selected ──────────────────────────
if sel_cat and sel_cat != "Tất cả":
    with st.container(border=True):
        render_card_header(
            f"Sản phẩm dẫn đầu ngành: {sel_cat}",
            "Danh sách sản phẩm đóng góp doanh số và sản lượng lớn nhất trong ngành đang lọc",
            "Top 20 SP",
        )
        df_cat_prods = cached_top_products(
            week_number=sel_week,
            category=sel_cat,
            top_n=20,
            exclude_anomalies=excl_anom,
            official_only=off_only,
            search_keyword="",
            sort_by=m_col,
        )
        render_product_table(df_cat_prods, max_rows=20, page_size=10, key_prefix="cat_drill_prods")

render_footer()
