"""Page 7: Advanced Analytics & Machine Learning."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.ml.anomaly_detection import AnomalyDetector
from src.ml.clustering import ProductClusterer
from src.ml.trend_classifier import TrendClassifier
from src.utils.formatters import format_currency_vnd, format_vn_compact, format_vn_integer
from src.visualization.chart_factory import ChartFactory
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
    title="Phân tích Nâng cao & Học máy (Machine Learning)",
    subtitle="Ứng dụng K-Means Clustering 5 chiều, giảm chiều PCA 2D, phân loại động lượng xu hướng và Isolation Forest phát hiện dị thường",
    badge="Phân hệ 07",
)

tab_kmeans, tab_trends, tab_anomalies = st.tabs(
    ["Phân cụm K-Means & PCA", "Phân loại Xu hướng Đa kỳ", "Phát hiện Dữ liệu Bất thường"]
)

# ── Tab 1: K-Means Clustering & PCA ───────────────────────────────────────────
with tab_kmeans:
    with st.container(border=True):
        render_card_header(
            "Phân cụm Sản phẩm (K-Means Clustering + PCA 2D)",
            "Sử dụng 5 đặc trưng chuẩn hóa (log1p + StandardScaler): Giá bán, % Giảm giá, Điểm sao, Số review và Tốc độ bán/ngày",
            "Scikit-learn",
        )

        where = ["price_curr > 0", "daily_sales_rate >= 0", "has_anomaly = FALSE"]
        params = []
        if sel_week is not None:
            where.append("curr_week = ?")
            params.append(sel_week)
        if sel_cat and sel_cat != "Tất cả":
            where.append("category = ?")
            params.append(sel_cat)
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
                f"Chưa đủ dữ liệu mẫu (hiện có {len(df_cluster_input)} sản phẩm, yêu cầu tối thiểu 50) để chạy thuật toán K-Means."
            )
        else:
            if len(df_cluster_input) > 3000:
                df_cluster_sample = df_cluster_input.sample(n=3000, random_state=42).copy()
                sample_note = f"Lấy mẫu ngẫu nhiên 3.000 / {format_vn_integer(len(df_cluster_input))} sản phẩm để tối ưu tốc độ dựng PCA"
            else:
                df_cluster_sample = df_cluster_input.copy()
                sample_note = f"Toàn bộ {format_vn_integer(len(df_cluster_sample))} sản phẩm đủ điều kiện"

            c_k1, c_k2 = st.columns([1.2, 2.8])
            with c_k1:
                k_choice = st.slider("Số lượng cụm phân tách (K)", min_value=2, max_value=6, value=4, step=1)
            with c_k2:
                st.caption(f"**Phạm vi mẫu:** {sample_note}")

            clusterer = ProductClusterer(min_samples=50)
            res = clusterer.fit_optimal_clusters(df_cluster_sample, k_range=(k_choice, k_choice))

            if res:
                var_pct = sum(res.pca_explained_variance) * 100.0
                mk1, mk2, mk3 = st.columns(3)
                with mk1:
                    render_kpi_card("Số cụm cấu hình", f"K = {res.k}", subtext="Phân tách trên không gian 5 chiều", icon_type="products")
                with mk2:
                    render_kpi_card("Chỉ số Silhouette Score", f"{res.silhouette:.4f}", subtext="Độ gắn kết & tách biệt cụm", icon_type="quality")
                with mk3:
                    render_kpi_card("Phương sai giải thích (PCA 2D)", f"{var_pct:.1f}%", subtext=f"PC1: {res.pca_explained_variance[0]*100:.1f}% · PC2: {res.pca_explained_variance[1]*100:.1f}%", icon_type="trend")

                fig_pca = ChartFactory.create_scatter_plot(
                    res.clustered_df,
                    x_col="pca_x",
                    y_col="pca_y",
                    color_col="cluster",
                    hover_name="product_name",
                    title="Không gian phân cụm 2D sau khi giảm chiều bằng PCA",
                    x_label="Thành phần chính 1 (PC1)",
                    y_label="Thành phần chính 2 (PC2)",
                    height=470,
                )
                st.plotly_chart(fig_pca, width="stretch")

                st.markdown("**Hồ sơ đặc trưng từng cụm sản phẩm (Cluster Profiles):**")
                profiles_data = [
                    {
                        "Cụm": f"Cụm {p.cluster_id + 1}",
                        "Nhãn phân khúc": p.cluster_label,
                        "Quy mô": f"{format_vn_integer(p.product_count)} ({p.pct_of_total}%)",
                        "Giá trung bình": format_currency_vnd(p.avg_price),
                        "Giảm giá TB": f"{p.avg_discount}%",
                        "Điểm sao TB": f"{p.avg_rating:.2f}",
                        "Review TB": format_vn_integer(p.avg_reviews),
                        "Tốc độ bán / ngày": f"{p.avg_daily_sales:,.2f}",
                        "Ngành hàng đại diện": ", ".join(p.top_categories[:2]),
                    }
                    for p in res.profiles
                ]
                st.dataframe(profiles_data, width="stretch", hide_index=True)

# ── Tab 2: Multi-Period Trend Classification ──────────────────────────────────
with tab_trends:
    with st.container(border=True):
        render_card_header(
            "Phân loại Xu hướng Tiêu dùng (Trend Momentum Classification)",
            "Đối chiếu tốc độ bán hàng ngày (Daily Sales Rate) giữa kỳ đang chọn và kỳ liền trước để nhận diện sản phẩm bứt phá hay suy giảm",
            "Momentum Model",
        )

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
                if sel_cat and sel_cat != "Tất cả":
                    t_where.append("category = ?")
                    t_params.append(sel_cat)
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
                    if sel_cat and sel_cat != "Tất cả":
                        p_where.append("category = ?")
                        p_params.append(sel_cat)
                    if off_only:
                        p_where.append("is_official_shop = TRUE")
                    prev_metrics = conn.execute(
                        f"SELECT product_key, daily_sales_rate FROM product_period_metrics WHERE {' AND '.join(p_where)}",
                        p_params,
                    ).df()

                if prev_w is not None:
                    st.caption(f"Đang đối chiếu tốc độ bán/ngày của **Tuần {target_w}** (W{target_w-1}→W{target_w}) so với **Tuần {prev_w}** (W{prev_w-1}→W{prev_w}).")
                else:
                    st.caption(f"Đang phân tầng theo phân vị tốc độ bán trong **Tuần {target_w}** (chưa có khoảng liền trước để so sánh WoW).")

                classifier = TrendClassifier()
                df_classified = classifier.classify_products(curr_metrics, previous_metrics_df=prev_metrics)

                if df_classified.empty:
                    render_empty_state("Không có dữ liệu phù hợp với bộ lọc.")
                else:
                    trend_summary = df_classified["trend_label"].value_counts().reset_index()
                    trend_summary.columns = ["Nhóm xu hướng", "Số lượng sản phẩm"]
                    tot_tr = trend_summary["Số lượng sản phẩm"].sum()
                    trend_summary["Tỷ trọng (%)"] = (trend_summary["Số lượng sản phẩm"] / tot_tr * 100.0).round(1)

                    c_tr1, c_tr2 = st.columns([1, 1.2])
                    with c_tr1:
                        st.dataframe(
                            trend_summary,
                            width="stretch",
                            hide_index=True,
                            column_config={
                                "Nhóm xu hướng": st.column_config.TextColumn("Nhóm xu hướng"),
                                "Số lượng sản phẩm": st.column_config.NumberColumn("Số sản phẩm", format="%d"),
                                "Tỷ trọng (%)": st.column_config.NumberColumn("Tỷ trọng", format="%.1f%%"),
                            },
                        )
                    with c_tr2:
                        fig_tr = ChartFactory.create_donut_chart(
                            trend_summary,
                            names_col="Nhóm xu hướng",
                            values_col="Số lượng sản phẩm",
                            height=330,
                        )
                        st.plotly_chart(fig_tr, width="stretch")

                    # Top rising products table
                    if "Tăng trưởng mạnh" in df_classified["trend_label"].values:
                        st.markdown("**Top sản phẩm có gia tốc tăng trưởng mạnh nhất:**")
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
                                "category": st.column_config.TextColumn("Ngành hàng"),
                                "shop_name": st.column_config.TextColumn("Gian hàng"),
                                "sales_delta": st.column_config.NumberColumn("Lượt bán trong kỳ", format="%d"),
                                "daily_sales_rate": st.column_config.NumberColumn("Tốc độ / ngày", format="%.2f"),
                                "velocity_change_pct": st.column_config.NumberColumn("Gia tốc (%)", format="%+.1f%%"),
                            },
                        )
        finally:
            conn.close()

# ── Tab 3: Anomaly Detection (Rule-Based + Isolation Forest) ──────────────────
with tab_anomalies:
    with st.container(border=True):
        render_card_header(
            "Phát hiện Bất thường Dữ liệu (Rule-based & Isolation Forest)",
            "Nhận diện lượt bán tích lũy bị sụt giảm (âm), nhảy giá >150% và các điểm dị biệt đa biến bằng Isolation Forest",
            "Kiểm toán dị thường",
        )

        a_where = ["(is_negative_sales_anomaly = TRUE OR is_price_jump_anomaly = TRUE)"]
        a_params = []
        if sel_week is not None:
            a_where.append("curr_week = ?")
            a_params.append(sel_week)
        if sel_cat and sel_cat != "Tất cả":
            a_where.append("category = ?")
            a_params.append(sel_cat)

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

        sub_rule, sub_iso = st.tabs(["Cảnh báo Luật thống kê (Rule-based)", "Ngoại lệ đa biến (Isolation Forest)"])

        with sub_rule:
            if df_raw_anom.empty:
                st.success("Không ghi nhận trường hợp lượt bán âm hoặc biến động giá >150% trong phạm vi lọc.")
            else:
                st.markdown(
                    f"""
                    <div style="background:#FFFAEB;border:1px solid #FEDF89;border-left:4px solid #F79009;border-radius:8px;padding:10px 14px;margin-bottom:12px;font-size:12.5px;color:#7A2E0E;">
                        Đã phát hiện và gắn cờ cô lập <b>{format_vn_integer(len(df_raw_anom))}</b> bản ghi bất thường (giữ nguyên giá trị thực tế trong kho, không tự động gán về 0).
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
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
                        "category": st.column_config.TextColumn("Ngành hàng"),
                        "shop_name": st.column_config.TextColumn("Gian hàng"),
                        "sales_delta": st.column_config.NumberColumn("Sales Delta", format="%d"),
                        "price_prev": st.column_config.NumberColumn("Giá trước", format="%.0f ₫"),
                        "price_curr": st.column_config.NumberColumn("Giá sau", format="%.0f ₫"),
                        "price_change_pct": st.column_config.NumberColumn("Thay đổi giá (%)", format="%+.1f%%"),
                        "anomaly_reasons": st.column_config.TextColumn("Nguyên nhân gắn cờ", width="large"),
                    },
                )

        with sub_iso:
            if len(df_clean_sample) < 50:
                render_empty_state("Chưa đủ mẫu (tối thiểu 50 bản ghi) để huấn luyện Isolation Forest.")
            else:
                df_iso = detector.detect_isolation_forest_anomalies(df_clean_sample)
                outliers = df_iso[df_iso["is_ml_anomaly"] == True].sort_values("anomaly_score")
                st.caption(
                    f"Isolation Forest (contamination=2%) đã quét {format_vn_integer(len(df_iso))} sản phẩm hợp lệ "
                    f"và nhận diện **{len(outliers)}** sản phẩm có tổ hợp Giá / Giảm giá / Tốc độ bán khác biệt so với mặt bằng chung."
                )
                st.dataframe(
                    outliers.head(100),
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "product_name": st.column_config.TextColumn("Tên sản phẩm", width="large"),
                        "category": st.column_config.TextColumn("Ngành hàng"),
                        "shop_name": st.column_config.TextColumn("Gian hàng"),
                        "current_price": st.column_config.NumberColumn("Giá bán", format="%.0f ₫"),
                        "discount_percent": st.column_config.NumberColumn("Giảm giá (%)", format="%.1f%%"),
                        "daily_sales_rate": st.column_config.NumberColumn("Bán/ngày", format="%.2f"),
                        "anomaly_score": st.column_config.NumberColumn("Điểm dị biệt", format="%.4f"),
                    },
                )

render_footer()
