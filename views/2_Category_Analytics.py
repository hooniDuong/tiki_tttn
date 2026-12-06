"""Page 2: Category Analytics — Multi-Level Category Tree (L1..L5 -> Product), BCG Matrix & Dead-Stock Risk."""

from __future__ import annotations

from html import escape

import streamlit as st

from src.utils.formatters import format_currency_vnd, format_vn_compact
from src.visualization.cached_queries import (
    cached_category_growth_matrix,
    cached_category_price_dist,
    cached_category_summary,
    cached_dead_stock,
    cached_hierarchy_treemap,
    cached_subcategory_summary,
    cached_top_products,
)
from src.visualization.chart_factory import CORAL_COLOR, DANGER_COLOR, PRIMARY_COLOR, ChartFactory
from src.visualization.kpi_cards import render_kpi_card
from src.visualization.ui_components import (
    get_analytics_service,
    render_card_header,
    render_empty_state,
    render_executive_insights,
    render_footer,
    render_page_header,
    render_product_table,
    render_sidebar_filters,
)

analytics_service = get_analytics_service()
filters = render_sidebar_filters(analytics_service, show_top_filter_bar=True, show_keyword=False)

sel_week = filters.get("selected_week")
sel_cat = filters.get("selected_category")
sel_main_cat = filters.get("selected_main_category", "Tất cả")
pin_prod = filters.get("selected_product_key")
off_only = filters.get("official_only", False)
excl_anom = filters.get("exclude_anomalies", True)

render_page_header(
    title="Phân tích Ngành hàng, Cây Phân cấp Đa tầng & Ma trận Cơ hội BCG",
    subtitle="Khám phá từ 26 ngành chính xuyên qua các tầng ngành con (Cấp 2 → Cấp 3 → Cấp 4 → Cấp 5+ → Sản phẩm), định vị Ma trận BCG và kiểm soát rủi ro tồn kho 0 đơn",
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

df_dead = cached_dead_stock(official_only=off_only)

# ── Executive Insights (#6, #3, #8) ──────────────────────────────────────────
top_vol_row = df_cat.sort_values("total_sales_delta", ascending=False).iloc[0]
top_rev_row = df_cat.sort_values("estimated_revenue", ascending=False).iloc[0]
stars_cnt = int((df_cat["bcg_quadrant"].str.startswith("Ngôi sao")).sum())
worst_dead_txt = ""
if not df_dead.empty:
    w_row = df_dead.iloc[0]
    worst_dead_txt = f"Ngành có tỷ lệ chôn vốn (0 đơn liên tiếp nhiều tuần) cao nhất là <b>{escape(str(w_row['category']))} ({w_row['dead_stock_pct']}%)</b>."

render_executive_insights(
    [
        f"<b>Ngành trụ cột:</b> <b>{escape(str(top_rev_row['category']))}</b> dẫn đầu doanh số ({format_vn_compact(top_rev_row['estimated_revenue'], is_currency=True)}), trong khi <b>{escape(str(top_vol_row['category']))}</b> dẫn đầu số lượng đơn vị tiêu thụ ({format_vn_compact(top_vol_row['total_sales_delta'])} sp).",
        f"<b>Định vị Ma trận BCG:</b> Hiện có <b>{stars_cnt}/{len(df_cat)}</b> ngành hàng nằm trong nhóm <b>Ngôi sao (Quy mô lớn &amp; Tăng trưởng nhanh)</b> đáng ưu tiên mở rộng vốn nhập hàng.",
        f"<b>Cảnh báo tồn đọng (Dead-Stock):</b> {worst_dead_txt} Hãy dùng bộ lọc phân cấp đa tầng phía trên để khoan sâu tới đúng ngách con đang có sức mua thật.",
    ]
)

# ── Top KPIs ─────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        title="Ngành dẫn đầu Doanh số",
        value=str(top_rev_row["category"]),
        growth_pct=top_rev_row.get("revenue_growth_pct"),
        subtext=f"Doanh số: {format_vn_compact(top_rev_row['estimated_revenue'], is_currency=True)}",
        icon_type="revenue",
    )
with k2:
    render_kpi_card(
        title="Ngành dẫn đầu Lượt bán",
        value=str(top_vol_row["category"]),
        growth_pct=top_vol_row.get("sales_growth_pct"),
        subtext=f"Lượt bán: {format_vn_compact(top_vol_row['total_sales_delta'])} sp",
        icon_type="sales",
    )
with k3:
    render_kpi_card(
        title="Số ngành nhóm 'Ngôi sao' (BCG)",
        value=f"{stars_cnt} / {len(df_cat)} ngành",
        subtext="Quy mô lớn & tốc độ tăng trên trung vị",
        icon_type="trend",
    )
with k4:
    avg_dead = float(df_dead["dead_stock_pct"].mean()) if not df_dead.empty else 0.0
    render_kpi_card(
        title="Tỷ lệ tồn kho 0 đơn TB",
        value=f"{avg_dead:.1f}%",
        subtext="SP theo dõi nhiều tuần không phát sinh đơn",
        icon_type="quality",
    )

# ── Metric Mode Switcher ─────────────────────────────────────────────────────
mode_choice = st.radio(
    "Chọn chỉ tiêu hiển thị cho toàn bộ biểu đồ ngành hàng",
    options=["Doanh số ước tính", "Lượt bán"],
    horizontal=True,
)
is_rev = mode_choice == "Doanh số ước tính"
m_col = "estimated_revenue" if is_rev else "total_sales_delta"
unit_lbl = "Doanh số ước tính (VNĐ)" if is_rev else "Lượt bán tăng thêm (sản phẩm)"

# ── Chart 1 (Full Row): Interactive Multi-Level Hierarchy Treemap (L1 -> L2 -> L3 -> L4 -> Product) ──
with st.container(border=True):
    tree_scope = f"nhánh '{sel_cat}'" if (sel_cat and sel_cat != "Tất cả") else "toàn bộ 26 ngành chính"
    render_card_header(
        title=f"Sơ đồ Cây Phân cấp Đa tầng: Khoan sâu từ Ngành chính → Con → Nhánh → Ngách → Sản phẩm ({mode_choice})",
        subtitle=f"Đang hiển thị cấu trúc phân cấp của {tree_scope} — bấm trực tiếp vào bất kỳ ô màu nào trên biểu đồ để phóng to vào tầng con bên trong!",
        right_text="Click để phóng to từng tầng",
        help_text=(
            "• Ý nghĩa: Tái hiện trọn vẹn cây danh mục nhiều tầng của Tiki từ lớn nhất đến nhỏ nhất.\n"
            "• Cách tương tác: Diện tích mỗi ô tỷ lệ thuận với doanh số (hoặc lượt bán). Hãy CLICK CHUỘT vào một ngành để đi sâu vào ngành con, nhánh con cho tới tận từng sản phẩm; bấm thanh tiêu đề phía trên biểu đồ để lùi ra ngoài.\n"
            "• Ứng dụng: Nhìn thấy ngay trong 1 ngành lớn, thực chất ngách nhỏ nào mới đang nắm giữ 80% doanh thu."
        ),
    )
    df_tree = cached_hierarchy_treemap(
        week_number=sel_week,
        category=sel_cat,
        official_only=off_only,
        exclude_anomalies=excl_anom,
    )
    if not df_tree.empty and df_tree[m_col].sum() > 0:
        path_cols = (
            ["level_1", "level_2", "level_3", "level_4", "product_leaf"]
            if "product_leaf" in df_tree.columns
            else ["level_1", "level_2", "level_3"]
        )
        fig_tree = ChartFactory.create_treemap(
            df_tree,
            path_cols=path_cols,
            values_col=m_col,
            height=500,
        )
        st.plotly_chart(fig_tree, width="stretch")
    else:
        render_empty_state("Chưa có dữ liệu cây phân cấp cho điều kiện lọc hiện tại.")

# ── Chart 2 (Full Row): Dynamic Next-Level Sub-category Bar Chart ────────────
cur_depth = len([p for p in str(sel_cat).split(">") if p.strip()]) if (sel_cat and sel_cat != "Tất cả") else 0
next_lvl_num = min(cur_depth + 1, 5) if cur_depth >= 1 else 2
sub_scope_title = (
    f"Xếp hạng Nhánh con Cấp {next_lvl_num} bên trong '{sel_cat}' ({mode_choice})"
    if (sel_cat and sel_cat != "Tất cả")
    else f"Top 15 Ngành hàng con (Cấp 2) sôi động nhất toàn sàn ({mode_choice})"
)
with st.container(border=True):
    render_card_header(
        title=sub_scope_title,
        subtitle="Tự động chuyển xuống tầng con sâu hơn mỗi khi bạn chọn thêm Cấp 1, Cấp 2, Cấp 3 hoặc Cấp 4 trên thanh bộ lọc đầu trang",
        right_text=f"Phân tích Tầng {next_lvl_num}",
        help_text=(
            "• Ý nghĩa: So sánh ngang hàng các nhánh con nằm ngay bên dưới nhánh bạn đang chọn.\n"
            "• Cách đọc: Chọn Cấp 1 trên bộ lọc -> biểu đồ hiện Cấp 2; chọn tiếp Cấp 2 -> biểu đồ tự động đào sâu xuống Cấp 3, Cấp 4, Cấp 5!\n"
            "• Ứng dụng: Xác định chính xác phân khúc sản phẩm ngách có nhu cầu cao nhất."
        ),
    )
    df_sub = cached_subcategory_summary(
        week_number=sel_week,
        category=sel_cat,
        top_n=15,
        official_only=off_only,
        exclude_anomalies=excl_anom,
    )
    if not df_sub.empty and df_sub[m_col].sum() > 0:
        df_sub_plot = df_sub.copy()
        if not sel_cat or sel_cat == "Tất cả":
            df_sub_plot["sub_label"] = df_sub_plot["sub_category"] + " (" + df_sub_plot["category"] + ")"
        else:
            df_sub_plot["sub_label"] = df_sub_plot["sub_category"]
        df_sub_plot = df_sub_plot.sort_values(by=m_col, ascending=False).head(15)
        fig_sub = ChartFactory.create_horizontal_bar_chart(
            df_sub_plot,
            x_col=m_col,
            y_col="sub_label",
            x_label=unit_lbl,
            y_label=f"Danh mục tầng {next_lvl_num}",
            height=440,
            bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR,
            is_currency=is_rev,
        )
        st.plotly_chart(fig_sub, width="stretch")
    else:
        render_empty_state("Nhánh đang chọn đã là ngách lá sâu nhất — hãy xem trực tiếp danh sách sản phẩm ở cuối trang!")

# ── Chart 3 (Full Row): BCG 4-Quadrant Opportunity Matrix (#3) ───────────────
with st.container(border=True):
    render_card_header(
        title="Ma trận Cơ hội Đầu tư Ngành hàng BCG (Quy mô Doanh số × Tốc độ Tăng trưởng)",
        subtitle="Phân loại 26 ngành chính thành 4 nhóm chiến lược: Ngôi sao, Bò sữa, Ngách Tiềm năng và Cần Tái cơ cấu (độ lớn bong bóng = số gian hàng cạnh tranh)",
        right_text="Ma trận Chiến lược BCG",
        help_text=(
            "• Ý nghĩa: Công cụ kinh điển giúp ban giám đốc quyết định rót vốn vào ngành nào.\n"
            "• Cách đọc 4 góc phần tư:\n"
            "  1. Góc Phải-Trên (Xanh lá - Ngôi sao): Doanh số lớn & đang tăng trưởng mạnh -> Ưu tiên số 1 để mở rộng.\n"
            "  2. Góc Phải-Dưới (Xanh dương - Bò sữa): Doanh số rất lớn nhưng tăng trưởng chậm lại -> Khai thác dòng tiền đều đặn.\n"
            "  3. Góc Trái-Trên (Cam - Ngách Tiềm năng): Quy mô còn nhỏ nhưng tốc độ tăng vọt -> Cơ hội đón đầu xu hướng mới ít đối thủ.\n"
            "  4. Góc Trái-Dưới (Xám - Cần Tái cơ cấu): Quy mô nhỏ & tăng chậm -> Thận trọng khi nhập hàng mới."
        ),
    )
    fig_bcg = ChartFactory.create_bcg_matrix_chart(df_cat, height=500)
    st.plotly_chart(fig_bcg, width="stretch")

# ── Chart 4 (Full Row): Top 15 Main Categories Ranking ───────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Xếp hạng 15 Ngành hàng chính theo {mode_choice}",
        subtitle="So sánh tổng quy mô tiêu thụ tuyệt đối của các ngành hàng lớn nhất toàn sàn",
        right_text="Top 15 / 26 ngành chính",
        help_text=(
            "• Ý nghĩa: Xếp hạng tổng doanh thu (hoặc tổng số hàng bán ra) của từng ngành hàng chính.\n"
            "• Cách đọc: Thanh nằm trên cùng là ngành có quy mô lớn nhất toàn sàn trong kỳ đang chọn."
        ),
    )
    ranked_df = df_cat.sort_values(by=m_col, ascending=False).head(15)
    fig_bar = ChartFactory.create_horizontal_bar_chart(
        ranked_df,
        x_col=m_col,
        y_col="category",
        x_label=unit_lbl,
        y_label="Ngành hàng chính",
        height=450,
        bar_color=CORAL_COLOR if is_rev else PRIMARY_COLOR,
        is_currency=is_rev,
    )
    st.plotly_chart(fig_bar, width="stretch")

# ── Chart 5 (Full Row): Sales Efficiency Per Active Product ──────────────────
with st.container(border=True):
    render_card_header(
        title="Hiệu suất bán bình quân trên mỗi Sản phẩm có đơn (Lượt bán / SP)",
        subtitle="Trung bình 1 mặt hàng trong ngành bán được bao nhiêu chiếc — đo tốc độ quay vòng hàng thực chất",
        right_text="Sức hút / SP",
        help_text=(
            "• Ý nghĩa: Loại bỏ sự chênh lệch về số lượng bài đăng giữa các ngành để biết trung bình 1 món hàng trong ngành nào đắt khách nhất.\n"
            "• Ứng dụng: Chọn ngành có tốc độ xoay vòng đơn hàng nhanh."
        ),
    )
    sorted_eff = df_cat.sort_values(by="sales_per_product", ascending=False).head(15)
    fig_eff = ChartFactory.create_horizontal_bar_chart(
        sorted_eff,
        x_col="sales_per_product",
        y_col="category",
        x_label="Số lượng bán trung bình trên 1 sản phẩm có đơn",
        y_label="Ngành hàng chính",
        height=440,
        bar_color=PRIMARY_COLOR,
        is_currency=False,
    )
    st.plotly_chart(fig_eff, width="stretch")

# ── Chart 6 (Full Row): Dead-Stock Risk Ratio by Category (#8) ───────────────
if not df_dead.empty:
    with st.container(border=True):
        render_card_header(
            title="Cảnh báo Rủi ro Chôn vốn: Tỷ lệ Hàng tồn 0 đơn liên tiếp nhiều tuần (%)",
            subtitle="Phần trăm mã sản phẩm đăng bán xuyên suốt từ 2 kỳ trở lên nhưng hoàn toàn không phát sinh lượt mua nào",
            right_text="Quản trị Rủi ro Tồn kho",
            help_text=(
                "• Ý nghĩa: Báo cáo thông thường chỉ khoe hàng bán chạy mà giấu đi tỷ lệ hàng ế. Sơ đồ này phơi bày tỷ lệ sản phẩm 'đóng băng' (0 đơn suốt nhiều tuần) ở từng ngành.\n"
                "• Cách đọc: Thanh màu đỏ càng dài nghĩa là tỷ lệ sản phẩm đăng lên nhưng không bán được chiếc nào càng cao (thường gặp ở thời trang, phụ kiện phân mảnh mẫu mã).\n"
                "• Ứng dụng: Cảnh báo nhà kinh doanh không nhập dàn trải quá nhiều mẫu mã (SKU) ở các ngành có tỷ lệ tồn đọng trên 70%."
            ),
        )
        fig_dead = ChartFactory.create_horizontal_bar_chart(
            df_dead.head(15),
            x_col="dead_stock_pct",
            y_col="category",
            x_label="Tỷ lệ sản phẩm 0 đơn liên tiếp nhiều tuần (%)",
            y_label="Ngành hàng chính",
            height=440,
            bar_color=DANGER_COLOR,
            is_currency=False,
        )
        st.plotly_chart(fig_dead, width="stretch")

# ── Chart 7 (Full Row): Price Dispersion Box Plot ────────────────────────────
with st.container(border=True):
    render_card_header(
        title="So sánh Khoảng giá bán phổ biến giữa 10 Ngành hàng dẫn đầu (Biểu đồ Hộp)",
        subtitle="Cho biết mặt bằng giá đắt hay rẻ và độ chênh lệch giá trong từng ngành (lọc 95% sản phẩm phổ thông)",
        right_text="Mặt bằng & Độ rộng giá",
        help_text=(
            "• Ý nghĩa: Cho thấy dải giá thực tế của phần lớn sản phẩm trong từng ngành.\n"
            "• Cách đọc: Đường gạch ngang giữa hộp là Giá trung vị (50% sản phẩm rẻ hơn, 50% đắt hơn). Hộp càng dài thì dải giá càng rộng."
        ),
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
            x_label="Ngành hàng chính",
            y_label="Giá bán hiện tại (VNĐ)",
            height=430,
        )
        st.plotly_chart(fig_box, width="stretch")

# ── Chart 8 (Full Row): Multi-Period Growth Heatmap ──────────────────────────
with st.container(border=True):
    render_card_header(
        title=f"Bản đồ nhiệt Diễn biến 26 Ngành hàng chính qua các tuần ({mode_choice})",
        subtitle="Nhìn tổng thể toàn bộ 26 ngành hàng qua tất cả các tuần trên cùng một bảng màu đậm nhạt",
        right_text="Ma trận 26 ngành × Đa kỳ",
        help_text=(
            "• Ý nghĩa: Tóm tắt sức tiêu thụ của cả 26 ngành qua từng chặng tuần chỉ trong một khung hình.\n"
            "• Cách đọc: Ô màu xanh càng đậm thì doanh số / lượt bán của ngành đó ở tuần đó càng lớn."
        ),
    )
    df_growth = cached_category_growth_matrix(
        official_only=off_only, exclude_anomalies=excl_anom
    )
    if not df_growth.empty:
        pivot_df = df_growth.pivot(index="category", columns="week_number", values=m_col).fillna(0)
        col_labels = [f"Tuần {int(c)-1} → Tuần {int(c)}" for c in pivot_df.columns]
        fig_heat = ChartFactory.create_heatmap(
            df=pivot_df,
            x_labels=col_labels,
            y_labels=pivot_df.index.tolist(),
            z_values=pivot_df.values,
            height=680,
            is_currency=is_rev,
        )
        st.plotly_chart(fig_heat, width="stretch")

# ── Full Category Summary Table ──────────────────────────────────────────────
with st.container(border=True):
    hdr_l, hdr_r = st.columns([3.5, 1])
    with hdr_l:
        render_card_header(
            title="Bảng tổng hợp chi tiết 26 Ngành hàng chính & Phân nhóm BCG",
            subtitle="Đầy đủ doanh số, thị phần, tăng trưởng, tỷ lệ 0 đơn và nhãn chiến lược BCG",
        )
    with hdr_r:
        st.download_button(
            "Tải bảng ngành hàng (CSV)",
            data=df_cat.to_csv(index=False).encode("utf-8-sig"),
            file_name="tiki_category_bcg_summary.csv",
            mime="text/csv",
            width="stretch",
        )

    st.dataframe(
        df_cat.sort_values(by=m_col, ascending=False),
        width="stretch",
        hide_index=True,
        column_config={
            "category": st.column_config.TextColumn("Ngành hàng chính", width="medium"),
            "bcg_quadrant": st.column_config.TextColumn("Phân nhóm BCG", width="medium"),
            "estimated_revenue": st.column_config.NumberColumn("Doanh số ước tính (₫)", format="%.0f ₫"),
            "revenue_share_pct": st.column_config.NumberColumn("Thị phần DS (%)", format="%.2f%%"),
            "revenue_growth_pct": st.column_config.NumberColumn("Tăng trưởng DS (%)", format="%+.1f%%"),
            "total_sales_delta": st.column_config.NumberColumn("Lượt bán trong kỳ", format="%d"),
            "valid_sales_products": st.column_config.NumberColumn("SP có đơn", format="%d"),
            "zero_sales_ratio_pct": st.column_config.NumberColumn("Tỷ lệ 0 đơn (%)", format="%.1f%%"),
            "sales_per_product": st.column_config.NumberColumn("Bán TB / SP", format="%.1f"),
            "median_price": st.column_config.NumberColumn("Giá trung vị", format="%.0f ₫"),
            "shop_count": st.column_config.NumberColumn("Số gian hàng", format="%d"),
        },
    )

# ── Drill-down Products when any Category / Sub-category / Product is Selected ──
if sel_cat and sel_cat != "Tất cả":
    with st.container(border=True):
        render_card_header(
            title=f"Danh sách Sản phẩm dẫn đầu trong nhánh: {sel_cat}",
            subtitle="Tự động lọc theo đúng tầng ngành con (Cấp 1 → Cấp 5) hoặc sản phẩm cụ thể bạn đang chọn",
            right_text="Top Sản phẩm trong nhánh",
        )
        df_cat_prods = cached_top_products(
            week_number=sel_week,
            category=sel_cat,
            top_n=30,
            exclude_anomalies=excl_anom,
            official_only=off_only,
            search_keyword="",
            sort_by=m_col,
            product_key_filter=pin_prod,
        )
        render_product_table(df_cat_prods, max_rows=30, page_size=10, key_prefix="cat_drill_prods")

render_footer()
