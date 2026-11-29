"""TIKI Consumer Trend Analytics System - Application Router & Shell.

Topic: XÂY DỰNG HỆ THỐNG TỰ ĐỘNG THU THẬP VÀ PHÂN TÍCH XU HƯỚNG TIÊU DÙNG
       TRÊN NỀN TẢNG THƯƠNG MẠI ĐIỆN TỬ TIKI
Student: Dương Hữu Hưng (A48162) - ĐH Thăng Long 2026
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Tiki Intelligence — Phân tích Xu hướng Tiêu dùng",
    layout="wide",
    initial_sidebar_state="expanded",
)

from src.visualization.ui_components import (
    get_analytics_service,
    inject_custom_css,
    render_sidebar_brand,
    render_sidebar_status,
)

inject_custom_css()
render_sidebar_brand()

pages = {
    "Báo cáo tổng hợp": [
        st.Page("pages/0_Control_Center.py", title="Trung tâm Điều hành", default=True, url_path=""),
        st.Page("pages/1_Market_Overview.py", title="Báo cáo Thị trường", url_path="thi-truong"),
    ],
    "Phân tích chuyên sâu": [
        st.Page("pages/2_Category_Analytics.py", title="Phân tích Ngành hàng", url_path="nganh-hang"),
        st.Page("pages/3_Product_Analytics.py", title="Phân tích Sản phẩm", url_path="san-pham"),
        st.Page("pages/4_Pricing_Promotion.py", title="Mức giá & Khuyến mại", url_path="gia-khuyen-mai"),
        st.Page("pages/5_Rating_Review.py", title="Đánh giá & Nhận xét", url_path="danh-gia"),
        st.Page("pages/6_Brand_Seller.py", title="Thương hiệu & Gian hàng", url_path="thuong-hieu-gian-hang"),
    ],
    "Mô hình & Quản trị": [
        st.Page("pages/7_Advanced_Analytics.py", title="Phân tích Nâng cao & ML", url_path="hoc-may"),
        st.Page("pages/8_Data_Quality.py", title="Chất lượng & Nguồn dữ liệu", url_path="chat-luong-du-lieu"),
    ],
}

pg = st.navigation(pages, position="sidebar", expanded=True)

analytics_service = get_analytics_service()
render_sidebar_status(analytics_service)

pg.run()
