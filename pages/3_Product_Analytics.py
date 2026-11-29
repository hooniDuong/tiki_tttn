"""Page 3: Product Analytics — Product Rankings, Price Shocks & Historical Trajectory."""

from __future__ import annotations

import streamlit as st

from src.utils.formatters import format_currency_vnd, format_vn_compact, format_vn_integer
from src.visualization.chart_factory import CORAL_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.ui_components import (
    get_analytics_service,
    render_card_header,
    render_empty_state,
    render_footer,
    render_page_header,
    render_product_table,
    render_sidebar_filters,
)

analytics_service = get_analytics_service()
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=True, show_keyword=True)

sel_week = filters.get("selected_week")
sel_cat = filters.get("selected_category")
off_only = filters.get("official_only", False)
excl_anom = filters.get("exclude_anomalies", True)
kw = filters.get("search_keyword", "")

render_page_header(
    title="Phân tích Sản phẩm Chi tiết",
    subtitle="Xếp hạng sản phẩm chủ lực theo doanh số và sản lượng, giám sát biến động giá bán và truy vết lịch sử từng mã định danh",
    badge="Phân hệ 03",
)

tab_rankings, tab_price_shocks, tab_drilldown = st.tabs(
    ["Bảng xếp hạng Sản phẩm", "Sản phẩm Biến động Giá mạnh", "Tra cứu Lịch sử Đa kỳ"]
)

# ── Tab 1: Product Leaderboard ───────────────────────────────────────────────
with tab_rankings:
    with st.container(border=True):
        c_sort, c_limit = st.columns([2.2, 1.2])
        with c_sort:
            sort_label = st.selectbox(
                "Tiêu chí xếp hạng sản phẩm",
                [
                    "Doanh số ước tính trong kỳ (VNĐ)",
                    "Lượt bán tăng thêm trong kỳ (Sales Delta)",
                    "Tốc độ tiêu thụ trung bình / ngày (Daily Velocity)",
                ],
            )
        with c_limit:
            top_limit = st.slider("Quy mô bảng xếp hạng (Top N)", min_value=20, max_value=100, value=50, step=10)

        sort_key = (
            "estimated_revenue"
            if "Doanh số" in sort_label
            else ("daily_sales_rate" if "Tốc độ" in sort_label else "sales_delta")
        )

        render_card_header(
            "Danh sách sản phẩm dẫn đầu thị trường",
            f"Xếp hạng theo: {sort_label}",
            f"Top {top_limit}",
        )

        df_prods = analytics_service.product.get_top_products_by_sales_delta(
            week_number=sel_week,
            category=sel_cat,
            top_n=top_limit,
            exclude_anomalies=excl_anom,
            official_only=off_only,
            search_keyword=kw,
            sort_by=sort_key,
        )
        render_product_table(df_prods, max_rows=top_limit, page_size=20, key_prefix="p3_rank")

# ── Tab 2: Price Shocks ──────────────────────────────────────────────────────
with tab_price_shocks:
    with st.container(border=True):
        render_card_header(
            "Giám sát sản phẩm điều chỉnh giá mạnh giữa hai kỳ liên tiếp",
            "Phát hiện các chương trình xả kho giảm sâu hoặc tăng giá đột biến ảnh hưởng trực tiếp tới cầu tiêu dùng",
            "Biến động giá",
        )
        sl_col, dl_col = st.columns([3, 1])
        with sl_col:
            min_pct = st.slider(
                "Ngưỡng tỷ lệ thay đổi giá tuyệt đối tối thiểu (%)",
                min_value=15,
                max_value=200,
                value=35,
                step=5,
            )

        df_price_shocks = analytics_service.product.get_price_jump_products(
            week_number=sel_week,
            category=sel_cat,
            min_abs_change_pct=float(min_pct),
            top_n=60,
            official_only=off_only,
            search_keyword=kw,
        )

        with dl_col:
            if not df_price_shocks.empty:
                st.download_button(
                    "Tải danh sách (CSV)",
                    data=df_price_shocks.to_csv(index=False).encode("utf-8-sig"),
                    file_name="tiki_price_shocks.csv",
                    mime="text/csv",
                    width="stretch",
                )

        if df_price_shocks.empty:
            render_empty_state(f"Không ghi nhận sản phẩm nào biến động giá vượt ngưỡng ±{min_pct}%.")
        else:
            st.dataframe(
                df_price_shocks[
                    [
                        "product_name",
                        "category",
                        "shop_name",
                        "is_official_shop",
                        "price_prev",
                        "price_curr",
                        "price_change_pct",
                        "sales_delta",
                        "estimated_revenue",
                        "daily_sales_rate",
                        "product_url",
                    ]
                ],
                width="stretch",
                hide_index=True,
                column_config={
                    "product_name": st.column_config.TextColumn("Tên sản phẩm", width="large"),
                    "category": st.column_config.TextColumn("Ngành hàng"),
                    "shop_name": st.column_config.TextColumn("Gian hàng"),
                    "is_official_shop": st.column_config.CheckboxColumn("Official"),
                    "price_prev": st.column_config.NumberColumn("Giá kỳ trước", format="%.0f ₫"),
                    "price_curr": st.column_config.NumberColumn("Giá kỳ này", format="%.0f ₫"),
                    "price_change_pct": st.column_config.NumberColumn("Biến động giá (%)", format="%+.1f%%"),
                    "sales_delta": st.column_config.NumberColumn("Lượt bán trong kỳ", format="%d"),
                    "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính", format="%.0f ₫"),
                    "daily_sales_rate": st.column_config.NumberColumn("Bán / ngày", format="%.1f"),
                    "product_url": st.column_config.LinkColumn("Liên kết", display_text="Xem trên Tiki"),
                },
            )

# ── Tab 3: Multi-Period Product Drill-down ───────────────────────────────────
with tab_drilldown:
    with st.container(border=True):
        render_card_header(
            "Tra cứu hồ sơ lịch sử đa kỳ của từng sản phẩm",
            "Truy vết toàn bộ đường cong giá bán, tổng lượt bán tích lũy và tốc độ tiêu thụ qua các tuần thu thập",
            "Product Key Tracking",
        )
        default_q = kw if kw else ""
        search_kw = st.text_input(
            "Nhập tên sản phẩm hoặc mã định danh (ví dụ: tiki_74021317, camera, bình giữ nhiệt...)",
            value=default_q,
            placeholder="Gõ ít nhất 2 ký tự để tìm kiếm trong kho DuckDB...",
        )

        conn = analytics_service.store.get_connection(read_only=True)
        try:
            if search_kw and len(search_kw.strip()) >= 2:
                q_like = f"%{search_kw.strip().lower()}%"
                matched_options = conn.execute(
                    """
                    SELECT
                        product_key,
                        ARG_MAX(product_name, week_number) as product_name,
                        ARG_MAX(category, week_number) as category,
                        ARG_MAX(shop_name, week_number) as shop_name,
                        COUNT(DISTINCT week_number) as weeks_seen,
                        MAX(sold_count) as max_sold
                    FROM clean_product_snapshots
                    WHERE LOWER(product_name) LIKE ? OR LOWER(product_key) LIKE ?
                    GROUP BY product_key
                    ORDER BY weeks_seen DESC, max_sold DESC
                    LIMIT 25
                    """,
                    [q_like, q_like],
                ).df()
            else:
                # Show top multi-week products by default so user can explore immediately!
                matched_options = conn.execute(
                    """
                    SELECT
                        product_key,
                        ARG_MAX(product_name, week_number) as product_name,
                        ARG_MAX(category, week_number) as category,
                        ARG_MAX(shop_name, week_number) as shop_name,
                        COUNT(DISTINCT week_number) as weeks_seen,
                        MAX(sold_count) as max_sold
                    FROM clean_product_snapshots
                    WHERE sold_count IS NOT NULL
                    GROUP BY product_key
                    HAVING COUNT(DISTINCT week_number) >= 3
                    ORDER BY max_sold DESC
                    LIMIT 20
                    """
                ).df()
        finally:
            conn.close()

        if matched_options.empty:
            render_empty_state("Không tìm thấy sản phẩm nào khớp với từ khóa tra cứu.")
        else:
            options_dict = {
                f"[{row['product_key']}] {str(row['product_name'])[:68]} — {row['category']} ({row['weeks_seen']} tuần)": row["product_key"]
                for _, row in matched_options.iterrows()
            }
            selected_label = st.selectbox("Chọn sản phẩm để xem hồ sơ chi tiết", list(options_dict.keys()))
            selected_key = options_dict[selected_label]

            detail = analytics_service.product.get_product_detail_history(selected_key)
            snaps = detail["snapshots"]
            metrics_hist = detail["metrics"]

            if not snaps.empty:
                latest = snaps.iloc[-1]
                st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                p_img, p_meta = st.columns([1, 4])
                with p_img:
                    img_url = str(latest.get("image_url") or "")
                    if img_url.startswith("http"):
                        st.image(img_url, width=165)
                with p_meta:
                    off_tag = (
                        '<span class="bi-badge-official">Official</span>'
                        if bool(latest.get("is_official_shop"))
                        else ""
                    )
                    st.markdown(
                        f"""
                        <div style="font-size:17px;font-weight:700;color:#101828;margin-bottom:8px;">
                            {off_tag}{latest['product_name']}
                        </div>
                        <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;background:#F8FAFC;padding:12px 14px;border-radius:8px;border:1px solid #EAECF0;font-size:12.5px;">
                            <div><span style="color:#667085;">Mã định danh:</span> <b>{selected_key}</b></div>
                            <div><span style="color:#667085;">Ngành hàng:</span> <b>{latest['category']}</b></div>
                            <div><span style="color:#667085;">Thương hiệu:</span> <b>{latest.get('brand') or 'Chưa công bố'}</b></div>
                            <div><span style="color:#667085;">Gian hàng:</span> <b>{latest['shop_name']}</b></div>
                            <div><span style="color:#667085;">Giá bán kỳ mới nhất:</span> <b style="color:#F26522;">{format_currency_vnd(latest['current_price'])}</b> (-{latest.get('discount_percent') or 0}%)</div>
                            <div><span style="color:#667085;">Tổng đã bán tích lũy:</span> <b>{format_vn_integer(latest.get('sold_count'))}</b> ({latest.get('rating_score') or 0} ★ · {format_vn_integer(latest.get('review_count'))} đánh giá)</div>
                        </div>
                        <div style="margin-top:8px;font-size:12.5px;">
                            <a href="{latest['product_url']}" target="_blank" style="color:#0B74E5;font-weight:600;text-decoration:none;">Mở trang sản phẩm gốc trên Tiki.vn ↗</a>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                snaps_plot = snaps.copy()
                snaps_plot["week_label"] = snaps_plot["week_number"].apply(lambda w: f"Tuần {int(w)}")

                ch1, ch2 = st.columns(2)
                with ch1:
                    fig_p = ChartFactory.create_line_chart(
                        snaps_plot,
                        x_col="week_label",
                        y_col="current_price",
                        title="Lịch sử giá bán hiện hành (VNĐ)",
                        x_label="Kỳ thu thập",
                        y_label="Giá bán (₫)",
                        height=300,
                        is_currency=True,
                        color=CORAL_COLOR,
                    )
                    st.plotly_chart(fig_p, width="stretch")

                with ch2:
                    fig_s = ChartFactory.create_line_chart(
                        snaps_plot,
                        x_col="week_label",
                        y_col="sold_count",
                        title="Lịch sử tổng lượt bán tích lũy",
                        x_label="Kỳ thu thập",
                        y_label="Tổng đã bán",
                        height=300,
                        is_currency=False,
                        color=PRIMARY_COLOR,
                    )
                    st.plotly_chart(fig_s, width="stretch")

                if not metrics_hist.empty:
                    st.markdown("**Biến động tiêu thụ giữa các cặp kỳ liên tiếp:**")
                    st.dataframe(
                        metrics_hist,
                        width="stretch",
                        hide_index=True,
                        column_config={
                            "observation_interval": st.column_config.TextColumn("Khoảng kỳ"),
                            "sales_delta": st.column_config.NumberColumn("Lượt bán tăng thêm", format="%+d"),
                            "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính", format="%.0f ₫"),
                            "daily_sales_rate": st.column_config.NumberColumn("Tốc độ bán / ngày", format="%.2f"),
                            "price_prev": st.column_config.NumberColumn("Giá kỳ trước", format="%.0f ₫"),
                            "price_curr": st.column_config.NumberColumn("Giá kỳ này", format="%.0f ₫"),
                            "price_change_pct": st.column_config.NumberColumn("Thay đổi giá (%)", format="%+.1f%%"),
                            "review_delta": st.column_config.NumberColumn("Review tăng thêm", format="%+d"),
                            "has_anomaly": st.column_config.CheckboxColumn("Cảnh báo bất thường"),
                        },
                    )

render_footer()
