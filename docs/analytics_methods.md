# PHƯƠNG PHÁP VÀ MÔ HÌNH PHÂN TÍCH DỮ LIỆU
## TIKI CONSUMER TREND ANALYTICS SYSTEM

> **Tài liệu phục vụ:** Báo cáo thực tập tốt nghiệp & Báo cáo khóa luận tốt nghiệp  
> **Sinh viên:** Dương Hữu Hưng (A48162) – Chuyên ngành Hệ thống thông tin – ĐH Thăng Long

---

### 1. Phương pháp tính Lượng bán tăng thêm (Sales Delta)

#### 1.1. Mục đích
Ước lượng số lượng sản phẩm được thị trường tiêu thụ giữa hai kỳ quan sát liên tiếp từ dữ liệu cào công khai trên sàn thương mại điện tử Tiki.

#### 1.2. Dữ liệu đầu vào
- $Sold_{curr}$: Lượt đã bán tích lũy của sản phẩm $i$ tại kỳ quan sát hiện tại ($t_2$).
- $Sold_{prev}$: Lượt đã bán tích lũy của sản phẩm $i$ tại kỳ quan sát liền trước ($t_1$).
- Điều kiện định danh: Cùng một sản phẩm đã ghép nối thành công (`match_status == 'matched'`).

#### 1.3. Công thức toán học
$$\Delta S_i = Sold_{curr, i} - Sold_{prev, i}$$

#### 1.4. Điều kiện áp dụng & Xử lý ngoại lệ
- Chỉ tính toán khi sản phẩm được nhận diện chính xác qua mã định danh ổn định (`product_key` bóc tách từ Tiki URL).
- **Quy tắc xử lý giá trị âm:** Nếu $\Delta S_i < 0$ (chỉ số đã bán bị giảm, có thể do Tiki hoàn đơn hàng loạt, thay đổi thuật toán hiển thị hoặc lỗi ghi nhận), hệ thống **tuyệt đối không tự ý gán bằng 0**. Bản ghi này được gắn cờ `is_negative_sales_anomaly = True` và tự động loại trừ khỏi tổng lượng bán hợp lệ của ngành và sàn cho đến khi được kiểm toán viên xác nhận.

#### 1.5. Giới hạn phương pháp
- Chỉ số `sold_count` trên sàn Tiki là số lượt bán tích lũy làm tròn, không đồng nhất hoàn toàn với số đơn hàng thực tế (Order Count) hay doanh thu nội bộ (GMV).
- Các sản phẩm có lượng bán dạng `1k+`, `10k+` được gắn cờ `is_sold_count_approx = True` để người phân tích lưu ý biên độ sai số.

---

### 2. Phương pháp tính Tốc độ bán hàng ngày (Daily Sales Rate)

#### 2.1. Mục đích
Chuẩn hóa lượng bán theo khoảng thời gian thực tế để có thể so sánh công bằng giữa các kỳ quan sát có khoảng cách ngày khác nhau.

#### 2.2. Dữ liệu đầu vào
- $\Delta S_i$: Lượng bán tăng thêm của sản phẩm $i$.
- $T_{curr, i}$: Thời điểm cào thực tế tại kỳ hiện tại (`collected_at_curr`).
- $T_{prev, i}$: Thời điểm cào thực tế tại kỳ trước (`collected_at_prev`).

#### 2.3. Công thức toán học
$$\Delta t_i = \frac{\text{Timestamp}(T_{curr, i}) - \text{Timestamp}(T_{prev, i})}{86.400 \text{ giây}}$$

$$Daily\ Sales\ Rate_i = \frac{\Delta S_i}{\Delta t_i} \quad (\text{sản phẩm/ngày})$$

#### 2.4. Tính cấp thiết thực tế
Dữ liệu thực nghiệm qua các kỳ cào cho thấy:
- Kỳ 1 (`2026-10-10`) đến Kỳ 2 (`2026-10-18`): khoảng cách là **7.5 ngày**.
- Kỳ 2 (`2026-10-18`) đến Kỳ 3 (`2026-10-27`): khoảng cách là **9.8 ngày**.  
Nếu mặc định chia cho 7 ngày, tốc độ bán của Kỳ 3 sẽ bị thổi phồng sai lệch tới gần 40%. Việc tính $\Delta t_i$ theo giây thực tế đảm bảo tính chính xác và khoa học của đề tài.

---

### 3. Phương pháp tính Biến động giá (Price Change Percentage)

#### 3.1. Mục đích
Đo lường mức độ điều chỉnh giá bán của nhà bán hàng qua các thời kỳ.

#### 3.2. Công thức
$$\Delta P_{\%_i} = \frac{Price_{curr, i} - Price_{prev, i}}{Price_{prev, i}} \times 100\%$$

#### 3.3. Phân loại biến động
- $\Delta P_{\%} > +150\%$: Gắn cờ cảnh báo bất thường tăng giá đột biến (`is_price_jump_anomaly`).
- $\Delta P_{\%} < -70\%$: Gắn cờ cảnh báo xả kho hoặc giảm giá sâu bất thường.

---

### 4. Phương pháp Kiểm định Tương quan Thống kê (Statistical Correlation)

#### 4.1. Hệ số tương quan Pearson ($r$)
Đo lường mức độ tương quan tuyến tính giữa hai biến định lượng:
$$r = \frac{\sum (X_i - \bar{X})(Y_i - \bar{Y})}{\sqrt{\sum (X_i - \bar{X})^2 \sum (Y_i - \bar{Y})^2}}$$
- Ứng dụng: Đánh giá mối quan hệ giữa tỷ lệ giảm giá (`discount_percent`) và tốc độ bán (`daily_sales_rate`).

#### 4.2. Hệ số tương quan hạng Spearman ($\rho$)
Đo lường mức độ tương quan đơn điệu phi tuyến:
$$\rho = 1 - \frac{6 \sum d_i^2}{n(n^2 - 1)}$$
- Ứng dụng: Đánh giá mối liên hệ giữa số lượt nhận xét (`review_count`), điểm số đánh giá (`rating_score`) với lượng bán. Biến số nhận xét thường có phân phối lệch phải mạnh (Power-law/Log-normal distribution), do đó Spearman phản ánh bản chất khách quan hơn Pearson.

#### 4.3. Điều kiện áp dụng
- Chỉ tính toán khi kích thước mẫu hợp lệ $n \ge 30$.
- Kèm theo giá trị $p$-value ($p < 0.05$ là có ý nghĩa thống kê).
- Luôn hiển thị cảnh báo: **Tương quan không đồng nghĩa với quan hệ nhân quả (Correlation does not imply Causation)**.

---

### 5. Mô hình Học máy: Phân cụm sản phẩm (K-Means Clustering)

#### 5.1. Mục đích
Phân nhóm tự động danh mục hàng chục nghìn sản phẩm thành các cụm tiêu biểu dựa trên hành vi giá, khuyến mại, độ uy tín và sức tiêu thụ.

#### 5.2. Không gian đặc trưng (Feature Vector)
Mỗi sản phẩm được biểu diễn bởi vector 5 chiều:
$$\mathbf{x}_i = [\log(Price_i + 1), Discount\%_i, Rating_i, \log(Reviews_i + 1), \log(DailyRate_i + 1)]$$
Biến đổi log tự nhiên $\log(1 + x)$ được áp dụng cho $Price$, $Reviews$ và $DailyRate$ để xử lý độ lệch phân phối cực đoan trong thương mại điện tử.

#### 5.3. Tiền xử lý & Chuẩn hóa
Chuẩn hóa Z-Score bằng `StandardScaler`:
$$z = \frac{x - \mu}{\sigma}$$

#### 5.4. Đánh giá chất lượng phân cụm
- **Hệ số Silhouette Score:** Đánh giá độ chặt chẽ nội cụm và độ phân tách ngoại cụm ($s \in [-1, 1]$).
- **Giảm chiều dữ liệu PCA (Principal Component Analysis):** Chiếu không gian 5 chiều xuống không gian 2D ($PC_1, PC_2$) phục vụ trực quan hóa phân cụm trên biểu đồ Scatter Plot.

---

### 6. Mô hình Học máy: Phát hiện bất thường (Anomaly Detection)

#### 6.1. Hướng tiếp cận đa tầng
1. **Tầng 1 (Rule-based heuristics):**
   - Chênh lệch lượng bán âm: $\Delta S_i < 0$.
   - Giá nhảy vọt: $|\Delta P_{\%_i}| > 150\%$.
   - Sức bán ngày phi thực tế: $DailyRate_i > 10.000$ sản phẩm/ngày.
2. **Tầng 2 (Unsupervised ML - Isolation Forest):**
   - Ứng dụng thuật toán rừng cô lập (`IsolationForest` từ Scikit-learn) với tỷ lệ ô nhiễm kỳ vọng (`contamination = 0.02`).
   - Tách biệt các điểm dữ liệu bất thường đa chiều trong không gian đặc trưng mà các quy tắc đơn lẻ không phát hiện được.
