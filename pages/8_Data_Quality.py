"""Page 8: Data Quality & System Monitoring."""

from __future__ import annotations

import streamlit as st

from src.ingestion.file_discovery import FileDiscovery
from src.utils.formatters import format_vn_compact, format_vn_integer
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
    subtitle="Theo dõi tỷ lệ hợp lệ toàn kho, bản đồ nhiệt giá trị khuyết thiếu theo trường dữ liệu và trạng thái các file thu thập",
    badge="Phân hệ 08",
)

audit_stats = analytics_service.quality.get_system_audit_stats()

# ── Top Audit KPI Strip ───────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Tổng bản ghi đã nạp",
        value=format_vn_compact(audit_stats["total_records_ingested"]),
        subtext=f"Qua {audit_stats['total_crawl_runs']} kỳ quan sát",
        icon_type="products",
    )
with k2:
    render_kpi_card(
        title="Tỷ lệ bản ghi đạt chuẩn",
        value=f"{audit_stats['global_completeness_pct']}%",
        subtext=f"{format_vn_integer(audit_stats['valid_records'])} hợp lệ · {format_vn_integer(audit_stats['warning_records'])} cảnh báo",
        icon_type="quality",
    )
with k3:
    render_kpi_card(
        title="Cặp sản phẩm đối sánh đa kỳ",
        value=format_vn_compact(audit_stats["matched_pairs_total"]),
        subtext="Tổng số lượt ghép cặp W(t-1) → W(t)",
        icon_type="sales",
    )
with k4:
    render_kpi_card(
        title="Bản ghi gắn cờ dị thường",
        value=format_vn_integer(audit_stats["anomaly_records"]),
        subtext="Được cô lập khỏi tổng sản lượng sạch",
        icon_type="trend",
    )

tab_runs, tab_missing, tab_files = st.tabs(
    ["Lịch sử Các kỳ Thu thập", "Bản đồ Khuyết thiếu Dữ liệu", "Khám phá File & Độ phủ Ngành"]
)

# ── Tab 1: Quality Summary ────────────────────────────────────────────────────
with tab_runs:
    with st.container(border=True):
        hdr_l, hdr_r = st.columns([3.5, 1])
        with hdr_l:
            render_card_header(
                "Báo cáo Chất lượng Dữ liệu theo từng Kỳ quan sát",
                "Tổng hợp số lượng bản ghi hợp lệ, cảnh báo nhẹ, bản ghi lỗi, trùng lặp và độ đầy đủ thông tin",
            )
        df_quality = analytics_service.quality.get_quality_summary_table()

        if df_quality.empty:
            render_empty_state("Chưa có báo cáo chất lượng nào được ghi nhận.")
        else:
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
                    "crawl_run_id": st.column_config.TextColumn("Mã phiên xử lý (Run ID)"),
                    "total_records": st.column_config.NumberColumn("Tổng bản ghi", format="%d"),
                    "valid_records": st.column_config.NumberColumn("Đạt chuẩn", format="%d"),
                    "warning_records": st.column_config.NumberColumn("Cảnh báo nhẹ", format="%d"),
                    "invalid_records": st.column_config.NumberColumn("Không hợp lệ", format="%d"),
                    "duplicate_records": st.column_config.NumberColumn("Trùng lặp", format="%d"),
                    "completeness_rate": st.column_config.NumberColumn("Độ đầy đủ (%)", format="%.2f%%"),
                    "anomalies_detected": st.column_config.NumberColumn("Cảnh báo dị thường", format="%d"),
                    "generated_at": st.column_config.TextColumn("Thời gian kiểm toán"),
                },
            )

# ── Tab 2: Missing Values Heatmap ─────────────────────────────────────────────
with tab_missing:
    with st.container(border=True):
        render_card_header(
            "Ma trận Tỷ lệ Giá trị Khuyết thiếu (%) theo Trường dữ liệu",
            "Theo dõi sự cải thiện chất lượng cào n8n từ các tuần đầu tiên đến các tuần gần đây (tỷ lệ thấp = dữ liệu đầy đủ)",
            "Missingness Matrix",
        )

        matrix_df = analytics_service.quality.get_missing_values_matrix()
        if matrix_df.empty:
            render_empty_state("Chưa có dữ liệu ma trận khuyết thiếu.")
        else:
            styled = matrix_df.style.format("{:.1f}%").background_gradient(cmap="Reds", vmin=0, vmax=100)
            st.dataframe(styled, width="stretch")

# ── Tab 3: File Discovery & Category Coverage ─────────────────────────────────
with tab_files:
    with st.container(border=True):
        render_card_header(
            "Khám phá File Data_Tiki_TuanN",
            "Tự động quét và nhận diện cấu trúc file từ Google Drive API hoặc thư mục cục bộ",
            "File Discovery",
        )

        discovery = FileDiscovery()
        files = discovery.discover_files()

        if not files:
            render_empty_state("Chưa phát hiện file Data_Tiki_TuanN nào.")
        else:
            file_data = [
                {
                    "Tuần": f"Tuần {f.week_number}",
                    "Tên File": f.file_name,
                    "Nguồn dữ liệu": "Google Drive" if f.source_type == "google_drive" else "Local Excel (.xlsx)",
                    "Dung lượng (MB)": f"{f.size / (1024 * 1024):.2f} MB" if f.size else "N/A",
                    "Trạng thái": "Trùng lặp" if f.is_duplicate else "Duy nhất (Hợp lệ)",
                    "Ghi chú": f.status_note,
                }
                for f in files
            ]
            st.dataframe(file_data, width="stretch", hide_index=True)

    with st.container(border=True):
        render_card_header(
            "Độ phủ 26 Ngành hàng qua từng Tuần thu thập",
            "Kiểm tra tính liên tục của từng ngành hàng giữa các kỳ để phát hiện sheet thiếu nếu có",
            "Category Coverage",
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
