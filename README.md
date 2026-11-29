# TIKI CONSUMER TREND ANALYTICS SYSTEM
### Hệ Thống Tự Động Thu Thập và Phân Tích Xu Hướng Tiêu Dùng Trên Nền Tảng Thương Mại Điện Tử Tiki

[![Python Version](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![Database](https://img.shields.io/badge/duckdb-OLAP-orange.svg)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/streamlit-1.32+-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Đề tài tốt nghiệp chuyên ngành **Hệ thống thông tin** – Trường Đại học Thăng Long (2026).  
**Sinh viên thực hiện:** Dương Hữu Hưng (Mã SV: A48162)  
**Giảng viên hướng dẫn:** TS. Nguyễn Quốc Việt

---

## 📌 1. Giới thiệu tổng quan

**Tiki Consumer Trend Analytics System** là hệ thống phân tích dữ liệu thương mại điện tử chuyên sâu, xử lý dữ liệu thu thập định kỳ từ nền tảng Tiki qua các tuần. Hệ thống giải quyết trọn vẹn chu trình dữ liệu từ **Google Drive / Google Sheets Ingestion**, **Data Cleaning & Standardization**, **Cross-period Product Matching**, **Analytical Storage (DuckDB/Parquet)**, **Statistical & Machine Learning Engine** cho tới **Streamlit Enterprise Dashboard**.

### Điểm nổi bật về mặt kỹ thuật:
- **Tự động khám phá:** Quét và nhận diện các kỳ cào `Data_Tiki_TuanN` và 26 ngành hàng từ tên worksheet.
- **Ghép nối sản phẩm chính xác:** Bóc tách mã định danh ổn định (`product_id` và `spid`) từ URL Tiki để theo dõi cùng một sản phẩm qua nhiều tuần.
- **Tính toán lượng bán tăng thêm (Sales Delta):** Phát hiện và cô lập các trường hợp bất thường (số bán giảm âm), không tùy tiện gán bằng 0.
- **Tốc độ bán hàng ngày (Daily Sales Rate):** Sử dụng chênh lệch thời gian cào thực tế theo giây, không áp đặt giả định cứng 7 ngày.
- **Lưu trữ hiệu năng cao:** DuckDB kết hợp Parquet theo mô hình Repository Pattern, sẵn sàng chuyển đổi PostgreSQL.
- **Học máy Scikit-learn:** Phân cụm K-Means, trực quan hóa giảm chiều PCA 2D, phân loại xu hướng và phát hiện ngoại lệ (Isolation Forest).

---

## 🚀 2. Cấu trúc thư mục dự án

```text
tiki-consumer-trend-analytics/
├── app.py                     # Entrypoint ứng dụng Streamlit & trang điều hướng
├── pyproject.toml             # Cấu hình dự án & pytest
├── requirements.txt           # Danh mục thư viện phụ thuộc
├── README.md                  # Hướng dẫn tổng quan
├── .env.example               # Biến môi trường mẫu
├── .streamlit/                # Cấu hình giao diện Streamlit
│   └── config.toml
├── config/                    # Cấu hình hệ thống & ánh xạ schema
│   ├── settings.py
│   ├── column_mapping.yaml    # Ánh xạ 18 trường chuẩn hóa
│   ├── categories.yaml        # Danh mục & alias ngành hàng
│   └── analytics_config.yaml  # Tham số phân tích & ngưỡng bất thường
├── src/
│   ├── ingestion/             # Google Drive/Sheets & Offline Loader
│   ├── processing/            # Làm sạch, kiểm định, ghép sản phẩm, tính chỉ số
│   ├── storage/               # DuckDB & Parquet Store (Repository pattern)
│   ├── analytics/             # Nghiên cứu thị trường, ngành, giá, đánh giá
│   ├── ml/                    # Phân cụm K-Means, PCA, Isolation Forest
│   ├── services/              # Dịch vụ đồng bộ dữ liệu & báo cáo chất lượng
│   ├── visualization/         # Nhà máy biểu đồ Plotly & thẻ KPI
│   └── utils/                 # Ghi log, định dạng & tính ngày
├── pages/                     # 8 Module Dashboard phân tích chuyên nghiệp
│   ├── 1_Market_Overview.py
│   ├── 2_Category_Analytics.py
│   ├── 3_Product_Analytics.py
│   ├── 4_Pricing_Promotion.py
│   ├── 5_Rating_Review.py
│   ├── 6_Brand_Seller.py
│   ├── 7_Advanced_Analytics.py
│   └── 8_Data_Quality.py
├── data/
│   ├── raw/                   # Tệp dữ liệu gốc
│   ├── processed/             # Tệp Parquet đã phân vùng
│   └── analytics/             # Cơ sở dữ liệu DuckDB tiki_analytics.duckdb
├── tests/                     # Bộ kiểm thử tự động pytest (21 test cases)
├── scripts/                   # Script đồng bộ & chạy kiểm thử
└── docs/                      # Tài liệu phục vụ báo cáo tốt nghiệp
    ├── architecture.md
    ├── data_dictionary.md
    ├── analytics_methods.md
    ├── deployment.md
    └── demo_scenarios.md
```

---

## 💻 3. Hướng dẫn cài đặt và khởi chạy nhanh

### Bước 1: Kích hoạt môi trường và cài đặt thư viện
```powershell
uv venv .venv --python 3.12
.venv\Scripts\activate
uv pip install -r requirements.txt
```

### Bước 2: Chạy kiểm thử tự động
```powershell
.venv\Scripts\pytest
```

### Bước 3: Đồng bộ dữ liệu
```powershell
.venv\Scripts\python scripts/initial_sync.py
```

### Bước 4: Khởi chạy Dashboard phân tích
```powershell
.venv\Scripts\streamlit run app.py
```
Truy cập trình duyệt tại địa chỉ: `http://localhost:8501`.

---

## 📖 4. Tài liệu chi tiết trong `docs/`
- [Kiến trúc hệ thống](docs/architecture.md)
- [Từ điển dữ liệu (18 trường & bảng DuckDB)](docs/data_dictionary.md)
- [Phương pháp và mô hình phân tích](docs/analytics_methods.md)
- [Hướng dẫn cấu hình Google Drive API & triển khai](docs/deployment.md)
- [Kịch bản trình diễn Demo & đối chiếu nghiệm thu](docs/demo_scenarios.md)
