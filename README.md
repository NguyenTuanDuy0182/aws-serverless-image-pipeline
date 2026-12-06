# Automatic Image Processing on AWS (Serverless)

Hệ thống xử lý ảnh và tạo ảnh thu nhỏ (thumbnails) tự động theo kiến trúc **Serverless** trên AWS: khi người dùng tải ảnh lên Amazon S3, AWS Lambda tự động kiểm tra tính hợp lệ, sinh ảnh thumbnail đa kích thước (`small`, `medium`, `large`) bằng Pillow, lưu metadata vào DynamoDB, đồng thời giám sát lỗi qua SQS Dead-Letter Queue, CloudWatch và cảnh báo SNS.

---

## 1. Thông tin nhóm & Môi trường triển khai

* **Đề tài:** Automatic Image Processing: Creating Thumbnails on Upload to S3
* **Môn học:** Cloud Computing — Đợt 2, HK1 2026–2027
* **Giảng viên hướng dẫn:** Huỳnh Xuân Phụng
* **Thành viên thực hiện:**
  * **Thành viên A:** Võ Minh Giàu — MSSV: `24110206` (`24110206@student.hcmute.edu.vn`)
  * **Thành viên B:** Nguyễn Tuấn Duy — MSSV: `24110182` (`24110182@student.hcmute.edu.vn`)
* **AWS Account ID (Learner Lab chính):** `493359774881`
* **Region cố định:** `us-east-1` (US East — N. Virginia)
* **IAM Role tái sử dụng:** `LabRole` (`arn:aws:iam::493359774881:role/LabRole`)
* **Tags quy chuẩn bắt buộc:**
  * `Project = ServerlessImagePipeline`
  * `Owner = 24110206-24110182`

---

## 2. Danh sách tài nguyên AWS chuẩn hóa

| Dịch vụ | Tên tài nguyên | Cấu hình / Ghi chú |
| :--- | :--- | :--- |
| **Amazon S3 (Input)** | `imgproc-input-24110206` | Lưu ảnh gốc tải lên (SSE-S3), gắn S3 Event Notification |
| **Amazon S3 (Output)** | `imgproc-output-24110206` | Lưu thumbnail đầu ra (`thumbnails/small/`, `medium/`, `large/`), **không** gắn trigger |
| **Amazon DynamoDB** | `ImageMetadata` | Partition Key: `image_id` (`String`), Capacity mode: **On-demand** |
| **Amazon SQS (DLQ)** | `imgproc-dlq` | Standard Queue nhận sự kiện lỗi sau khi Lambda retry thất bại |
| **Amazon SNS** | `imgproc-alerts` | Standard Topic gửi cảnh báo qua Email (đã xác nhận cả 2 email thành viên) |

---

## 3. Quy tắc bảo mật & Chống vòng lặp vô hạn

### 3.1. Allow-list & Kiểm tra tính hợp lệ đầu vào
* **Lọc ở tầng S3 Event Notification:** chỉ kích hoạt Lambda đối với các object có đuôi (suffix) thuộc danh sách cho phép: `.jpg`, `.jpeg`, `.png`, `.webp` *(lưu ý: S3 suffix filter phân biệt chữ hoa/chữ thường)*.
* **Kiểm tra sâu ở tầng AWS Lambda:**
  * Kiểm tra `Content-Type` thực tế: `image/jpeg`, `image/png`, `image/webp`.
  * Kiểm tra cấu trúc/magic bytes của file ảnh bằng **Pillow (`Image.verify()`)** nhằm chặn file giả mạo phần mở rộng (fake MIME).
  * Giới hạn dung lượng tối đa: **5 MB (`5,242,880` bytes)**.
* **Xử lý file vi phạm:** từ chối sinh thumbnail, ghi log chi tiết lý do lên Amazon CloudWatch Logs và lưu bản ghi trạng thái `REJECTED` kèm `error_message` vào bảng `ImageMetadata`.

### 3.2. Cơ chế chống vòng lặp vô hạn (`S3 -> Lambda -> S3 -> Lambda`)
* **Tách biệt hoàn toàn 2 S3 Bucket:**
  * Bucket `imgproc-input-24110206` chỉ dùng để nhận ảnh gốc và là nơi **duy nhất** gắn sự kiện `ObjectCreated`.
  * Bucket `imgproc-output-24110206` chỉ dùng để lưu các bản thumbnail đầu ra và **không** gắn bất kỳ S3 Event Trigger nào.
* Lambda xử lý ảnh chỉ đọc từ Input Bucket và ghi sang Output Bucket, tuyệt đối không ghi ngược lại Input Bucket.

---

## 4. Schema bảng DynamoDB (`ImageMetadata`)

* **ARN:** `arn:aws:dynamodb:us-east-1:493359774881:table/ImageMetadata`
* **Partition Key:** `image_id` (`String`) — không dùng Sort Key.
* **Capacity Mode:** On-demand.

| Attribute | Type | Mô tả | Ví dụ |
| :--- | :--- | :--- | :--- |
| `image_id` | String (PK) | Khóa chính duy nhất (UUID hoặc định danh chuẩn hóa) | `test-sample-001` |
| `original_key` | String | Key của ảnh gốc trong Input Bucket | `uploads/valid_small.jpg` |
| `content_type` | String | MIME type thực tế của ảnh | `image/jpeg` |
| `file_size_bytes` | Number | Dung lượng ảnh gốc tính theo byte | `307200` |
| `status` | String | Trạng thái xử lý: `SUCCESS`, `REJECTED`, hoặc `FAILED` | `SUCCESS` |
| `thumbnails` | Map | Đường dẫn key các ảnh thumbnail (`small`, `medium`, `large`) | `{"small": "thumbnails/small/...", "medium": "...", "large": "..."}` |
| `processing_time_ms` | Number | Thời gian xử lý (ms), dùng thống kê độ trễ `p50`/`p95` | `420` |
| `created_at` | String | Thời điểm xử lý theo chuẩn ISO-8601 UTC | `2026-12-06T08:43:55Z` |
| `error_message` | String | Lý do lỗi hoặc lý do bị từ chối (rỗng nếu `SUCCESS`) | `""` |

---

## 5. Cấu trúc thư mục dự án

```text
aws-serverless-image-pipeline/
├── docs/
│   ├── evidence/week1/        # Ảnh chụp minh chứng hạ tầng AWS Tuần 1
│   ├── lab-limits.md          # Ghi nhận giới hạn quyền AWS Learner Lab & phương án CI/CD
│   └── worklog-week1.md       # Nhật ký công việc Tuần 1
├── infra/                     # Template CloudFormation / IaC (Tuần 3)
├── lambda/
│   ├── processor/             # Mã nguồn Lambda xử lý ảnh & tạo thumbnail (Tuần 2)
│   └── gallery_api/           # Mã nguồn Lambda API trả danh sách ảnh/metadata (Tuần 2)
├── layer/
│   └── build_layer.ps1        # Script build Pillow Lambda Layer (Linux x86_64, Python 3.12)
├── tests/
│   ├── generate_samples.py    # Script tạo bộ 6 file kiểm thử tự động
│   └── samples/               # Các file mẫu (valid, oversized, fake MIME, unsupported)
├── web/                       # Giao diện tĩnh Gallery Web (Tuần 2)
├── .gitignore
└── README.md
```

---

## 6. Hướng dẫn chuẩn bị môi trường phát triển & Kiểm thử

### 6.1. Build Pillow AWS Lambda Layer (Python 3.12 — `x86_64`)
Chạy script PowerShell từ thư mục gốc repository để tải gói wheel biên dịch sẵn cho Amazon Linux (`manylinux2014_x86_64`) và nén thành `layer/pillow-layer.zip`:

```powershell
.\layer\build_layer.ps1
```

> File `layer/python/` và `*.zip` đã được đưa vào `.gitignore` để không đẩy binary dung lượng lớn lên Git.

### 6.2. Tạo bộ 6 file kiểm thử đầu vào
Yêu cầu đã cài Pillow cục bộ (`pip install Pillow`), sau đó chạy:

```powershell
python tests/generate_samples.py
```

Bộ dữ liệu kiểm thử sinh trong `tests/samples/` gồm 6 trường hợp:
1. `valid_small.jpg` (~300 KB) — ảnh JPEG hợp lệ
2. `valid_medium.png` (~1.2 MB) — ảnh PNG hợp lệ
3. `valid_large.webp` (~1.1–2.5 MB) — ảnh WebP hợp lệ
4. `oversized_6mb.jpg` (> 5 MB) — kiểm thử từ chối vượt dung lượng
5. `fake_image.jpg` — file văn bản giả mạo đuôi `.jpg` (kiểm thử Pillow verify)
6. `unsupported.pdf` — định dạng không được hỗ trợ (kiểm thử S3 suffix filter)

---

## 7. Giới hạn AWS Learner Lab & Định hướng CI/CD

Qua khảo sát quyền thực tế trên tài khoản AWS Academy Learner Lab (`493359774881`, xem chi tiết tại [`docs/lab-limits.md`](docs/lab-limits.md)):
* **Khả dụng:** IAM (`LabRole`), S3, DynamoDB, SQS, SNS, CloudFormation, CodePipeline.
* **Bị chặn quyền (`AccessDeniedException`):** CodeStar Connections (`codeconnections:ListConnections`) và AWS CodeBuild (`codebuild:ListProjects`).
* **Phương án CI/CD chốt cho Tuần 3:** `GitHub Actions` (build, test, đóng gói `.zip` và đẩy lên S3 có bật Versioning) → `AWS CodePipeline` (Source: S3, Skip Build, Service Role: `LabRole`) → `AWS CloudFormation` (Deploy stack dùng `LabRole`).

---

## 8. Tài liệu liên quan
* [Nhật ký công việc Tuần 1 (`docs/worklog-week1.md`)](docs/worklog-week1.md)
* [Báo cáo giới hạn AWS Learner Lab (`docs/lab-limits.md`)](docs/lab-limits.md)
