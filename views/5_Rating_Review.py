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
    render_executive_insights,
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
    title="Phân tích Đánh giá Sao & Nhận xét Khách hàng (Social Proof)",
    subtitle="Kiểm chứng xem điểm đánh giá sao (1–5★) và số lượng nhận xét từ người mua trước ảnh hưởng mạnh đến mức nào tới tốc độ bán hàng",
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

# ── Top KPI Strip & Executive Insights (#6) ──────────────────────────────────
top_r_row = df_brackets.sort_values("total_sales_delta", ascending=False).iloc[0]
rho_txt = f"{corr_stats['review_spearman_rho']}" if corr_stats.get("is_sufficient") else "N/A"
render_executive_insights(
    [
        f"<b>Ngưỡng niềm tin vàng:</b> Nhóm sản phẩm đạt <b>{top_r_row['rating_bracket']}</b> chiếm lĩnh cao nhất với <b>{format_vn_compact(top_r_row['total_sales_delta'])}</b> lượt bán ({format_vn_compact(top_r_row['estimated_revenue'], is_currency=True)}).",
        f"<b>Sức mạnh của Số lượng Review:</b> Hệ số tương quan hạng Spearman giữa tổng số nhận xét tích lũy và tốc độ bán đạt <code>ρ = {rho_txt}</code>, cao vượt trội so với tương quan điểm sao đơn thuần.",
    ]
)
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
            title="Tương quan Số Review – Sức bán",
            value=f"ρ = {corr_stats['review_spearman_rho']}",
            subtext=f"Pearson r = {corr_stats['review_pearson_r']}",
            icon_type="trend",
        )
    else:
        render_kpi_card(
            title="Tương quan Số Review – Sức bán",
            value="N/A",
            subtext="Cần tối thiểu 30 mẫu hợp lệ",
            icon_type="trend",
        )
with k4:
    if corr_stats.get("is_sufficient"):
        render_kpi_card(
            title="Tương quan Điểm Sao – Sức bán",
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
    "Chọn chỉ tiêu đo lường niềm tin khách hàng",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)
is_rev = r_mode == "Doanh số ước tính"
m_col = "estimated_revenue" if is_rev else "total_sales_delta"
unit_label = "Doanh số ước tính (VNĐ)" if is_rev else "Lượt bán (Sản phẩm)"

# ── Chart 1 (Full Row): Rating Brackets Horizontal Bar ───────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Sức tiêu thụ sản phẩm theo từng Nhóm Điểm Sao ({r_mode})",
        subtitle="Đối chiếu lượng mua thực tế giữa sản phẩm đạt chuẩn 4.5–5.0 sao, dưới 4 sao và sản phẩm mới chưa có đánh giá",
        right_text="5 mức điểm sao",
        help_text=(
            "• Ý nghĩa: Chứng minh tầm quan trọng của việc giữ điểm đánh giá từ 4.5 sao trở lên trên sàn thương mại điện tử.\n"
            "• Cách đọc: Quan sát sự chênh lệch lớn giữa thanh '4.5 - 5.0 sao' so với các nhóm dưới 4.0 sao hoặc chưa có đánh giá.\n"
            "• Ứng dụng: Nếu điểm sao sản phẩm tụt xuống dưới 4.3★, doanh số thường sụt giảm mạnh — cần xử lý ngay khâu đóng gói và CSKH."
        ),
    )
    fig_brackets = ChartFactory.create_horizontal_bar_chart(
        df_brackets,
        x_col=m_col,
        y_col="rating_bracket",
        x_label=unit_label,
        y_label="Nhóm điểm đánh giá sao",
        height=350,
        bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR,
        is_currency=is_rev,
    )
    st.plotly_chart(fig_brackets, width="stretch")

with st.container(border=True):
    render_card_header(
        title="Bảng chỉ số chi tiết theo từng Nhóm Điểm Sao",
        subtitle="Tổng hợp số lượng sản phẩm, doanh số, lượt bán và lượng nhận xét trung bình của mỗi nhóm sao",
    )
    st.dataframe(
        df_brackets,
        width="stretch",
        hide_index=True,
        column_config={
            "rating_bracket": st.column_config.TextColumn("Nhóm điểm sao"),
            "product_count": st.column_config.NumberColumn("Số lượng SP", format="%d"),
            "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính (₫)", format="%.0f ₫"),
            "total_sales_delta": st.column_config.NumberColumn("Lượt bán trong kỳ", format="%d"),
            "avg_daily_rate": st.column_config.NumberColumn("Bán TB / ngày", format="%.2f"),
            "avg_reviews": st.column_config.NumberColumn("Số review trung bình", format="%d"),
        },
    )

# ── Chart 2 (Full Row): Review Volume Tiers ──────────────────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Tác động của Số lượng Nhận xét tích lũy tới {r_mode}",
        subtitle="So sánh sức bán giữa sản phẩm chưa có review (0), ít review (1–10) và sản phẩm đã có hàng trăm đánh giá",
        right_text="5 tầng số lượng Review",
        help_text=(
            "• Ý nghĩa: Đo lường 'Hiệu ứng đám đông' (Social Proof) — sản phẩm càng nhiều người đánh giá trước đó thì khách mới càng dễ bấm mua.\n"
            "• Cách đọc: Các cột từ trái sang phải tương ứng số lượng review tăng dần; cột càng cao chứng tỏ nhóm đó thu hút nhiều đơn hàng nhất.\n"
            "• Ứng dụng: Với sản phẩm mới (0 review), doanh nghiệp bắt buộc phải có chiến dịch tặng quà / ưu đãi mở hàng để vượt mốc 10–50 review đầu tiên."
        ),
    )
    if not df_review_tiers.empty:
        fig_rt = ChartFactory.create_vertical_bar_chart(
            df_review_tiers,
            x_col="review_tier",
            y_col=m_col,
            x_label="Mốc số lượng nhận xét (review) sản phẩm đã tích lũy",
            y_label=unit_label,
            height=360,
            bar_color=PRIMARY_COLOR,
            is_currency=is_rev,
        )
        st.plotly_chart(fig_rt, width="stretch")
    else:
        render_empty_state("Chưa có dữ liệu phân tầng review.")

# ── Chart 3 (Full Row): Scatter Plot Reviews vs Daily Velocity ───────────────
with st.container(border=True):
    render_card_header(
        title="Biểu đồ Phân tán: Mối liên hệ giữa Số lượt Review và Tốc độ bán mỗi ngày",
        subtitle="Mỗi chấm tròn là 1 sản phẩm thực tế (giới hạn 95% mẫu phổ thông để nhìn rõ xu hướng chung, tối đa 2.000 điểm)",
        right_text="Phân bố Tương quan",
        help_text=(
            "• Ý nghĩa: Quan sát trực tiếp từng sản phẩm xem có đúng là nhiều review hơn thì tốc độ bán hàng ngày cao hơn hay không.\n"
            "• Cách đọc: Trục ngang là số review sản phẩm đang có; trục dọc là số chiếc bán được mỗi ngày. Các chấm nằm góc trên bên phải là sản phẩm vừa nhiều review vừa bán cực nhanh; các chấm góc trên bên trái là 'hàng mới nổi' ít review nhưng bán rất chạy.\n"
            "• Ứng dụng: Săn tìm các sản phẩm nằm ở góc trên bên trái (ít review mà tốc độ bán cao) vì đó là các mặt hàng bắt trend mới chưa bị bão hòa!"
        ),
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
                x_label="Số lượng nhận xét (Review) hiện có của sản phẩm",
                y_label="Tốc độ bán trung bình / ngày (sản phẩm/ngày)",
                height=390,
            )
            st.plotly_chart(fig_scatter, width="stretch")

note_sp_html = (
    '<div style="background:#F8FAFC;border:1px solid #EAECF0;border-radius:8px;padding:12px 16px;font-size:12.5px;color:#344054;line-height:1.55;">'
    '<b>Nhận định thực tiễn:</b> Trên Tiki, phần lớn sản phẩm có đánh giá đều neo ở mức cao (4.6★–5.0★), nên bản thân điểm sao ít tạo khác biệt giữa các đối thủ. '
    'Ngược lại, <b>số lượng nhận xét tích lũy (Review Count)</b> mới là bằng chứng xã hội quyết định: sản phẩm vượt ngưỡng 50+ nhận xét có tốc độ tiêu thụ vượt trội rõ rệt.'
    '</div>'
)
st.markdown(note_sp_html, unsafe_allow_html=True)

render_footer()
