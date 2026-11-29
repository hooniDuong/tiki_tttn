# BÁO CÁO KIẾN TRÚC HỆ THỐNG
## TIKI CONSUMER TREND ANALYTICS SYSTEM

> **Đề tài:** XÂY DỰNG HỆ THỐNG TỰ ĐỘNG THU THẬP VÀ PHÂN TÍCH XU HƯỚNG TIÊU DÙNG TRÊN NỀN TẢNG THƯƠNG MẠI ĐIỆN TỬ TIKI  
> **Sinh viên thực hiện:** Dương Hữu Hưng (Mã SV: A48162)  
> **Chuyên ngành:** Hệ thống thông tin  
> **Đơn vị:** Trường Đại học Thăng Long – 2026

---

### 1. Tổng quan kiến trúc hệ thống

Hệ thống được thiết kế theo mô hình kiến trúc phân lớp hướng dịch vụ (**Layered Enterprise Data Analytics Architecture**) tuân thủ nguyên tắc phân tách trách nhiệm (**Separation of Concerns - SoC**), tính toàn vẹn dữ liệu (**Idempotency**) và khả năng mở rộng (**Scalability**).

```
+-------------------------------------------------------------------------------+
|                       NGUỒN DỮ LIỆU ĐẦU VÀO (DATA SOURCES)                    |
|  - Google Drive Folder (Data_Tiki_TuanN Spreadsheets)                         |
|  - Google Sheets API / Service Account / OAuth2                               |
|  - Thư mục ngoại tuyến: data/raw/*.xlsx, *.csv (Chế độ phát triển & kiểm thử) |
+-------------------------------------------------------------------------------+
                                      │
                                      ▼
+-------------------------------------------------------------------------------+
|                    LỚP THU NHẬP DỮ LIỆU (DATA INGESTION LAYER)                |
|  - FileDiscovery: Regex `^Data_Tiki_Tuan([0-9]+)$`, phát hiện trùng lặp       |
|  - WorksheetParser: Regex `^(.+)_Tuan([0-9]+)$`, chuẩn hóa 31-char Excel limit|
|  - SchemaMapper: Ánh xạ 18 trường thực tế sang canonical schema chuẩn hóa     |
+-------------------------------------------------------------------------------+
                                      │
                                      ▼
+-------------------------------------------------------------------------------+
|                   LỚP XỬ LÝ & CHUẨN HÓA (DATA PROCESSING LAYER)               |
|  - DataCleaner: Chuẩn hóa NFC tiếng Việt, bóc tách VND, % giảm, giờ cào       |
|  - DataValidator: Phân loại chất lượng VALID/WARNING/INVALID, cờ ngoại lệ     |
|  - ProductMatcher: Trích xuất Product ID & SPID ổn định, ghép nối đa kỳ       |
|  - MetricsCalculator: Tính Sales Delta, Daily Sales Rate theo thời gian thực  |
+-------------------------------------------------------------------------------+
                                      │
                                      ▼
+-------------------------------------------------------------------------------+
|                   LỚP LƯU TRỮ PHÂN TÍCH (ANALYTICAL STORAGE LAYER)            |
|  - DuckDB Engine: Cơ sở dữ liệu OLAP cục bộ tốc độ cao                        |
|  - Repository Pattern: Cho phép hoán đổi sang PostgreSQL linh hoạt           |
|  - Parquet Store: Lưu trữ nén cột partitioned theo `week_number`              |
|  - 10 bảng logic: crawl_runs, clean_product_snapshots, product_period_metrics |
+-------------------------------------------------------------------------------+
                                      │
                                      ▼
+-------------------------------------------------------------------------------+
|                 LỚP PHÂN TÍCH & HỌC MÁY (ANALYTICS & MACHINE LEARNING)        |
|  - Market & Category Analyzers: Xếp hạng ngành, cơ cấu tiêu thụ, Box Plot     |
|  - Pricing & Rating Analyzers: Phân khúc giá, tương quan Pearson/Spearman     |
|  - Machine Learning Engine: K-Means Clustering, PCA 2D, Isolation Forest      |
+-------------------------------------------------------------------------------+
                                      │
                                      ▼
+-------------------------------------------------------------------------------+
|                 LỚP TRÌNH DIỄN GIAO DIỆN (STREAMLIT DASHBOARD UI)             |
|  - Phong cách Clean Enterprise Analytics (8 Modules chuyên nghiệp)            |
|  - Thư viện biểu đồ: Plotly tương tác cao, hover thông minh, thẻ KPI sắc nét  |
|  - Bộ lọc toàn cục: Kỳ quan sát, Ngành hàng, Thương hiệu, Cửa hàng chính hãng |
+-------------------------------------------------------------------------------+
```

---

### 2. Chi tiết các lớp kiến trúc

#### 2.1. Ingestion Layer (`src/ingestion/`)
- **`drive_connector.py`:** Kết nối Google Drive v3 API sử dụng Service Account ưu tiên và OAuth 2.0 fallback. Nếu chưa cấu hình credentials, hệ thống kích hoạt chế độ **Offline Fallback** an toàn, không giả mạo trạng thái kết nối.
- **`sheets_connector.py`:** Đọc metadata và bảng tính thông qua Google Sheets v4 API.
- **`file_discovery.py`:** Quét toàn bộ thư mục chỉ định, trích xuất số tuần theo biểu thức chính quy `^Data_Tiki_Tuan([0-9]+)$`. Cơ chế phát hiện trùng lặp file tuần ngăn chặn việc chọn ngẫu nhiên file lỗi.
- **`worksheet_parser.py`:** Bóc tách tên ngành hàng từ `^(.+)_Tuan([0-9]+)$` bằng cách loại bỏ `_TuanN` ở cuối, giữ nguyên các dấu gạch dưới trong tên ngành hàng. Tự động hỗ trợ bảng tra alias cho các sheet bị giới hạn 31 ký tự của Excel (như `Điện Thoại & Máy Tính Bảng_Tuan`).
- **`schema_mapper.py`:** Ánh xạ các tên cột thực tế (tiếng Việt, tiếng Anh, viết tắt) sang 18 trường chuẩn hóa thông qua tệp cấu hình `config/column_mapping.yaml`.

#### 2.2. Processing Layer (`src/processing/`)
- **`data_cleaner.py`:** Chuẩn hóa Unicode NFC tiếng Việt, bóc tách định dạng tiền tệ VND (loại bỏ dấu phân cách hàng nghìn chấm/phẩy, ký hiệu ₫/đ), chuyển đổi phần trăm giảm giá sang thang 0-100, chuẩn hóa boolean cho shop chính hãng và nhận diện số bán dạng ước lượng (`1k+`, `10k+`).
- **`data_validator.py`:** Kiểm tra tính toàn vẹn của dữ liệu, tính tỷ lệ khuyết thiếu trên từng cột, phát hiện bản ghi trùng lặp và phân bổ trạng thái `VALID`, `WARNING`, `INVALID`.
- **`product_matcher.py`:** Bóc tách mã sản phẩm ổn định (`product_id`) và mã biến thể/nhà bán (`spid`) từ URL Tiki (`...-p12345678.html?spid=...`). Ghép nối cùng một sản phẩm qua các kỳ quan sát với trạng thái tin cậy: `matched`, `unmatched`, `ambiguous`. Chỉ cho phép các cặp `matched` tham gia tính toán chênh lệch lượng bán.
- **`metrics_calculator.py`:** Tính toán các chỉ số:
  - **Lượng bán tăng thêm (Sales Delta):** $Sold_{current} - Sold_{previous}$. Nếu âm, gắn cờ bất thường và loại bỏ khỏi tổng lượng bán hợp lệ.
  - **Tốc độ bán hàng ngày (Daily Sales Rate):** $Sales\ Delta / Actual\ Days$. Sử dụng chênh lệch thời gian thực tế giữa hai lần cào dữ liệu, không ấn định mặc định 7 ngày.
  - **Biến động giá (%):** $(Price_{curr} - Price_{prev}) / Price_{prev} \times 100$.

#### 2.3. Storage Layer (`src/storage/`)
- Triển khai **Repository Pattern** (`AnalyticsRepository`) để đóng gói các thao tác cơ sở dữ liệu.
- Lưu trữ chính bằng **DuckDB** (`tiki_analytics.duckdb`) với cấu trúc bảng tối ưu hóa cho truy vấn phân tích OLAP.
- Hỗ trợ lưu trữ bản sao dạng **Apache Parquet** phân vùng theo tuần (`data/processed/week_N/snapshots.parquet`).
- Đảm bảo tính **Idempotent**: chạy lại cùng một kỳ dữ liệu sẽ tự động làm sạch bản ghi cũ của kỳ đó trước khi nạp mới, tuyệt đối không nhân đôi bản ghi.

#### 2.4. Presentation Layer (`app.py` & `pages/`)
Giao diện Streamlit được phân tách thành 8 module độc lập:
1. `Market Overview`: Bức tranh toàn cảnh, 10 chỉ số KPI và biểu đồ tiêu thụ tổng quan.
2. `Category Analytics`: Xếp hạng 26 ngành hàng, Box Plot phân bố giá và hiệu quả bán bình quân.
3. `Product Analytics`: Top sản phẩm dẫn đầu, biến động giá mạnh và tra cứu lịch sử chi tiết đa kỳ.
4. `Pricing & Promotion`: Phân khúc giá, độ sâu chiết khấu và tương quan giảm giá - lượng bán.
5. `Rating & Review`: Tác động của điểm sao và review, kiểm định tương quan Pearson/Spearman.
6. `Brand & Seller`: Thị phần thương hiệu, shop chính hãng vs thường, khử trùng lặp cửa hàng.
7. `Advanced Analytics`: Phân cụm K-Means, giảm chiều PCA 2D, phân loại xu hướng và phát hiện ngoại lệ.
8. `Data Quality & System Monitoring`: Giám sát kỹ thuật, tỷ lệ khuyết thiếu và tải báo cáo chất lượng.
