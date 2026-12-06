"""Page 8: Data Quality & System Monitoring."""

from __future__ import annotations

import streamlit as st

from src.utils.formatters import format_vn_compact, format_vn_integer
from src.visualization.cached_queries import cached_discovered_files, cached_quality_audit
from src.visualization.chart_factory import PRIMARY_COLOR, ChartFactory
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
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=False, show_keyword=False)

render_page_header(
    title="Kiểm toán Chất lượng Dữ liệu & Giám sát Hệ thống",
    subtitle="Theo dõi tỷ lệ bản ghi đạt chuẩn toàn kho, kiểm tra tỷ lệ thiếu thông tin ở từng cột dữ liệu và độ phủ của 26 ngành hàng chính qua các tuần",
    badge="Phân hệ 08",
)

quality_bundle = cached_quality_audit()
audit_stats = quality_bundle["stats"]

# ── Top Audit KPI Strip ───────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Tổng bản ghi đã nạp",
        value=format_vn_compact(audit_stats["total_records_ingested"]),
        subtext=f"Qua {audit_stats['total_crawl_runs']} tuần thu thập",
        icon_type="products",
    )
with k2:
    render_kpi_card(
        title="Tỷ lệ bản ghi đạt chuẩn",
        value=f"{audit_stats['global_completeness_pct']}%",
        subtext=f"{format_vn_integer(audit_stats['valid_records'])} hợp lệ · {format_vn_integer(audit_stats['warning_records'])} cảnh báo nhẹ",
        icon_type="quality",
    )
with k3:
    render_kpi_card(
        title="Cặp sản phẩm ghép nối đa kỳ",
        value=format_vn_compact(audit_stats["matched_pairs_total"]),
        subtext="Tổng số lượt khớp mã SP giữa 2 tuần liên tiếp",
        icon_type="sales",
    )
with k4:
    render_kpi_card(
        title="Bản ghi gắn cờ dị thường",
        value=format_vn_integer(audit_stats["anomaly_records"]),
        subtext="Đã cô lập khỏi thống kê doanh số sạch",
        icon_type="trend",
    )

tab_runs, tab_missing, tab_files = st.tabs(
    ["Lịch sử Các tuần Thu thập", "Tỷ lệ Khuyết thiếu Trường dữ liệu", "Nguồn File & Độ phủ 26 Ngành hàng"]
)

# ── Tab 1: Quality Summary & Volume Chart (1 Chart Per Row) ───────────────────
with tab_runs:
    df_quality = quality_bundle["summary"]
    if df_quality.empty:
        render_empty_state("Chưa có báo cáo chất lượng nào được ghi nhận.")
    else:
        df_q_plot = df_quality.sort_values("week_number").copy()
        df_q_plot["week_label"] = df_q_plot["week_number"].apply(lambda w: f"Tuần {int(w)}")

        with st.container(border=True):
            render_card_header(
                title="Quy mô Bản ghi Thu thập qua từng Tuần",
                subtitle="Số lượng dòng sản phẩm hệ thống quét và chuẩn hóa thành công ở mỗi kỳ tuần",
                right_text="Sản lượng cào",
                help_text=(
                    "• Ý nghĩa: Kiểm tra tính ổn định của quy trình thu thập tự động qua từng tuần.\n"
                    "• Cách đọc: Mỗi cột thể hiện tổng số bản ghi sản phẩm thu được của tuần đó. Nếu một tuần sụt giảm đột ngột, có thể một số ngành bị lỗi mạng khi cào.\n"
                    "• Ứng dụng: Đảm bảo quy mô mẫu giữa các tuần tương đương nhau trước khi so sánh tăng trưởng."
                ),
            )
            fig_q = ChartFactory.create_vertical_bar_chart(
                df_q_plot,
                x_col="week_label",
                y_col="total_records",
                x_label="Kỳ thu thập",
                y_label="Tổng số bản ghi sản phẩm",
                height=330,
                bar_color=PRIMARY_COLOR,
                is_currency=False,
            )
            st.plotly_chart(fig_q, width="stretch")

        with st.container(border=True):
            hdr_l, hdr_r = st.columns([3.5, 1])
            with hdr_l:
                render_card_header(
                    title="Bảng Báo cáo Kiểm toán Chất lượng Dữ liệu theo Tuần",
                    subtitle="Chi tiết số bản ghi đạt chuẩn, cảnh báo nhẹ (thiếu trường phụ), trùng lặp và độ đầy đủ thông tin",
                )
            with hdr_r:
                csv_data = df_quality.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    label="Tải báo cáo (CSV)",
                    data=csv_data,
                    file_name="tiki_data_quality_report.csv",
                    mime="text/csv",
                    width="stretch",
                )

            display_cols = [
                c for c in [
                    "week_number", "source_file", "crawl_run_id", "total_records",
                    "valid_records", "warning_records", "invalid_records",
                    "duplicate_records", "completeness_rate", "anomalies_detected", "generated_at",
                ] if c in df_quality.columns
            ]
            st.dataframe(
                df_quality[display_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "week_number": st.column_config.NumberColumn("Tuần", format="Tuần %d"),
                    "source_file": st.column_config.TextColumn("Tên File nguồn"),
                    "crawl_run_id": st.column_config.TextColumn("Mã phiên xử lý"),
                    "total_records": st.column_config.NumberColumn("Tổng bản ghi", format="%d"),
                    "valid_records": st.column_config.NumberColumn("Đạt chuẩn", format="%d"),
                    "warning_records": st.column_config.NumberColumn("Cảnh báo nhẹ", format="%d"),
                    "invalid_records": st.column_config.NumberColumn("Không hợp lệ", format="%d"),
                    "duplicate_records": st.column_config.NumberColumn("Trùng lặp", format="%d"),
                    "completeness_rate": st.column_config.NumberColumn("Độ đầy đủ (%)", format="%.2f%%"),
                    "anomalies_detected": st.column_config.NumberColumn("Dị thường", format="%d"),
                    "generated_at": st.column_config.TextColumn("Thời gian kiểm toán"),
                },
            )

# ── Tab 2: Missing Values Heatmap ─────────────────────────────────────────────
with tab_missing:
    with st.container(border=True):
        render_card_header(
            title="Ma trận Tỷ lệ Khuyết thiếu (%) theo từng Trường dữ liệu",
            subtitle="Màu càng nhạt (gần 0.0%) nghĩa là trường dữ liệu đó càng đầy đủ; màu đỏ đậm chỉ ra cột hay bị trống khi thu thập",
            right_text="Độ đầy đủ 18 trường",
            help_text=(
                "• Ý nghĩa: Giúp quản trị viên biết cột thông tin nào (ví dụ Thương hiệu, Giá gốc, Tuổi gian hàng) đang bị khuyết trên trang Tiki.\n"
                "• Cách đọc: Giá trị 0.0% nghĩa là 100% sản phẩm đều có đầy đủ thông tin ở cột đó; tỷ lệ càng cao màu đỏ càng đậm.\n"
                "• Ứng dụng: Kiểm chứng tính minh bạch — hệ thống giữ nguyên giá trị trống (NULL) chứ không tự điền số 0 làm sai lệch trung bình."
            ),
        )

        matrix_df = quality_bundle["matrix"]
        if matrix_df.empty:
            render_empty_state("Chưa có dữ liệu ma trận khuyết thiếu.")
        else:
            styled = matrix_df.style.format("{:.1f}%").background_gradient(cmap="Reds", vmin=0, vmax=100)
            st.dataframe(styled, width="stretch")

# ── Tab 3: File Discovery & 26-Category Coverage ──────────────────────────────
with tab_files:
    with st.container(border=True):
        render_card_header(
            title="Danh sách Tệp dữ liệu Nguồn đã nhận diện (Data_Tiki_TuanN)",
            subtitle="Tự động quét và kiểm tra trùng lặp từ thư mục cục bộ hoặc Google Drive API",
            right_text="File Discovery",
        )

        file_data = cached_discovered_files()
        if not file_data:
            render_empty_state("Chưa phát hiện file Data_Tiki_TuanN nào.")
        else:
            st.dataframe(file_data, width="stretch", hide_index=True)

    with st.container(border=True):
        render_card_header(
            title="Bảng Kiểm tra Độ phủ 26 Ngành hàng chính qua từng Tuần",
            subtitle="Đối chiếu số lượng sản phẩm thu thập được ở mỗi ngành qua các tuần để phát hiện ngay nếu có ngành bị sót sheet",
            right_text="26 Ngành hàng × 5 Tuần",
            help_text=(
                "• Ý nghĩa: Xác nhận cả 26 ngành hàng chính đều được thu thập liên tục, đầy đủ ở mọi tuần.\n"
                "• Cách đọc: Mỗi dòng là 1 trong 26 ngành hàng chính đã chuẩn hóa; mỗi cột là số lượng sản phẩm thu được ở tuần tương ứng."
            ),
        )
        conn = analytics_service.store.get_connection(read_only=True)
        try:
            cov_df = conn.execute(
                """
                SELECT category, week_number, COUNT(*) as record_count
                FROM clean_product_snapshots
                WHERE category IS NOT NULL
                GROUP BY category, week_number
                ORDER BY category, week_number
                """
            ).df()
        finally:
            conn.close()

        if cov_df.empty:
            render_empty_state("Chưa có dữ liệu độ phủ ngành hàng.")
        else:
            piv_cov = cov_df.pivot(index="category", columns="week_number", values="record_count").fillna(0).astype(int)
            piv_cov.columns = [f"Tuần {int(c)}" for c in piv_cov.columns]
            st.dataframe(piv_cov, width="stretch")

render_footer()
