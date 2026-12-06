"""Page 4: Pricing and Promotion Analytics — Price Elasticity, Fake Discount Audit (#4) & Discount Depth."""

from __future__ import annotations

from html import escape

import streamlit as st

from src.utils.formatters import format_vn_compact, format_vn_integer
from src.visualization.cached_queries import cached_fake_discount_audit
from src.visualization.chart_factory import CORAL_COLOR, DANGER_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.kpi_cards import render_kpi_card
from src.visualization.ui_components import (
    get_analytics_service,
    render_card_header,
    render_concentration_footer,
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
    title="Phân tích Mức giá, Hiệu quả Khuyến mại & Kiểm toán Giảm giá Ảo",
    subtitle="Tìm điểm rơi giá tối ưu, đồng thời bóc tách rạch ròi giữa 'Khuyến mại giảm giá thật' và chiêu trò 'Nâng giá gốc rồi treo giảm giá ảo'",
    badge="Phân hệ 04",
)

df_tiers_8 = analytics_service.pricing.get_price_tiers_summary(
    week_number=sel_week, category=sel_cat, official_only=off_only, detailed_brackets=True
)

if df_tiers_8.empty:
    render_empty_state("Chưa có dữ liệu giá và sản lượng cho bộ lọc hiện tại.")
    st.stop()

best_rev_tier = df_tiers_8.sort_values("estimated_revenue", ascending=False).iloc[0]
best_vol_tier = df_tiers_8.sort_values("total_sales_delta", ascending=False).iloc[0]
discount_data = analytics_service.pricing.get_discount_impact_summary(
    week_number=sel_week, category=sel_cat, official_only=off_only
)
fake_audit = cached_fake_discount_audit(
    week_number=sel_week, category=sel_cat, official_only=off_only
)
df_fake_sum = fake_audit["summary"]
fake_cnt = 0
if not df_fake_sum.empty:
    f_rows = df_fake_sum[df_fake_sum["promo_authenticity"].str.contains("Giảm giá ảo", case=False, na=False)]
    fake_cnt = int(f_rows["product_count"].sum()) if not f_rows.empty else 0

render_executive_insights(
    [
        f"<b>Điểm rơi giá vàng:</b> Phân khúc <b>{escape(str(best_rev_tier['price_tier']))}</b> mang về doanh số cao nhất ({best_rev_tier['revenue_share_pct']}% tỷ trọng), trong khi <b>{escape(str(best_vol_tier['price_tier']))}</b> dẫn đầu số lượng đơn ({best_vol_tier['sales_share_pct']}%).",
        f"<b>Giải mã nghịch lý khuyến mại:</b> Tương quan giữa <i>% giảm giá niêm yết</i> với tốc độ bán chỉ đạt <code>r = {discount_data['pearson_r']}</code>, nhưng khi đo bằng <b>% giảm giá thực chất so với lịch sử giá bán</b> thì tương quan đạt <code>ρ = {fake_audit['real_discount_spearman_rho']}</code>.",
        f"<b>Kiểm toán giảm giá ảo:</b> Phát hiện <b>{format_vn_integer(fake_cnt)}</b> mặt hàng treo biển giảm sâu ≥25% nhưng thực chất giá bán hiện tại không hề thấp hơn mức giá bán trung bình các tuần trước.",
    ]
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
        title="Tương quan Giảm giá thật – Sức bán",
        value=f"ρ = {fake_audit['real_discount_spearman_rho']}",
        subtext=f"So với % treo biển ảo: r = {discount_data['pearson_r']}",
        icon_type="trend",
    )
with k4:
    render_kpi_card(
        title="SP nghi vấn Giảm giá ảo",
        value=format_vn_integer(fake_cnt),
        subtext="Treo giảm ≥25% nhưng giá thực không hạ",
        icon_type="quality",
    )

p_mode = st.radio(
    "Chọn chỉ tiêu hiển thị trên các sơ đồ giá & khuyến mại",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)
is_rev = p_mode == "Doanh số ước tính"
m_col = "estimated_revenue" if is_rev else "total_sales_delta"
unit_lbl = "Doanh số ước tính (VNĐ)" if is_rev else "Lượt bán (Sản phẩm)"

# ── Chart 1 (Full Row): 8-Bracket Price Tier Column Chart ────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Phân bổ {p_mode} theo 8 Khoảng mức giá bán",
        subtitle="Cho biết tầm giá nào đang đóng góp nhiều tiền hoặc nhiều đơn hàng nhất cho nhánh ngành đang chọn",
        right_text="8 khoảng giá",
        help_text=(
            "• Ý nghĩa: So sánh sức tiêu thụ thực tế giữa các phân khúc giá rẻ (<50k), tầm trung (100k–500k) và cao cấp (>1 triệu).\n"
            "• Ứng dụng: Cân đối danh mục hàng giá rẻ kéo lượt mua (traffic) và hàng giá cao tối ưu doanh thu."
        ),
    )
    fig_vbar = ChartFactory.create_vertical_bar_chart(
        df_tiers_8, x_col="price_tier", y_col=m_col,
        x_label="Khoảng giá bán (VNĐ)", y_label=unit_lbl, height=370,
        bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR, is_currency=is_rev,
    )
    st.plotly_chart(fig_vbar, width="stretch")

# ── Chart 2 (Full Row): Product Supply Donut by Price Tier ───────────────────
with st.container(border=True):
    render_card_header(
        title="Cơ cấu Nguồn cung Sản phẩm theo từng Khoảng giá",
        subtitle="Tỷ lệ số lượng mặt hàng đang được các shop đăng bán ở mỗi phân khúc giá",
        right_text="Mật độ cạnh tranh",
        help_text=(
            "• Ý nghĩa: Nếu một phân khúc có ít % số lượng SP (ít đối thủ) nhưng lại chiếm % Doanh số lớn ở sơ đồ trên, đó là 'mỏ vàng' ít cạnh tranh!"
        ),
    )
    fig_donut = ChartFactory.create_donut_chart(
        df_tiers_8, names_col="price_tier", values_col="product_count", height=350, is_currency=False
    )
    st.plotly_chart(fig_donut, width="stretch")
    tot_prods_t = float(df_tiers_8["product_count"].sum())
    under_200k = df_tiers_8.iloc[:3]["product_count"].sum() if len(df_tiers_8) >= 3 else 0
    pct_under_200k = (under_200k / tot_prods_t * 100.0) if tot_prods_t > 0 else 0.0
    render_concentration_footer("nhóm sản phẩm bình dân dưới 200.000₫", pct_under_200k)

# ── Chart 3 (Full Row): Fake Discount vs True Discount Audit (#4) ────────────
if not df_fake_sum.empty:
    with st.container(border=True):
        render_card_header(
            title=f"Kiểm toán Tính Trung thực của Khuyến mại: Giảm giá Thật vs Giảm giá Ảo ({p_mode})",
            subtitle="Đối chiếu giá bán tuần này với lịch sử giá bán thực tế các tuần trước để vạch trần chiêu nâng giá gốc rồi gắn nhãn giảm sâu",
            right_text="Phát hiện Giá ảo",
            help_text=(
                "• Ý nghĩa: Nhiều shop kê 'Giá gốc' cao gấp đôi rồi treo biển '-50%' quanh năm dù giá bán thật không hề giảm. Hệ thống lấy chính lịch sử giá bán thực tế các tuần trước làm mốc chuẩn để phân loại 4 nhóm trung thực.\n"
                "• Cách đọc: Quan sát tốc độ bán và quy mô của nhóm 'Khuyến mại thật' so với nhóm 'Nghi vấn Giảm giá ảo'.\n"
                "• Ứng dụng: Giúp sàn TMĐT bảo vệ người tiêu dùng và giúp doanh nghiệp biết đối thủ nào đang giảm giá thật sự."
            ),
        )
        fig_fake = ChartFactory.create_horizontal_bar_chart(
            df_fake_sum, x_col=m_col, y_col="promo_authenticity",
            x_label=unit_lbl, y_label="Phân loại tính trung thực khuyến mại",
            height=330, bar_color=DANGER_COLOR, is_currency=is_rev,
        )
        st.plotly_chart(fig_fake, width="stretch")

        flagged_df = fake_audit["flagged_fake_discounts"]
        if not flagged_df.empty:
            with st.expander(f"Xem danh sách chi tiết {len(flagged_df)} sản phẩm treo giảm giá ≥30% nhưng giá thực không giảm"):
                st.dataframe(
                    flagged_df,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "product_name": st.column_config.TextColumn("Tên sản phẩm", width="large"),
                        "shop_name": st.column_config.TextColumn("Gian hàng"),
                        "claimed_original_price": st.column_config.NumberColumn("Giá gốc tự khai", format="%.0f ₫"),
                        "hist_avg_price": st.column_config.NumberColumn("Giá bán thực các tuần trước", format="%.0f ₫"),
                        "current_price": st.column_config.NumberColumn("Giá bán tuần này", format="%.0f ₫"),
                        "claimed_discount_pct": st.column_config.NumberColumn("Treo giảm (%)", format="-%.0f%%"),
                        "real_discount_pct": st.column_config.NumberColumn("Giảm thực tế (%)", format="%+.1f%%"),
                        "sales_delta": st.column_config.NumberColumn("Lượt bán", format="%d"),
                        "product_url": st.column_config.LinkColumn("Liên kết", display_text="Xem trên Tiki"),
                    },
                )

# ── Chart 4 (Full Row): Promotional Discount Depth Bands ─────────────────────
df_disc_bands = analytics_service.pricing.get_discount_bands_summary(
    week_number=sel_week, category=sel_cat, official_only=off_only
)
with st.container(border=True):
    render_card_header(
        title=f"Hiệu quả tiêu thụ theo 5 Mức độ Giảm giá niêm yết ({p_mode})",
        subtitle="So sánh sức mua giữa hàng không giảm giá (0%) với các mức giảm nhẹ (1–15%), vừa (16–30%), sâu (31–50%) và trên 50%",
        right_text="5 bậc khuyến mại",
        help_text="Tránh việc giảm giá quá sâu (>50%) gây bào mòn lợi nhuận nếu mức giảm 16%–30% đã đủ thu hút phần lớn đơn hàng.",
    )
    if not df_disc_bands.empty:
        fig_db = ChartFactory.create_horizontal_bar_chart(
            df_disc_bands, x_col=m_col, y_col="discount_band",
            x_label=unit_lbl, y_label="Mức độ giảm giá niêm yết", height=340,
            bar_color=PRIMARY_COLOR, is_currency=is_rev,
        )
        st.plotly_chart(fig_db, width="stretch")

# ── Table: Price Tiers Summary (including Dead-Stock % per tier) ─────────────
with st.container(border=True):
    render_card_header(
        title="Bảng tổng hợp chi tiết 8 phân khúc mức giá (kèm Tỷ lệ 0 đơn mỗi tầm giá)",
        subtitle="Đầy đủ số lượng sản phẩm, doanh số, tỷ trọng, tỷ lệ 0 đơn và điểm đánh giá sao",
    )
    st.dataframe(
        df_tiers_8,
        width="stretch",
        hide_index=True,
        column_config={
            "price_tier": st.column_config.TextColumn("Khoảng mức giá"),
            "product_count": st.column_config.NumberColumn("Số sản phẩm", format="%d"),
            "zero_sales_ratio_pct": st.column_config.NumberColumn("Tỷ lệ 0 đơn (%)", format="%.1f%%"),
            "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính", format="%.0f ₫"),
            "revenue_share_pct": st.column_config.NumberColumn("Tỷ trọng DS (%)", format="%.1f%%"),
            "total_sales_delta": st.column_config.NumberColumn("Lượt bán tăng thêm", format="%d"),
            "avg_daily_rate": st.column_config.NumberColumn("Bán TB / ngày", format="%.2f"),
            "avg_discount": st.column_config.NumberColumn("Giảm giá TB (%)", format="%.1f%%"),
            "avg_rating": st.column_config.NumberColumn("Điểm sao TB", format="%.2f"),
        },
    )

render_footer()
