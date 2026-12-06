# WORKLOG TUẦN 1 — NHÓM SERVERLESS

* **Đề tài:** Automatic Image Processing: Creating Thumbnails on Upload to S3
* **Môn học:** Cloud Computing — Đợt 2, HK1 2026–2027
* **Giảng viên hướng dẫn:** Huỳnh Xuân Phụng
* **Tài khoản AWS Learner Lab chính (Account ID):** `493359774881`
* **Region triển khai:** `us-east-1` (N. Virginia)
* **Tags quy chuẩn:** `Project = ServerlessImagePipeline` | `Owner = 24110206-24110182`

---

## 1. Thành viên A: Võ Minh Giàu — MSSV: `24110206`
* **Vai trò:** Hạ tầng AWS, Kiến trúc hệ thống & Giám sát
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả | Mức độ sử dụng AI |
| :--- | :--- | :---: | :--- | :--- |
| 06/12/2026 | Thống nhất thông số chung, kiểm tra quyền `LabRole` và rà soát giới hạn dịch vụ CI/CD trên AWS Learner Lab (ghi nhận chặn `codeconnections:ListConnections` và đề xuất luồng S3 Source thay thế) | 2.0h | `docs/lab-limits.md`, `docs/evidence/week1/01-iam-labrole.png`, `01b-codeconnections-denied.png` | Dùng AI phân tích lỗi `AccessDenied` của CodeConnections và đề xuất giải pháp S3 Source + CodeBuild |
| 06/12/2026 | Thiết kế kiến trúc tổng thể gồm 4 luồng (Main Processing, Error/DLQ & CloudWatch Alarms, Gallery Web, CI/CD) và vẽ sơ đồ bằng draw.io | 2.5h | `docs/architecture.drawio`, `docs/architecture.png` | Dùng AI hỗ trợ xuất cấu trúc XML draw.io và kiểm tra cơ chế chống lặp vô hạn S3 |
| 06/12/2026 | Khởi tạo hạ tầng nền tảng trên AWS Console (`us-east-1`): 2 S3 buckets (`imgproc-input`, `imgproc-output`), SQS DLQ (`imgproc-dlq`), SNS Topic (`imgproc-alerts`), xác nhận email và gắn đầy đủ Tags | 2.0h | `docs/evidence/week1/02-s3-buckets.png`, `03-s3-tags.png`, `04-sqs-dlq.png`, `05-sns-confirmed.png` | Tự thực hiện trực tiếp trên AWS Console |
| 06/12/2026 | Kiểm tra định dạng minh chứng (Account ID, Region, đồng hồ hệ thống), đồng bộ mã nguồn lên GitHub và hoàn thiện Worklog Tuần 1 | 1.5h | Commit & Push lên GitHub, `docs/worklog-week1.md` | Dùng AI tạo mẫu trình bày Worklog |
| **Tổng cộng** | | **8.0h** | | |

---

## 2. Thành viên B: `Nguyễn Tuấn Duy` — MSSV: `24110182`
* **Vai trò:** Quản lý mã nguồn (Git), Cơ sở dữ liệu (DynamoDB), Xử lý ảnh & Kiểm thử
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả | Mức độ sử dụng AI |
| :--- | :--- | :---: | :--- | :--- |
| DD/12/2026 | Khởi tạo GitHub Repository, phân quyền Collaborator, dựng cấu trúc thư mục dự án và viết đặc tả kỹ thuật (`README.md`) | 1.5h | Commit khởi tạo repo, cây thư mục chuẩn & `README.md` | Dùng AI gợi ý cấu trúc thư mục dự án Serverless |
| DD/12/2026 | Thiết kế schema và khởi tạo bảng DynamoDB `ImageMetadata` (Partition Key: `image_id`, chế độ On-demand) kèm đầy đủ Tags trên tài khoản Lab chính | 2.0h | `docs/evidence/week1/06-dynamodb-table.png` | Tự thực hiện trực tiếp trên AWS Console |
| DD/12/2026 | Nghiên cứu và đóng gói thư viện Pillow (`manylinux2014_x86_64`) tương thích Python 3.12 runtime cho AWS Lambda Layer | 2.5h | `layer/build_layer.ps1` (hoặc `.sh`), kiểm thử cấu trúc `python/PIL` | Tra cứu tham số lệnh `pip` đa nền tảng qua AI |
| DD/12/2026 | Xác nhận email đăng ký nhận cảnh báo SNS, chuẩn bị bộ 6 file kiểm thử (hợp lệ, quá dung lượng, giả mạo định dạng) và review chéo kiến trúc | 2.0h | Thư mục `tests/samples/`, cập nhật `docs/worklog-week1.md` | Tự thực hiện |
| **Tổng cộng** | | **8.0h** | | |

---

## 3. Xác nhận hoàn thành Tuần 1
* [x] Toàn bộ tài nguyên nền tảng (S3, DynamoDB, SQS, SNS) đã được khởi tạo tại Region `us-east-1` (Account `493359774881`).
* [x] Mọi tài nguyên đều được gắn đủ 2 thẻ `Project` và `Owner`.
* [x] Toàn bộ ảnh minh chứng hiển thị rõ Account ID, Region và thời gian thực hiện.
* [x] Cả hai thành viên đã hoàn thành tối thiểu 8 giờ làm việc và tắt phiên Lab (`End Lab`) sau khi thực hành.