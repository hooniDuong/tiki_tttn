"""Page 3: Product Analytics — Rankings, Price Shocks, Lifecycle (New vs Delisted) & Historical Trajectory."""

from __future__ import annotations

from html import escape

import streamlit as st

from src.utils.formatters import format_currency_vnd, format_vn_integer
from src.utils.query_helpers import append_category_filter
from src.visualization.cached_queries import cached_lifecycle_entrants_exits
from src.visualization.chart_factory import CORAL_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.kpi_cards import render_kpi_card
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
pin_prod = filters.get("selected_product_key")
off_only = filters.get("official_only", False)
excl_anom = filters.get("exclude_anomalies", True)
kw = filters.get("search_keyword", "")

render_page_header(
    title="Phân tích Sản phẩm, Vòng đời Lên kệ/Đứt hàng & Lịch sử Giá",
    subtitle="Xếp hạng sản phẩm chủ lực, phát hiện sản phẩm mới ra mắt bán chạy ngay tuần đầu, theo dõi đứt gãy tồn kho và đường cong lịch sử từng SP",
    badge="Phân hệ 03",
)

tab_rankings, tab_lifecycle, tab_price_shocks, tab_drilldown = st.tabs(
    [
        "Bảng xếp hạng Sản phẩm",
        "SP Mới chào sân & Rời kệ (Vòng đời)",
        "Sản phẩm Biến động Giá mạnh",
        "Tra cứu Lịch sử Từng Sản phẩm",
    ]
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
                    "Lượt bán tăng thêm trong kỳ (Số lượng bán ra)",
                    "Tốc độ tiêu thụ trung bình / ngày",
                ],
            )
        with c_limit:
            top_limit = st.slider("Số lượng sản phẩm hiển thị (Top N)", min_value=20, max_value=100, value=50, step=10)

        sort_key = (
            "estimated_revenue"
            if "Doanh số" in sort_label
            else ("daily_sales_rate" if "Tốc độ" in sort_label else "sales_delta")
        )

        render_card_header(
            title="Danh sách Sản phẩm dẫn đầu thị trường",
            subtitle=f"Xếp hạng theo: {sort_label} (lọc theo đúng nhánh ngành con hoặc sản phẩm đã chọn)",
            right_text=f"Top {top_limit}",
            help_text=(
                "• Ý nghĩa: Liệt kê những mã hàng cụ thể đang mang về doanh thu hoặc lượng đơn hàng lớn nhất.\n"
                "• Cách đọc: Doanh số trong kỳ đã được tính chuẩn theo Giá bán trung bình hai đầu kỳ.\n"
                "• Ứng dụng: Nghiên cứu danh mục sản phẩm mồi (Hero SKU) của đối thủ cạnh tranh."
            ),
        )

        df_prods = analytics_service.product.get_top_products_by_sales_delta(
            week_number=sel_week,
            category=sel_cat,
            top_n=top_limit,
            exclude_anomalies=excl_anom,
            official_only=off_only,
            search_keyword=kw,
            sort_by=sort_key,
            product_key_filter=pin_prod,
        )
        render_product_table(df_prods, max_rows=top_limit, page_size=20, key_prefix="p3_rank")

# ── Tab 2: New Entrants vs Delisted SKUs (#9) ────────────────────────────────
with tab_lifecycle:
    lc = cached_lifecycle_entrants_exits(
        week_number=sel_week, category=sel_cat, official_only=off_only
    )
    if not lc or not lc.get("curr_week"):
        render_empty_state("Cần tối thiểu 2 tuần dữ liệu để phân tích vòng đời sản phẩm mới lên kệ và rời sàn.")
    else:
        lk1, lk2, lk3 = st.columns(3)
        with lk1:
            render_kpi_card(
                title=f"SP mới chào sân (Tuần {lc['curr_week']})",
                value=format_vn_integer(lc["new_count"]),
                subtext=f"Chưa từng xuất hiện ở Tuần {lc['prev_week']}",
                icon_type="products",
            )
        with lk2:
            render_kpi_card(
                title=f"SP rời kệ / hết hàng (từ Tuần {lc['prev_week']})",
                value=format_vn_integer(lc["delisted_count"]),
                subtext="Không còn hiển thị trong danh mục tuần này",
                icon_type="trend",
            )
        with lk3:
            render_kpi_card(
                title="Tỷ lệ biến động kệ hàng (Churn)",
                value=f"{lc['churn_rate_pct']}%",
                subtext=f"Trên tổng {format_vn_integer(lc['curr_total'])} SP đang niêm yết",
                icon_type="quality",
            )

        with st.container(border=True):
            render_card_header(
                title=f"Top Sản phẩm Mới Lên Kệ bắt nhịp đơn hàng nhanh nhất (Tuần {lc['curr_week']})",
                subtitle="Những mặt hàng mới xuất hiện trên bảng xếp hạng ngành tuần này đã có sức mua tích lũy cao",
                right_text="Sản phẩm Mới nổi",
                help_text=(
                    "• Ý nghĩa: Phát hiện sớm các sản phẩm vừa được tung ra thị trường hoặc vừa lọt vào trang ngành hàng nhưng đã hút khách mạnh.\n"
                    "• Ứng dụng: Giúp bộ phận R&D và Mua hàng bắt kịp mẫu mã mới của đối thủ ngay từ tuần đầu tiên."
                ),
            )
            df_new = lc["new_entrants"]
            if df_new.empty:
                render_empty_state("Không ghi nhận sản phẩm mới chào sân trong nhánh lọc này.")
            else:
                st.dataframe(
                    df_new,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "product_name": st.column_config.TextColumn("Tên sản phẩm mới nổi", width="large"),
                        "category": st.column_config.TextColumn("Ngành chính"),
                        "sub_category": st.column_config.TextColumn("Ngành con"),
                        "brand": st.column_config.TextColumn("Thương hiệu"),
                        "shop_name": st.column_config.TextColumn("Gian hàng"),
                        "is_official_shop": st.column_config.CheckboxColumn("Official"),
                        "current_price": st.column_config.NumberColumn("Giá mở bán", format="%.0f ₫"),
                        "discount_percent": st.column_config.NumberColumn("Giảm (%)", format="%.0f%%"),
                        "sold_count": st.column_config.NumberColumn("Đã bán", format="%d"),
                        "rating_score": st.column_config.NumberColumn("Sao", format="%.1f"),
                        "review_count": st.column_config.NumberColumn("Review", format="%d"),
                        "product_url": st.column_config.LinkColumn("Liên kết", display_text="Xem trên Tiki"),
                    },
                )

        with st.container(border=True):
            render_card_header(
                title=f"Danh sách Sản phẩm Rời Kệ / Tạm Đứt Hàng (Có ở Tuần {lc['prev_week']} nhưng vắng mặt ở Tuần {lc['curr_week']})",
                subtitle="Cảnh báo các mã hàng từng bán rất chạy nhưng vừa hết tồn kho (Out-of-stock) hoặc ngừng kinh doanh",
                right_text="Cảnh báo Đứt hàng",
                help_text=(
                    "• Ý nghĩa: Khi đối thủ đang bán chạy một mặt hàng mà đột ngột hết hàng (ẩn khỏi kệ), khách hàng đang tìm mua sẽ bơ vơ.\n"
                    "• Ứng dụng: Cơ hội vàng để đẩy quảng cáo sản phẩm thay thế tương đương của bạn để đón trọn lượng khách này!"
                ),
            )
            df_ex = lc["delisted"]
            if df_ex.empty:
                render_empty_state("Không có sản phẩm rời kệ trong nhánh lọc này.")
            else:
                st.dataframe(
                    df_ex,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "product_name": st.column_config.TextColumn("Tên sản phẩm tạm vắng / hết hàng", width="large"),
                        "category": st.column_config.TextColumn("Ngành chính"),
                        "sub_category": st.column_config.TextColumn("Ngành con"),
                        "brand": st.column_config.TextColumn("Thương hiệu"),
                        "shop_name": st.column_config.TextColumn("Gian hàng"),
                        "is_official_shop": st.column_config.CheckboxColumn("Official"),
                        "last_price": st.column_config.NumberColumn("Giá kỳ cuối", format="%.0f ₫"),
                        "last_sold_count": st.column_config.NumberColumn("Tổng bán trước khi vắng", format="%d"),
                        "rating_score": st.column_config.NumberColumn("Sao", format="%.1f"),
                        "product_url": st.column_config.LinkColumn("Liên kết", display_text="Kiểm tra"),
                    },
                )

# ── Tab 3: Price Shocks ──────────────────────────────────────────────────────
with tab_price_shocks:
    with st.container(border=True):
        render_card_header(
            title="Giám sát Sản phẩm điều chỉnh giá mạnh giữa hai tuần liên tiếp",
            subtitle="Phát hiện các đợt giảm giá xả kho sâu hoặc tăng giá đột ngột và phản ứng mua hàng thực tế",
            right_text="Biến động giá",
            help_text=(
                "• Ý nghĩa: Lọc ra những sản phẩm có giá bán tuần này tăng hoặc giảm mạnh so với tuần liền trước.\n"
                "• Cách đọc: Cột 'Biến động giá (%)' âm (-) là giảm giá khuyến mại; dương (+) là tăng giá."
            ),
        )
        sl_col, dl_col = st.columns([3, 1])
        with sl_col:
            min_pct = st.slider(
                "Ngưỡng tỷ lệ thay đổi giá tối thiểu (%)",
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
                        "product_name", "category", "shop_name", "is_official_shop",
                        "price_prev", "price_curr", "price_change_pct",
                        "sales_delta", "estimated_revenue", "daily_sales_rate", "product_url",
                    ]
                ],
                width="stretch",
                hide_index=True,
                column_config={
                    "product_name": st.column_config.TextColumn("Tên sản phẩm", width="large"),
                    "category": st.column_config.TextColumn("Ngành hàng chính"),
                    "shop_name": st.column_config.TextColumn("Gian hàng"),
                    "is_official_shop": st.column_config.CheckboxColumn("Official"),
                    "price_prev": st.column_config.NumberColumn("Giá tuần trước", format="%.0f ₫"),
                    "price_curr": st.column_config.NumberColumn("Giá tuần này", format="%.0f ₫"),
                    "price_change_pct": st.column_config.NumberColumn("Biến động giá (%)", format="%+.1f%%"),
                    "sales_delta": st.column_config.NumberColumn("Lượt bán trong kỳ", format="%d"),
                    "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính", format="%.0f ₫"),
                    "daily_sales_rate": st.column_config.NumberColumn("Bán / ngày", format="%.1f"),
                    "product_url": st.column_config.LinkColumn("Liên kết", display_text="Xem trên Tiki"),
                },
            )

# ── Tab 4: Multi-Period Product Drill-down (1 Chart Per Row) ─────────────────
with tab_drilldown:
    with st.container(border=True):
        render_card_header(
            title="Tra cứu Hồ sơ Lịch sử của từng Sản phẩm qua các tuần",
            subtitle="Tự động nhận sản phẩm bạn chọn từ Cây phân cấp phía trên hoặc tìm kiếm trực tiếp theo tên / mã SP",
            right_text="Theo dõi mã SP",
        )
        default_q = pin_prod if pin_prod else (kw if kw else "")
        search_kw = st.text_input(
            "Nhập tên sản phẩm hoặc mã định danh (ví dụ: 74021317, camera, bình giữ nhiệt, sách...)",
            value=default_q,
            placeholder="Gõ ít nhất 2 ký tự để tìm sản phẩm...",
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
                        ARG_MAX(category_path, week_number) as category_path,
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
                w_clauses = ["sold_count IS NOT NULL"]
                w_params: list = []
                append_category_filter(w_clauses, w_params, sel_cat)
                matched_options = conn.execute(
                    f"""
                    SELECT
                        product_key,
                        ARG_MAX(product_name, week_number) as product_name,
                        ARG_MAX(category_path, week_number) as category_path,
                        COUNT(DISTINCT week_number) as weeks_seen,
                        MAX(sold_count) as max_sold
                    FROM clean_product_snapshots
                    WHERE {' AND '.join(w_clauses)}
                    GROUP BY product_key
                    HAVING COUNT(DISTINCT week_number) >= 2
                    ORDER BY max_sold DESC
                    LIMIT 25
                    """,
                    w_params,
                ).df()
        finally:
            conn.close()

        snaps = None
        metrics_hist = None

        if matched_options.empty:
            render_empty_state("Không tìm thấy sản phẩm nào khớp với từ khóa tra cứu.")
        else:
            options_dict = {
                f"[{row['product_key']}] {str(row['product_name'])[:64]} — {row['category_path']} ({row['weeks_seen']} tuần)": row["product_key"]
                for _, row in matched_options.iterrows()
            }
            selected_label = st.selectbox("Chọn sản phẩm để xem hồ sơ chi tiết", list(options_dict.keys()))
            selected_key = options_dict[selected_label]

            detail = analytics_service.product.get_product_detail_history(selected_key)
            snaps = detail["snapshots"]
            metrics_hist = detail["metrics"]

            if snaps is not None and not snaps.empty:
                latest = snaps.iloc[-1]
                st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                p_img, p_meta = st.columns([1, 4])
                with p_img:
                    img_url = str(latest.get("image_url") or "")
                    if img_url.startswith("http"):
                        st.image(img_url, width=165)
                with p_meta:
                    off_tag = '<span class="bi-badge-official">Official</span>' if bool(latest.get("is_official_shop")) else ""
                    safe_name = escape(str(latest.get("product_name") or ""))
                    safe_path = escape(str(latest.get("category_path") or latest.get("category") or ""))
                    safe_brand = escape(str(latest.get("brand") or "Chưa công bố"))
                    safe_shop = escape(str(latest.get("shop_name") or ""))
                    safe_url = escape(str(latest.get("product_url") or "#"))
                    meta_html = (
                        f'<div style="font-size:17px;font-weight:700;color:#101828;margin-bottom:8px;">{off_tag}{safe_name}</div>'
                        f'<div style="font-size:12px;color:#0B74E5;font-weight:600;margin-bottom:8px;">Cây phân cấp: {safe_path}</div>'
                        f'<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;background:#F8FAFC;padding:12px 14px;border-radius:8px;border:1px solid #EAECF0;font-size:12.5px;">'
                        f'<div><span style="color:#667085;">Mã định danh:</span> <b>{escape(str(selected_key))}</b></div>'
                        f'<div><span style="color:#667085;">Thương hiệu:</span> <b>{safe_brand}</b></div>'
                        f'<div><span style="color:#667085;">Gian hàng:</span> <b>{safe_shop}</b></div>'
                        f'<div><span style="color:#667085;">Giá bán mới nhất:</span> <b style="color:#F26522;">{format_currency_vnd(latest["current_price"])}</b> (-{latest.get("discount_percent") or 0}%)</div>'
                        f'<div><span style="color:#667085;">Tổng đã bán tích lũy:</span> <b>{format_vn_integer(latest.get("sold_count"))}</b></div>'
                        f'<div><span style="color:#667085;">Đánh giá:</span> <b>{latest.get("rating_score") or 0} ★</b> ({format_vn_integer(latest.get("review_count"))} nhận xét)</div>'
                        f'</div>'
                        f'<div style="margin-top:8px;font-size:12.5px;">'
                        f'<a href="{safe_url}" target="_blank" style="color:#0B74E5;font-weight:600;text-decoration:none;">Mở trang sản phẩm gốc trên Tiki.vn ↗</a>'
                        f'</div>'
                    )
                    st.markdown(meta_html, unsafe_allow_html=True)

    if snaps is not None and not snaps.empty:
        snaps_plot = snaps.copy()
        snaps_plot["week_label"] = snaps_plot["week_number"].apply(lambda w: f"Tuần {int(w)}")

        with st.container(border=True):
            render_card_header(
                title="Biểu đồ Lịch sử Giá bán hiện hành của Sản phẩm (VNĐ)",
                subtitle="Theo dõi mức giá niêm yết thực tế của sản phẩm này qua từng tuần thu thập",
                right_text="Biến động Giá",
                help_text="Cho thấy nhà bán hàng giữ giá ổn định hay thường xuyên nâng/hạ giá qua các tuần.",
            )
            fig_p = ChartFactory.create_line_chart(
                snaps_plot, x_col="week_label", y_col="current_price",
                x_label="Tuần thu thập dữ liệu", y_label="Giá bán (VNĐ)", height=330, is_currency=True, color=CORAL_COLOR,
            )
            st.plotly_chart(fig_p, width="stretch")

        with st.container(border=True):
            render_card_header(
                title="Biểu đồ Lịch sử Tổng lượt bán tích lũy của Sản phẩm",
                subtitle="Con số 'Đã bán' cộng dồn hiển thị trên trang sản phẩm Tiki qua từng tuần",
                right_text="Đà tăng Lượt mua",
                help_text="Đường biểu diễn càng dốc lên mạnh ở tuần nào thì tuần đó sản phẩm bán được càng nhiều đơn hàng mới.",
            )
            fig_s = ChartFactory.create_line_chart(
                snaps_plot, x_col="week_label", y_col="sold_count",
                x_label="Tuần thu thập dữ liệu", y_label="Tổng lượt đã bán tích lũy", height=330, is_currency=False, color=PRIMARY_COLOR,
            )
            st.plotly_chart(fig_s, width="stretch")

        if metrics_hist is not None and not metrics_hist.empty:
            with st.container(border=True):
                render_card_header(
                    title="Bảng chi tiết biến động của sản phẩm giữa từng cặp tuần",
                    subtitle="Bao gồm cả lượt bán hiệu chỉnh 1k+ và doanh số theo giá bình quân hai đầu kỳ",
                )
                st.dataframe(metrics_hist, width="stretch", hide_index=True)

render_footer()
