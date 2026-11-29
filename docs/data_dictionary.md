# TỪ ĐIỂN DỮ LIỆU (DATA DICTIONARY)
## TIKI CONSUMER TREND ANALYTICS SYSTEM

> **Tài liệu phục vụ:** Báo cáo thực tập tốt nghiệp & Khóa luận tốt nghiệp  
> **Hệ thống:** Tiki Consumer Trend Analytics  
> **Tác giả:** Dương Hữu Hưng (A48162)

---

### 1. Danh mục 18 trường dữ liệu nghiệp vụ chuẩn hóa (Canonical Schema)

Dữ liệu đầu vào thu thập từ n8n qua Google Sheets / Excel được `SchemaMapper` và `DataCleaner` chuẩn hóa về 18 trường ngữ nghĩa sau:

| STT | Tên trường chuẩn | Kiểu dữ liệu | Bắt buộc | Nhóm thông tin | Mô tả ngữ nghĩa & Quy tắc chuẩn hóa |
|:---:|:---|:---:|:---:|:---|:---|
| 1 | `product_name` | String | Có | Sản phẩm | Tên tiêu đề sản phẩm, được chuẩn hóa Unicode NFC và loại bỏ khoảng trắng thừa. |
| 2 | `product_url` | String | Có | Sản phẩm | Đường dẫn URL đầy đủ trên Tiki (chứa `-p[ID].html?spid=[SPID]`). Dùng trích xuất khóa định danh `product_key`. |
| 3 | `image_url` | String | Không | Sản phẩm | Đường dẫn ảnh thumbnail sản phẩm từ CDN của Tiki (`salt.tikicdn.com`). |
| 4 | `brand` | String | Không | Sản phẩm | Tên thương hiệu/nhà sản xuất (hoặc tác giả đối với sách). |
| 5 | `category` | String | Có | Sản phẩm | Tên ngành hàng, trích xuất từ tên worksheet (`^(.+)_Tuan[N]$`) và chuẩn hóa alias. |
| 6 | `current_price` | Float (VNĐ) | Có | Giá | Giá bán thực tế tại thời điểm cào. Đã loại bỏ ký hiệu `₫`, `đ`, `VND` và dấu phân cách hàng nghìn. |
| 7 | `original_price` | Float (VNĐ) | Không | Giá | Giá niêm yết ban đầu trước khi giảm giá. Giữ nguyên `None` nếu không có (không điền 0). |
| 8 | `discount_percent` | Float (%) | Không | Giá | Phần trăm giảm giá chuẩn hóa thang đo 0 - 100%. |
| 9 | `sold_count` | Float | Có | Tiêu thụ | Lượt đã bán tích lũy hiển thị trên sàn Tiki. Hỗ trợ nhận diện `1k+`, `10k+` và gắn cờ ước lượng. |
| 10 | `rating_score` | Float (Sao) | Không | Đánh giá | Điểm sao trung bình của sản phẩm (thang điểm 0.0 - 5.0). Giữ `None` nếu chưa có đánh giá. |
| 11 | `review_count` | Float | Không | Đánh giá | Tổng số lượt khách hàng để lại bình luận/nhận xét cho sản phẩm. |
| 12 | `shop_name` | String | Có | Cửa hàng | Tên gian hàng bán sản phẩm (ví dụ: `Tiki Trading`, `Nhà Sách Fahasa`,...). |
| 13 | `shop_rating` | Float (Sao) | Không | Cửa hàng | Điểm đánh giá trung bình của gian hàng (thang điểm 0.0 - 5.0). |
| 14 | `shop_review_count` | Float | Không | Cửa hàng | Tổng số lượt nhận xét của toàn bộ gian hàng. |
| 15 | `shop_followers` | Float | Không | Cửa hàng | Số người bấm theo dõi gian hàng. Được khử trùng lặp khi tính tổng theo shop. |
| 16 | `is_official_shop` | Boolean | Không | Cửa hàng | Trạng thái chính hãng (`True` nếu là Tiki Trading/Official Store, `False` nếu là shop thường). |
| 17 | `shop_age_days` | Float (Ngày) | Không | Cửa hàng | Số ngày gian hàng đã tham gia hoạt động trên sàn Tiki. |
| 18 | `collected_at` | Datetime | Có | Thời gian | Thời điểm hệ thống n8n ghi nhận dữ liệu (ví dụ: `2026-10-10 22:56:05`). |

---

### 2. Các trường quản trị kỹ thuật (Technical Audit Fields)

Bên cạnh 18 trường nghiệp vụ, mỗi bản ghi snapshot được gắn thêm 9 trường kỹ thuật phục vụ kiểm toán và liên kết đa kỳ:

| Tên trường kỹ thuật | Kiểu dữ liệu | Ý nghĩa |
|:---|:---:|:---|
| `source_file_id` | String | ID của tệp Google Drive hoặc tên file nội bộ (`local_Data_Tiki_Tuan1`). |
| `source_file_name` | String | Tên tệp nguồn (ví dụ: `Data_Tiki_Tuan1.xlsx`). |
| `source_sheet_name` | String | Tên worksheet nguồn (ví dụ: `Nhà Sách Tiki_Tuan1`). |
| `week_number` | Integer | Số thứ tự tuần quan sát trích xuất tự động từ tên tệp và tên sheet. |
| `crawl_run_id` | String | Định danh duy nhất của lượt chạy xử lý dữ liệu (ví dụ: `run_w1_a7b8c9d0`). |
| `product_key` | String | Khóa định danh sản phẩm ổn định (`tiki_[product_id]` hoặc `tiki_[product_id]_[spid]`). |
| `seller_key` | String | Khóa định danh người bán trích xuất từ `spid` hoặc tên shop chuẩn hóa. |
| `data_quality_status` | String | Trạng thái kiểm tra chất lượng dữ liệu: `VALID`, `WARNING`, `INVALID`. |
| `processed_at` | Timestamp | Thời điểm hệ thống thực hiện chuẩn hóa và lưu vào kho phân tích. |

---

### 3. Cấu trúc các bảng dữ liệu trong DuckDB (`tiki_analytics.duckdb`)

Hệ thống tổ chức 10 bảng logic theo chuẩn OLAP:

1. **`crawl_runs`**: Quản lý lịch sử và trạng thái từng lần quét dữ liệu theo tuần.
2. **`clean_product_snapshots`**: Lưu trữ toàn bộ bản ghi sản phẩm đã làm sạch theo từng tuần.
3. **`product_matches`**: Lưu kết quả ghép nối cùng một sản phẩm giữa 2 kỳ quan sát liên tiếp (`prev_week`, `curr_week`, `match_confidence`, `match_status`).
4. **`product_period_metrics`**: Bảng chỉ số biến động sản phẩm qua khoảng quan sát (`sales_delta`, `daily_sales_rate`, `price_change_pct`, `has_anomaly`).
5. **`category_metrics`**: Tổng hợp chỉ số tiêu thụ, tăng trưởng và giá cả theo 26 ngành hàng.
6. **`brand_metrics`**: Tổng hợp sản lượng tiêu thụ và số mặt hàng theo từng thương hiệu.
7. **`seller_metrics`**: Tổng hợp số liệu cửa hàng (đã khử trùng lặp follower và số lượng shop).
8. **`quality_reports`**: Báo cáo kiểm định chất lượng dữ liệu (tỷ lệ thiếu, số bản ghi lỗi, tỷ lệ trùng).
9. **`analytics_results`**: Lưu trữ các kết quả phân tích nâng cao và tham số phiên bản chạy Machine Learning.
