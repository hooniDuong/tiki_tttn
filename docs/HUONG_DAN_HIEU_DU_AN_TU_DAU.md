# HƯỚNG DẪN ĐỌC HIỂU DỰ ÁN TỪ CON SỐ 0 (BẢN DỄ HIỂU, TRỰC QUAN)
## Đề tài: Hệ thống Tự động Thu thập và Phân tích Xu hướng Tiêu dùng trên Sàn TMĐT Tiki

> Mục đích của file này: Giúp bạn nắm trọn vẹn **dự án chạy từ đâu đến đâu, file nào làm nhiệm vụ gì, làm sạch ở chỗ nào, ánh xạ ở đâu, kiểm định ở đâu, áp dụng mô hình nào** bằng ngôn ngữ đời thường và ví dụ thực tế — không dùng ký hiệu toán học rối mắt.

---

## PHẦN 1. BỨC TRANH TOÀN CẢNH TRONG 1 PHÚT

### 1.1. Tại sao phải xây dựng hệ thống này?
Khi bạn lên web **Tiki.vn** xem một cuốn sách thấy ghi **"Đã bán 77.449"**, con số đó là tổng cộng dồn từ 4–5 năm trước đến nay. Nhìn vào đó, doanh nghiệp **không thể biết tuần vừa rồi cuốn sách đó bán được 500 cuốn (đang rất hot) hay 0 cuốn (đã hết thời)**.

Cách duy nhất để biết xu hướng hiện tại là:
- **Tuần nào cũng chụp lại dữ liệu 1 lần** (`Data_Tiki_Tuan1.xlsx` -> `Data_Tiki_Tuan5.xlsx`).
- **Tìm đúng cuốn sách đó ở Tuần trước và Tuần này rồi trừ cho nhau:**
  `Tuần 4 (77.449) - Tuần 3 (77.000) = Tuần qua bán mới được +449 cuốn!`

Toàn bộ dự án này được sinh ra để làm việc đó một cách **tự động, chính xác cho hơn 53.942 sản phẩm thuộc 26 ngành hàng**.

---

### 1.2. Sơ đồ dây chuyền 7 Trạm của dự án (Nhìn từ trên xuống dưới)

```text
  [NGUYÊN LIỆU THÔ] 5 file Excel: Data_Tiki_Tuan1.xlsx ... Data_Tiki_Tuan5.xlsx
          │
          ▼
  ┌───────────────────────────────────────────────────────────────────────────┐
  │ TRẠM 1: KHÁM PHÁ FILE & ĐỌC TÊN SHEET                                     │
  │ File chạy: src/ingestion/file_discovery.py + worksheet_parser.py          │
  │ Việc làm : Tìm file từng tuần, bỏ file copy trùng, sửa tên sheet bị cụt   │
  └───────────────────────────────────────────────────────────────────────────┘
          │
          ▼
  ┌───────────────────────────────────────────────────────────────────────────┐
  │ TRẠM 2: ÁNH XẠ CỘT (SCHEMA MAPPING)                                       │
  │ File chạy: src/ingestion/schema_mapper.py + config/column_mapping.yaml    │
  │ Việc làm : Đổi tên cột tiếng Việt ("Giá bán", "Link"...) về 18 cột chuẩn  │
  └───────────────────────────────────────────────────────────────────────────┘
          │
          ▼
  ┌───────────────────────────────────────────────────────────────────────────┐
  │ TRẠM 3: LÀM SẠCH DỮ LIỆU & TÁCH CÂY NGÀNH HÀNG 5 TẦNG (DATA CLEANING)     │
  │ File chạy: src/processing/data_cleaner.py                                 │
  │ Việc làm : Bỏ chữ "₫", đổi "1k+" -> 1000, cắt dấu ">" lấy ngành chính/con │
  └───────────────────────────────────────────────────────────────────────────┘
          │
          ▼
  ┌───────────────────────────────────────────────────────────────────────────┐
  │ TRẠM 4: KIỂM ĐỊNH CHẤT LƯỢNG DỮ LIỆU (DATA VALIDATION)                    │
  │ File chạy: src/processing/data_validator.py                               │
  │ Việc làm : Gắn nhãn từng dòng Đạt chuẩn (VALID) / Cảnh báo / Lỗi          │
  └───────────────────────────────────────────────────────────────────────────┘
          │
          ▼
  ┌───────────────────────────────────────────────────────────────────────────┐
  │ TRẠM 5: GHÉP MÃ SẢN PHẨM QUA CÁC TUẦN & TÍNH SỐ BÁN MỚI                   │
  │ File chạy: src/processing/product_matcher.py + metrics_calculator.py      │
  │ Việc làm : Bóc mã số trong URL, trừ số bán 2 tuần, tính doanh số & tốc độ │
  └───────────────────────────────────────────────────────────────────────────┘
          │
          ▼
  ┌───────────────────────────────────────────────────────────────────────────┐
  │ TRẠM 6: LƯU VÀO KHO DỮ LIỆU SẠCH (STORAGE)                                │
  │ File chạy: src/storage/duckdb_store.py + parquet_store.py                 │
  │ Kết quả  : Tạo ra kho data/analytics/tiki_analytics.duckdb (199.118 dòng) │
  └───────────────────────────────────────────────────────────────────────────┘
          │
          ▼
  ┌───────────────────────────────────────────────────────────────────────────┐
  │ TRẠM 7: CHẠY MÔ HÌNH PHÂN TÍCH / AI & VẼ LÊN 9 TRANG WEB                  │
  │ • Chạy mô hình kinh doanh & kiểm định : src/analytics/*.py                │
  │ • Chạy mô hình Học máy AI             : src/ml/*.py                       │
  │ • Vẽ biểu đồ & giao diện 9 trang Web  : app.py + views/0..8_*.py          │
  └───────────────────────────────────────────────────────────────────────────┘
```

---

## PHẦN 2. CÂY THƯ MỤC CÓ CHÚ THÍCH TỪNG FILE MỘT

Khi mở thư mục `f:\tiki_tttn`, bạn chỉ cần tra cứu theo đúng bản đồ 6 ngăn dưới đây:

```text
f:\tiki_tttn\
│
├── Data_Tiki_Tuan1..5.xlsx          # 5 file Excel dữ liệu gốc thu thập qua 5 tuần
├── start_dashboard.bat              # File bấm đúp để bật máy chủ Web (cổng 8501)
├── app.py                           # Cửa chính của Web: tạo thanh menu bên trái gồm 9 trang
├── requirements.txt                 # Danh sách các thư viện Python cần cài đặt
│
├── config/                          # [NGĂN 1: CẤU HÌNH & TỪ ĐIỂN]
│   ├── settings.py                  # Khai báo đường dẫn thư mục data/, logs/, file duckdb
│   ├── column_mapping.yaml          # Từ điển ánh xạ tên cột Excel sang 18 tên cột chuẩn
│   └── categories.yaml              # Danh sách chuẩn 26 ngành hàng chính và tên viết tắt
│
├── src/                             # [THƯ MỤC CHỨA TOÀN BỘ LÕI XỬ LÝ]
│   │
│   ├── ingestion/                   # [NGĂN 2: ĐỌC DỮ LIỆU & ÁNH XẠ]
│   │   ├── file_discovery.py        # Tự động tìm file Data_Tiki_TuanN trong máy hoặc Google Drive
│   │   ├── offline_loader.py        # Mở và đọc nhanh 26 sheet trong file Excel (.xlsx)
│   │   ├── drive_connector.py       # Kết nối Google Drive API (nếu dùng chế độ đám mây)
│   │   ├── sheets_connector.py      # Đọc trực tiếp Google Sheets API (nếu có khóa kết nối)
│   │   ├── worksheet_parser.py      # Tách tên ngành và số tuần từ tên sheet (VD: "Sách_Tuan4")
│   │   └── schema_mapper.py         # *** NƠI ÁNH XẠ CỘT *** Đổi tên cột thô về 18 cột chuẩn
│   │
│   ├── processing/                  # [NGĂN 3: LÀM SẠCH, KIỂM ĐỊNH & GHÉP TUẦN]
│   │   ├── pipeline.py              # "Nhạc trưởng" điều phối chạy từ Trạm 1 -> Trạm 6
│   │   ├── data_cleaner.py          # *** NƠI LÀM SẠCH *** Tiền tệ, ngày giờ, tách 5 tầng ngành con
│   │   ├── data_validator.py        # *** NƠI KIỂM ĐỊNH DỮ LIỆU *** Chấm VALID / WARNING / INVALID
│   │   ├── product_matcher.py       # *** NƠI GHÉP SẢN PHẨM *** Rút mã PID+SPID từ URL để khớp tuần
│   │   └── metrics_calculator.py    # *** NƠI TÍNH SỐ BÁN *** Trừ số bán 2 tuần, tính tốc độ/ngày
│   │
│   ├── storage/                     # [NGĂN 4: NHÀ KHO LƯU TRỮ]
│   │   ├── repository.py            # Khuôn mẫu chuẩn cho kho lưu trữ
│   │   ├── duckdb_store.py          # Lưu & truy vấn siêu tốc trên file tiki_analytics.duckdb
│   │   └── parquet_store.py         # Lưu bản sao nén .parquet theo từng tuần (week_1..week_5)
│   │
│   ├── analytics/                   # [NGĂN 5A: MÔ HÌNH KINH TẾ & KIỂM ĐỊNH THỐNG KÊ]
│   │   ├── market_analysis.py       # Tính KPI toàn sàn, doanh số giá TB 2 đầu kỳ, tách 1P/3P
│   │   ├── category_analysis.py     # Cây ngành con 5 tầng, Ma trận BCG, tỷ lệ hàng ế (Dead-Stock)
│   │   ├── product_analysis.py      # Top SP bán chạy, biến động giá sốc, SP mới lên kệ & đứt hàng
│   │   ├── pricing_analysis.py      # 8 tầm giá, kiểm định Pearson/Spearman, bắt bài Giảm giá ảo
│   │   ├── rating_analysis.py       # Kiểm định tác động của Điểm sao & Số lượng Review tới sức bán
│   │   └── seller_analysis.py       # Top thương hiệu/shop, chỉ số độc quyền HHI, cảnh báo phá giá MAP
│   │
│   ├── ml/                          # [NGĂN 5B: MÔ HÌNH HỌC MÁY AI (SCIKIT-LEARN)]
│   │   ├── clustering.py            # Phân cụm sản phẩm 5 chiều K-Means + giảm chiều vẽ biểu đồ PCA 2D
│   │   ├── trend_classifier.py      # Phân loại động lượng SP: Tăng trưởng mạnh / Ổn định / Suy giảm
│   │   └── anomaly_detection.py     # Phát hiện điểm bất thường bằng Luật thống kê + Isolation Forest
│   │
│   ├── services/                    # [CẦU NỐI DỊCH VỤ]
│   │   ├── analytics_service.py     # Gom tất cả bộ phân tích lại thành 1 đầu mối cho Web gọi
│   │   ├── data_refresh.py          # Xử lý khi bấm nút "Quét & Đồng bộ mới" trên giao diện
│   │   ├── quality_service.py       # Tổng hợp số liệu kiểm toán chất lượng cho Trang 8
│   │   └── report_exporter.py       # Xuất file Báo cáo Quản trị Excel (.xlsx) gồm 6 Sheet
│   │
│   ├── visualization/               # [NGĂN 6A: CÔNG CỤ VẼ GIAO DIỆN & BIỂU ĐỒ]
│   │   ├── chart_factory.py         # Nhà máy vẽ mọi loại biểu đồ Plotly (Đường, Cột, Tròn, Hộp, BCG...)
│   │   ├── kpi_cards.py             # Vẽ 4 ô thẻ chỉ số KPI đầu mỗi trang
│   │   ├── ui_components.py         # Vẽ Bộ lọc 5 tầng ngành con, nút gợi ý "?" và Bảng xếp hạng
│   │   └── cached_queries.py        # Bộ nhớ đệm giúp chuyển trang Web nhanh dưới 0.1 giây
│   │
│   └── utils/                       # [TIỆN ÍCH PHỤ TRỢ]
│       ├── date_utils.py            # Đổi ngày giờ và tính số ngày thực tế giữa 2 lần cào
│       ├── formatters.py            # Định dạng tiền Việt ("12,4 tỷ ₫", "35,2 nghìn")
│       ├── query_helpers.py         # Công thức lọc nhánh ngành con ">" dùng chung cho SQL
│       └── logger.py                # Ghi nhật ký chạy hệ thống vào thư mục logs/
│
├── views/                           # [NGĂN 6B: 9 TRANG MÀN HÌNH CỦA WEB DASHBOARD]
│   ├── 0_Control_Center.py          # Trang chủ: Trung tâm Điều hành & Xuất Excel 6 Sheet
│   ├── 1_Market_Overview.py         # Phân hệ 01: Báo cáo Thị trường Tổng quan
│   ├── 2_Category_Analytics.py      # Phân hệ 02: Ngành hàng, Cây 5 tầng, Ma trận BCG & Hàng tồn
│   ├── 3_Product_Analytics.py       # Phân hệ 03: Xếp hạng SP, Vòng đời Lên kệ/Đứt hàng & Lịch sử giá
│   ├── 4_Pricing_Promotion.py       # Phân hệ 04: Phân khúc Giá, Khuyến mại & Kiểm toán Giảm giá ảo
│   ├── 5_Rating_Review.py           # Phân hệ 05: Đánh giá Sao & Nhận xét khách hàng (Social Proof)
│   ├── 6_Brand_Seller.py            # Phân hệ 06: Thương hiệu, Gian hàng, Độc quyền HHI & Phá giá MAP
│   ├── 7_Advanced_Analytics.py      # Phân hệ 07: Học máy K-Means, Xu hướng & Isolation Forest
│   └── 8_Data_Quality.py            # Phân hệ 08: Kiểm toán Chất lượng Dữ liệu & Độ phủ 26 ngành
│
├── scripts/                         # [CÁC LỆNH CHẠY BẰNG DÒNG LỆNH]
│   ├── initial_sync.py              # Lệnh nạp toàn bộ 5 file Excel vào DuckDB lần đầu
│   └── recalc_canonical_categories.py # Lệnh bóc tách cây ngành con 5 tầng & cập nhật chỉ số nâng cao
│
└── tests/                           # [22 BÀI KIỂM THỬ TỰ ĐỘNG PYTEST]
    └── test_*.py                    # Kiểm tra tự động để đảm bảo code làm sạch & tính toán không sai
```

---

## PHẦN 3. GIẢI ĐÁP CỤ THỂ: TỪNG KHÂU LÀM Ở ĐÂU & LÀM NHƯ THẾ NÀO?

### Câu hỏi 1: "Ánh xạ dữ liệu (Mapping) nằm ở đâu và hoạt động thế nào?"
- **Nằm ở:** `src/ingestion/schema_mapper.py` kết hợp với từ điển `config/column_mapping.yaml` và `config/categories.yaml`.
- **Tại sao cần?** Dữ liệu cào từ Excel có tên cột tiếng Việt có dấu, viết hoa/thường không đồng nhất (`"Tên Sản Phẩm"`, `"Giá bán"`, `"Số lượt đã bán"`, `"Giờ cào"`), và tên sheet bị Excel cắt mất chữ ở ký tự thứ 31 (`"Laptop - Máy Vi Tính - Linh kiệ"`).
- **Cách làm:**
  1. `worksheet_parser.py` đọc tên sheet, bỏ đuôi `_Tuan4` và đối chiếu `categories.yaml` để nhận diện đúng 1 trong **26 ngành hàng chính**.
  2. `schema_mapper.py` đổi toàn bộ tên cột tiếng Việt về đúng **18 cột tiếng Anh chuẩn** (`product_name`, `current_price`, `sold_count`, `collected_at`...) để mọi file code phía sau gọi chung một tên thống nhất. Nếu thiếu 1 trong 6 cột bắt buộc (Tên, Link, Giá, Đã bán, Tên shop, Giờ cào), nó lập tức phát cảnh báo.

---

### Câu hỏi 2: "Làm sạch dữ liệu (Data Cleaning) nằm ở đâu và xử lý những gì?"
- **Nằm ở:** `src/processing/data_cleaner.py` (hàm `clean_dataframe`).
- **5 việc làm sạch quan trọng nhất:**
  1. **Làm sạch tiền tệ & con số (`clean_numeric`):** Xóa ký tự `"₫"`, `"đ"`, `"VND"`, dấu chấm phân cách hàng nghìn của tiếng Việt (`"125.000 ₫"` -> số `125000.0`).
  2. **Xử lý số bán viết tắt (`detect_approximate_sold_flag`):** Khi Tiki ghi `"1k+"` hay `"10k+"`, hệ thống đổi thành `1000`, `10000` nhưng đồng thời bật công tắc `is_sold_count_approx = True` để bước sau biết con số này đã bị làm tròn.
  3. **Chuẩn hóa tỷ lệ giảm giá (`clean_discount_percent`):** Dù dữ liệu ghi `"35%"` hay `0.35` hay `35`, tất cả đều đưa về thang `0 - 100` (tức `35.0`).
  4. **Tách cây ngành hàng 5 tầng (`extract_full_category_hierarchy`):**
     Chuỗi gốc trên Tiki có dạng:
     `"Nhà Cửa - Đời Sống > Đồ dùng phòng ăn > Bình/ Ly giữ nhiệt > Bình giữ nhiệt > Bình giữ nhiệt Elmich 480ml"`
     Hàm này phát hiện đoạn cuối cùng chính là **tên sản phẩm** nên cắt bỏ đoạn cuối đi, rồi chia phần còn lại vào 5 ngăn:
     - Cấp 1 (`category`): `Nhà Cửa - Đời Sống` (26 ngành chính)
     - Cấp 2 (`sub_category`): `Đồ dùng phòng ăn` (202 ngành con)
     - Cấp 3 (`cat_level_3`): `Bình/ Ly giữ nhiệt` (936 nhánh)
     - Cấp 4 (`cat_level_4`): `Bình giữ nhiệt` (1.415 ngách)
     - Cấp 5 (`cat_level_5`): Ngách sâu hơn nếu có (557 ngách)
  5. **Không bao giờ tự bịa số 0 vào chỗ trống:** Nếu một sản phẩm chưa có người chấm sao (`rating_score` bị trống), hệ thống giữ nguyên là `NULL` (trống) chứ không điền `0 sao` (vì nếu điền `0 sao`, khi tính trung bình cộng sẽ kéo tụt oan điểm chất lượng của cả ngành hàng!).

---

### Câu hỏi 3: "Kiểm định dữ liệu & Kiểm định thống kê nằm ở đâu?"
Trong dự án có **2 loại kiểm định khác nhau**, bạn cần phân biệt rõ khi thuyết trình:

1. **Kiểm định Chất lượng Dữ liệu đầu vào (Data Quality Validation):**
   - **Nằm ở:** `src/processing/data_validator.py` -> hiển thị kết quả ở **Phân hệ 08 (`views/8_Data_Quality.py`)**.
   - **Cách làm:** Duyệt từng dòng trong 199.118 dòng để phân làm 3 hạng:
     - `INVALID` (Loại bỏ): Thiếu tên sản phẩm, thiếu link, hoặc giá bán `<= 0`.
     - `WARNING` (Cảnh báo nhẹ): Hợp lệ để phân tích nhưng thiếu thông tin phụ (như thiếu tên thương hiệu, chưa có đánh giá sao, hoặc bị trùng URL trong cùng 1 lần cào).
     - `VALID` (Đạt chuẩn hoàn hảo): Đầy đủ mọi thông tin cốt lõi.

2. **Kiểm định Giả thuyết Thống kê (Statistical Correlation Testing):**
   - **Nằm ở:**
     - `src/analytics/pricing_analysis.py` (hàm `get_discount_impact_summary` & `get_fake_discount_audit`) -> hiển thị ở **Phân hệ 04**.
     - `src/analytics/rating_analysis.py` (hàm `get_rating_correlation_stats`) -> hiển thị ở **Phân hệ 05**.
   - **Cách làm:** Dùng thư viện khoa học `scipy.stats` chạy 2 phép kiểm định:
     - **Hệ số Pearson (`r`):** Kiểm tra mối quan hệ đường thẳng (ví dụ: có phải cứ treo % giảm giá càng cao thì bán càng nhanh không?).
     - **Hệ số hạng Spearman (`ρ` - rho) kèm `p-value`:** Kiểm tra mối quan hệ thứ bậc (có phải sản phẩm càng nhiều nhận xét Review thì tốc độ bán hàng ngày càng cao không?). Chỉ cho phép chạy khi mẫu có từ **30 sản phẩm trở lên** và `p-value < 0.05` mới kết luận là có ý nghĩa thống kê.

---

### Câu hỏi 4: "Ghép sản phẩm qua các tuần & Tính doanh số nằm ở đâu?"
- **Nằm ở:** `src/processing/product_matcher.py` và `src/processing/metrics_calculator.py`.
- **Cách làm:**
  1. `product_matcher.py` nhìn vào link sản phẩm: `https://tiki.vn/sach-cay-cam-ngot-p74021317.html?spid=74021318`, rút ra cặp mã số `p74021317` và `spid=74021318`. Dù tuần sau shop có sửa tên bài đăng thế nào thì 2 mã số này trên Tiki không bao giờ đổi!
  2. Nhờ mã đó, hệ thống ghép thành công **138.020 cặp sản phẩm** giữa các tuần liên tiếp.
  3. `metrics_calculator.py` tính ra:
     - **Lượt bán mới (`sales_delta`):** `Đã bán Tuần này - Đã bán Tuần trước`. (Nếu ra số âm do khách hủy đơn hoặc lỗi sàn -> đánh dấu cờ bất thường `is_negative_sales_anomaly`, tách riêng không cộng vào doanh thu).
     - **Tốc độ bán mỗi ngày (`daily_sales_rate`):** Lấy `Lượt bán mới` chia cho **số ngày thực tế tính đến từng giây** giữa 2 lần cào (`collected_at`).
     - **Doanh số ước tính (`estimated_revenue`):** Lấy `Lượt bán mới × Trung bình cộng của (Giá tuần trước + Giá tuần này)`.

---

### Câu hỏi 5: "Các Mô hình Kinh tế học & Học máy AI được áp dụng ở chỗ nào?"

Hệ thống áp dụng **7 mô hình phân tích giá trị cao**, chia làm 2 nhóm rõ rệt:

#### Nhóm A — 4 Mô hình Quản trị & Kinh tế học (nằm trong `src/analytics/`)
1. **Ma trận Cơ hội Đầu tư BCG (`category_analysis.py` -> Phân hệ 02):**
   - Chia 26 ngành thành 4 góc dựa trên Doanh số và % Tăng trưởng: **Ngôi sao** (lớn & tăng nhanh -> nên đầu tư), **Bò sữa** (lớn & ổn định), **Ngách tiềm năng** (nhỏ nhưng tăng vọt), **Cần tái cơ cấu** (nhỏ & chậm).
2. **Mô hình Bắt bài "Nâng giá gốc rồi Giảm giá ảo" (`pricing_analysis.py` -> Phân hệ 04):**
   - So sánh giá bán tuần này với **giá bán thực tế trung bình các tuần trước của chính sản phẩm đó**. Nếu shop treo biển `"Giảm -40%"` mà giá thực bán vẫn bằng hoặc đắt hơn tuần trước -> vạch trần ngay vào danh sách *Nghi vấn Giảm giá ảo*.
3. **Chỉ số Độc quyền Thị trường HHI & Phân tầng 1P/3P (`seller_analysis.py` -> Phân hệ 06):**
   - Tính tổng bình phương thị phần các shop trong ngành (thang `0 - 10.000` điểm). Ngành nào trên `2.500 điểm` là bị độc quyền nhóm cao (thường do kho tự doanh `Tiki Trading` nắm giữ); ngành dưới `1.500 điểm` là thị trường mở dễ kinh doanh. Đồng thời có công cụ **MAP Alert** rà soát shop bán lẻ phá giá thương hiệu.
4. **Mô hình Rủi ro Chôn vốn Dead-Stock & Vòng đời Kệ hàng (`category_analysis.py` + `product_analysis.py` -> Phân hệ 02 & 03):**
   - Đếm tỷ lệ % sản phẩm đăng nhiều tuần liền nhưng **bán 0 đơn** để cảnh báo rủi ro tồn kho, đồng thời lọc ra các sản phẩm **mới lên kệ tuần đầu đã bán chạy** và các sản phẩm đối thủ **vừa hết hàng (đứt kệ)**.

#### Nhóm B — 3 Mô hình Học máy AI từ thư viện Scikit-learn (nằm trong `src/ml/`, hiển thị ở Phân hệ 07)
5. **Phân cụm Sản phẩm K-Means + Giảm chiều PCA 2D (`src/ml/clustering.py`):**
   - Đưa 5 chỉ số của mỗi sản phẩm (Giá, % Giảm giá, Điểm sao, Số review, Tốc độ bán/ngày) qua phép lấy `log` và chuẩn hóa `StandardScaler`, rồi cho AI tự gom thành `K` cụm sản phẩm có chân dung giống nhau (ví dụ: *Cụm hàng giá rẻ bán siêu tốc*, *Cụm hàng cao cấp bán chậm*...) và chiếu lên biểu đồ chấm 2D bằng thuật toán `PCA`.
6. **Phân loại Gia tốc Xu hướng (`src/ml/trend_classifier.py`):**
   - So sánh tốc độ bán/ngày của kỳ này với kỳ liền trước: tăng trên `+20%` gắn nhãn **Tăng trưởng mạnh**, giảm quá `-20%` gắn nhãn **Suy giảm**, ở giữa là **Ổn định**.
7. **Rừng Cô lập Phát hiện Dị thường — Isolation Forest (`src/ml/anomaly_detection.py`):**
   - Dùng 100 cây quyết định ngẫu nhiên quét toàn bộ sản phẩm để tìm ra 2% mặt hàng có tổ hợp `(Giá - Khuyến mại - Sức bán)` khác thường nhất mà mắt thường hay công thức cố định bỏ sót.

---

## PHẦN 4. THỨ TỰ ĐỌC CODE ĐỂ HIỂU NHANH NHẤT CHO NGƯỜI MỚI

Nếu bạn muốn tự mở code ra đọc để chuẩn bị bảo vệ đồ án, hãy mở đúng **5 file theo thứ tự từ 1 đến 5** dưới đây (mỗi file chỉ khoảng 100–250 dòng rất sáng sủa):

1. **Bước 1:** Mở `src/processing/pipeline.py` -> Đọc hàm `run_full_pipeline` (chỉ 50 dòng) để thấy toàn bộ dây chuyền gọi các bước theo thứ tự nào.
2. **Bước 2:** Mở `src/processing/data_cleaner.py` -> Xem cách biến đổi chữ thành số và cách cắt dấu `>` tách ngành hàng chính / ngành hàng con.
3. **Bước 3:** Mở `src/processing/metrics_calculator.py` -> Xem phép trừ lượt bán 2 tuần, phép chia số ngày thực tế và cách gắn cờ số âm.
4. **Bước 4:** Mở `src/ml/clustering.py` -> Xem cách chuẩn bị 5 biến đầu vào và gọi `KMeans` + `PCA` của Scikit-learn.
5. **Bước 5:** Mở `app.py` rồi mở thử `views/1_Market_Overview.py` -> Xem cách giao diện Web gọi dữ liệu ra và đưa vào `ChartFactory` để vẽ từng biểu đồ lên màn hình.
