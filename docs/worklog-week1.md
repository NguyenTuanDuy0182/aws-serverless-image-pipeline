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
| 06/12/2026 | Thống nhất thông số chung, kiểm tra quyền `LabRole` và rà soát giới hạn dịch vụ CI/CD trên AWS Learner Lab (ghi nhận chặn `codeconnections:ListConnections`, `codebuild:ListProjects` và đề xuất luồng GitHub Actions → S3 Source → CodePipeline → CloudFormation) | 2.0h | `docs/lab-limits.md`, `docs/evidence/week1/01-iam-labrole.jpg`, `CodePipeline_Connection.jpg`, `CodeBuild.jpg`, `CodePipeline_Pipeline.jpg`, `CloudFormation.jpg` | Dùng AI phân tích lỗi `AccessDenied` của CodeConnections/CodeBuild và đề xuất giải pháp GitHub Actions → S3 Source → CodePipeline → CloudFormation |
| 06/12/2026 | Thiết kế kiến trúc tổng thể gồm 4 luồng (Main Processing, Error/DLQ & CloudWatch Alarms, Gallery Web, CI/CD) và vẽ sơ đồ bằng draw.io | 2.5h | `docs/architecture.drawio`, `docs/architecture.drawio.png` | Dùng AI hỗ trợ xuất cấu trúc XML draw.io và kiểm tra cơ chế chống lặp vô hạn S3 |
| 06/12/2026 | Khởi tạo hạ tầng nền tảng trên AWS Console (`us-east-1`): 2 S3 buckets (`imgproc-input-24110206`, `imgproc-output-24110206`), SQS DLQ (`imgproc-dlq`), SNS Topic (`imgproc-alerts`), xác nhận email và gắn đầy đủ Tags | 2.0h | `docs/evidence/week1/02-s3-bucket.jpg`, `03-s3-tags-input.jpg`, `03-s3-tags-output.jpg`, `04-sqs-dlq.jpg`, `05-sns-confirmed.jpg`, `SNS.jpg`, `SQS.jpg` | Tự thực hiện trực tiếp trên AWS Console |
| 06/12/2026 | Kiểm tra định dạng minh chứng (Account ID, Region, đồng hồ hệ thống), đồng bộ mã nguồn lên GitHub và hoàn thiện Worklog Tuần 1 | 1.5h | Commit & Push lên GitHub, `docs/worklog-week1.md` | Dùng AI tạo mẫu trình bày Worklog |
| **Tổng cộng** | | **8.0h** | | |

---

## 2. Thành viên B: Nguyễn Tuấn Duy — MSSV: `24110182`
* **Vai trò:** Quản lý mã nguồn (Git), Cơ sở dữ liệu (DynamoDB), Xử lý ảnh (Lambda Layer) & Kiểm thử
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả | Mức độ sử dụng AI |
| :--- | :--- | :---: | :--- | :--- |
| 06/12/2026 | Khởi tạo GitHub Repository, dựng cây thư mục chuẩn cho dự án Serverless, viết đặc tả kỹ thuật (`README.md`) và cấu hình `.gitignore` | 1.5h | Commit khởi tạo repo (`02bf715`), `README.md`, `.gitignore` | Dùng AI tham khảo cấu trúc repo chuẩn & schema DynamoDB |
| 06/12/2026 | Thiết kế schema, khởi tạo bảng DynamoDB `ImageMetadata` (Partition Key: `image_id`, chế độ On-demand, gắn đầy đủ Tags), thêm item mẫu kiểm chứng schema và chụp minh chứng | 2.0h | `docs/evidence/week1/06-dynamodb-table.jpg`, `06b-dynamodb-sample-item.jpg` | Tự thực hiện trực tiếp trên AWS Console |
| 06/12/2026 | Nghiên cứu và viết script build Pillow Lambda Layer bản Linux `manylinux2014_x86_64` tương thích Python 3.12 runtime, kiểm tra các thư viện native `.so` (`_imaging`, `_webp`, ...) và đóng gói `pillow-layer.zip` | 2.5h | `layer/build_layer.ps1`, kiểm chứng cấu trúc `layer/python/PIL/*.so` | Dùng AI tham khảo các cờ `pip install --platform` đa nền tảng cho AWS Lambda |
| 06/12/2026 | Xác nhận email đăng ký nhận cảnh báo SNS và xây dựng script tạo bộ 6 file kiểm thử (ảnh hợp lệ JPG/PNG/WebP, quá dung lượng > 5 MB, giả mạo MIME, định dạng không hỗ trợ PDF) | 1.0h | `tests/generate_samples.py`, `tests/samples/` | Dùng AI tham khảo script sinh ảnh test nhiễu ngẫu nhiên theo dung lượng |
| 06/12/2026 | Review chéo sơ đồ kiến trúc `docs/architecture.drawio.png` đối chiếu với hạ tầng AWS thực tế đã khởi tạo và hoàn thiện Worklog Tuần 1 | 1.0h | `docs/worklog-week1.md` | Tự thực hiện |
| **Tổng cộng** | | **8.0h** | | |

---

## 3. Xác nhận hoàn thành Tuần 1
* [x] Toàn bộ tài nguyên nền tảng (S3, DynamoDB `ImageMetadata`, SQS DLQ, SNS Alerts) đã được khởi tạo tại Region `us-east-1` (Account `493359774881`).
* [x] Mọi tài nguyên đều được gắn đủ 2 thẻ quy chuẩn `Project = ServerlessImagePipeline` và `Owner = 24110206-24110182`.
* [x] Toàn bộ ảnh minh chứng hiển thị rõ Account ID, Region và thời gian thực hiện.
* [x] Đã chuẩn bị sẵn Pillow Lambda Layer (`manylinux2014_x86_64`, Python 3.12) và bộ dữ liệu kiểm thử phục vụ phát triển Lambda ở Tuần 2.
* [x] Cả hai thành viên đã hoàn thành **8.0 giờ/thành viên** (tổng **16.0 giờ** toàn nhóm) và tắt phiên Lab (`End Lab`) sau khi thực hành.
