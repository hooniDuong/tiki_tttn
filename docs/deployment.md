# HƯỚNG DẪN CÀI ĐẶT VÀ VẬN HÀNH HỆ THỐNG
## TIKI CONSUMER TREND ANALYTICS SYSTEM

> **Tài liệu phục vụ:** Báo cáo thực tập tốt nghiệp & Bàn giao hệ thống  
> **Sinh viên:** Dương Hữu Hưng (A48162)  
> **Ngành:** Hệ thống thông tin – ĐH Thăng Long – 2026

---

### 1. Yêu cầu môi trường (System Requirements)
- **Hệ điều hành:** Windows 10/11, macOS, Linux (Ubuntu 20.04+).
- **Python:** Phiên bản `>= 3.11` (khuyến nghị Python 3.12).
- **Công cụ quản lý gói:** `uv` hoặc `pip`.
- **Dung lượng đĩa trống:** Tối thiểu 2 GB cho cơ sở dữ liệu DuckDB và Parquet.

---

### 2. Các bước cài đặt từ đầu (Installation Steps)

#### Bước 1: Clone hoặc mở thư mục mã nguồn
```powershell
cd d:\tttn
```

#### Bước 2: Tạo môi trường ảo Python 3.12 và kích hoạt
Sử dụng `uv` (nhanh hơn 10x):
```powershell
uv venv .venv --python 3.12
.venv\Scripts\activate
```
Hoặc sử dụng `python -m venv`:
```powershell
python -m venv .venv
.venv\Scripts\activate
```

#### Bước 3: Cài đặt các thư viện phụ thuộc
```powershell
uv pip install -r requirements.txt
# hoặc: pip install -r requirements.txt
```

---

### 3. Cấu hình biến môi trường (`.env`)

Sao chép tệp mẫu `.env.example` thành `.env`:
```powershell
Copy-Item .env.example .env
```

Các biến cấu hình chính:
```ini
APPLICATION_ENV=development
DATA_DIRECTORY=data
DUCKDB_PATH=data/analytics/tiki_analytics.duckdb

# Cấu hình Google Drive (khi có quyền truy cập Google Cloud)
GOOGLE_DRIVE_FOLDER_ID=your_folder_id_here
GOOGLE_CREDENTIALS_PATH=config/google_credentials.json
```

---

### 4. Hướng dẫn cấu hình Google Drive & Google Sheets API

Hệ thống được thiết kế để tự động quét Google Drive khi có tệp `credentials.json`. Các bước thực hiện trên Google Cloud Console:

1. **Tạo Service Account trên GCP:**
   - Truy cập [Google Cloud Console](https://console.cloud.google.com/).
   - Tạo dự án mới: `tiki-analytics-system`.
   - Vào mục **APIs & Services** > Bật **Google Drive API** và **Google Sheets API**.
   - Vào mục **IAM & Admin** > **Service Accounts** > Chọn **Create Service Account**.
   - Đặt tên Service Account (ví dụ: `tiki-sync-agent`).

2. **Tải khóa xác thực JSON:**
   - Tại Service Account vừa tạo, vào tab **Keys** > **Add Key** > **Create new key** (chọn định dạng JSON).
   - Đổi tên tệp tải về thành `google_credentials.json` và đặt vào thư mục `config/` của dự án (`d:\tttn\config\google_credentials.json`).

3. **Chia sẻ thư mục Google Drive chứa dữ liệu:**
   - Sao chép email của Service Account (dạng: `tiki-sync-agent@...iam.gserviceaccount.com`).
   - Mở Google Drive, tìm đến thư mục chứa các tệp `Data_Tiki_TuanN`.
   - Bấm **Share (Chia sẻ)** và dán email Service Account vào với quyền **Viewer (Người xem)**.
   - Sao chép ID của thư mục từ URL (phần chuỗi ký tự sau `/folders/...`) và điền vào biến `GOOGLE_DRIVE_FOLDER_ID` trong tệp `.env`.

> **Chế độ Ngoại tuyến (Offline Mode):**  
> Khi chưa cấu hình Google API, hệ thống tự động nhận diện các tệp `.xlsx` hoặc `.csv` xuất từ Google Sheets đặt trong thư mục gốc hoặc `data/raw/` (như `Data_Tiki_Tuan1.xlsx`, `Data_Tiki_Tuan2.xlsx`,...). Hệ thống hiển thị rõ trạng thái Offline trên Dashboard và không giả lập kết nối.

---

### 5. Khởi chạy và kiểm thử hệ thống

#### 5.1. Chạy bộ kiểm thử tự động (Unit & Integration Tests)
```powershell
.venv\Scripts\pytest
# Hoặc chạy script chuyên dụng:
.venv\Scripts\python scripts/run_tests.py
```
*Kết quả mong đợi:* Toàn bộ 21 kiểm thử thành công 100%.

#### 5.2. Chạy đồng bộ dữ liệu ban đầu
```powershell
.venv\Scripts\python scripts/initial_sync.py
```

#### 5.3. Khởi chạy Dashboard phân tích Streamlit
```powershell
.venv\Scripts\streamlit run app.py
```
Ứng dụng sẽ tự động mở trên trình duyệt tại địa chỉ: `http://localhost:8501`.
