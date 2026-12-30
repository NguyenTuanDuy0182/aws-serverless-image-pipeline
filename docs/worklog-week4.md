# WORKLOG TUẦN 4 — NHÓM SERVERLESS

* **Đề tài:** Automatic Image Processing: Creating Thumbnails on Upload to S3
* **Môn học:** Cloud Computing — Đợt 2, HK1 2026–2027
* **Giảng viên hướng dẫn:** Huỳnh Xuân Phụng
* **GitHub Repository:** https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline
* **Thành viên thực hiện:**
  * **Thành viên A:** Võ Minh Giàu — MSSV: `24110206`
  * **Thành viên B:** Nguyễn Tuấn Duy — MSSV: `24110182`
* **Tài khoản AWS Learner Lab chính (Account ID):** `493359774881`
* **Region triển khai:** `us-east-1` (N. Virginia)
* **Tags quy chuẩn:** `Project = ServerlessImagePipeline` | `Owner = 24110206-24110182`
* **Gallery Web (Live S3 Website):** `http://imgproc-gallery-24110206.s3-website-us-east-1.amazonaws.com/`
* **Video Demo:** `https://drive.google.com/file/d/1R_kkAK0tL7ZGqcOQ5cF9SBN4smmtk6_x/view?usp=sharing`

---

## 1. Kế hoạch & Kết quả hoàn thành Tuần 4 (kèm bằng chứng)

| STT | Hạng mục công việc | Phụ trách | Thời lượng | Bằng chứng đã nộp | Trạng thái |
| :---: | :--- | :--- | :---: | :--- | :---: |
| 1 | **Tắt Legacy DLQ trùng lặp & kiểm chứng 2 CloudWatch Alarms (`OK` ↔ `In alarm`):** giữ duy nhất On-failure Destination → `imgproc-dlq` (xác nhận 1 file lỗi = 1 message & 1 email); chỉnh `TreatMissingData = not breaching` cho `imgproc-lambda-errors-alarm` & `imgproc-dlq-messages-alarm`, test kích hoạt `OK → In alarm → OK` và nhận email cảnh báo từ CloudWatch Alarm | Võ Minh Giàu (`24110206`) | 2.0h | Commit [`e6f8620`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/e6f86209a051056c58307124ba13da1eb380df62), `docs/evidence/week4/01-dlq-single-email.jpg`, `02-cw-alarms-ok.jpg`, `03-cw-alarms-in-alarm.jpg`, `04-sns-alarm-email.jpg`, `docs/evidence/week4/cw-logs-dlq-single.txt` | Hoàn thành |
| 2 | **Xây dựng & triển khai Gallery Web + Upload ảnh trực tiếp (`gallery_api` + `web/`):** viết `lambda/gallery_api/handler.py` (Scan DynamoDB phân trang, sinh S3 Presigned URL `s3v4` cho 3 kích thước `small`/`medium`/`large`, hỗ trợ `POST` upload trực tiếp & Presigned PUT, CORS) và `web/index.html` (Upload kéo thả, 4 thẻ KPI, lọc `SUCCESS`/`REJECTED`, Lightbox 3 size + watermark); host trên S3 Static Website `imgproc-gallery-24110206` | Nguyễn Tuấn Duy (code) + Võ Minh Giàu (deploy AWS) | 4.5h | Commit [`0e8fc69`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/0e8fc69145f98016fb095f37db0ea9d6e0d73f97), [`1f1be20`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/1f1be20d0f3f0b8748fb3c84a63cc993ecf63776), [`517f1bb`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/517f1bb493f62651050c37934ede19526e321ec8), [`161ea20`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/161ea2050c39cf3a2fed02929a5395dda677be49), `docs/evidence/week4/05-gallery-web.jpg`, `06-gallery-api-config.jpg` | Hoàn thành |
| 3 | **Đóng gói hạ tầng vào 1 CloudFormation Template tham số hóa (`infra/template.yaml`):** khai báo 20 tài nguyên (S3 Input có CORS & trigger `uploads/`, S3 Output không trigger chống lặp, DynamoDB `PAY_PER_REQUEST`, SQS DLQ, SNS Alerts, 3 Lambdas + 3 Log Groups dùng `LabRole`, 2 CloudWatch Alarms `notBreaching`, đủ quyền `InvokeFunctionUrl` + `InvokeFunction` cho Function URL, gắn đủ Tags `Project`/`Owner`) và deploy thành công `imgproc-serverless-stack` (`CREATE_COMPLETE` / `UPDATE_COMPLETE`) | Nguyễn Tuấn Duy (template) + Võ Minh Giàu (deploy AWS) | 3.5h | Commit [`9437097`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/94370975123ced92a844d9f419fbb6646f4c003d), [`c9fa09c`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/c9fa09ced18ebdc3551aca4439dbe0b5c5a9875f), [`e6f8620`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/e6f86209a051056c58307124ba13da1eb380df62), `infra/template.yaml`, `docs/evidence/week4/07-cfn-stack-complete.jpg`, `08-cfn-resources.jpg` | Hoàn thành |
| 4 | **CI/CD Pipeline (GitHub Actions + CloudFormation `LabRole`) & Automated Upload Smoke Test:** kiểm chứng giới hạn cứng CodePipeline trên Learner Lab (`AssumeRole` thiếu `codepipeline.amazonaws.com` trong Trust Policy của `LabRole`), triển khai `.github/workflows/ci-cd.yml` tự động chạy 8 unit tests (`tests/test_unit.py`), nén & đẩy 3 file `.zip` lên S3 Artifacts, chạy `aws cloudformation deploy` (`LabRole`), auto-deploy `web/index.html` lên S3 Website và chạy `tests/smoke_test_aws.py` kiểm chứng `SUCCESS`/`REJECTED`/Gallery API `HTTP 200` | Nguyễn Tuấn Duy (CI/CD & tests) + Võ Minh Giàu (chụp lỗi CodePipeline & Secrets) | 4.0h | Commit [`ba2276c`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/ba2276cbc0fcdf993b7188d6a31f53572f238b08), [`b7d1ca3`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/b7d1ca3bb405743047a1cdf3c9161154f31114ef), `.github/workflows/ci-cd.yml`, `tests/test_unit.py`, `tests/smoke_test_aws.py`, `docs/evidence/week4/09-codepipeline-assume-role-error.jpg`, `10-labrole-trust-policy.jpg`, `11-github-actions-pass.jpg`, `labrole-trust-policy.json`, `smoke-test-output.txt` | Hoàn thành |
| 5 | **Nghiệm thu cuối đợt — Quay Video Demo (8:19 ≤ 10 phút), Tổng kết chi phí & Dọn dẹp tài nguyên:** quay video demo trực tiếp toàn bộ luồng (Web Upload → 3 Thumbnails + Watermark → DynamoDB → Validation Rejected + CloudWatch Logs + Alarm `In alarm` → CloudFormation 20 Resources → GitHub Actions & Smoke Test PASS → Cost and Usage `$0.00`), tổng hợp Worklog Tuần 4 & thực hiện dọn dẹp sau demo | Võ Minh Giàu + Nguyễn Tuấn Duy | 2.0h | Video demo (`8:19`), `docs/worklog-week4.md` | Hoàn thành *(đính kèm link video & ảnh cleanup khi tắt Lab)* |

---

## 2. Kết quả kiểm chứng kỹ thuật Tuần 4

### 2.1. Khắc phục DLQ trùng lặp & Kiểm chứng 2 CloudWatch Alarms
* **DLQ 1 file lỗi = 1 email duy nhất** ([cw-logs-dlq-single.txt](evidence/week4/cw-logs-dlq-single.txt), [01-dlq-single-email.jpg](evidence/week4/01-dlq-single-email.jpg)):
  * Sau khi tắt Legacy DLQ trên `imgproc-processor` và chỉ giữ **On-failure Destination → `imgproc-dlq`**, log ghi nhận đúng **`DLQ_BATCH_RECEIVED | count=1`**, **`source=on_failure_destination`**, **`handle_time_ms=303 ms`**, **`Max Memory Used: 87 MB / 128 MB`**, gửi duy nhất **1 email** `[ImgProc DLQ Alert] Failed object: fake_image.jpg`.
* **Chứng minh 2 CloudWatch Alarms chuyển `Insufficient data → OK → In alarm → OK`:**
  * Chỉnh `Missing data treatment = not breaching` → cả 2 Alarm (`imgproc-lambda-errors-alarm`, `imgproc-dlq-messages-alarm`) chuyển xanh **`OK`** ([02-cw-alarms-ok.jpg](evidence/week4/02-cw-alarms-ok.jpg)).
  * Khi upload `fake_image.jpg`, `imgproc-lambda-errors-alarm` nhảy **`OK → ALARM`** lúc `2026-12-29 06:45:39 UTC` và gửi email cảnh báo thực tế ([04-sns-alarm-email.jpg](evidence/week4/04-sns-alarm-email.jpg)); `imgproc-dlq-messages-alarm` chuyển **`OK → In alarm`** lúc `06:51:25 UTC`, bắn SNS `imgproc-alerts`, rồi tự hồi về **`OK`** lúc `07:03:25 UTC` sau khi message được tiêu thụ ([03-cw-alarms-in-alarm.jpg](evidence/week4/03-cw-alarms-in-alarm.jpg)).

### 2.2. Gallery Web + CloudFormation IaC + CI/CD Smoke Test
* **Gallery Web (`http://imgproc-gallery-24110206.s3-website-us-east-1.amazonaws.com/`):** hiển thị trực tiếp dữ liệu thật từ `ImageMetadata` (`58` bản ghi: `54 SUCCESS`, `4 REJECTED`, độ trễ TB `873.4 ms`), hỗ trợ upload trực tiếp từ web, lọc trạng thái và xem Lightbox 3 kích thước kèm watermark qua S3 Presigned URL (Output Bucket giữ nguyên Private) ([05-gallery-web.jpg](evidence/week4/05-gallery-web.jpg), [06-gallery-api-config.jpg](evidence/week4/06-gallery-api-config.jpg)).
* **CloudFormation (`imgproc-serverless-stack`):** khởi tạo thành công toàn bộ **20/20 tài nguyên** (`CREATE_COMPLETE` / `UPDATE_COMPLETE`) chỉ dùng `LabRole`, không tạo IAM Role ([07-cfn-stack-complete.jpg](evidence/week4/07-cfn-stack-complete.jpg), [08-cfn-resources.jpg](evidence/week4/08-cfn-resources.jpg)).
* **Hạn chế AWS CodePipeline trên Learner Lab & Giải pháp CI/CD:**
  * Bằng chứng [09-codepipeline-assume-role-error.jpg](evidence/week4/09-codepipeline-assume-role-error.jpg), [10-labrole-trust-policy.jpg](evidence/week4/10-labrole-trust-policy.jpg) và [labrole-trust-policy.json](evidence/week4/labrole-trust-policy.json) xác nhận trong 52 dịch vụ của `LabRole` Trust Policy **không có `codepipeline.amazonaws.com`** (và Learner Lab chặn `iam:CreateRole`/`iam:UpdateAssumeRolePolicy`), nên CodePipeline bị từ chối `AssumeRole`.
  * Nhóm sử dụng **GitHub Actions CI/CD** ([.github/workflows/ci-cd.yml](../.github/workflows/ci-cd.yml)) triển khai CloudFormation bằng `LabRole` + tự động chạy `tests/smoke_test_aws.py` — vượt qua toàn bộ kiểm tra ([11-github-actions-pass.jpg](evidence/week4/11-github-actions-pass.jpg), [smoke-test-output.txt](evidence/week4/smoke-test-output.txt)):
    * `CHECK 1`: `valid_small.jpg` → DynamoDB `SUCCESS` (`260 ms`) + đủ 3 thumbnail (`46,627 B`, `213,914 B`, `213,914 B`).
    * `CHECK 2`: `fake_image.jpg` → DynamoDB `REJECTED` kèm `error_message` chi tiết.
    * `CHECK 3`: Gallery API Endpoint trả `HTTP 200` tìm thấy đúng `valid_small-7983e37f`, sau đó tự động `[CLEANUP]` 2 file input tạm.

### 2.3. Tổng kết chi phí cuối đợt & Dọn dẹp tài nguyên
* **Chi phí thực tế trên AWS Learner Lab (từ màn hình AWS Cost and Usage trong video demo tại `08:00`):** `$0.00` (nằm gọn trong AWS Free Tier / định mức Learner Lab; chi phí mô phỏng vận hành 10,000 ảnh từ benchmark Tuần 3 là `$0.3883` ở `512 MB` và `$0.4009` ở `1024 MB`).
* **Quy trình dọn dẹp tài nguyên:** Script `tests/smoke_test_aws.py --cleanup` tự xóa file smoke test sau mỗi lần chạy CI; sau khi kết thúc demo nhóm dọn dữ liệu benchmark tạm (`uploads/bench_*`), empty bucket thử nghiệm & xóa stack phụ nếu không dùng và bấm `End Lab` sau mỗi phiên.

---

## 3. Nhật ký công việc Tuần 4

### 3.1. Thành viên A: Võ Minh Giàu — MSSV: `24110206`
* **Vai trò:** Triển khai & kiểm chứng AWS (DLQ đơn, CloudWatch Alarms `In alarm`, Gallery API & S3 Website, CloudFormation Stack, ghi nhận giới hạn CodePipeline & quay demo)
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả |
| :--- | :--- | :---: | :--- |
| 29/12/2026 | Tắt Legacy DLQ trùng lặp trên `imgproc-processor`, test lại `fake_image.jpg` xác nhận 1 email duy nhất & trích xuất log `cw-logs-dlq-single.txt`; chỉnh 2 CloudWatch Alarms sang `not breaching` và kiểm chứng chuyển trạng thái `OK → In alarm → OK` kèm email cảnh báo | 2.0h | Commit [`e6f8620`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/e6f86209a051056c58307124ba13da1eb380df62), `docs/evidence/week4/01-dlq-single-email.jpg`, `02-cw-alarms-ok.jpg`, `03-cw-alarms-in-alarm.jpg`, `04-sns-alarm-email.jpg`, `cw-logs-dlq-single.txt` |
| 29/12/2026 | Triển khai Lambda `imgproc-gallery-api` (Function URL) và host giao diện tĩnh `web/index.html` trên S3 Static Website `imgproc-gallery-24110206`, kiểm chứng hiển thị 3 kích thước thumbnail qua Presigned URL | 1.5h | `docs/evidence/week4/05-gallery-web.jpg`, `06-gallery-api-config.jpg` |
| 29/12/2026 | Tạo S3 Artifacts Bucket (`imgproc-artifacts-24110206`, Versioning), triển khai CloudFormation `imgproc-serverless-stack` (`CREATE_COMPLETE`, 20 tài nguyên dùng `LabRole`), kiểm tra & chụp bằng chứng giới hạn `CodePipeline AssumeRole` + xuất `labrole-trust-policy.json` | 2.5h | Commit [`e6f8620`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/e6f86209a051056c58307124ba13da1eb380df62), `docs/evidence/week4/07-cfn-stack-complete.jpg`, `08-cfn-resources.jpg`, `09-codepipeline-assume-role-error.jpg`, `10-labrole-trust-policy.jpg`, `labrole-trust-policy.json` |
| 30/12/2026 | Phối hợp cấp STS credentials chạy GitHub Actions CI/CD xanh, thực hiện quay video demo toàn hệ thống (`8:19`), kiểm tra chi phí Cost and Usage và dọn dẹp tài nguyên / End Lab | 2.0h | Video demo (`8:19`), `docs/worklog-week4.md` |
| **Tổng cộng** | | **8.0h** | |

### 3.2. Thành viên B: Nguyễn Tuấn Duy — MSSV: `24110182`
* **Vai trò:** Phát triển mã nguồn Gallery API & Web Upload, CloudFormation IaC, GitHub Actions CI/CD, Automated Smoke Test & Tổng hợp báo cáo
* **Tổng thời gian thực hiện:** **8.0 giờ**

| Ngày | Công việc thực hiện | Thời gian (giờ) | Minh chứng / Kết quả |
| :--- | :--- | :---: | :--- |
| 29/12/2026 | Viết `lambda/gallery_api/handler.py` (quét DynamoDB phân trang, chuyển `Decimal`, sinh S3 Presigned URL `s3v4` cho `small`/`medium`/`large`, CORS) và giao diện `web/index.html` kết nối trực tiếp Function URL | 2.0h | Commit [`0e8fc69`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/0e8fc69145f98016fb095f37db0ea9d6e0d73f97), [`1f1be20`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/1f1be20d0f3f0b8748fb3c84a63cc993ecf63776), `lambda/gallery_api/handler.py`, `web/index.html` |
| 29/12/2026 | Viết CloudFormation template tham số hóa `infra/template.yaml` (20 tài nguyên, không tạo IAM Role, không circular dependency, fix quyền `lambda:InvokeFunction` với `InvokedViaFunctionUrl: true` giải quyết lỗi 403 Function URL) | 2.0h | Commit [`9437097`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/94370975123ced92a844d9f419fbb6646f4c003d), [`c9fa09c`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/c9fa09ced18ebdc3551aca4439dbe0b5c5a9875f), `infra/template.yaml` |
| 29/12/2026 | Viết `.github/workflows/ci-cd.yml`, bộ 8 unit tests `tests/test_unit.py` và script kiểm thử tự động `tests/smoke_test_aws.py`; cấu hình GitHub Secrets và chạy thành công CI/CD deploy stack + smoke test xanh | 2.0h | Commit [`ba2276c`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/ba2276cbc0fcdf993b7188d6a31f53572f238b08), `docs/evidence/week4/11-github-actions-pass.jpg`, `smoke-test-output.txt` |
| 30/12/2026 | Bổ sung tính năng upload ảnh trực tiếp trên `web/index.html` & `POST` upload/presign trong `gallery_api/handler.py`, mở rộng CI/CD tự động deploy `web/index.html` lên S3 Website `imgproc-gallery-24110206` + đồng bộ `imgproc-gallery-api`, cập nhật minh chứng & hoàn thiện Worklog Tuần 4 | 2.0h | Commit [`517f1bb`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/517f1bb493f62651050c37934ede19526e321ec8), [`b7d1ca3`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/b7d1ca3bb405743047a1cdf3c9161154f31114ef), [`161ea20`](https://github.com/NguyenTuanDuy0182/aws-serverless-image-pipeline/commit/161ea2050c39cf3a2fed02929a5395dda677be49), `docs/worklog-week4.md` |
| **Tổng cộng** | | **8.0h** | |

---

## 4. Khai báo sử dụng AI (Tổng hợp toàn đợt 4 tuần)

Theo yêu cầu của môn học và góp ý Tuần 3 của GVHD, nhóm khai báo minh bạch toàn bộ các phần có sử dụng công cụ AI hỗ trợ (ChatGPT / Antigravity) trong suốt 4 tuần:

| Giai đoạn | Phần có sự hỗ trợ của AI | Phần sinh viên tự thực hiện, triển khai & kiểm chứng trên AWS |
| :--- | :--- | :--- |
| **Tuần 1 — Thiết kế & Nền tảng** | Tham khảo cấu trúc repo chuẩn, schema bảng DynamoDB, phân tích lỗi `AccessDeniedException` của CodeConnections/CodeBuild, tham khảo cờ `pip install --platform manylinux2014_x86_64` và gợi ý XML sơ đồ draw.io. | Tự kiểm tra quyền `LabRole` thực tế, tự khởi tạo toàn bộ S3 Input/Output, DynamoDB `ImageMetadata`, SQS DLQ, SNS Topic trên AWS Console (`493359774881`, `us-east-1`), gắn Tags chuẩn và build Pillow Layer. |
| **Tuần 2 — Core Lambda Processor** | Rà soát các ca biên kiểm tra đầu vào Pillow (`img.load()`, `DecompressionBombError`, đối chiếu MIME ↔ định dạng ảnh), hỗ trợ xử lý kênh alpha RGBA khi lưu JPEG/PNG/WebP và tách mã nguồn thành 3 module (`validator.py`, `image_utils.py`, `handler.py`). | Tự publish Layer `pillow-py312-layer:1`, triển khai `imgproc-processor`, cấu hình S3 Trigger & DLQ, chạy thực tế 6 file mẫu và đối chiếu từng dòng DynamoDB, CloudWatch Logs và SQS DLQ. |
| **Tuần 3 — DLQ, Alarms & Benchmark 50 ảnh** | Hỗ trợ parser 2 định dạng payload SQS DLQ (`on_failure_destination` & `legacy_dlq`), viết script `tests/benchmark_50.py` trích xuất `REPORT` CloudWatch & công thức ước tính chi phí AWS. | Tự triển khai `imgproc-dlq-handler`, tạo 2 CloudWatch Alarms, tự chạy thực tế 100 ảnh benchmark ở `512 MB` & `1024 MB` trên AWS, chạy Logs Insights (`101 invocations`) và kiểm chứng số liệu thật. |
| **Tuần 4 — Gallery Web, CloudFormation IaC & CI/CD** | Hỗ trợ viết `lambda/gallery_api/handler.py` (Presigned URLs + `POST` upload), giao diện `web/index.html`, khung CloudFormation `infra/template.yaml` (gồm quyền `InvokedViaFunctionUrl` fix lỗi 403), workflow `.github/workflows/ci-cd.yml`, unit test & `smoke_test_aws.py`. | Tự triển khai `imgproc-gallery-api` & host S3 Website `imgproc-gallery-24110206`, tự kiểm chứng giới hạn `CodePipeline AssumeRole` & xuất `labrole-trust-policy.json`, tự deploy stack `imgproc-serverless-stack`, tự cấu hình Secrets chạy GitHub Actions xanh, kiểm chứng `In alarm` và tự quay video demo live `8:19`. |

*Cả hai thành viên (Võ Minh Giàu — `24110206` và Nguyễn Tuấn Duy — `24110182`) xác nhận toàn bộ tài nguyên đều chạy thật trên AWS Academy Learner Lab và chịu trách nhiệm giải thích mọi cấu hình, mã nguồn và số liệu khi vấn đáp.*

---

## 5. Xác nhận hoàn thành Tuần 4 & Nghiệm thu đồ án
* [x] Đã tắt Legacy DLQ trùng lặp (`1` file lỗi = `1` email SNS, `cw-logs-dlq-single.txt`) và chứng minh 2 CloudWatch Alarms chuyển đủ `Insufficient data → OK → In alarm → OK` kèm email cảnh báo.
* [x] Đã triển khai chạy thật **Gallery Web** có upload trực tiếp (`http://imgproc-gallery-24110206.s3-website-us-east-1.amazonaws.com/`) kết hợp S3 Presigned URLs (Output Bucket giữ Private).
* [x] Đã hoàn thiện 1 **CloudFormation template** tham số hóa (`infra/template.yaml`, 20 tài nguyên, dùng `LabRole`) và **GitHub Actions CI/CD** chạy xanh kèm automated upload smoke test (`tests/smoke_test_aws.py`).
* [x] Đã gộp **Mục khai báo sử dụng AI** thành mục riêng ngay trong nội dung báo cáo.
* [x] Đã quay **Video Demo 8 phút 19 giây (≤ 10 phút)**, ghi nhận chi phí cuối đợt (`$0.00`) và hoàn thành **8.0 giờ/thành viên** (tổng **16.0 giờ** Tuần 4; **64.0 giờ** toàn đồ án 4 tuần).
