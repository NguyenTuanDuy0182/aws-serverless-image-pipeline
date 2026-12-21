# WORKLOG TUẦN 3 — NHÓM SERVERLESS

* **Đề tài:** Automatic Image Processing: Creating Thumbnails on Upload to S3
* **Môn học:** Cloud Computing — Đợt 2, HK1 2026–2027
* **Giảng viên hướng dẫn:** Huỳnh Xuân Phụng
* **Thành viên thực hiện:**
  * **Thành viên A:** Võ Minh Giàu — MSSV: `24110206`
  * **Thành viên B:** Nguyễn Tuấn Duy — MSSV: `24110182`
* **Tài khoản AWS Learner Lab chính (Account ID):** `493359774881`
* **Region triển khai:** `us-east-1` (N. Virginia)
* **Tags quy chuẩn:** `Project = ServerlessImagePipeline` | `Owner = 24110206-24110182`
* **Yêu cầu Tuần 3 từ GVHD:**
  1. Đưa kế hoạch Tuần 3 vào báo cáo, mỗi hạng mục kèm bằng chứng cụ thể khi nộp.
  2. Tải bản trích xuất log CloudWatch lên `docs/evidence/` và sửa toàn bộ tên tệp minh chứng cho khớp (`jpg`/`png`, bổ sung tệp thiếu).
  3. Theo hướng đề tài: chạy bộ ảnh quy mô lớn (≥ 50 ảnh), so sánh thời gian/chi phí theo cấu hình RAM & số lượng, đồng thời bổ sung bước xử lý hàng đợi DLQ (`imgproc-dlq`) + cảnh báo SNS/CloudWatch Alarms — kèm đầy đủ số liệu đo được.

---

## 1. Kế hoạch & Kết quả triển khai Tuần 3 (kèm bằng chứng nộp từng hạng mục)

| STT | Hạng mục công việc | Phụ trách | Thời lượng | Bằng chứng đã nộp | Trạng thái |
| :---: | :--- | :--- | :---: | :--- | :---: |
| 1 | **Chuẩn hóa minh chứng Tuần 1–2 & trích xuất log CloudWatch:** sửa 6 tên tệp lệch (`jpg`/`png`) trong `docs/worklog-week1.md`, đổi `04-sqs-dql.jpg` → `04-sqs-dlq.jpg`, bổ sung bản trích xuất log `docs/evidence/week2/cloudwatch_lambda_logs.txt` | Nguyễn Tuấn Duy (`24110182`) | 1.5h | Commit [`906b964`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/906b964e7dacdc0e65bb157c0f2ef6fca6eee8c9), [`3b8b3d6`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/3b8b3d61f8c256c34e40bec4c5b4cb569e69dd57), `docs/worklog-week1.md`, `docs/evidence/week1/04-sqs-dlq.jpg`, `docs/evidence/week2/cloudwatch_lambda_logs.txt` | Hoàn thành |
| 2 | **Xử lý hàng đợi DLQ (`imgproc-dlq`) → SNS (`imgproc-alerts`):** viết `lambda/dlq_notifier/handler.py` và triển khai Lambda `imgproc-dlq-handler` (Python 3.12, `LabRole`) gắn SQS trigger từ `imgproc-dlq`, parse cả 2 định dạng `on_failure_destination` và `legacy_dlq`, gửi email cảnh báo chi tiết qua SNS kèm đo `dlq_wait_ms` / `handle_time_ms` | Nguyễn Tuấn Duy (code) + Võ Minh Giàu (triển khai AWS) | 4.5h | Commit [`3b8b3d6`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/3b8b3d61f8c256c34e40bec4c5b4cb569e69dd57), [`0038eea`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/0038eead3533187a6777d2a96d7158311509358b), `docs/evidence/week3/01-dlq-handler-config.jpg`, `03-sns-email-alert.jpg`, `04-dlq-handler-logs.jpg`, `docs/evidence/week3/cloudwatch_lambda_logs.txt` | Hoàn thành |
| 3 | **Thiết lập 2 CloudWatch Alarms → SNS (`imgproc-alerts`):** tạo `imgproc-lambda-errors-alarm` (`Errors >= 1 within 1 min`) trên `imgproc-processor` và `imgproc-dlq-messages-alarm` (`ApproximateNumberOfMessagesVisible >= 1 within 1 min`) trên `imgproc-dlq`, bật Actions gửi cảnh báo về `imgproc-alerts` | Võ Minh Giàu (`24110206`) | 2.0h | Commit [`0038eea`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/0038eead3533187a6777d2a96d7158311509358b), `docs/evidence/week3/02-cw-alarms-status.jpg`, `08-cw-metrics-dashboard.jpg` | Hoàn thành |
| 4 | **Benchmark lô lớn 50 ảnh đa kích thước & phân tích hiệu năng/chi phí:** viết `tests/benchmark_50.py` (sinh 50 ảnh JPG/PNG/WebP cố định `seed=42`, upload ≤ 10 workers, gom số liệu DynamoDB & CloudWatch `REPORT`), chạy đo thật ở 2 mức RAM `512 MB` và `1024 MB` (50/50 ảnh thành công mỗi lượt), đối chiếu CloudWatch Logs Insights (`101 invocations`) và tính `p50`/`p95`/chi phí | Nguyễn Tuấn Duy (script & phân tích) + Võ Minh Giàu (chạy đo AWS) | 6.5h | Commit [`3b8b3d6`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/3b8b3d61f8c256c34e40bec4c5b4cb569e69dd57), [`0038eea`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/0038eead3533187a6777d2a96d7158311509358b), `05-benchmark-512mb.jpg`, `06a-benchmark-1024mb.jpg`, `06b-benchmark-1024mb.jpg`, `07-cw-logs-insights-stats.jpg`, `benchmark_512mb_50imgs.csv`, `benchmark_512mb_50imgs_summary.json`, `benchmark_1024mb_50imgs.csv`, `benchmark_1024mb_50imgs_summary.json` | Hoàn thành |
| 5 | **Kiểm tra minh chứng, phân tích số liệu & lập kế hoạch Tuần 4 (Gallery Web, CloudFormation IaC, CI/CD, cleanup & video demo):** tổng hợp báo cáo số liệu đo đạc DLQ & benchmark, kiểm tra đủ Account ID/Region/thời gian trên 14 tệp minh chứng Tuần 3 | Võ Minh Giàu + Nguyễn Tuấn Duy | 1.5h | `docs/worklog-week3.md`, toàn bộ 14 tệp trong `docs/evidence/week3/` | Hoàn thành |

---

## 2. Nhật ký công việc Tuần 3

### 2.1. Thành viên A: Võ Minh Giàu — MSSV: `24110206`
* **Vai trò:** Triển khai hạ tầng AWS (`imgproc-dlq-handler`, CloudWatch Alarms & Dashboard), Thực thi Benchmark 50 ảnh trên AWS & Thu thập minh chứng
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả | Mức độ sử dụng AI |
| :--- | :--- | :---: | :--- | :--- |
| 21/12/2026 | Tạo hàm Lambda `imgproc-dlq-handler` (Python 3.12, `LabRole`), cấu hình biến `SNS_TOPIC_ARN`, gắn SQS Trigger từ `imgproc-dlq`, chạy kiểm thử đẩy `uploads/fake_image.jpg` nhận email cảnh báo `[ImgProc DLQ Alert]` qua SNS `imgproc-alerts` và trích xuất log CloudWatch | 2.5h | Commit [`0038eea`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/0038eead3533187a6777d2a96d7158311509358b), `docs/evidence/week3/01-dlq-handler-config.jpg`, `03-sns-email-alert.jpg`, `04-dlq-handler-logs.jpg`, `cloudwatch_lambda_logs.txt` | Tự thực hiện trực tiếp trên AWS Console |
| 21/12/2026 | Thiết lập 2 CloudWatch Alarms (`imgproc-lambda-errors-alarm` & `imgproc-dlq-messages-alarm`, chu kỳ 1 phút, Actions enabled → `imgproc-alerts`) và cấu hình biểu đồ CloudWatch Metrics theo dõi `Duration`, `Errors`, `ConcurrentExecutions` | 2.0h | `docs/evidence/week3/02-cw-alarms-status.jpg`, `08-cw-metrics-dashboard.jpg` | Tự thực hiện trực tiếp trên AWS Console |
| 21/12/2026 | Thực thi benchmark bộ 50 ảnh đa kích thước trên AWS (10 workers) với 2 cấu hình RAM `512 MB` và `1024 MB` của `imgproc-processor` (đạt 50/50 ảnh thành công ở cả 2 lượt), chạy truy vấn CloudWatch Logs Insights trên dòng `REPORT` (101 invocations) để đối chiếu thống kê | 2.5h | `docs/evidence/week3/05-benchmark-512mb.jpg`, `06a-benchmark-1024mb.jpg`, `06b-benchmark-1024mb.jpg`, `07-cw-logs-insights-stats.jpg`, `benchmark_512mb_50imgs.csv`, `benchmark_1024mb_50imgs.csv` | Tự thực hiện trên AWS & PowerShell |
| 21/12/2026 | Rà soát đủ 14 tệp minh chứng Tuần 3 (Account ID `493359774881`, Region `us-east-1`, thời gian), đồng bộ commit lên GitHub và hoàn thiện Worklog Tuần 3 | 1.0h | Commit [`0038eea`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/0038eead3533187a6777d2a96d7158311509358b), `docs/worklog-week3.md` | Dùng AI hỗ trợ đối chiếu bảng số liệu |
| **Tổng cộng** | | **8.0h** | | |

### 2.2. Thành viên B: Nguyễn Tuấn Duy — MSSV: `24110182`
* **Vai trò:** Chuẩn hóa minh chứng & log CloudWatch, Phát triển mã nguồn (`dlq_notifier`, `benchmark_50.py`) & Phân tích số liệu hiệu năng/chi phí
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả | Mức độ sử dụng AI |
| :--- | :--- | :---: | :--- | :--- |
| 21/12/2026 | Sửa toàn bộ 6 chỗ lệch tên tệp minh chứng trong `docs/worklog-week1.md`, đổi tên `04-sqs-dql.jpg` → `04-sqs-dlq.jpg`, bổ sung bản trích xuất log CloudWatch `docs/evidence/week2/cloudwatch_lambda_logs.txt` và lập kế hoạch chi tiết Tuần 3 | 1.5h | Commit [`906b964`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/906b964e7dacdc0e65bb157c0f2ef6fca6eee8c9), [`3b8b3d6`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/3b8b3d61f8c256c34e40bec4c5b4cb569e69dd57), `docs/worklog-week1.md`, `docs/worklog-week2.md`, `docs/evidence/week2/cloudwatch_lambda_logs.txt` | Dùng AI đối chiếu tự động tên tệp trong repo và dựng khung kế hoạch Tuần 3 |
| 21/12/2026 | Viết mã nguồn Lambda xử lý hàng đợi DLQ `lambda/dlq_notifier/handler.py` (hỗ trợ cả On-failure Destination & Legacy DLQ, gửi cảnh báo SNS chi tiết với Subject ≤ 100 ký tự, Partial Batch Failure và ghi log đo `dlq_wait_ms` / `handle_time_ms`), kiểm thử unit test cục bộ | 2.5h | Commit [`3b8b3d6`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/3b8b3d61f8c256c34e40bec4c5b4cb569e69dd57), `lambda/dlq_notifier/handler.py` | Dùng AI hỗ trợ xử lý 2 định dạng payload SQS DLQ và kiểm thử unit test |
| 21/12/2026 | Viết script `tests/benchmark_50.py` sinh 50 ảnh đa kích thước (`seed=42`, JPG/PNG/WebP), upload 10 workers, tự động kiểm tra khớp `original_key` trên DynamoDB, trích xuất CloudWatch `REPORT`, tính `p50`/`p95`/throughput/ước tính chi phí AWS và xuất CSV/JSON | 2.5h | Commit [`3b8b3d6`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/3b8b3d61f8c256c34e40bec4c5b4cb569e69dd57), `tests/benchmark_50.py` | Dùng AI hỗ trợ viết truy vấn CloudWatch `REPORT` và công thức ước tính chi phí |
| 21/12/2026 | Tổng hợp số liệu đo đạc thực tế từ `benchmark_512mb_50imgs_summary.json`, `benchmark_1024mb_50imgs_summary.json`, CloudWatch Logs Insights & log `imgproc-dlq-handler`; viết phân tích chi phí/hiệu năng và hoàn thiện Worklog Tuần 3 | 1.5h | `docs/worklog-week3.md`, `docs/evidence/week3/benchmark_*_summary.json` | Dùng AI hỗ trợ kiểm tra phép tính và trình bày phân tích chi phí/hiệu năng |
| **Tổng cộng** | | **8.0h** | | |

---

## 3. Số liệu đo đạc thực tế trên AWS Tuần 3

### 3.1. Kết quả xử lý hàng đợi DLQ (`imgproc-dlq` → `imgproc-dlq-handler` → SNS `imgproc-alerts`)

Trích xuất từ [cloudwatch_lambda_logs.txt](evidence/week3/cloudwatch_lambda_logs.txt), [04-dlq-handler-logs.jpg](evidence/week3/04-dlq-handler-logs.jpg) và email thực tế [03-sns-email-alert.jpg](evidence/week3/03-sns-email-alert.jpg):

| SQS Message ID | Nguồn sự kiện (`source_type`) | Object lỗi | Loại lỗi (`error_type`) | Thời gian chờ DLQ (`dlq_wait_ms`) | Thời gian xử lý & gửi SNS (`handle_time_ms`) | SNS Message ID | Kết quả |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| `10469ccd-...-30020be5e9c5` | `on_failure_destination` | `uploads/fake_image.jpg` (45 B) | `ValueError` | `690,698 ms` *(~11.5 phút — chờ tới lúc gắn trigger)* | **`320 ms`** | `9c727b05-...-18a7744c1e18` | Gửi email SNS thành công |
| `86a835b2-...-b936f6492611` | `legacy_dlq` | `uploads/fake_image.jpg` (45 B) | `LambdaExecutionError` | `690,787 ms` | **`279 ms`** | `915de1a4-...-8206294bee85` | Gửi email SNS thành công |

* **Nhận xét xử lý DLQ:**
  * Hàm `imgproc-dlq-handler` giải mã thành công **cả 2 định dạng payload** (`on_failure_destination` và `legacy_dlq`), thời gian đọc message và publish email cảnh báo lên SNS trung bình chỉ **`~300 ms`** (`279–320 ms`), gửi thành công email đầy đủ `bucket`, `key`, `size`, `errorMessage`, `requestId` tới hộp thư nhóm (`03-sns-email-alert.jpg`).
  * 2 CloudWatch Alarms (`imgproc-lambda-errors-alarm` và `imgproc-dlq-messages-alarm`) đều đã bật `Actions enabled` trỏ tới `imgproc-alerts` (`02-cw-alarms-status.jpg`).

### 3.2. Kết quả Benchmark bộ 50 ảnh đa kích thước (`512 MB` vs `1024 MB`, Concurrency ≤ 10)

Dữ liệu đo trực tiếp trên cùng bộ 50 ảnh cố định (`seed=42`, tổng 44.40 MB, dải `175.4 KB – 2.56 MB`, gồm JPG/PNG/WebP) từ [benchmark_512mb_50imgs_summary.json](evidence/week3/benchmark_512mb_50imgs_summary.json) và [benchmark_1024mb_50imgs_summary.json](evidence/week3/benchmark_1024mb_50imgs_summary.json):

| Cấu hình thử nghiệm | Số ảnh | Thành công | `p50` (ms) | `p95` (ms) | Avg Processing (ms) | Avg Billed Duration (ms) | Max Memory Used (MB) | Tổng thời gian lô (s) | Throughput (ảnh/phút) | Tổng GB-s | Chi phí Lambda Compute (USD) | Tổng chi phí lô (USD) | Quy đổi 10,000 ảnh (USD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`512 MB`** (`512mb_50imgs`) | 50 | **50/50** (100%) | 1,340.5 | 3,349.6 | 1,610.3 | 2,064.3 | 195 | 25.06 | 119.72 | 51.61 | `$0.000860` | **`$0.001941`** | **`$0.3883`** |
| **`1024 MB`** (`1024mb_50imgs`) | 50 | **50/50** (100%) | **706.0** | **1,602.0** | **809.7** | **1,107.8** | 195 | 25.65 | 116.96 | 55.39 | `$0.000923` | **`$0.002004`** | **`$0.4009`** |
| **Chênh lệch (`1024` vs `512`)** | — | — | **-47.3%** | **-52.2%** | **-49.7%** | **-46.3%** | 0% | +2.4% | -2.3% | +7.3% | +7.3% | **+3.2%** | **`+$0.0126`** |

* **Đối chiếu CloudWatch Logs Insights (`07-cw-logs-insights-stats.jpg`, tổng hợp 101 invocations trên `/aws/lambda/imgproc-processor`):**
  * `invocations`: **101** | `cold_starts`: **53** | `avg_duration_ms`: **1,237.70 ms** | `p50_duration_ms`: **1,032.29 ms** | `p95_duration_ms`: **3,001.89 ms** | `max_duration_ms`: **4,419.14 ms** | `max_mem_used_mb`: **185.97 MB**.
* **Phân tích hiệu năng & chi phí (Cost/Performance Analysis):**
  1. **Tác động của tăng Memory (`512 MB` → `1024 MB`) lên độ trễ:** Vì xử lý ảnh bằng Pillow (resize LANCZOS + alpha composite watermark + nén JPEG/PNG/WebP) là tác vụ **CPU-bound**, và AWS Lambda cấp phát vCPU tỉ lệ thuận với dung lượng RAM, khi tăng RAM gấp đôi từ `512 MB` lên `1024 MB`, độ trễ từng ảnh giảm gần một nửa (**`p50` giảm 47.3%**: `1,340.5 → 706.0 ms`; **`p95` giảm 52.2%**: `3,349.6 → 1,602.0 ms`).
  2. **Tác động lên chi phí:** Do `Avg Billed Duration` giảm mạnh (`2,064.3 → 1,107.8 ms`), tổng `GB-seconds` chỉ tăng nhẹ **+7.3%** (`51.61 → 55.39 GB-s`). Cộng thêm chi phí cố định của S3 (`$0.001040` / 50 ảnh) và DynamoDB (`$0.000031` / 50 ảnh), tổng chi phí toàn pipeline chỉ tăng **+3.2%** (`$0.3883` → `$0.4009` cho 10,000 ảnh — chênh hơn 1 cent).
  3. **Giới hạn thông lượng lô (Throughput) trong mức 10 concurrency:** Thời gian hoàn tất cả lô 50 ảnh ở hai cấu hình gần tương đương (`25.06s` vs `25.65s`, ~`117–120 ảnh/phút`) do nút thắt nằm ở băng thông upload 10 luồng từ máy client, thời gian khởi tạo cold start (53 cold starts khi đổi cấu hình RAM) và giới hạn 10 concurrent executions.
  4. **Khuyến nghị cấu hình tối ưu:** Chọn **`1024 MB`** cho môi trường ưu tiên trải nghiệm người dùng (giảm một nửa `p50`/`p95` với chi phí gần như không đổi); chọn **`512 MB`** nếu ưu tiên tối thiểu hóa chi phí (mức RAM thực tế chỉ dùng tối đa `195 MB`).

*(Đơn giá tham khảo AWS `us-east-1`: Lambda Compute `$0.0000166667 / GB-s`, Lambda Requests `$0.20 / 1M`, S3 PUT `$0.005 / 1,000`, S3 GET `$0.0004 / 1,000`, DynamoDB On-Demand Write `$0.625 / 1M WRUs`.)*

---

## 4. Kế hoạch chốt Tuần 4 (Hoàn thiện sản phẩm & Nghiệm thu)
* Xây dựng & triển khai **Gallery Web** (`lambda/gallery_api/handler.py` + `web/index.html`) hiển thị ảnh thumbnail 3 kích thước có watermark từ Output S3 & DynamoDB.
* Refactor hạ tầng thành **1 CloudFormation template tham số hóa** (`infra/template.yaml`, sử dụng `LabRole`) và hoàn thiện **CI/CD pipeline** (`GitHub Actions → S3 Versioning → CodePipeline → CloudFormation` + automated upload test).
* Tổng kiểm thử toàn hệ thống, dọn dẹp tài nguyên tạm (`uploads/bench_*`), chốt báo cáo cuối cùng và quay **video demo ≤ 10 phút**.

---

## 5. Xác nhận hoàn thành Tuần 3
* [x] Đã sửa toàn bộ tên tệp minh chứng lệch (`jpg`/`png`) trong `docs/worklog-week1.md` và bổ sung bản trích xuất log CloudWatch (`docs/evidence/week2/cloudwatch_lambda_logs.txt` & `docs/evidence/week3/cloudwatch_lambda_logs.txt`).
* [x] Đã đưa kế hoạch Tuần 3 kèm bằng chứng cụ thể cho từng hạng mục vào báo cáo.
* [x] Đã triển khai `imgproc-dlq-handler` xử lý hàng đợi `imgproc-dlq`, gửi email cảnh báo chi tiết qua SNS `imgproc-alerts` kèm số liệu đo (`handle_time_ms` `279–320 ms`).
* [x] Đã thiết lập 2 CloudWatch Alarms (`imgproc-lambda-errors-alarm` & `imgproc-dlq-messages-alarm`) nối `imgproc-alerts`.
* [x] Đã chạy thành công benchmark 50 ảnh đa kích thước ở 2 mức RAM (`512 MB` và `1024 MB`, 50/50 thành công mỗi lượt), xuất CSV/JSON, đối chiếu CloudWatch Logs Insights và hoàn thiện phân tích chi phí/hiệu năng.
* [x] Cả hai thành viên đã hoàn thành **8.0 giờ/thành viên** (tổng **16.0 giờ** toàn nhóm) và tắt phiên Lab (`End Lab`) sau khi thực hành.
