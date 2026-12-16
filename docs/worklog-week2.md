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