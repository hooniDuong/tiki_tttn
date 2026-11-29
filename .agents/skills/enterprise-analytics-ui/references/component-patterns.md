# Component Patterns for Streamlit BI Dashboards

## 1. Custom Sidebar Navigation (Replacing Default `stSidebarNav`)

Hide raw filename navigation (`[data-testid="stSidebarNav"] { display: none !important; }`) and render grouped `st.page_link` items with clean Vietnamese labels:
- **TỔNG QUAN**: Trung tâm điều hành (`app.py`), Báo cáo Thị trường (`pages/1_Market_Overview.py`)
- **PHÂN TÍCH NGHIỆP VỤ**: Ngành hàng (`pages/2_Category_Analytics.py`), Sản phẩm (`pages/3_Product_Analytics.py`), Mức giá & Khuyến mại (`pages/4_Pricing_Promotion.py`), Đánh giá & Nhận xét (`pages/5_Rating_Review.py`), Thương hiệu & Gian hàng (`pages/6_Brand_Seller.py`)
- **MÔ HÌNH & DỮ LIỆU**: Phân tích Nâng cao & ML (`pages/7_Advanced_Analytics.py`), Chất lượng Dữ liệu (`pages/8_Data_Quality.py`)

## 2. Section & Card Headers with Vertical Accent Bar

```html
<!-- Section Header -->
<div class="bi-section-header">
  <span class="bi-accent-bar"></span>
  <div>
    <div class="bi-section-title">Tổng quan thị trường</div>
    <div class="bi-section-sub">Kỳ quan sát: Tuần 4 → Tuần 5 · 26 ngành hàng</div>
  </div>
</div>

<!-- Chart Card Header (inside st.container(border=True)) -->
<div class="bi-card-header">
  <div class="bi-card-header-left">
    <span class="bi-card-pill"></span>
    <div>
      <div class="bi-card-title">Ngành hàng dẫn đầu</div>
      <div class="bi-card-subtitle">Theo doanh số ước tính trong kỳ (VNĐ)</div>
    </div>
  </div>
  <span class="bi-card-badge">Top 12 ngành</span>
</div>
```

## 3. Metric Mode Switcher (`Doanh số ước tính` | `Lượng bán`)

Provide a segmented pill control (`st.radio(..., horizontal=True)` styled as solid pills) allowing analysts to switch charts between:
- **Lượng bán tăng thêm (Sản phẩm)**: `sales_delta`
- **Doanh số ước tính (VNĐ)**: `estimated_revenue = sales_delta * price_curr`

## 4. Rich HTML Leaderboard Tables (Products, Sellers, Brands)

Render leaderboards using sanitized HTML tables (`escape()` on all text fields!) inside `st.container(border=True)` with:
- Header row `#F4F5FA`, `12px` semibold `#475467`
- Product cell: `44×44px` `object-fit: cover` thumbnail (`onerror` fallback to clean SVG placeholder), `OFFICIAL` pill badge when `is_official_shop == True`, clickable `<a href="..." target="_blank">` title, star rating bar + review count + shop name sub-row.
- Numeric cells: right-aligned VND price, period revenue, period sales delta, price/velocity change badge (`▲ +X%` / `▼ -X%`), cumulative sold count.
- Top-right `st.download_button("Tải về danh sách (CSV)")` and page selector (`Trang 1 / N`, `10 / 20 / 50 dòng`).
