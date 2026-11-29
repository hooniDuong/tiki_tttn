# KỊCH BẢN TRÌNH DIỄN & BÁO CÁO NGHIỆM THU
## TIKI CONSUMER TREND ANALYTICS SYSTEM

> **Tài liệu phục vụ:** Báo cáo thực tập tốt nghiệp lần 2 & Khóa luận tốt nghiệp  
> **Sinh viên:** Dương Hữu Hưng (A48162)  
> **Ngành:** Hệ thống thông tin – ĐH Thăng Long – 2026

---

### 1. Kịch bản trình diễn Demo (Demo Scenarios)

#### Kịch bản 1: Khởi động hệ thống và Khám phá dữ liệu tự động
1. Khởi chạy ứng dụng: `streamlit run app.py`.
2. Giới thiệu màn hình chính:
   - Hiển thị nhận diện tự động **5 kỳ dữ liệu (Tuần 1 đến Tuần 5)**.
   - Thể hiện trạng thái tích hợp Google Drive / Chế độ Offline rõ ràng.
   - Trình bày 5 thẻ KPI tổng hợp (Tổng bản ghi, Lượng bán tăng thêm, Tỷ lệ dữ liệu hợp lệ).

#### Kịch bản 2: Phân tích Xu hướng Thị trường & Ngành hàng (Modules 1 & 2)
1. Mở trang `1_Market_Overview`:
   - Trình diễn biểu đồ đường (Line Chart) diễn biến lượng bán tăng thêm qua các khoảng quan sát (W1->W2, W2->W3, W3->W4, W4->W5).
   - Biểu đồ Donut tỷ trọng tiêu thụ giữa các ngành hàng lớn.
   - Sử dụng bộ lọc Sidebar để lọc theo ngành hàng (ví dụ: `Nhà Sách Tiki` hoặc `Thiết Bị Số - Phụ Kiện Số`).
2. Mở trang `2_Category_Analytics`:
   - So sánh xếp hạng tổng lượng bán và lượng bán bình quân trên mỗi sản phẩm ghép (`sales_per_product`).
   - Phân tích biểu đồ Box Plot mức giá các ngành hàng, giải thích sự khác biệt giữa ngành công nghệ cao và bách hóa.

#### Kịch bản 3: Tra cứu sâu lịch sử sản phẩm (Module 3)
1. Mở trang `3_Product_Analytics`:
   - Xem bảng xếp hạng Top sản phẩm bán chạy nhất trong kỳ.
   - Chuyển sang tab **Biến động giá mạnh** để xem các sản phẩm có khuyến mại sốc hoặc tăng giá bất thường.
   - Chuyển sang tab **Tra cứu chi tiết sản phẩm**: Nhập từ khóa (ví dụ: "Cây Cam Ngọt Của Tôi"), hiển thị ảnh sản phẩm, thông tin shop, đường dẫn Tiki và biểu đồ lịch sử giá bán cùng số bán tích lũy qua 5 tuần.

#### Kịch bản 4: Phân tích Giá, Đánh giá và Cửa hàng (Modules 4, 5, 6)
1. Trang `4_Pricing_Promotion`: Phân tích 5 phân khúc giá; kiểm tra hệ số tương quan Pearson/Spearman giữa phần trăm giảm giá và tốc độ bán.
2. Trang `5_Rating_Review`: Phân tích tác động của số lượng review và điểm sao tới sức tiêu thụ; giải thích hiện tượng tương quan phi tuyến.
3. Trang `6_Brand_Seller`: So sánh doanh số và độ uy tín giữa Shop chính hãng (Tiki Trading) và nhà bán hàng thông thường. Nhấn mạnh việc **khử trùng lặp cửa hàng** để không tính thừa số người theo dõi.

#### Kịch bản 5: Ứng dụng Học máy nâng cao (Module 7)
1. Trang `7_Advanced_Analytics`:
   - Thực hiện phân cụm K-Means với $K=4$, trực quan hóa cụm trên mặt phẳng 2D bằng PCA.
   - Giải thích hồ sơ từng cụm: Cụm giá rẻ bán chạy, Cụm cao cấp, Cụm phổ thông.
   - Tab **Phát hiện bất thường**: Xem danh sách các bản ghi bị giảm số bán hoặc giá nhảy vọt.

#### Kịch bản 6: Giám sát kỹ thuật & Bổ sung tuần mới (Module 8 & Refresh)
1. Trang `8_Data_Quality`: Xem ma trận tỷ lệ giá trị thiếu (Missingness heatmap) và tải về báo cáo chất lượng file CSV.
2. Trình diễn tính **Idempotent** và **Incremental Sync**: Bấm nút **"Đồng bộ dữ liệu mới"**, giải thích cơ chế pipeline tự động cập nhật mà không tạo bản ghi trùng lặp.

---

### 2. Bảng đối chiếu tiến độ yêu cầu và kết quả thực tế

| STT | Yêu cầu nghiệp vụ & kỹ thuật | Trạng thái | Minh chứng thực tế |
|:---:|:---|:---:|:---|
| 1 | Ứng dụng chạy được bằng Python và Streamlit | **HOÀN THÀNH** | Khởi chạy thành công qua `streamlit run app.py` |
| 2 | Kết nối Google Drive / Google Sheets API có Service Account & Offline fallback | **HOÀN THÀNH** | `drive_connector.py`, `sheets_connector.py`, `offline_loader.py` |
| 3 | Tự động khám phá file theo regex `^Data_Tiki_Tuan([0-9]+)$` | **HOÀN THÀNH** | `file_discovery.py` nhận diện chuẩn 5 tuần |
| 4 | Tự động nhận diện ngành hàng từ worksheet `^(.+)_Tuan([0-9]+)$` | **HOÀN THÀNH** | `worksheet_parser.py` bóc tách 26 ngành, xử lý giới hạn 31-char |
| 5 | Chuẩn hóa, làm sạch và kiểm tra chất lượng 18 trường dữ liệu | **HOÀN THÀNH** | `schema_mapper.py`, `data_cleaner.py`, `data_validator.py` |
| 6 | Ghép cùng một sản phẩm giữa các tuần (`product_key` ổn định) | **HOÀN THÀNH** | `product_matcher.py` bóc tách Tiki product ID và SPID |
| 7 | Tính Sales Delta, Daily Sales Rate theo thời gian thực tế | **HOÀN THÀNH** | `metrics_calculator.py` sử dụng $\Delta t$ thực tế theo giây |
| 8 | Dashboard chuyên nghiệp 8 module có biểu đồ Plotly tương tác | **HOÀN THÀNH** | 8 trang đầy đủ tại thư mục `pages/` |
| 9 | Tích hợp Học máy K-Means, PCA, Trend Classifier, Anomaly Detection | **HOÀN THÀNH** | Module 7 và thư mục `src/ml/` |
| 10 | Tự động cập nhật dữ liệu, xử lý gia tăng (incremental) & Idempotent | **HOÀN THÀNH** | `pipeline.py`, `data_refresh.py` |
| 11 | Bộ kiểm thử tự động pytest bao phủ 20 kịch bản bắt buộc | **HOÀN THÀNH** | 21/21 tests passed trong `tests/` |
| 12 | Tài liệu kỹ thuật phục vụ báo cáo tốt nghiệp trong `docs/` | **HOÀN THÀNH** | 5 tài liệu chi tiết đầy đủ trong `docs/` |
