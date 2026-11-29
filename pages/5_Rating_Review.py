"""Page 5: Rating & Review Analytics — Social Proof & Consumer Velocity."""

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
    title="Phân tích Đánh giá & Nhận xét (Social Proof)",
    subtitle="Đo lường tác động của điểm xếp hạng sao và quy mô nhận xét tích lũy tới tốc độ tiêu thụ hàng ngày",
    badge="Phân hệ 05",
)

df_brackets = analytics_service.rating.get_rating_brackets_summary(
    week_number=sel_week,
    category=sel_cat,
    official_only=off_only,
)

if df_brackets.empty:
    render_empty_state("Chưa có dữ liệu đánh giá và tiêu thụ cho bộ lọc hiện tại.")
    st.stop()

df_review_tiers = analytics_service.rating.get_review_volume_tiers(
    week_number=sel_week,
    category=sel_cat,
    official_only=off_only,
)

corr_stats = analytics_service.rating.get_rating_correlation_stats(
    week_number=sel_week,
    category=sel_cat,
    official_only=off_only,
)

# ── Top KPI Strip ─────────────────────────────────────────────────────────────
top_r_row = df_brackets.sort_values("total_sales_delta", ascending=False).iloc[0]
k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Nhóm sao dẫn đầu Lượt bán",
        value=str(top_r_row["rating_bracket"]),
        subtext=f"Đạt {format_vn_compact(top_r_row['total_sales_delta'])} lượt bán",
        icon_type="sales",
    )
with k2:
    render_kpi_card(
        title="Doanh số nhóm dẫn đầu",
        value=format_vn_compact(top_r_row["estimated_revenue"], is_currency=True),
        subtext=f"Trên {format_vn_integer(top_r_row['product_count'])} sản phẩm",
        icon_type="revenue",
    )
with k3:
    if corr_stats.get("is_sufficient"):
        render_kpi_card(
            title="Spearman ρ (Số Review – Bán/ngày)",
            value=f"ρ = {corr_stats['review_spearman_rho']}",
            subtext=f"Pearson r = {corr_stats['review_pearson_r']}",
            icon_type="trend",
        )
    else:
        render_kpi_card(
            title="Spearman ρ (Số Review – Bán/ngày)",
            value="N/A",
            subtext="Cần tối thiểu 30 mẫu hợp lệ",
            icon_type="trend",
        )
with k4:
    if corr_stats.get("is_sufficient"):
        render_kpi_card(
            title="Pearson r (Điểm Sao – Bán/ngày)",
            value=f"r = {corr_stats['rating_pearson_r']}",
            subtext=f"Mẫu kiểm định: {format_vn_integer(corr_stats['sample_size'])} SP",
            icon_type="quality",
        )
    else:
        render_kpi_card(
            title="Mẫu kiểm định hợp lệ",
            value=format_vn_integer(corr_stats.get("sample_size", 0)),
            subtext="Chưa đủ ngưỡng N >= 30",
            icon_type="quality",
        )

# ── Metric Mode Switcher ──────────────────────────────────────────────────────
r_mode = st.radio(
    "Chỉ tiêu đánh giá hiệu quả Social Proof",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)
is_rev = r_mode == "Doanh số ước tính"
m_col = "estimated_revenue" if is_rev else "total_sales_delta"
unit_label = "Doanh số (VNĐ)" if is_rev else "Lượt bán"

# ── Section 1: Rating Brackets ────────────────────────────────────────────────
c_bar_r, c_table_r = st.columns([1.25, 1])

with c_bar_r:
    with st.container(border=True):
        render_card_header(
            f"Phân bổ {r_mode} theo Điểm đánh giá sao",
            "Đối chiếu quy mô tiêu thụ giữa 5 phân nhóm điểm sao",
            "5 nhóm sao",
        )
        fig_brackets = ChartFactory.create_horizontal_bar_chart(
            df_brackets,
            x_col=m_col,
            y_col="rating_bracket",
            x_label=unit_label,
            height=340,
            bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR,
            is_currency=is_rev,
        )
        st.plotly_chart(fig_brackets, width="stretch")

with c_table_r:
    with st.container(border=True):
        render_card_header("Bảng chỉ số theo nhóm điểm sao", "Tốc độ bán và mật độ review trung bình")
        st.dataframe(
            df_brackets,
            width="stretch",
            hide_index=True,
            column_config={
                "rating_bracket": st.column_config.TextColumn("Nhóm điểm sao"),
                "product_count": st.column_config.NumberColumn("Số SP", format="%d"),
                "estimated_revenue": st.column_config.NumberColumn("Doanh số (₫)", format="%.0f ₫"),
                "total_sales_delta": st.column_config.NumberColumn("Lượt bán", format="%d"),
                "avg_daily_rate": st.column_config.NumberColumn("Bán/ngày", format="%.2f"),
                "avg_reviews": st.column_config.NumberColumn("Review TB", format="%d"),
            },
        )

# ── Section 2: Review Volume Tiers & Scatter Plot ─────────────────────────────
c_rev_t, c_scatter = st.columns([1, 1.3])

with c_rev_t:
    with st.container(border=True):
        render_card_header(
            "Tác động của Quy mô Nhận xét tích lũy",
            "Phân tầng theo số lượng review đã nhận của sản phẩm",
            "5 tầng Review",
        )
        if not df_review_tiers.empty:
            fig_rt = ChartFactory.create_vertical_bar_chart(
                df_review_tiers,
                x_col="review_tier",
                y_col=m_col,
                x_label="Số lượng review tích lũy",
                y_label=unit_label,
                height=340,
                bar_color=PRIMARY_COLOR,
                is_currency=is_rev,
            )
            st.plotly_chart(fig_rt, width="stretch")
        else:
            render_empty_state("Chưa có dữ liệu phân tầng review.")

with c_scatter:
    with st.container(border=True):
        render_card_header(
            "Tương quan Số lượt Review và Tốc độ bán hàng ngày",
            "Giới hạn tại phân vị 95% để quan sát rõ cụm phân bố tập trung (lấy mẫu tối đa 2.000 điểm)",
            "Scatter Plot",
        )
        if not corr_stats.get("is_sufficient", False):
            render_empty_state(corr_stats.get("message", "Chưa đủ dữ liệu để tính tương quan tin cậy."))
        else:
            df_sample = corr_stats.get("df_sample")
            if df_sample is not None and not df_sample.empty:
                p95_reviews = df_sample["review_count_curr"].quantile(0.95)
                p95_sales = df_sample["daily_sales_rate"].quantile(0.95)
                filtered_scatter = df_sample[
                    (df_sample["review_count_curr"] <= p95_reviews)
                    & (df_sample["daily_sales_rate"] <= p95_sales)
                ]
                if len(filtered_scatter) > 2000:
                    filtered_scatter = filtered_scatter.sample(n=2000, random_state=42)
                fig_scatter = ChartFactory.create_scatter_plot(
                    filtered_scatter,
                    x_col="review_count_curr",
                    y_col="daily_sales_rate",
                    x_label="Số lượng Review đã nhận",
                    y_label="Tốc độ bán trung bình / ngày",
                    height=340,
                )
                st.plotly_chart(fig_scatter, width="stretch")

st.markdown(
    """
    <div style="background:#F8FAFC;border:1px solid #EAECF0;border-radius:8px;padding:11px 16px;font-size:12px;color:#475467;">
        <b>Ghi chú học thuật:</b> Số lượt review tích lũy phản ánh độ tin cậy lịch sử (Social Proof), thường thể hiện mối tương quan đơn điệu phi tuyến (Spearman ρ) rõ nét hơn với sức tiêu thụ thực tế so với điểm sao trung bình đơn thuần.
    </div>
    """,
    unsafe_allow_html=True,
)

render_footer()
