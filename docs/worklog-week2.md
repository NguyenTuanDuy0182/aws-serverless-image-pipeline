# WORKLOG TUẦN 2 — NHÓM SERVERLESS

* **Đề tài:** Automatic Image Processing: Creating Thumbnails on Upload to S3
* **Môn học:** Cloud Computing — Đợt 2, HK1 2026–2027
* **Giảng viên hướng dẫn:** Huỳnh Xuân Phụng
* **Tài khoản AWS Learner Lab chính (Account ID):** `493359774881`
* **Region triển khai:** `us-east-1` (N. Virginia)
* **Tags quy chuẩn:** `Project = ServerlessImagePipeline` | `Owner = 24110206-24110182`
* **Mục tiêu Tuần 2 (theo yêu cầu GVHD):** Hoàn thiện hàm Lambda xử lý ảnh chạy được (`imgproc-processor`) — validate MIME/đuôi file/magic bytes/dung lượng, resize 3 kích thước kèm watermark, ghi kết quả vào DynamoDB `ImageMetadata`, kiểm thử trên đủ 6 file mẫu và kiểm chứng luồng lỗi đẩy sang SQS DLQ (`imgproc-dlq`), kèm link commit và log CloudWatch.

---

## 1. Thành viên A: Võ Minh Giàu — MSSV: `24110206`
* **Vai trò:** Triển khai hạ tầng Lambda / Layer / S3 Trigger / DLQ trên AWS, Kiểm thử End-to-End & Minh chứng
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả | Mức độ sử dụng AI |
| :--- | :--- | :---: | :--- | :--- |
| 13/12/2026 | Publish Pillow Lambda Layer (`pillow-py312-layer:1`, Python 3.12, `x86_64`), khởi tạo hàm Lambda `imgproc-processor` dùng `LabRole`, cấu hình biến môi trường (`OUTPUT_BUCKET`, `DYNAMODB_TABLE`, `SNS_TOPIC_ARN`), gắn Layer và Tags quy chuẩn | 2.0h | `docs/evidence/week2/01-lambda-layer.jpg`, `02a-lambda-config-env-tags.jpg`, `02b-lambda-config-env-tags.jpg`, `02c-lambda-config-env-tags.jpg`, `02d-lambda-config-env-tags.jpg` | Tự thực hiện trực tiếp trên AWS Console |
| 13/12/2026 | Cấu hình S3 Event Notification `TriggerImageProcessor` (`All object create events`, prefix `uploads/`) trên bucket `imgproc-input-24110206` và cấu hình Asynchronous Invocation (Retry attempts = `0`, Dead-letter queue & On-failure Destination → `imgproc-dlq`) | 2.0h | `docs/evidence/week2/03-s3-trigger.jpg`, `04-lambda-async-dlq.jpg` | Tự thực hiện trực tiếp trên AWS Console |
| 13/12/2026 | Deploy gói mã nguồn `lambda/processor/` lên `imgproc-processor`, thực hiện upload kiểm thử End-to-End toàn bộ 6 file mẫu (3 ảnh hợp lệ + `fake_image.jpg`, `unsupported.pdf`, `oversized_6mb.jpg`), kiểm chứng Output S3, ảnh watermark, DynamoDB `ImageMetadata`, CloudWatch Logs và poll message trên SQS `imgproc-dlq` | 2.5h | `docs/evidence/week2/05a-s3-output-thumbnails.jpg`, `05b-s3-output-thumbnails.jpg`, `06-watermark-preview.jpg`, `07-dynamodb-items.jpg`, `08-cw-logs-success.jpg`, `09-cw-logs-rejected.jpg`, `10-sqs-dlq-messages.jpg` | Tự thực hiện và đối chiếu log CloudWatch |
| 13/12/2026 | Kiểm tra chất lượng 14 ảnh minh chứng Tuần 2 (Account ID, Region, thời gian), cập nhật `docs/worklog-week1.md`, commit & push lên GitHub và rà soát Worklog Tuần 2 | 1.5h | Commit [`df2f6aa`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/df2f6aafd4a4436867f378920d4e4962a46e049e), `docs/worklog-week2.md` | Dùng AI rà soát checklist minh chứng Tuần 2 |
| **Tổng cộng** | | **8.0h** | | |

---

## 2. Thành viên B: Nguyễn Tuấn Duy — MSSV: `24110182`
* **Vai trò:** Phát triển mã nguồn Lambda Processor (`validator`, `image_utils`, `handler`), Tích hợp DynamoDB & Kiểm thử cục bộ
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả | Mức độ sử dụng AI |
| :--- | :--- | :---: | :--- | :--- |
| 13/12/2026 | Đồng bộ đầy đủ 6 file mẫu kiểm thử trong `tests/samples/` (bổ sung `oversized_6mb.jpg` dung lượng 8.88 MB > 5 MB) phục vụ kiểm thử allow-list và DLQ | 1.0h | Commit [`fb96f19`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/fb96f19779295983f09297cdf15494698c53fb37), `tests/samples/` | Tự thực hiện |
| 13/12/2026 | Viết module kiểm tra đầu vào `lambda/processor/validator.py`: chống vòng lặp vô hạn (`bucket == OUTPUT_BUCKET`), chặn folder marker, kiểm tra allow-list đuôi file & `Content-Type`, giới hạn ≤ 5 MB trước khi tải body, xác thực magic bytes (`img.verify()` + `img.load()`) và đối chiếu chéo MIME ↔ định dạng giải mã | 2.0h | Commit [`37dd5b5`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/37dd5b5c412e9b9bde8f597d914c40e035f92991), `lambda/processor/validator.py` | Dùng AI rà soát các ca biên của Pillow (`DecompressionBombError`, `img.load()`, đối chiếu MIME) |
| 13/12/2026 | Viết module xử lý ảnh `lambda/processor/image_utils.py`: chuẩn hóa hướng EXIF (`exif_transpose`), resize 3 kích thước (`small` 320×320, `medium` 800×800, `large` 1600×1600) bằng LANCZOS, gắn watermark bán trong suốt `"ServerlessPipeline"` có đổ bóng và upload lên `imgproc-output-24110206` | 2.0h | Commit [`6b83b45`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/6b83b45cc2345fe447db1228095bc817cb9a146c), `lambda/processor/image_utils.py` | Dùng AI hỗ trợ xử lý kênh alpha RGBA khi xuất JPEG/PNG/WebP |
| 13/12/2026 | Viết `lambda/processor/handler.py` điều phối luồng xử lý, sinh `image_id` ổn định theo `eTag` chống trùng khi retry, đo `processing_time_ms`, ghi đủ 9 trường vào DynamoDB `ImageMetadata` (`SUCCESS`/`REJECTED`/`FAILED`), log có cấu trúc lên CloudWatch và bắt buộc `raise ValueError` đẩy sự kiện lỗi sang `imgproc-dlq` | 2.0h | Commit [`dd66d13`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/dd66d13772470da239902265f2cceec8d082b534), `lambda/processor/handler.py` | Chạy unit test mock cục bộ |
| 13/12/2026 | Phối hợp kiểm chứng kết quả chạy thật 6 file mẫu trên AWS (DynamoDB `ImageMetadata`, CloudWatch Logs `PROCESSING_SUCCESS`/`VALIDATION_REJECTED`, SQS `imgproc-dlq`), trích xuất log CloudWatch và hoàn thiện Worklog Tuần 2 | 1.0h | `docs/worklog-week2.md`, `docs/evidence/week2/cloudwatch_lambda_logs.txt`, `07-dynamodb-items.jpg`, `08-cw-logs-success.jpg`, `09-cw-logs-rejected.jpg`, `10-sqs-dlq-messages.jpg` | Dùng AI hỗ trợ tổng hợp bảng Worklog từ lịch sử commit và ảnh minh chứng |
| **Tổng cộng** | | **8.0h** | | |

---

## 3. Kết quả kiểm thử thực tế trên AWS (Bộ 6 file mẫu + DLQ)

| File kiểm thử (`uploads/...`) | Dung lượng | Trạng thái DynamoDB | Thời gian xử lý | Kết quả S3 / CloudWatch / SQS DLQ | Minh chứng |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `valid_small.jpg` | 230,147 B | `SUCCESS` | 693 ms | Tạo đủ 3 thumbnail (`small`/`medium`/`large`) có watermark `"ServerlessPipeline"` | `05a`, `06`, `07` |
| `valid_medium.png` | 1,262,087 B | `SUCCESS` | 1,862 ms | Tạo đủ 3 thumbnail PNG, CloudWatch log `PROCESSING_SUCCESS` | `05a`, `05b`, `07`, `08` |
| `valid_large.webp` | 1,153,830 B | `SUCCESS` | 3,703 ms | Tạo đủ 3 thumbnail WebP, lưu đủ 9 trường vào `ImageMetadata` | `05a`, `05b`, `07` |
| `unsupported.pdf` | 63 B | `REJECTED` | 14 ms | Chặn theo đuôi file `.pdf`, log `VALIDATION_REJECTED`, `raise ValueError` → đẩy vào `imgproc-dlq` | `07`, `10` |
| `fake_image.jpg` | 45 B | `REJECTED` | 87 ms | Chặn theo magic bytes (Pillow verify), log `VALIDATION_REJECTED`, `raise ValueError` → đẩy vào `imgproc-dlq` | `07`, `10` |
| `oversized_6mb.jpg` | 8,883,554 B | `REJECTED` | 76 ms | Chặn vượt ngưỡng `5,242,880 B` (không tải body), log `VALIDATION_REJECTED` + traceback `ValueError` → đẩy vào `imgproc-dlq` | `07`, `09`, `10` |

---

## 4. Xác nhận hoàn thành Tuần 2
* [x] Hàm Lambda `imgproc-processor` (Python 3.12, `x86_64`, `LabRole`) kết hợp Layer `pillow-py312-layer:1` đã chạy ổn định trên AWS (`us-east-1`, Account `493359774881`).
* [x] Đã tách mã nguồn gọn thành 3 module (`validator.py`, `image_utils.py`, `handler.py`) với 3 commit riêng biệt kèm link commit rõ ràng.
* [x] Chạy thành công trên cả 3 ảnh hợp lệ (`JPG`, `PNG`, `WebP`): sinh đủ 3 kích thước thumbnail kèm watermark và lưu đủ 9 thuộc tính vào bảng DynamoDB `ImageMetadata`.
* [x] Kiểm chứng thành công luồng xử lý lỗi với `fake_image.jpg`, `unsupported.pdf` và `oversized_6mb.jpg`: CloudWatch Logs ghi `VALIDATION_REJECTED` + `ValueError`, DynamoDB ghi trạng thái `REJECTED`, và SQS `imgproc-dlq` nhận được đầy đủ message lỗi.
* [x] Cả hai thành viên hoàn thành **8.0 giờ/thành viên** (tổng **16.0 giờ** toàn nhóm), đã kiểm tra minh chứng đầy đủ Account ID / Region / thời gian và tắt phiên Lab (`End Lab`) sau khi thực hành.
