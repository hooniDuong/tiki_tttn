"""Executive Multi-Sheet Excel Report Exporter (Improvement #10).

Generates a formatted 6-sheet commercial BI Excel workbook (.xlsx) ready for weekly management meetings.
"""

from __future__ import annotations

import io
from typing import Any, Optional

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.services.analytics_service import AnalyticsService


class ExecutiveReportExporter:
    """Builds a downloadable multi-sheet .xlsx Executive Pack."""

    @staticmethod
    def build_excel_pack(
        service: AnalyticsService,
        week_number: Optional[int] = None,
        category: Optional[str] = None,
        official_only: bool = False,
        exclude_anomalies: bool = True,
    ) -> bytes:
        kpis = service.market.get_market_overview_kpis(
            week_number=week_number,
            category=category,
            official_only=official_only,
            exclude_anomalies=exclude_anomalies,
            all_periods=(week_number is None),
        )
        df_kpi = pd.DataFrame(
            [
                {"Chỉ tiêu Quản trị": "Kỳ báo cáo", "Giá trị": kpis.get("period_label", "")},
                {"Chỉ tiêu Quản trị": "Phạm vi ngành hàng lọc", "Giá trị": category or "Tất cả 26 ngành chính"},
                {"Chỉ tiêu Quản trị": "Doanh số ước tính (Giá bình quân 2 đầu kỳ - VNĐ)", "Giá trị": round(kpis.get("estimated_revenue", 0))},
                {"Chỉ tiêu Quản trị": "Biên độ Doanh số Tối thiểu (VNĐ)", "Giá trị": round(kpis.get("revenue_min", 0))},
                {"Chỉ tiêu Quản trị": "Biên độ Doanh số Tối đa (VNĐ)", "Giá trị": round(kpis.get("revenue_max", 0))},
                {"Chỉ tiêu Quản trị": "Doanh số hiệu chỉnh làm tròn 1k+/5k+ (VNĐ)", "Giá trị": round(kpis.get("adjusted_revenue", 0))},
                {"Chỉ tiêu Quản trị": "Tổng lượt bán tăng thêm (sản phẩm)", "Giá trị": kpis.get("total_sales_delta", 0)},
                {"Chỉ tiêu Quản trị": "Lượt bán hiệu chỉnh 1k+/5k+ (sản phẩm)", "Giá trị": kpis.get("adjusted_sales_delta", 0)},
                {"Chỉ tiêu Quản trị": "Tăng trưởng doanh số so với kỳ trước (%)", "Giá trị": kpis.get("revenue_growth_pct")},
                {"Chỉ tiêu Quản trị": "Số sản phẩm có phát sinh đơn", "Giá trị": kpis.get("active_sales_products", 0)},
                {"Chỉ tiêu Quản trị": "Tỷ lệ sản phẩm không phát sinh đơn / tồn đọng (%)", "Giá trị": kpis.get("zero_sales_ratio_pct", 0.0)},
                {"Chỉ tiêu Quản trị": "Số gian hàng có phát sinh đơn", "Giá trị": kpis.get("active_sales_shops", 0)},
            ]
        )

        df_cat_bcg = service.category.get_category_summary_table(
            week_number=week_number, official_only=official_only, exclude_anomalies=exclude_anomalies
        )
        df_top_prods = service.product.get_top_products_by_sales_delta(
            week_number=week_number,
            category=category,
            top_n=100,
            exclude_anomalies=exclude_anomalies,
            official_only=official_only,
            sort_by="estimated_revenue",
        )
        fake_audit = service.pricing.get_fake_discount_audit(
            week_number=week_number, category=category, official_only=official_only, top_n=100
        )
        hhi_bundle = service.seller.get_market_concentration_hhi(
            week_number=week_number, category=category
        )
        df_dead = service.category.get_dead_stock_by_category(official_only=official_only)

        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            sheets_map = [
                ("1_Tong_Quan_KPI", df_kpi),
                ("2_Ma_Tran_Nganh_BCG", df_cat_bcg),
                ("3_Top_100_San_Pham", df_top_prods),
                ("4_Canh_Bao_Giam_Gia_Ao", fake_audit.get("flagged_fake_discounts", pd.DataFrame())),
                ("5_Chi_So_Doc_Quyen_HHI", hhi_bundle.get("category_hhi_table", pd.DataFrame())),
                ("6_Rui_Ro_Ton_Kho", df_dead),
            ]
            hdr_fill = PatternFill(start_color="0B74E5", end_color="0B74E5", fill_type="solid")
            hdr_font = Font(color="FFFFFF", bold=True, size=11)

            for sname, df_s in sheets_map:
                out_df = df_s if (df_s is not None and not df_s.empty) else pd.DataFrame({"Ghi chú": ["Không có bản ghi trong phạm vi lọc"]})
                out_df.to_excel(writer, sheet_name=sname, index=False)
                ws = writer.sheets[sname]
                for col_idx, col_cells in enumerate(ws.columns, start=1):
                    ws.cell(row=1, column=col_idx).fill = hdr_fill
                    ws.cell(row=1, column=col_idx).font = hdr_font
                    ws.cell(row=1, column=col_idx).alignment = Alignment(horizontal="center", vertical="center")
                    max_len = max(
                        (len(str(cell.value or "")) for cell in col_cells[:60]),
                        default=12,
                    )
                    ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 14), 48)
                ws.freeze_panes = "A2"

        return buf.getvalue()
