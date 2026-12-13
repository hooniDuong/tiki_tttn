# CẨM NANG TOÀN DIỆN: CỐT LÕI ĐỀ TÀI, HỆ THỐNG MÔ HÌNH & SƠ ĐỒ PHÂN TÍCH
## Hệ Thống Tự Động Thu Thập và Phân Tích Xu Hướng Tiêu Dùng Trên Sàn TMĐT Tiki

- **Đề tài:** Xây dựng hệ thống tự động thu thập và phân tích xu hướng tiêu dùng trên nền tảng thương mại điện tử Tiki
- **Sinh viên thực hiện:** Dương Hữu Hưng (Mã SV: `A48162`) — Chuyên ngành Hệ thống Thông tin, Trường Đại học Thăng Long
- **Quy mô dữ liệu thực nghiệm trong kho:** `5` kỳ tuần (`199.118` bản ghi ảnh chụp · `53.942` mã sản phẩm duy nhất · `138.020` cặp đối sánh liên kỳ · `2.342` gian hàng · `5.149` thương hiệu · Cây danh mục 5 tầng với `2.534` nhánh phân cấp)

---

## PHẦN I. BẢN CHẤT CỐT LÕI CỦA ĐỀ TÀI (CORE PHILOSOPHY)

### 1. Bài toán thực tế mà đề tài giải quyết là gì?
Trên các sàn thương mại điện tử như **Tiki.vn**, dữ liệu hiển thị công khai trên giao diện web chỉ là **trạng thái tĩnh tại một thời điểm (Static Snapshot)**:
- Mức giá đang rao bán hôm nay (ví dụ `93.750₫`).
- Con số *"Đã bán"* là **tổng tích lũy từ ngày đầu tiên sản phẩm mở bán cách đây nhiều năm** (ví dụ `Đã bán 77.449`).

> [!IMPORTANT]
> Nếu chỉ thu thập dữ liệu **1 lần duy nhất**, doanh nghiệp hoàn toàn **mù thông tin về xu hướng hiện tại**: Một sản phẩm có *"Đã bán 50.000"* có thể đã bán từ 3 năm trước còn tuần vừa rồi bán được `0` chiếc (hàng hết thời); ngược lại một sản phẩm mới có *"Đã bán 400"* nhưng riêng tuần vừa rồi tăng thêm `+350` chiếc mới chính là **xu hướng tiêu dùng đang bùng nổ**.

**Cốt lõi khoa học lớn nhất của đề tài này** là xây dựng một **Hệ thống Dữ liệu Bảng Dọc Đa Kỳ (Longitudinal Panel Data Pipeline)**:
1. Thu thập định kỳ hàng tuần toàn bộ 26 ngành hàng trên Tiki.
2. Dùng thuật toán định danh bền vững để **nhận diện chính xác cùng một sản phẩm xuyên qua các tuần** bất chấp nhà bán đổi tên bài đăng hay thay đổi giá.
3. Lấy hiệu số giữa hai kỳ liên tiếp để chuyển hóa *"Số liệu tích lũy tĩnh"* thành **"Dòng chảy tiêu thụ động trong kỳ"** (lượt bán tăng thêm, tốc độ tiêu thụ thực mỗi ngày, doanh số ước tính hai đầu kỳ, biến động giá thực chất và sự dịch chuyển thị phần).

### 2. Kiến trúc Luồng Dữ liệu Tổng thể (End-to-End Pipeline Architecture)

```mermaid
flowchart TD
    A["Nguồn dữ liệu hàng tuần (n8n Crawler -> Google Sheets / 5 file Data_Tiki_TuanN.xlsx)"] --> B["Tầng 1: Khám phá & Kiểm tra Trùng lặp File (file_discovery.py)"]
    B --> C["Tầng 2: Phân tích Tên Sheet & Ánh xạ 18 Trường chuẩn (worksheet_parser.py + schema_mapper.py)"]
    C --> D["Tầng 3: Làm sạch Unicode/VNĐ & Bóc tách Cây Danh mục 5 Tầng (data_cleaner.py)"]
    D --> E["Tầng 4: Kiểm định Chất lượng VALID / WARNING / INVALID (data_validator.py)"]
    E --> F["Tầng 5: Trích xuất Khóa PID + SPID & Ghép cặp Đa kỳ (product_matcher.py)"]
    F --> G["Tầng 6: Tính Chỉ số Kinh tế, Bù sai số 1k+ & Phát hiện Dị thường (metrics_calculator.py)"]
    G --> H["Kho Lưu trữ Phân tích Kép: DuckDB OLAP + Phân vùng Parquet (duckdb_store.py + parquet_store.py)"]
    H --> I["Tầng Dịch vụ Nghiệp vụ: 6 Domain Analyzers + 3 Mô hình Học máy Scikit-learn"]
    I --> J["Giao diện Enterprise BI 9 Phân hệ (Streamlit + Plotly) & Xuất Báo cáo Excel 6 Sheet"]
```

### 3. Sơ đồ Cấu trúc 9 Bảng trong Kho Dữ liệu Phân tích DuckDB

```mermaid
erDiagram
    CRAWL_RUNS ||--o{ CLEAN_PRODUCT_SNAPSHOTS : "ghi_nhan_phien_cao"
    CRAWL_RUNS ||--|| QUALITY_REPORTS : "sinh_bao_cao_kiem_toan"
    CLEAN_PRODUCT_SNAPSHOTS ||--o{ PRODUCT_MATCHES : "doi_sanh_t1_va_t2"
    CLEAN_PRODUCT_SNAPSHOTS ||--o{ PRODUCT_PERIOD_METRICS : "tinh_delta_lien_ky"
    PRODUCT_PERIOD_METRICS }o--|| CATEGORY_METRICS : "tong_hop_26_nganh"
    PRODUCT_PERIOD_METRICS }o--|| BRAND_METRICS : "tong_hop_thuong_hieu"
    PRODUCT_PERIOD_METRICS }o--|| SELLER_METRICS : "khu_trung_lap_gian_hang"

    CLEAN_PRODUCT_SNAPSHOTS {
        varchar product_key
        varchar seller_key
        int week_number
        varchar category
        varchar sub_category
        varchar cat_level_3
        varchar cat_level_4
        varchar cat_level_5
        varchar category_path
        double current_price
        double original_price
        double discount_percent
        double sold_count
        boolean is_sold_count_approx
        double rating_score
        double review_count
        varchar shop_name
        boolean is_official_shop
        timestamp collected_at
        varchar data_quality_status
    }

    PRODUCT_PERIOD_METRICS {
        varchar product_key
        int prev_week
        int curr_week
        varchar category_path
        double actual_days
        double sales_delta
        double adjusted_sales_delta
        double daily_sales_rate
        double price_prev
        double price_curr
        double hist_avg_price
        double price_change_pct
        double review_delta
        boolean is_negative_sales_anomaly
        boolean is_price_jump_anomaly
        boolean has_anomaly
    }
```

### 4. Tại sao chọn kiến trúc lưu trữ kép `DuckDB + Parquet` thay vì MySQL / SQL Server?
- **Bản chất truy vấn là OLAP (Phân tích trên hàng trăm nghìn dòng), không phải OLTP (Thêm/sửa từng hóa đơn lẻ):** MySQL lưu dữ liệu theo từng dòng (*Row-oriented*), rất chậm khi tính trung vị (`MEDIAN`), phân vị 95% hay chỉ số HHI trên 200.000 bản ghi. **DuckDB** là cơ sở dữ liệu phân tích hướng cột (*Columnar Vectorized Engine*) thực thi các phép tính thống kê phức tạp trên 199.118 dòng chỉ trong **15–35 mili-giây**.
- **Parquet phân vùng theo tuần (`data/processed/week_N/snapshots.parquet`):** Nén dữ liệu nhỏ hơn 5–8 lần so với CSV/Excel, giữ nguyên kiểu dữ liệu (`Timestamp`, `Float64`, `Boolean`) và sẵn sàng tích hợp sang Data Lake doanh nghiệp (Spark / BigQuery).
- **Chế độ đa luồng an toàn (`read_only=True`):** Trong [duckdb_store.py](file:///f:/tiki_tttn/src/storage/duckdb_store.py#L49-L61), toàn bộ truy vấn từ giao diện mở kết nối chỉ đọc, triệt tiêu hoàn toàn lỗi khóa tệp (file-lock) trên hệ điều hành Windows.

---

## PHẦN II. CHI TIẾT 12 MÔ HÌNH TOÁN HỌC, THỐNG KÊ, KINH TẾ HỌC & HỌC MÁY

Dưới đây là toàn bộ 12 mô hình cốt lõi đã được xây dựng trong mã nguồn, giải thích tường tận từ lý do lựa chọn, công thức toán học đến từng bước cài đặt.

---

### Mô hình 1. Định danh Thực thể Xuyên kỳ từ Cấu trúc URL (*Deterministic Entity Resolution*)
- **Tệp cài đặt:** [product_matcher.py](file:///f:/tiki_tttn/src/processing/product_matcher.py#L28-L165)
- **Tại sao phải dùng?**
  Trên TMĐT, nhiều gian hàng bán sản phẩm trùng tên nhau, hoặc cùng một sản phẩm nhưng tuần 1 đặt tên *"Bình giữ nhiệt Elmich 500ml"*, sang tuần 2 đổi tên thành *"[Flash Sale] Bình giữ nhiệt Elmich 500ml chính hãng"*. Nếu ghép cặp theo tên (`product_name`), hệ thống sẽ đứt gãy chuỗi lịch sử hoặc ghép nhầm sản phẩm của hai shop khác nhau.
- **Cách xây dựng từng bước:**
  1. Dùng biểu thức chính quy (Regex) bóc tách 2 mã số bất biến từ đường dẫn Tiki (`https://tiki.vn/...-p74021317.html?spid=74021318`):
     - `pid` (Mã sản phẩm gốc trên catalog Tiki): khớp mẫu `-p([0-9]+)\.html`.
     - `spid` (Mã biến thể của riêng nhà bán cụ thể — Seller Product ID): khớp mẫu `[?&]spid=([0-9]+)`.
  2. Tạo khóa định danh tổ hợp bất biến: `product_key = tiki_{pid}_spid_{spid}`.
  3. Khi đối sánh Tuần $t-1$ và Tuần $t$:
     - Chỉ những bản ghi có `product_key` xuất hiện duy nhất (1–1) ở cả hai tuần mới được gán `match_status = 'matched'` (đạt tỷ lệ khớp thực tế **93,4% – 94,1%** từ Tuần 2 đến Tuần 5).
     - Nếu 1 khóa bị trùng lặp nhiều lần bất thường trong cùng 1 kỳ, gán `ambiguous` và loại khỏi phép trừ lượng bán để tránh nhân bản ảo.

---

### Mô hình 2. Phân rã Cây Danh mục Đa tầng & Cắt Lá Tên Sản phẩm (*5-Level Taxonomy Parser*)
- **Tệp cài đặt:** [data_cleaner.py](file:///f:/tiki_tttn/src/processing/data_cleaner.py#L65-L122), [categories.yaml](file:///f:/tiki_tttn/config/categories.yaml), [query_helpers.py](file:///f:/tiki_tttn/src/utils/query_helpers.py#L8-L30)
- **Tại sao phải dùng?**
  Cột `Danh mục` cào từ thanh điều hướng (breadcrumb) của Tiki có dạng:
  `Nhà Sách Tiki > Sách tiếng Việt > Sách văn học > Tiểu Thuyết > Tiểu Thuyết Phương Tây > Sách Cây Cam Ngọt Của Tôi`
  Phần tử cuối cùng sau dấu `>` thực chất là **tên riêng của từng sản phẩm**, làm số lượng "ngành hàng" bị phình ảo lên tới `46.299` chuỗi khác nhau. Tuy nhiên nếu xóa sạch mọi thứ sau dấu `>`, ta lại đánh mất toàn bộ hệ thống ngành con vô cùng giá trị.
- **Cách xây dựng từng bước:**
  1. Tách chuỗi theo ký tự `>` và chuẩn hóa Unicode chuẩn `NFC`.
  2. **Thuật toán cắt lá sản phẩm (Product-Leaf Stripping):** So khớp phần tử cuối `parts[-1]` với `product_name` (hoặc kiểm tra độ sâu $\ge 3$ tầng). Nếu trùng khớp với tên sản phẩm thì loại bỏ phần tử lá cuối cùng, giữ nguyên toàn bộ các nút danh mục cha phía trước.
  3. **Ánh xạ gốc về 26 Ngành chính chuẩn hóa:** Đưa nút gốc `parts[0]` qua bảng từ điển đồng nghĩa [categories.yaml](file:///f:/tiki_tttn/config/categories.yaml) (ví dụ gộp `NGON` $\rightarrow$ `Thực Phẩm Tươi Sống Giao Nhanh`, sửa các tên sheet bị Excel cắt cụt 31 ký tự như `Laptop - Máy Vi Tính - Linh kiệ`).
  4. **Lưu trữ phân tầng 5 cấp + Đường dẫn tiền tố:**
     - `category` (Cấp 1: `26` ngành) $\rightarrow$ `sub_category` (Cấp 2: `202` ngành) $\rightarrow$ `cat_level_3` (Cấp 3: `936` nhánh) $\rightarrow$ `cat_level_4` (Cấp 4: `1.415` ngách) $\rightarrow$ `cat_level_5` (Cấp 5+: `557` ngách sâu).
     - Ghép chuỗi `category_path = "Cấp 1 > Cấp 2 > ..."` giúp mọi bộ lọc SQL chỉ cần truy vấn tiền tố `category_path = P OR category_path LIKE 'P > %'` là lọc xuyên suốt tới bất kỳ độ sâu nào.

---

### Mô hình 3. Động lượng Lượt bán, Tốc độ Bán Theo Giây Thực & Bù Sai số Làm tròn `1k+`
- **Tệp cài đặt:** [metrics_calculator.py](file:///f:/tiki_tttn/src/processing/metrics_calculator.py#L70-L128), [date_utils.py](file:///f:/tiki_tttn/src/utils/date_utils.py)
- **Tại sao phải dùng?**
  - Khoảng cách giữa hai lần chạy crawler thực tế không bao giờ tròn đúng 7,00 ngày (ví dụ Tuần 1 $\rightarrow$ Tuần 2 cách nhau `7,5 ngày`, Tuần 2 $\rightarrow$ Tuần 3 cách nhau `9,8 ngày`). Nếu chia cứng cho 7, tốc độ bán Tuần 3 sẽ bị thổi phồng giả tạo thêm gần `40%`.
  - Ngoài ra, với các sản phẩm bán trên 1.000 chiếc, giao diện danh mục Tiki đôi khi làm tròn thành `1k+`, `5k+`. Nếu hai tuần liên tiếp cùng hiện `1k+`, hiệu số thô bằng `0` dù sản phẩm vẫn có thêm hàng chục bình luận mua hàng mới.
- **Công thức toán học & Cách xây dựng:**
  1. **Lượt bán tăng thêm thô (Raw Sales Delta):**
     $$\Delta S_{i,t} = \text{Sold}_{i,t} - \text{Sold}_{i,t-1}$$
     *Nguyên tắc minh bạch dữ liệu:* Nếu $\Delta S_{i,t} < 0$ (do hủy/hoàn đơn hoặc Tiki tính lại bộ đếm), hệ thống **không bao giờ ép về 0** trong cơ sở dữ liệu mà giữ nguyên số âm và bật cờ `is_negative_sales_anomaly = True` để tách khỏi tổng doanh thu sạch.
  2. **Khoảng thời gian thực tế chính xác tới từng giây ($\Delta t_{i,t}$) & Tốc độ bán ngày ($v_{i,t}$):**
     $$\Delta t_{i,t} = \frac{\text{Timestamp}(T_{i,t}) - \text{Timestamp}(T_{i,t-1})}{86.400} \quad (\text{ngày}), \qquad v_{i,t} = \frac{\Delta S_{i,t}}{\Delta t_{i,t}} \quad (\text{sp/ngày})$$
  3. **Hiệu chỉnh lượng bán ẩn cho nhóm làm tròn `1k+` (`adjusted_sales_delta`):**
     Khi `is_sold_approx_curr = True`, $\Delta S_{i,t} = 0$ nhưng số nhận xét mới tăng ($\Delta R_{i,t} = \text{Review}_{i,t} - \text{Review}_{i,t-1} > 0$), hệ thống lấy tỷ lệ chuyển đổi trung vị thực nghiệm của ngành $c$ (kẹp trong khoảng an toàn $[5, 25]$ đơn/review):
     $$\widehat{\Delta S}_{i,t} = \text{round}\!\left(\Delta R_{i,t} \times \text{clip}\!\left(\text{Median}_{j \in c}\frac{\Delta S_j}{\Delta R_j},\; 5,\; 25\right)\right)$$

---

### Mô hình 4. Ước lượng Doanh số Giá Bình quân Hai Đầu kỳ & Biên độ Giao động Min–Max
- **Tệp cài đặt:** [query_helpers.py](file:///f:/tiki_tttn/src/utils/query_helpers.py#L33-L40), [market_analysis.py](file:///f:/tiki_tttn/src/analytics/market_analysis.py#L140-L185)
- **Tại sao phải dùng?**
  Chúng ta không biết chính xác từng đơn hàng trong tuần khớp ở mức giá giờ nào. Nếu chỉ lấy $\Delta S \times P_t$ (giá cuối tuần), khi một sản phẩm chạy Flash Sale giá rẻ suốt tuần rồi tối Chủ nhật tăng về giá gốc, doanh thu ước tính sẽ bị thổi phồng quá mức.
- **Công thức toán học:**
  Sử dụng phương pháp xấp xỉ hình thang (Mid-point Price Approximation) kèm khoảng tin cậy cận dưới – cận trên:
  $$\bar{P}_{i,t} = \frac{P_{i,t-1} + P_{i,t}}{2}, \qquad \widehat{\text{Rev}}_{i,t} = \Delta S_{i,t} \times \bar{P}_{i,t}$$
  $$\text{Rev}_{\min} = \sum_i \Delta S_{i,t} \cdot \min(P_{i,t-1}, P_{i,t}), \qquad \text{Rev}_{\max} = \sum_i \Delta S_{i,t} \cdot \max(P_{i,t-1}, P_{i,t})$$

---

### Mô hình 5. Ma trận Định vị Chiến lược Ngành hàng BCG (*Boston Consulting Group Matrix*)
- **Tệp cài đặt:** [category_analysis.py](file:///f:/tiki_tttn/src/analytics/category_analysis.py#L140-L162), [chart_factory.py](file:///f:/tiki_tttn/src/visualization/chart_factory.py#L408-L450)
- **Tại sao phải dùng?**
  Nếu chỉ xếp hạng ngành theo tổng doanh số, doanh nghiệp sẽ bỏ lỡ các ngành ngách mới nổi đang tăng trưởng 50%/tuần hoặc lao vào các ngành tuy lớn nhưng đã bão hòa và suy giảm.
- **Cách xây dựng:**
  - Lấy **Trung vị Doanh số** ($\tilde{R} = \text{Median}(\text{Rev}_c)$) làm vách ngăn dọc và **Trung vị Tốc độ tăng trưởng tuần** ($\tilde{G} = \text{Median}(\text{Growth}\%_c)$) làm vách ngăn ngang (dùng Trung vị thay vì Trung bình cộng để không bị 1–2 siêu ngành kéo lệch tâm ma trận).
  - Chia 26 ngành chính vào 4 góc chiến lược:
    1. **Ngôi sao ($\text{Rev}_c \ge \tilde{R}$ và $G_c \ge \tilde{G}$):** Quy mô lớn & tăng nhanh $\rightarrow$ Ưu tiên đầu tư mở rộng.
    2. **Bò sữa ($\text{Rev}_c \ge \tilde{R}$ và $G_c < \tilde{G}$):** Quy mô lớn & ổn định $\rightarrow$ Duy trì khai thác dòng tiền.
    3. **Ngách Tiềm năng ($\text{Rev}_c < \tilde{R}$ và $G_c \ge \tilde{G}$):** Quy mô nhỏ nhưng tăng vọt $\rightarrow$ Đón đầu xu hướng mới.
    4. **Cần Tái cơ cấu ($\text{Rev}_c < \tilde{R}$ và $G_c < \tilde{G}$):** Quy mô nhỏ & chững lại $\rightarrow$ Hạn chế ôm tồn kho.

---

### Mô hình 6. Kiểm toán Khuyến mại Thật vs Nâng Giá Gốc Giảm Giá Ảo (*Fake Discount Audit*)
- **Tệp cài đặt:** [recalc_canonical_categories.py](file:///f:/tiki_tttn/scripts/recalc_canonical_categories.py#L118-L135), [pricing_analysis.py](file:///f:/tiki_tttn/src/analytics/pricing_analysis.py#L222-L320)
- **Tại sao phải dùng?**
  Trên sàn TMĐT, `original_price` (giá gạch ngang) là con số do shop tự gõ. Rất nhiều shop nâng giá gốc từ `100.000₫` lên `200.000₫` rồi treo nhãn `-50%` để vẫn bán giá `100.000₫`. Đó là lý do tương quan giữa `% giảm giá niêm yết` với lượng bán thực tế gần bằng `0`.
- **Công thức toán học & Phân loại:**
  1. Tính **Giá bán thực tế trung bình lịch sử** của chính mã sản phẩm $i$ ở tất cả các tuần trước đó ($\tau < t$):
     $$\bar{P}^{\text{hist}}_{i,t} = \frac{1}{|\{\tau < t\}|} \sum_{\tau < t} P_{i,\tau}$$
  2. Tính **Tỷ lệ giảm giá thực chất (Real Discount %):**
     $$\text{RealDisc}_{i,t} = \frac{\bar{P}^{\text{hist}}_{i,t} - P_{i,t}}{\bar{P}^{\text{hist}}_{i,t}} \times 100\%$$
  3. Đối chiếu với `% giảm giá tự khai` ($\text{ClaimedDisc}_{i,t}$) để phân làm 4 nhóm minh bạch:
     - *Khuyến mại thật:* $\text{RealDisc}_{i,t} \ge 5\%$ (giá thực bán hạ thật so với các tuần trước).
     - *Nghi vấn Giảm giá ảo:* $\text{ClaimedDisc}_{i,t} \ge 25\%$ nhưng $\text{RealDisc}_{i,t} < 1\%$ (treo biển giảm sâu nhưng giá thực không hạ hoặc còn tăng).
     - *Chiết khấu neo cố định:* Có treo giảm nhẹ quanh năm, giá giữ nguyên.
     - *Niêm yết đúng giá:* Không treo giảm giá (`0%`).

---

### Mô hình 7. Kiểm định Tương quan Kép Tham số & Phi tham số (*Pearson $r$ vs Spearman $\rho$*)
- **Tệp cài đặt:** [pricing_analysis.py](file:///f:/tiki_tttn/src/analytics/pricing_analysis.py#L199-L220), [rating_analysis.py](file:///f:/tiki_tttn/src/analytics/rating_analysis.py#L125-L185)
- **Tại sao phải dùng cả hai?**
  - **Pearson ($r$):** Đo tương quan **tuyến tính** trên giá trị gốc, rất nhạy cảm với các siêu sản phẩm có 50.000 nhận xét.
  - **Spearman ($\rho$):** Chuyển toàn bộ dữ liệu sang **Thứ hạng (Rank)** rồi mới tính tương quan, giúp đo chính xác mối quan hệ **đơn điệu phi tuyến** trên dữ liệu TMĐT bị lệch phải nặng (Power-law distribution):
    $$r = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{\sqrt{\sum (x_i - \bar{x})^2 \sum (y_i - \bar{y})^2}}, \qquad \rho = 1 - \frac{6 \sum d_i^2}{n(n^2 - 1)}$$
  - **Rào chắn khoa học:** Hệ thống khóa không cho phép kết luận thống kê nếu cỡ mẫu hợp lệ $n < 30$, đồng thời xuất kèm trị số $p\text{-value}$ kiểm định giả thuyết $H_0: r = 0$.

---

### Mô hình 8. Đo lường Độc quyền Thị trường (HHI, CR4), Phân tầng 1P/3P & Bảo vệ Giá MAP
- **Tệp cài đặt:** [seller_analysis.py](file:///f:/tiki_tttn/src/analytics/seller_analysis.py#L280-L475)
- **Tại sao phải dùng?**
  Tiki khác Shopee/Lazada ở chỗ Tiki có khối tự doanh **Tiki Trading (1P)** cực lớn. Nếu một nhà bán lẻ mới không biết ngành nào đang bị Tiki Trading độc quyền mà nhập hàng vào cạnh tranh giá thì chắc chắn thua lỗ.
- **Công thức & Kỹ thuật cốt lõi:**
  1. **Khử trùng lặp thông tin gian hàng (Seller Deduplication):** Trong bảng dữ liệu thô, nếu `Tiki Trading` có 5.000 sản phẩm thì cột `shop_followers = 515.455` xuất hiện 5.000 lần. Hệ thống dùng CTE `GROUP BY shop_name` với `MAX(shop_followers)` và `AVG(NULLIF(shop_rating, 0))` để tuyệt đối không bao giờ cộng dồn sai số người theo dõi.
  2. **Tách 3 tầng sinh thái nhà bán:** `Tiki Trading (Tự doanh 1P)` vs `Official Store 3P (Nhãn hàng chính hãng)` vs `Gian hàng thường (Marketplace 3P)`.
  3. **Chỉ số Tập trung CR4 & Chỉ số Độc quyền Herfindahl-Hirschman (HHI):**
     Gọi $s_j \in [0, 100]$ là % thị phần doanh số của gian hàng thứ $j$ trong ngành:
     $$\text{CR}_4 = \sum_{j=1}^{4} s_j, \qquad \text{HHI} = \sum_{j=1}^{M} s_j^2 \in [0,\; 10.000]$$
     - $\text{HHI} < 1.500$: Thị trường cạnh tranh mở (dễ gia nhập).
     - $1.500 \le \text{HHI} < 2.500$: Thị trường tập trung trung bình.
     - $\text{HHI} \ge 2.500$: Thị trường tập trung cao / độc quyền nhóm.
  4. **Cảnh báo Bán phá giá Nhãn hàng (MAP Alert):** Lấy trung vị giá bán của các `Official Store` trong cùng thương hiệu & ngành con làm giá chuẩn $P_{\text{ref}}$, tự động quét các shop ngoài luồng rao bán thấp hơn ngưỡng $P_{\text{ref}} \times (1 - \alpha\%)$.

---

### Mô hình 9. Quản trị Rủi ro Chôn vốn (*Dead-Stock Ratio*) & Vòng đời Kệ hàng (*SKU Lifecycle*)
- **Tệp cài đặt:** [category_analysis.py](file:///f:/tiki_tttn/src/analytics/category_analysis.py#L317-L355), [product_analysis.py](file:///f:/tiki_tttn/src/analytics/product_analysis.py#L222-L350)
- **Tại sao phải dùng?**
  Tránh "thiên kiến kẻ sống sót" (*Survivorship Bias* — chỉ nhìn top hàng bán chạy mà quên mất 70% mặt hàng đăng lên không bán nổi 1 đơn).
- **Cách xây dựng:**
  - **Tỷ lệ tồn đọng đa kỳ (`dead_stock_pct`):** Tỷ lệ % các mã sản phẩm xuất hiện liên tiếp từ $\ge 2$ chặng tuần nhưng tổng lượng bán tăng thêm $\sum_t \Delta S_{i,t} = 0$.
  - **Mô hình Vòng đời Lên kệ & Rời kệ (`LEFT ANTI JOIN` giữa $W_{t-1}$ và $W_t$):**
    - *Sản phẩm mới chào sân:* Có mặt ở $W_t$ nhưng chưa có ở $W_{t-1}$ ($W_t \setminus W_{t-1}$).
    - *Sản phẩm đứt hàng / rời kệ:* Từng bán ở $W_{t-1}$ nhưng biến mất ở $W_t$ ($W_{t-1} \setminus W_t$).

---

### Mô hình 10. Học máy Phân cụm Chân dung Sản phẩm (*K-Means Clustering + Silhouette + PCA 2D*)
- **Tệp cài đặt:** [clustering.py](file:///f:/tiki_tttn/src/ml/clustering.py#L54-L206)
- **Tại sao phải dùng?**
  Giúp máy tính tự động gom hàng chục nghìn sản phẩm có hành vi tương đồng thành $K$ nhóm chiến lược mà con người không thể phân loại thủ công trên 5 chiều cùng lúc.
- **Quy trình 5 bước toán học trong code:**
  1. **Trích xuất vector 5 đặc trưng:** Giá bán ($P$), % Giảm giá ($D$), Điểm sao ($R$), Số nhận xét ($V$), Tốc độ bán ngày ($S$).
  2. **Biến đổi Logarit khử độ lệch cực đoan:** Vì $P, V, S$ trải dài từ 0 đến hàng chục triệu, áp dụng $x' = \ln(1 + \max(0, x))$ cho 3 biến này để nén phân phối lệch phải về gần phân phối chuẩn, tránh việc biến Giá (hàng triệu đồng) nuốt chửng biến Điểm sao (0–5).
  3. **Chuẩn hóa Z-Score (`StandardScaler`):** Đưa cả 5 chiều về cùng kỳ vọng $0$ và phương sai $1$:
     $$z_{ij} = \frac{x'_{ij} - \mu_j}{\sigma_j}$$
  4. **Tối ưu hóa K-Means & Đánh giá Silhouette Score:**
     Cực tiểu hóa tổng bình phương khoảng cách nội cụm $\mathcal{J} = \sum_{k=1}^K \sum_{i \in C_k} \|\mathbf{z}_i - \boldsymbol{\mu}_k\|^2$ (`n_init=10`, `random_state=42`) và chấm điểm gắn kết cụm bằng hệ số Silhouette:
     $$s(i) = \frac{b(i) - a(i)}{\max\{a(i),\; b(i)\}} \in [-1, 1]$$
     (trên dữ liệu thực tế với $K=4$, mô hình đạt `Silhouette ≈ 0.4006` — mức phân tách tốt đối với dữ liệu hành vi thương mại điện tử thực).
  5. **Chiếu giảm chiều PCA 2D & Định danh Nhãn kinh doanh:** Phân rã trị riêng ma trận hiệp phương sai của $\mathbf{Z}$ lấy 2 trục thành phần chính $(PC_1, PC_2)$ giữ lại nhiều phương sai thông tin nhất để vẽ lên mặt phẳng 2D, sau đó đối chiếu trung bình cụm với trung vị mẫu để tự động đặt tên (*Cao cấp - Bán chạy, Giá rẻ - Bán chạy, Phổ thông...*).

---

### Mô hình 11. Phân loại Động lượng Xu hướng Đa chế độ (*Velocity Momentum Classifier*)
- **Tệp cài đặt:** [trend_classifier.py](file:///f:/tiki_tttn/src/ml/trend_classifier.py#L18-L101)
- **Tại sao phải dùng?**
  Một sản phẩm bán 100 chiếc tuần này là tốt hay xấu? Nếu tuần trước bán 30 chiếc thì là **Bứt phá (+233%)**, nhưng nếu tuần trước bán 300 chiếc thì là **Đang lao dốc (-67%)**. Phải đo **đạo hàm bậc hai (gia tốc bán)** mới bắt được sự đảo chiều xu hướng sớm.
- **Công thức phân lớp:**
  $$\text{VelocityChange}\%_i = \frac{v_{i,t} - v_{i,t-1}}{v_{i,t-1}} \times 100\%$$
  - $\ge +20\%$: **Tăng trưởng mạnh**
  - Trong $(-20\%, +20\%)$: **Ổn định**
  - $\le -20\%$: **Suy giảm**
  - Dự phòng thông minh: Nếu chưa có kỳ liền trước, tự động chuyển sang phân lớp theo tứ phân vị tốc độ bán ($Q_{75}$ = *Top 25% Bán chạy*, $Q_{50}$ = *Bán ổn định*).

---

### Mô hình 12. Phát hiện Bất thường Đa tầng (*Rule-Based Heuristics + Isolation Forest*)
- **Tệp cài đặt:** [anomaly_detection.py](file:///f:/tiki_tttn/src/ml/anomaly_detection.py#L20-L108)
- **Tại sao kết hợp cả Luật cứng lẫn Học máy?**
  - **Tầng 1 (Rule-Based):** Bắt chính xác 100% các vi phạm logic vật lý đã biết ($\Delta S < 0$, nhảy giá $\ge +150\%$ hoặc $\le -70\%$, bán $> 10.000\text{ sp/ngày}$) với lý do giải thích rõ bằng tiếng Việt.
  - **Tầng 2 (Scikit-learn `IsolationForest`):** Phát hiện các **ngoại lệ đa biến tinh vi** (ví dụ giá đắt bất thường trong phân khúc, không giảm giá nhưng tốc độ bán lại vọt cao khác thường). Thuật toán xây dựng `100` cây phân tách ngẫu nhiên trên không gian $\ln(1+x)$ với `contamination = 0.02` (2%): những điểm dị biệt nằm cô lập sẽ bị tách rời chỉ sau rất ít nhát cắt (đường đi gốc-lá ngắn), sinh ra `anomaly_score < 0`.

---

## PHẦN III. TOÀN BỘ HỆ THỐNG SƠ ĐỒ & BIỂU ĐỒ TRÊN 9 PHÂN HỆ (TẠI SAO DÙNG & XÂY DỰNG NHƯ THẾ NÀO)

> [!TIP]
> **Nguyên tắc Thiết kế Giao diện (UI/UX Design Rules) áp dụng xuyên suốt toàn hệ thống:**
> 1. **Mỗi sơ đồ nằm độc lập trên 1 hàng ngang toàn màn hình (1 Chart Per Row):** Không ép 2 sơ đồ chật chội cạnh nhau để người không chuyên dễ đọc nhãn tiếng Việt và chú thích.
> 2. **Biểu tượng Gợi ý `?` (Interactive Hover Tooltip) trên mọi sơ đồ:** Di chuột vào dấu `?` cạnh tiêu đề để xem ngay 3 gạch đầu dòng: *Ý nghĩa — Cách đọc — Ứng dụng thực tế*.
> 3. **Định dạng số tiếng Việt thân thiện (`nghìn`, `triệu`, `tỷ`) & Không dùng Emoji trang trí rối mắt.**

Tất cả sơ đồ đều được chuẩn hóa qua nhà máy sản xuất biểu đồ [chart_factory.py](file:///f:/tiki_tttn/src/visualization/chart_factory.py):

### 1. Trang chủ — Trung tâm Điều hành ([0_Control_Center.py](file:///f:/tiki_tttn/views/0_Control_Center.py))
| Sơ đồ / Thành phần | Loại biểu đồ | Tại sao chọn loại biểu đồ này? | Cách xây dựng kỹ thuật |
| :--- | :--- | :--- | :--- |
| **Biểu đồ 1: Xu hướng Doanh số ước tính qua từng tuần** | Đường cong mượt tô vùng (`Spline Area-Line Chart`) | Dữ liệu chuỗi thời gian liên tục cần đường nối để mắt người nhận diện ngay độ dốc tăng/giảm và đỉnh/đáy mùa vụ; lớp màu nền mờ (`opacity 0.08`) tạo cảm nhận rõ về "khối lượng dòng tiền". | `go.Scatter(mode="lines+markers+text", line=dict(shape="spline", smoothing=0.6), fill="tozeroy")`, in trực tiếp nhãn `tỷ ₫` trên đỉnh mỗi nút tuần. |
| **Biểu đồ 2: Xu hướng Số lượng sản phẩm bán ra qua từng tuần** | Đường cong mượt tô vùng (`Spline Area-Line Chart`) | Đặt ngay hàng dưới Biểu đồ Doanh số (cùng trục hoành các cặp tuần) để lãnh đạo đối chiếu song song: Doanh thu tăng do bán được nhiều hàng hơn hay do giá hàng đắt lên. | Truy vấn `SUM(sales_delta)` trên các bản ghi hợp lệ (`has_anomaly = FALSE`), màu xanh `PRIMARY_COLOR (#0B74E5)`. |

### 2. Phân hệ 01 — Báo cáo Thị trường Tổng quan ([1_Market_Overview.py](file:///f:/tiki_tttn/views/1_Market_Overview.py))
| Sơ đồ / Thành phần | Loại biểu đồ | Tại sao chọn loại biểu đồ này? | Cách xây dựng kỹ thuật |
| :--- | :--- | :--- | :--- |
| **Xếp hạng 12 Ngành hàng chính dẫn đầu** | Cột ngang bo góc (`Horizontal Bar Chart`) | Tên ngành tiếng Việt rất dài (*"Laptop - Máy Vi Tính - Linh kiện"*). Nếu vẽ cột đứng, chữ trục X sẽ bị xoay chéo 45° rất khó đọc; vẽ cột ngang giúp chữ nằm ngang tự nhiên từ trái sang phải. | Sắp xếp tăng dần trước khi đưa vào `go.Bar(orientation="h", cornerradius=5)` để thanh lớn nhất nằm trên đỉnh, tự căn lề `automargin=True`. |
| **Sức mua theo 8 Khoảng mức giá** | Cột đứng (`Vertical Column Chart`) | 8 nấc giá (`<50k` $\rightarrow$ `>5 triệu`) là biến thứ bậc tăng dần tự nhiên từ trái qua phải; cột đứng giúp nhìn ngay dạng phân phối chuẩn hay lệch trái của túi tiền người mua. | Phân nhóm SQL `CASE WHEN price_curr < ...` cố định `tier_order 1..8` để các cột luôn giữ đúng thứ tự giá tăng dần chứ không bị xáo trộn. |
| **Thị phần Top 10 Thương hiệu & Top 10 Gian hàng** | Biểu đồ Vòng khuyên kèm Chú thích phải (`Donut Chart + Right Legend`) | Biểu đồ tròn thường bị vỡ chữ nếu vẽ quá 9 lát nhỏ. Vòng khuyên rỗng tâm (`hole=0.56`) giảm cảm giác nặng nề và dễ so sánh góc cung hơn hình tròn đặc. | Tự động gộp các phần tử từ vị trí thứ 9 trở đi vào lát `"Nhóm còn lại"`, đặt chú thích dọc bên phải (`x=0.62`) + dòng footer tính tổng độ tập trung Top 10 so với toàn sàn. |
| **Cấu trúc 3 Tầng Kênh bán (1P Tiki Trading · 3P Official · Shop thường)** | Biểu đồ Vòng khuyên 3 mảng màu tương phản | Thể hiện cơ cấu tổng bằng 100% giữa đúng 3 mô hình kinh doanh cốt lõi trên Tiki. | Phối màu phân biệt ngữ nghĩa: Đỏ cam (`#D92D20`) cho Tiki Trading 1P, Xanh đậm (`#0B74E5`) cho Official 3P, Xanh nhạt (`#93C5FD`) cho Shop thường. |
| **Diễn biến đa kỳ của nhánh đang lọc** | Đường cong xu hướng (`Spline Line Chart`) | Cho phép kiểm tra xu hướng thời gian của riêng 1 ngành con khi người dùng chọn bộ lọc thác nước phía trên. | Tự động đổi trục tung và đơn vị tiền tệ theo nút gạt `Doanh số ước tính` / `Lượt bán`. |

### 3. Phân hệ 02 — Phân tích Ngành hàng, Cây Đa tầng & BCG ([2_Category_Analytics.py](file:///f:/tiki_tttn/views/2_Category_Analytics.py))
| Sơ đồ / Thành phần | Loại biểu đồ | Tại sao chọn loại biểu đồ này? | Cách xây dựng kỹ thuật |
| :--- | :--- | :--- | :--- |
| **Sơ đồ Cây Phân cấp Đa tầng (Ngành chính → Con → Nhánh → Ngách → SP)** | Bản đồ Cây Tương tác (`Interactive Treemap`) | Không có biểu đồ cột hay tròn nào hiển thị nổi 5 tầng lồng nhau cùng lúc. Treemap dùng diện tích hình chữ nhật lồng nhau và cho phép **click chuột phóng to** từng tầng như bản đồ số. | `px.treemap(path=[level_1..product_leaf], values=m_col)`: tự động mở sâu tới tận lá sản phẩm khi người dùng chọn 1 ngành cụ thể. |
| **Xếp hạng Nhánh con Tầng kế tiếp** | Cột ngang động theo độ sâu bộ lọc | Giúp so sánh chính xác con số tuyệt đối giữa các ngành con ngang cấp (bổ trợ cho Treemap). | Hàm `get_subcategory_summary_table` tự đếm độ sâu dấu `>` của bộ lọc để tự động chuyển cột SQL từ `sub_category` $\rightarrow$ `cat_level_3` $\rightarrow$ `cat_level_4` $\rightarrow$ `cat_level_5`. |
| **Ma trận Cơ hội Đầu tư BCG** | Biểu đồ Bong bóng 4 Góc phần tư (`Quadrant Bubble Chart`) | Kết hợp được **4 chiều thông tin** trong 1 hình duy nhất: Trục X (Quy mô Doanh số), Trục Y (% Tăng trưởng), Độ lớn bóng (Số shop cạnh tranh), Màu sắc (4 nhóm chiến lược). | `px.scatter` kết hợp `fig.add_vline(med_x)` và `fig.add_hline(med_y)` nét đứt chia 4 vùng chiến lược chuẩn quản trị. |
| **Hiệu suất bán bình quân / Sản phẩm** | Cột ngang (`Horizontal Bar`) | Khắc phục bẫy "ngành đông sản phẩm thì tổng bán lớn", đo độ đắt khách trung bình trên 1 mặt hàng. | Tính tỷ số `SUM(sales_delta) / COUNT(DISTINCT active_product_key)`. |
| **Cảnh báo Rủi ro Chôn vốn (Dead-Stock %)** | Cột ngang cảnh báo đỏ (`DANGER_COLOR`) | Nhấn mạnh thị giác về mức độ rủi ro hàng ế tồn đọng giữa các ngành. | Đếm tỷ lệ SKU theo dõi $\ge 2$ kỳ có tổng `sales_delta = 0`. |
| **Khoảng giá phổ biến 10 Ngành lớn** | Biểu đồ Hộp Tứ phân vị (`Box Plot`) | Giá TMĐT có nhiều hàng siêu đắt làm lệch giá trung bình; Box Plot cho thấy rõ Trung vị ($Q_2$) và dải giá của 50% sản phẩm phổ thông ($Q_1 \rightarrow Q_3$). | Cắt lọc ngưỡng phân vị `quantile(0.95)` trước khi vẽ `px.box` để hộp không bị ép dẹt bởi vài món hàng trăm triệu đồng. |
| **Bản đồ nhiệt 26 Ngành × Đa tuần** | Ma trận Nhiệt (`2D Heatmap`) | Quan sát cùng lúc $26 \times 4 = 104$ điểm dữ liệu ngành–tuần mà biểu đồ đường nhiều dây (spaghetti line chart) sẽ bị rối không thể đọc nổi. | `go.Heatmap` với thang màu xanh đơn sắc (`#F8FAFC` $\rightarrow$ `#0C4A6E`) kèm nhãn giá trị rút gọn in thẳng vào từng ô. |

### 4. Phân hệ 03 — Sản phẩm, Vòng đời & Lịch sử Giá ([3_Product_Analytics.py](file:///f:/tiki_tttn/views/3_Product_Analytics.py))
- **Bảng xếp hạng Sản phẩm HTML Giàu thông tin (`render_product_table`):** Kết hợp ảnh thu nhỏ sản phẩm (có SVG dự phòng khi ảnh lỗi), huy hiệu `OFFICIAL`, sao đánh giá, huy hiệu `% giảm giá`, mũi tên tăng trưởng kỳ trước (`▲/▼`), phân trang và xuất CSV.
- **2 Biểu đồ Đường Lịch sử Cá nhân từng Sản phẩm (Lịch sử Giá bán & Lịch sử Tổng lượt bán tích lũy):** Đặt trên 2 hàng độc lập giúp thấy rõ mối quan hệ nhân quả trực tiếp trên 1 mã hàng (tuần nào hạ đường Giá thì tuần đó đường Lượt bán tích lũy dốc đứng lên).

### 5. Phân hệ 04 — Mức giá, Khuyến mại & Kiểm toán Giá Ảo ([4_Pricing_Promotion.py](file:///f:/tiki_tttn/views/4_Pricing_Promotion.py))
- **Biểu đồ Cột đứng 8 Khoảng giá** đối ứng với **Biểu đồ Vòng khuyên Cơ cấu Nguồn cung SP theo giá**: Đặt nối tiếp giúp phát hiện khoảng trống thị trường (tầm giá ít người bán nhưng doanh thu lớn).
- **Biểu đồ Cột ngang Kiểm toán 4 Nhóm Trung thực Khuyến mại** & **Biểu đồ 5 Bậc Độ sâu Chiết khấu**: Bóc tách hiệu quả thực tế giữa giảm giá thật và treo giảm giá ảo.

### 6. Phân hệ 05 — Đánh giá Sao & Nhận xét Social Proof ([5_Rating_Review.py](file:///f:/tiki_tttn/views/5_Rating_Review.py))
- **Biểu đồ Cột ngang 5 Nhóm Điểm sao** (`Chưa có đánh giá` $\rightarrow$ `4.8 - 5.0 sao`).
- **Biểu đồ Cột đứng 5 Cột mốc Số lượng Review** (`0`, `1–10`, `11–50`, `51–200`, `>200 review`): Chỉ ra rõ "ngưỡng bùng nổ niềm tin" từ mốc `50+ nhận xét`.
- **Biểu đồ Phân tán (`Scatter Plot`) Số lượt Review × Tốc độ bán/ngày:** Lấy mẫu ngẫu nhiên có kiểm soát (`random_state=42`, tối đa `2.000` điểm trong phân vị `95%`) giúp trình duyệt mượt mà và làm lộ rõ vùng góc trên-trái (sản phẩm mới ít review nhưng tốc độ bán cực nhanh).

### 7. Phân hệ 06 — Thương hiệu, HHI & Bảo vệ Giá MAP ([6_Brand_Seller.py](file:///f:/tiki_tttn/views/6_Brand_Seller.py))
- **Cột ngang Top 10 & Vòng khuyên Thị phần** cho cả Thương hiệu lẫn Gian hàng.
- **Vòng khuyên 3 Tầng Sinh thái (1P / 3P Official / 3P Thường)**.
- **Biểu đồ Cột ngang Xếp hạng Điểm Độc quyền HHI (0–10.000) của 26 Ngành chính:** Giúp nhà đầu tư nhìn lướt qua biết ngay ngành nào độc quyền cao, ngành nào cạnh tranh mở.

### 8. Phân hệ 07 — Phân tích Nâng cao & Học máy ([7_Advanced_Analytics.py](file:///f:/tiki_tttn/views/7_Advanced_Analytics.py))
- **Bản đồ Phân tán Phân cụm 2D (`K-Means + PCA Scatter Plot`):** Tô màu theo cụm `0..K-1`, di chuột vào từng chấm hiện tên sản phẩm thực tế, đi kèm bảng giải nghĩa Chân dung Cụm ngay bên dưới.
- **Biểu đồ Vòng khuyên Cơ cấu Trạng thái Động lượng Xu hướng** (*Tăng trưởng mạnh, Ổn định, Suy giảm*).

### 9. Phân hệ 08 — Kiểm toán Chất lượng Dữ liệu ([8_Data_Quality.py](file:///f:/tiki_tttn/views/8_Data_Quality.py))
- **Biểu đồ Cột đứng Sản lượng Bản ghi Thu thập qua 5 Tuần:** Xác nhận quy mô mẫu ổn định (~30.600 ở Tuần 1 lên ~41.600–43.400 ở Tuần 2–5).
- **Ma trận Nhiệt Tỷ lệ Khuyết thiếu 18 Trường (`Missingness Gradient Matrix`)** & **Bảng Độ phủ 26 Ngành × 5 Tuần:** Chứng minh tính minh bạch và toàn vẹn của quy trình kỹ thuật dữ liệu.

---

## PHẦN IV. 5 CÂU HỎI PHẢN BIỆN HỘI ĐỒNG THƯỜNG HỎI & CÁCH TRẢ LỜI ĐIỂM TỐI ĐA

> [!NOTE]
> Phần này giúp bạn chuẩn bị sẵn lập luận sắc bén khi bảo vệ báo cáo thực tập / khóa luận trước giảng viên phản biện.

1. **Câu hỏi 1: *"Dữ liệu cào từ giao diện web không phải số liệu kế toán nội bộ của Tiki, làm sao em đảm bảo ước lượng doanh số có độ tin cậy?"***
   - **Trả lời:** Hệ thống kiểm soát sai số qua 4 lớp chặt chẽ: (1) Ghép nối chính xác mã định danh `pid + spid` từ URL để chỉ trừ lượng bán trên cùng 1 biến thể sản phẩm; (2) Cô lập toàn bộ bản ghi có lượng bán tụt âm hoặc nhảy giá $>150\%$ thay vì cộng gộp mù quáng; (3) Dùng công thức giá bình quân hai đầu kỳ $\frac{P_{t-1}+P_t}{2}$ kèm biên độ `Min – Max` rõ ràng; và (4) Bù sai số làm tròn `1k+` dựa trên tốc độ tăng nhận xét thực tế của ngành.

2. **Câu hỏi 2: *"Tại sao hệ số tương quan Pearson giữa % Giảm giá và Tốc độ bán lại rất thấp (gần bằng 0)? Phải chăng khuyến mại trên Tiki vô tác dụng?"***
   - **Trả lời:** Không phải khuyến mại vô tác dụng, mà do `% giảm giá niêm yết` bị nhiễu bởi hiện tượng nhà bán tự nâng `giá gốc` rồi treo biển giảm giá ảo quanh năm. Khi hệ thống của em dùng mô hình **Kiểm toán Giá Lịch sử (`hist_avg_price`)** để tách riêng nhóm *Giảm giá thật so với các tuần trước*, nhóm khuyến mại thật cho tốc độ tiêu thụ vượt trội rõ rệt. Đây chính là phát hiện thực nghiệm đắt giá của đề tài.

3. **Câu hỏi 3: *"Tại sao trong mô hình K-Means em phải lấy `log1p` trước khi đưa vào `StandardScaler`?"***
   - **Trả lời:** Vì K-Means dùng khoảng cách Euclid. Các biến như Giá bán (tới hàng chục triệu đồng) và Số nhận xét (tới hàng chục nghìn) có phân phối lệch phải cực đoan (*Heavy-tailed*). Nếu chỉ chuẩn hóa Z-score thông thường mà không lấy $\ln(1+x)$ trước, độ lệch chuẩn $\sigma$ bị kéo giãn bởi vài điểm cực đại khiến 95% sản phẩm bình thường bị ép dính vào nhau gần điểm 0, làm thuật toán phân cụm thất bại.

4. **Câu hỏi 4: *"Nếu một doanh nghiệp vừa và nhỏ sử dụng hệ thống này vào sáng thứ Hai đầu tuần, họ sẽ thao tác theo quy trình nào để ra quyết định nhập hàng?"***
   - **Trả lời:** Quy trình 4 bước: (1) Mở **Phân hệ 02 (Ma trận BCG & Cảnh báo Dead-Stock)** để chọn ngành thuộc góc *Ngôi sao* hoặc *Ngách Tiềm năng* có tỷ lệ tồn đọng 0 đơn thấp; (2) Mở **Phân hệ 06 (Chỉ số HHI)** để kiểm tra ngành đó có bị `Tiki Trading 1P` độc quyền ($\text{HHI} > 2.500$) hay không; (3) Dùng **Bộ lọc Thác nước 5 tầng** khoan sâu xuống đúng ngách hàng con và vào **Phân hệ 04** xác định khoảng giá bán chạy nhất; (4) Vào **Phân hệ 03** xem các sản phẩm mới chào sân đang bán chạy hoặc sản phẩm đối thủ vừa đứt hàng để tung hàng thay thế, rồi bấm **Xuất Báo cáo Excel 6 Sheet** gửi cuộc họp giao ban.

5. **Câu hỏi 5: *"Tại sao em không cộng tổng lượng `Người theo dõi shop` của tất cả các dòng sản phẩm để xếp hạng gian hàng?"***
   - **Trả lời:** Vì dữ liệu thu thập ở cấp độ sản phẩm (mỗi dòng là 1 sản phẩm, nhưng thông tin `shop_followers` là thuộc tính chung của cả gian hàng lặp lại trên mọi sản phẩm của shop đó). Nếu dùng hàm `SUM()` sẽ gây lỗi nhân bản dữ liệu nghiêm trọng (shop có 1.000 SP sẽ bị nhân gấp 1.000 lần lượng theo dõi). Hệ thống của em đã chuẩn hóa bằng CTE khử trùng lặp theo thực thể gian hàng (`GROUP BY shop_name` lấy `MAX(shop_followers)`).
