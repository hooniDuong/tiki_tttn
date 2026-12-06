"""Page 7: Advanced Analytics & Machine Learning."""

from __future__ import annotations

import streamlit as st

from src.ml.anomaly_detection import AnomalyDetector
from src.ml.clustering import ProductClusterer
from src.ml.trend_classifier import TrendClassifier
from src.utils.formatters import format_currency_vnd, format_vn_integer
from src.utils.query_helpers import append_category_filter
from src.visualization.chart_factory import ChartFactory
from src.visualization.kpi_cards import render_kpi_card
from src.visualization.ui_components import (
    get_analytics_service,
    render_card_header,
    render_concentration_footer,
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
    title="Phân tích Nâng cao & Ứng dụng Học máy (AI / Machine Learning)",
    subtitle="Tự động chia nhóm chân dung sản phẩm bằng thuật toán K-Means, phát hiện sớm mặt hàng đang bứt phá xu hướng và lọc dữ liệu bất thường",
    badge="Phân hệ 07",
)

tab_kmeans, tab_trends, tab_anomalies = st.tabs(
    ["Phân nhóm Sản phẩm Tự động (K-Means)", "Nhận diện Sản phẩm Bứt phá Xu hướng", "Kiểm toán Dữ liệu Bất thường"]
)

# ── Tab 1: K-Means Clustering & PCA (1 Chart Per Row) ─────────────────────────
with tab_kmeans:
    where = ["price_curr > 0", "daily_sales_rate >= 0", "has_anomaly = FALSE"]
    params = []
    if sel_week is not None:
        where.append("curr_week = ?")
        params.append(sel_week)
    append_category_filter(where, params, sel_cat)
    if off_only:
        where.append("is_official_shop = TRUE")

    conn = analytics_service.store.get_connection(read_only=True)
    try:
        df_cluster_input = conn.execute(
            f"""
            SELECT
                product_key, product_name, category, brand, shop_name,
                price_curr as current_price,
                COALESCE(discount_percent_curr, 0) as discount_percent,
                COALESCE(rating_score_curr, 0) as rating_score,
                COALESCE(review_count_curr, 0) as review_count,
                daily_sales_rate
            FROM product_period_metrics
            WHERE {' AND '.join(where)}
            """,
            params,
        ).df()
    finally:
        conn.close()

    if len(df_cluster_input) < 50:
        render_empty_state(
            f"Chưa đủ dữ liệu mẫu (hiện có {len(df_cluster_input)} sản phẩm, yêu cầu tối thiểu 50) để chạy mô hình phân nhóm K-Means."
        )
    else:
        if len(df_cluster_input) > 3000:
            df_cluster_sample = df_cluster_input.sample(n=3000, random_state=42).copy()
            sample_note = f"Lấy mẫu đại diện 3.000 / {format_vn_integer(len(df_cluster_input))} sản phẩm để hiển thị mượt mà"
        else:
            df_cluster_sample = df_cluster_input.copy()
            sample_note = f"Phân tích trên toàn bộ {format_vn_integer(len(df_cluster_sample))} sản phẩm đủ điều kiện"

        with st.container(border=True):
            c_k1, c_k2 = st.columns([1.2, 2.8])
            with c_k1:
                k_choice = st.slider("Chọn số lượng nhóm sản phẩm muốn chia (K)", min_value=2, max_value=6, value=4, step=1)
            with c_k2:
                st.caption(f"**Phạm vi dữ liệu đưa vào mô hình:** {sample_note}")

            clusterer = ProductClusterer(min_samples=50)
            res = clusterer.fit_optimal_clusters(df_cluster_sample, k_range=(k_choice, k_choice))

            if res:
                var_pct = sum(res.pca_explained_variance) * 100.0
                mk1, mk2, mk3 = st.columns(3)
                with mk1:
                    render_kpi_card("Số nhóm phân tách", f"{res.k} nhóm", subtext="Dựa trên 5 chỉ số kinh doanh", icon_type="products")
                with mk2:
                    render_kpi_card("Độ tách biệt cụm (Silhouette)", f"{res.silhouette:.3f}", subtext="Càng gần 1.0 các nhóm càng rõ nét", icon_type="quality")
                with mk3:
                    render_kpi_card("Độ bảo toàn thông tin 2D", f"{var_pct:.1f}%", subtext=f"Trục ngang {res.pca_explained_variance[0]*100:.1f}% · Trục dọc {res.pca_explained_variance[1]*100:.1f}%", icon_type="trend")

        if res:
            with st.container(border=True):
                render_card_header(
                    title="Bản đồ Phân nhóm Sản phẩm 2D (K-Means Clustering & PCA)",
                    subtitle="Máy tính tự động gom các sản phẩm có tính chất giống nhau (về Giá, % Giảm giá, Điểm sao, Số review, Tốc độ bán) thành cùng một màu",
                    right_text=f"Mô hình {res.k} cụm",
                    help_text=(
                        "• Ý nghĩa cho người mới: Thay vì phải đọc bảng hàng chục nghìn dòng, AI tự động gom các sản phẩm có đặc điểm tương đồng vào thành từng cụm màu (ví dụ: Cụm hàng giá rẻ bán siêu tốc, Cụm hàng cao cấp ít đơn nhưng giá trị lớn, Cụm hàng mới đăng chưa có review...).\n"
                        "• Cách đọc: Mỗi chấm tròn là 1 sản phẩm (di chuột vào chấm để xem tên SP). Các chấm nằm gần nhau và cùng màu có hành vi tiêu dùng giống nhau.\n"
                        "• Ứng dụng: Xem bảng tóm tắt ngay bên dưới để biết chính xác từng cụm màu có mức giá và tốc độ bán trung bình ra sao."
                    ),
                )
                fig_pca = ChartFactory.create_scatter_plot(
                    res.clustered_df,
                    x_col="pca_x",
                    y_col="pca_y",
                    color_col="cluster",
                    hover_name="product_name",
                    x_label="Trục đặc trưng tổng hợp 1 (PC1 — phản ánh quy mô tương tác & sức bán)",
                    y_label="Trục đặc trưng tổng hợp 2 (PC2 — phản ánh phân khúc giá & khuyến mại)",
                    height=470,
                )
                st.plotly_chart(fig_pca, width="stretch")

            with st.container(border=True):
                render_card_header(
                    title="Bảng giải nghĩa Chân dung từng Nhóm Sản phẩm",
                    subtitle="Đặc điểm trung bình của mỗi nhóm màu trên biểu đồ giúp doanh nghiệp định vị sản phẩm của mình đang thuộc nhóm nào",
                )
                profiles_data = [
                    {
                        "Mã cụm": f"Cụm {p.cluster_id} (trên biểu đồ)",
                        "Tên gọi đặc trưng": p.cluster_label,
                        "Số lượng SP": f"{format_vn_integer(p.product_count)} ({p.pct_of_total}%)",
                        "Giá bán TB": format_currency_vnd(p.avg_price),
                        "Giảm giá TB": f"{p.avg_discount}%",
                        "Điểm sao TB": f"{p.avg_rating:.2f} ★",
                        "Review TB": format_vn_integer(p.avg_reviews),
                        "Tốc độ bán / ngày": f"{p.avg_daily_sales:,.2f} sp",
                        "Ngành hàng tiêu biểu": ", ".join(p.top_categories[:2]),
                    }
                    for p in res.profiles
                ]
                st.dataframe(profiles_data, width="stretch", hide_index=True)

# ── Tab 2: Multi-Period Trend Classification (1 Chart Per Row) ────────────────
with tab_trends:
    conn = analytics_service.store.get_connection(read_only=True)
    try:
        weeks_df = conn.execute(
            "SELECT DISTINCT curr_week FROM product_period_metrics ORDER BY curr_week"
        ).df()
        available_w = [int(w) for w in weeks_df["curr_week"].tolist()] if not weeks_df.empty else []

        if not available_w:
            render_empty_state("Cần có ít nhất 1 khoảng quan sát để đánh giá xu hướng.")
        else:
            target_w = sel_week if (sel_week in available_w) else available_w[-1]
            prev_w = target_w - 1 if (target_w - 1) in available_w else None

            t_where = ["curr_week = ?", "has_anomaly = FALSE"]
            t_params: list = [target_w]
            append_category_filter(t_where, t_params, sel_cat)
            if off_only:
                t_where.append("is_official_shop = TRUE")

            curr_metrics = conn.execute(
                f"SELECT * FROM product_period_metrics WHERE {' AND '.join(t_where)}",
                t_params,
            ).df()

            prev_metrics = None
            if prev_w is not None:
                p_where = ["curr_week = ?", "has_anomaly = FALSE"]
                p_params: list = [prev_w]
                append_category_filter(p_where, p_params, sel_cat)
                if off_only:
                    p_where.append("is_official_shop = TRUE")
                prev_metrics = conn.execute(
                    f"SELECT product_key, daily_sales_rate FROM product_period_metrics WHERE {' AND '.join(p_where)}",
                    p_params,
                ).df()

            classifier = TrendClassifier()
            df_classified = classifier.classify_products(curr_metrics, previous_metrics_df=prev_metrics)

            if df_classified.empty:
                render_empty_state("Không có dữ liệu phù hợp với bộ lọc.")
            else:
                trend_summary = df_classified["trend_label"].value_counts().reset_index()
                trend_summary.columns = ["Nhóm xu hướng", "Số lượng sản phẩm"]
                tot_tr = float(trend_summary["Số lượng sản phẩm"].sum())
                trend_summary["Tỷ trọng (%)"] = (trend_summary["Số lượng sản phẩm"] / tot_tr * 100.0).round(1)

                scope_note = (
                    f"Đối chiếu tốc độ bán/ngày của Tuần {target_w} (W{target_w-1}→W{target_w}) so với Tuần {prev_w} (W{prev_w-1}→W{prev_w})"
                    if prev_w is not None
                    else f"Phân tầng theo tốc độ bán trong Tuần {target_w}"
                )

                # Chart on its own full-width row!
                with st.container(border=True):
                    render_card_header(
                        title="Cơ cấu Trạng thái Xu hướng của Sản phẩm trên thị trường",
                        subtitle=scope_note,
                        right_text="Động lượng tiêu dùng",
                        help_text=(
                            "• Ý nghĩa: Phân loại toàn bộ sản phẩm thành các nhóm sức khỏe rõ ràng: Tăng trưởng mạnh, Tăng nhẹ/Ổn định, Giảm tốc hoặc Không phát sinh đơn.\n"
                            "• Cách đọc: Quan sát tỷ lệ % nhóm 'Tăng trưởng mạnh' để biết thị trường đang có bao nhiêu phần trăm mặt hàng bứt phá doanh số so với tuần trước.\n"
                            "• Ứng dụng: Tập trung nguồn lực nhập hàng và chạy quảng cáo cho nhóm 'Tăng trưởng mạnh', đồng thời xả tồn kho nhóm suy giảm."
                        ),
                    )
                    fig_tr = ChartFactory.create_donut_chart(
                        trend_summary,
                        names_col="Nhóm xu hướng",
                        values_col="Số lượng sản phẩm",
                        height=350,
                        is_currency=False,
                    )
                    st.plotly_chart(fig_tr, width="stretch")
                    rising_rows = trend_summary[trend_summary["Nhóm xu hướng"].str.contains("Tăng", case=False, na=False)]
                    rising_pct = float(rising_rows["Tỷ trọng (%)"].sum()) if not rising_rows.empty else 0.0
                    render_concentration_footer("nhóm sản phẩm giữ đà Tăng trưởng", rising_pct)

                with st.container(border=True):
                    render_card_header(
                        title="Bảng thống kê số lượng sản phẩm theo từng Nhóm xu hướng",
                        subtitle="Tổng hợp quy mô và tỷ trọng phần trăm của từng trạng thái tiêu thụ",
                    )
                    st.dataframe(
                        trend_summary,
                        width="stretch",
                        hide_index=True,
                        column_config={
                            "Nhóm xu hướng": st.column_config.TextColumn("Nhóm xu hướng"),
                            "Số lượng sản phẩm": st.column_config.NumberColumn("Số lượng sản phẩm", format="%d"),
                            "Tỷ trọng (%)": st.column_config.NumberColumn("Tỷ trọng (%)", format="%.1f%%"),
                        },
                    )

                if "Tăng trưởng mạnh" in df_classified["trend_label"].values:
                    with st.container(border=True):
                        render_card_header(
                            title="Top 15 Sản phẩm đang bứt phá tốc độ bán nhanh nhất",
                            subtitle="Những mặt hàng có tốc độ ra đơn hàng ngày tăng vọt so với kỳ liền trước",
                            right_text="Sản phẩm bắt Trend",
                        )
                        risers = df_classified[df_classified["trend_label"] == "Tăng trưởng mạnh"].sort_values(
                            by="daily_sales_rate", ascending=False
                        ).head(15)
                        st.dataframe(
                            risers[
                                ["product_name", "category", "shop_name", "sales_delta", "daily_sales_rate", "velocity_change_pct"]
                            ],
                            width="stretch",
                            hide_index=True,
                            column_config={
                                "product_name": st.column_config.TextColumn("Tên sản phẩm", width="large"),
                                "category": st.column_config.TextColumn("Ngành hàng chính"),
                                "shop_name": st.column_config.TextColumn("Gian hàng"),
                                "sales_delta": st.column_config.NumberColumn("Lượt bán trong kỳ", format="%d"),
                                "daily_sales_rate": st.column_config.NumberColumn("Tốc độ / ngày", format="%.2f"),
                                "velocity_change_pct": st.column_config.NumberColumn("Tăng tốc so với tuần trước (%)", format="%+.1f%%"),
                            },
                        )
    finally:
        conn.close()

# ── Tab 3: Anomaly Detection (Rule-Based + Isolation Forest) ──────────────────
with tab_anomalies:
    with st.container(border=True):
        render_card_header(
            title="Hệ thống Phát hiện & Cô lập Dữ liệu Bất thường (Rule-based & AI Isolation Forest)",
            subtitle="Tự động tách riêng các bản ghi có lượt bán bị tụt âm (do hoàn/hủy đơn hoặc Tiki cập nhật lại bộ đếm) và các pha nhảy giá >150%",
            right_text="Bảo vệ độ chính xác",
            help_text=(
                "• Ý nghĩa: Dữ liệu thu thập thực tế luôn có nhiễu (ví dụ tổng đã bán tuần này thấp hơn tuần trước, hoặc shop gõ nhầm giá gấp 10 lần). Nếu cộng gộp bừa bãi sẽ làm sai lệch toàn bộ báo cáo doanh thu.\n"
                "• Cách xử lý: Hệ thống gắn cờ cô lập nhưng giữ nguyên gốc để kiểm toán minh bạch ở bảng dưới, tuyệt đối không tự ý sửa thành số 0."
            ),
        )

        a_where = ["(is_negative_sales_anomaly = TRUE OR is_price_jump_anomaly = TRUE)"]
        a_params = []
        if sel_week is not None:
            a_where.append("curr_week = ?")
            a_params.append(sel_week)
        append_category_filter(a_where, a_params, sel_cat)

        conn = analytics_service.store.get_connection(read_only=True)
        try:
            df_raw_anom = conn.execute(
                f"SELECT * FROM product_period_metrics WHERE {' AND '.join(a_where)} LIMIT 2000",
                a_params,
            ).df()
            df_clean_sample = conn.execute(
                """
                SELECT product_name, category, shop_name, price_curr as current_price,
                       COALESCE(discount_percent_curr, 0) as discount_percent, daily_sales_rate
                FROM product_period_metrics
                WHERE price_curr > 0 AND daily_sales_rate > 0 AND has_anomaly = FALSE
                LIMIT 3000
                """
            ).df()
        finally:
            conn.close()

        detector = AnomalyDetector()

        sub_rule, sub_iso = st.tabs(["Cảnh báo theo Quy tắc Nghiệp vụ", "Phát hiện Ngoại lệ bằng AI (Isolation Forest)"])

        with sub_rule:
            if df_raw_anom.empty:
                st.success("Không ghi nhận trường hợp lượt bán âm hoặc biến động giá >150% trong phạm vi lọc.")
            else:
                anom_banner = (
                    f'<div style="background:#FFFAEB;border:1px solid #FEDF89;border-left:4px solid #F79009;border-radius:8px;padding:10px 14px;margin-bottom:12px;font-size:12.5px;color:#7A2E0E;">'
                    f'Đã phát hiện và gắn cờ cô lập <b>{format_vn_integer(len(df_raw_anom))}</b> bản ghi bất thường (giữ nguyên giá trị gốc trong kho để kiểm toán minh bạch).'
                    f'</div>'
                )
                st.markdown(anom_banner, unsafe_allow_html=True)
                df_flagged = detector.detect_rule_based_anomalies(df_raw_anom)
                if "anomaly_reasons" in df_flagged.columns:
                    df_flagged["anomaly_reasons"] = df_flagged["anomaly_reasons"].apply(
                        lambda r: ", ".join(r) if isinstance(r, (list, tuple)) else str(r)
                    )
                cols = [
                    c for c in [
                        "observation_interval", "product_name", "category", "shop_name",
                        "sales_delta", "price_prev", "price_curr", "price_change_pct", "anomaly_reasons"
                    ] if c in df_flagged.columns
                ]
                st.dataframe(
                    df_flagged[cols].head(200),
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "observation_interval": st.column_config.TextColumn("Kỳ"),
                        "product_name": st.column_config.TextColumn("Tên sản phẩm", width="large"),
                        "category": st.column_config.TextColumn("Ngành hàng chính"),
                        "shop_name": st.column_config.TextColumn("Gian hàng"),
                        "sales_delta": st.column_config.NumberColumn("Chênh lệch lượt bán", format="%d"),
                        "price_prev": st.column_config.NumberColumn("Giá tuần trước", format="%.0f ₫"),
                        "price_curr": st.column_config.NumberColumn("Giá tuần này", format="%.0f ₫"),
                        "price_change_pct": st.column_config.NumberColumn("Thay đổi giá (%)", format="%+.1f%%"),
                        "anomaly_reasons": st.column_config.TextColumn("Nguyên nhân cảnh báo", width="large"),
                    },
                )

        with sub_iso:
            if len(df_clean_sample) < 50:
                render_empty_state("Chưa đủ mẫu (tối thiểu 50 bản ghi) để huấn luyện Isolation Forest.")
            else:
                df_iso = detector.detect_isolation_forest_anomalies(df_clean_sample)
                outliers = df_iso[df_iso["is_ml_anomaly"] == True].sort_values("anomaly_score")
                st.caption(
                    f"Thuật toán Isolation Forest đã quét {format_vn_integer(len(df_iso))} sản phẩm hợp lệ "
                    f"và nhận diện **{len(outliers)}** sản phẩm đặc biệt (ví dụ giá cao nhưng tốc độ bán cao đột biến so với mặt bằng chung)."
                )
                st.dataframe(
                    outliers.head(100),
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "product_name": st.column_config.TextColumn("Tên sản phẩm", width="large"),
                        "category": st.column_config.TextColumn("Ngành hàng chính"),
                        "shop_name": st.column_config.TextColumn("Gian hàng"),
                        "current_price": st.column_config.NumberColumn("Giá bán", format="%.0f ₫"),
                        "discount_percent": st.column_config.NumberColumn("Giảm giá (%)", format="%.1f%%"),
                        "daily_sales_rate": st.column_config.NumberColumn("Bán/ngày", format="%.2f"),
                        "anomaly_score": st.column_config.NumberColumn("Điểm dị biệt", format="%.4f"),
                    },
                )

render_footer()
