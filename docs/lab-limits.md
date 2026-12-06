# Giới hạn môi trường AWS Academy Learner Lab (`lab-limits`)

## 1. Thông tin môi trường kiểm tra

- **Thời gian kiểm tra:** 2026-12-06 (14:16 – 14:40 UTC+07:00)
- **AWS Account ID:** `4933-5977-4881` (`493359774881`)
- **IAM Session:** `arn:aws:sts::493359774881:assumed-role/voclabs/user5689099=24110206@student.hcmute.edu.vn`
- **Region chính:** `us-east-1` (US East - N. Virginia), `Global` (IAM)
- **Role có sẵn (bắt buộc tái sử dụng trong Learner Lab):**
  - **Role ARN:** `arn:aws:iam::493359774881:role/LabRole`
  - **Instance Profile ARN:** `arn:aws:iam::493359774881:instance-profile/LabInstanceProfile`
  - **Maximum session duration:** `1 hour`

---

## 2. Bảng tổng hợp quyền truy cập các dịch vụ

| Dịch vụ / Tính năng | Trạng thái | Chi tiết ghi nhận | Bằng chứng |
| --- | --- | --- | --- |
| **IAM (`LabRole`)** | Mở được | Xem được `LabRole` (`arn:aws:iam::493359774881:role/LabRole`) và `LabInstanceProfile` cùng 7 policies đính kèm (4 AWS managed: `AmazonEC2ContainerRegistryReadOnly`, `AmazonEKSClusterPolicy`, `AmazonEKSWorkerNodePolicy`, `AmazonSSMManagedInstanceCore`; 3 Customer managed `VocLabPolicy1..3`). Không tự tạo IAM Role mới mà tái sử dụng `LabRole`. | [01-iam-labrole.jpg](evidence/week1/01-iam-labrole.jpg) |
| **AWS CloudFormation** | Mở được | Mở trang `Stacks` tại `us-east-1` bình thường, thấy stack mặc định của lab (`c240753a6036346l18947307t1w493359774881` — `CREATE_COMPLETE`), nút `Create stack` khả dụng. | [CloudFormation.jpg](evidence/week1/CloudFormation.jpg) |
| **Amazon SNS** | Mở được | Mở trang `Amazon SNS / Dashboard` tại `us-east-1` bình thường (hiển thị sẵn `1` Topic, `0` Platform applications, `3` Subscriptions), không lỗi quyền. | [SNS.jpg](evidence/week1/SNS.jpg) |
| **Amazon SQS** | Mở được | Mở trang `Amazon SQS` tại `us-east-1` bình thường, hiển thị nút `Create queue`, không lỗi quyền. | [SQS.jpg](evidence/week1/SQS.jpg) |
| **AWS CodePipeline** *(Pipelines)* | Mở được & tạo được pipeline | Mở trang `Developer Tools / CodePipeline / Pipelines` tại `us-east-1` bình thường (`codepipeline:ListPipelines` hợp lệ) và đã xác nhận thực hiện được `Create pipeline` (chọn Existing service role = `LabRole`). | [CodePipeline_Pipeline.jpg](evidence/week1/CodePipeline_Pipeline.jpg) |
| **CodeStar Connections / CodeConnections** *(Developer Tools > Settings > Connections)* | **Bị chặn quyền** (`AccessDeniedException`) | Không có quyền `codeconnections:ListConnections` trên `arn:aws:codeconnections:us-east-1:493359774881:*`. Không thể tạo hoặc quản lý kết nối trực tiếp tới GitHub qua CodeStar Connections / CodeConnections. | [CodePipeline_Connection.jpg](evidence/week1/CodePipeline_Connection.jpg) |
| **AWS CodeBuild** *(Build projects)* | **Bị chặn quyền** (`AccessDeniedException`) | Không có quyền `codebuild:ListProjects`. Không thể mở hoặc tạo dự án build trên CodeBuild. | [CodeBuild.jpg](evidence/week1/CodeBuild.jpg) |

---

## 3. Chi tiết lỗi các dịch vụ bị chặn

### 3.1. CodeStar Connections / CodeConnections (`evidence/week1/CodePipeline_Connection.jpg`)
- **Màn hình:** `Developer Tools > Settings > Connections` (`us-east-1`; AWS đã chuyển prefix dịch vụ từ `codestar-connections` sang `codeconnections` từ 01/07/2024)
- **Lỗi:**
  ```text
  AccessDeniedException
  User: arn:aws:sts::493359774881:assumed-role/voclabs/user5689099=24110206@student.hcmute.edu.vn
  is not authorized to perform: codeconnections:ListConnections on resource:
  arn:aws:codeconnections:us-east-1:493359774881:* because no identity-based policy allows the
  codeconnections:ListConnections action
  ```
- **Ảnh hưởng:** Không thể kết nối trực tiếp repository GitHub vào AWS CodePipeline bằng CodeStar Connections / CodeConnections.

### 3.2. AWS CodeBuild (`evidence/week1/CodeBuild.jpg`)
- **Màn hình:** `Developer Tools > CodeBuild > Build projects` (`us-east-1`)
- **Lỗi:**
  ```text
  AccessDeniedException
  User: arn:aws:sts::493359774881:assumed-role/voclabs/user5689099=24110206@student.hcmute.edu.vn
  is not authorized to perform: codebuild:ListProjects because no identity-based policy allows the
  codebuild:ListProjects action
  ```
- **Ảnh hưởng:** Không thể sử dụng AWS CodeBuild (kể cả chế độ kéo public repo) trong tài khoản Learner Lab này.

---

## 4. Phương án triển khai CI/CD cho Tuần 3

Do **CodeStar Connections (`codeconnections`)** và **AWS CodeBuild** đều bị chặn quyền, trong khi **CodePipeline (đã xác nhận `Create pipeline` thành công)** và **CloudFormation** hoạt động bình thường, kế hoạch Tuần 3 được chốt như sau:

1. **Phương án chính (khả thi): GitHub Actions đẩy `.zip` lên S3 → CodePipeline → Deploy bằng CloudFormation**
   - **GitHub Actions:** Tự động build, kiểm thử, đóng gói artifact / CloudFormation template thành file `.zip` rồi upload lên **Amazon S3** (bật **Versioning** trên bucket để tự kích hoạt phiên bản mới).
   - **AWS CodePipeline:**
     - **Service role:** Chọn Existing service role = **`LabRole`**.
     - **Source stage:** Chọn **Amazon S3** (trỏ tới bucket và object `.zip` do GitHub Actions đẩy lên).
     - **Build stage:** **Skip** *(vì CodeBuild bị chặn)*.
     - **Deploy stage:** Chọn **AWS CloudFormation** (`Create or update a stack`, Execution role = **`LabRole`**).
   - **Lưu ý vận hành trong Learner Lab:**
     - Cập nhật temporary credentials của phiên Learner Lab trong GitHub Secrets (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`) mỗi khi khởi động phiên lab mới.
     - Không khai báo tài nguyên `AWS::IAM::Role` trong template CloudFormation; truyền trực tiếp ARN của `LabRole` và `LabInstanceProfile`.

2. **Phương án CodeBuild public repo — *KHÔNG KHẢ THI trên môi trường lab hiện tại***
   - Theo bằng chứng [CodeBuild.jpg](evidence/week1/CodeBuild.jpg), dịch vụ **AWS CodeBuild** bị chặn (`codebuild:ListProjects` trả về `AccessDeniedException`), nên không sử dụng phương án kéo public repo bằng CodeBuild trong bài lab này.
