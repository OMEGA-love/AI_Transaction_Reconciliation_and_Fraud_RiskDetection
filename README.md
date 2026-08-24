# AI Reconciliation Platform

Ứng dụng đối chiếu hóa đơn với giao dịch ngân hàng, hỗ trợ OCR, nhập dữ liệu,
mô hình ML matching, phát hiện giao dịch bất thường và duyệt Confirm/Reject.

## Chạy nhanh trên Windows PowerShell

### Backend

```powershell
cd ai-service
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Nếu Tesseract không nằm trong `PATH`, đặt biến môi trường trước khi chạy:

```powershell
$env:TESSERACT_CMD="C:\Program Files\Tesseract-OCR\tesseract.exe"
```

Backend sẽ nạp hai artifact có sẵn khi khởi động. Nó không huấn luyện lại model.
Kiểm tra tại `http://localhost:8000/docs`.

### Frontend

Mở cửa sổ PowerShell khác:

```powershell
cd ai-client
Copy-Item .env.example .env
npm install
npm run dev
```

Mở URL Vite in ra, thường là `http://localhost:5173`.

## Huấn luyện lại model

Chạy trong thư mục `ai-service` sau khi đã kích hoạt virtual environment:

```powershell
python -m training.build_matching_dataset
python -m training.train_matching
python -m training.train_anomaly
```

Kết quả được ghi vào:

- `models/matching/`: model ghép hóa đơn/giao dịch và metadata checksum;
- `models/risk/`: IsolationForest và metadata;
- `reports/`: báo cáo đánh giá thực tế;
- `datasets/training/matching_pairs.csv`: 9.900 cặp train/validation/test.

Confirm tạo nhãn `1`, Reject tạo nhãn `0` trong bảng `matching_feedback`.
Xuất nhãn người dùng để dùng cho vòng huấn luyện sau:

```powershell
python -m training.export_feedback
```

File đầu ra là `datasets/feedback/matching_labels.csv`. Không tự động retrain sau
mỗi lần duyệt; chỉ thay artifact sau khi model mới vượt qua bước đánh giá.

## Test và build

```powershell
cd ai-service
python -m pip install -r requirements-dev.txt
pytest -q

cd ..\ai-client
npm run build
```

## Cấu hình

Sao chép `.env.example` ở thư mục gốc và cấu hình `DATABASE_URL`,
`CORS_ORIGINS`, đường dẫn model, threshold, giới hạn upload. Frontend chỉ lấy API
URL từ `VITE_API_BASE_URL`; không có API URL hard-code trong source.

Chi tiết kiến trúc, schema feature, artifact và chính sách fallback nằm tại
`ai-service/docs/ml-architecture.md`.
