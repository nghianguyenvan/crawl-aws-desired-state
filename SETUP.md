# 🚀 Hướng Dẫn Setup Môi Trường - Từ Đầu Cho Người Mới

Hướng dẫn này sẽ giúp bạn cài đặt tất cả các công cụ cần thiết để chạy dự án **LLM-Based IaC Drift Analyzer**.

---

## 📋 Mục Lục

1. [Yêu cầu hệ thống](#yêu-cầu-hệ-thống)
2. [Cài đặt Python](#1-cài-đặt-python)
3. [Cài đặt AWS CLI](#2-cài-đặt-aws-cli)
4. [Cài đặt Terraform](#3-cài-đặt-terraform)
5. [Cài đặt Driftctl](#4-cài-đặt-driftctl)
6. [Clone và Setup Project](#5-clone-và-setup-project)
7. [Cấu hình AWS Credentials](#6-cấu-hình-aws-credentials)
8. [Kiểm tra cài đặt](#7-kiểm-tra-cài-đặt)
9. [Xử lý lỗi thường gặp](#8-xử-lý-lỗi-thường-gặp)

---

## Yêu cầu hệ thống

- **macOS**: 10.15 (Catalina) trở lên
- **RAM**: Tối thiểu 8GB (khuyến nghị 16GB)
- **Disk Space**: Ít nhất 5GB trống
- **Internet**: Kết nối ổn định để tải packages

---

## 1. Cài đặt Python

### Bước 1.1: Kiểm tra Python đã cài chưa

```bash
python3 --version
```

Nếu hiển thị version `Python 3.9` trở lên → bỏ qua phần cài đặt.

### Bước 1.2: Cài đặt Homebrew (nếu chưa có)

Homebrew là package manager cho macOS, giúp cài đặt công cụ dễ dàng.

```bash
# Kiểm tra Homebrew đã cài chưa
brew --version

# Nếu chưa có, cài đặt Homebrew
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Sau khi cài xong, chạy lệnh được hiển thị để thêm Homebrew vào PATH (thường là):

```bash
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zshrc
source ~/.zshrc
```

### Bước 1.3: Cài đặt Python 3.11

```bash
brew install python@3.11
```

### Bước 1.4: Xác nhận cài đặt

```bash
python3 --version
# Expected output: Python 3.11.x

pip3 --version
# Expected output: pip 23.x.x from /opt/homebrew/...
```

---

## 2. Cài đặt AWS CLI

AWS CLI giúp bạn tương tác với AWS services từ terminal.

### Bước 2.1: Cài đặt AWS CLI v2

```bash
# Tải AWS CLI installer
curl "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o "AWSCLIV2.pkg"

# Cài đặt
sudo installer -pkg AWSCLIV2.pkg -target /
```

### Bước 2.2: Xác nhận cài đặt

```bash
aws --version
# Expected output: aws-cli/2.x.x Python/3.x.x Darwin/xx.x.x
```

---

## 3. Cài đặt Terraform

Terraform giúp bạn quản lý AWS infrastructure as code.

### Bước 3.1: Cài đặt qua Homebrew

```bash
brew tap hashicorp/tap
brew install hashicorp/tap/terraform
```

### Bước 3.2: Xác nhận cài đặt

```bash
terraform --version
# Expected output: Terraform v1.7.x
```

---

## 4. Cài đặt Driftctl

Driftctl phát hiện sự khác biệt giữa Terraform code và AWS actual state.

### Bước 4.1: Cài đặt qua Homebrew

```bash
brew install driftctl
```

### Bước 4.2: Xác nhận cài đặt

```bash
driftctl version
# Expected output: driftctl version 0.40.x
```

---

## 5. Clone và Setup Project

### Bước 5.1: Di chuyển đến thư mục dự án

```bash
# Bạn đã có project tại đây rồi
cd /Users/vannghia/company-mobile-app-project/hackerthon
```

### Bước 5.2: Tạo Python virtual environment

Virtual environment giúp cô lập dependencies của project.

```bash
# Tạo virtual environment
python3 -m venv venv

# Kích hoạt virtual environment
source venv/bin/activate

# Sau khi kích hoạt, prompt sẽ hiển thị (venv) ở đầu
```

**Lưu ý**: Mỗi lần mở terminal mới, bạn cần chạy lại `source venv/bin/activate`.

### Bước 5.3: Upgrade pip

```bash
pip install --upgrade pip
```

### Bước 5.4: Cài đặt Python dependencies

```bash
pip install -r requirements.txt
```

Quá trình này có thể mất 3-5 phút. Nếu gặp lỗi, xem phần [Xử lý lỗi thường gặp](#8-xử-lý-lỗi-thường-gặp).

### Bước 5.5: Xác nhận cài đặt packages

```bash
pip list | grep boto3
# Expected output: boto3  1.34.20

pip list | grep langchain
# Expected output: langchain  0.1.0
```

---

## 6. Cấu hình AWS Credentials

### Bước 6.1: Tạo AWS Access Keys

1. Đăng nhập vào AWS Console: https://console.aws.amazon.com
2. Vào **IAM** → **Users** → chọn user của bạn
3. Tab **Security credentials** → **Create access key**
4. Chọn **Command Line Interface (CLI)**
5. Lưu lại **Access key ID** và **Secret access key**

### Bước 6.2: Cấu hình AWS CLI

```bash
aws configure
```

Nhập thông tin khi được hỏi:

```
AWS Access Key ID [None]: AKIAIOSFODNN7EXAMPLE
AWS Secret Access Key [None]: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
Default region name [None]: us-east-1
Default output format [None]: json
```

### Bước 6.3: Test AWS connection

```bash
aws sts get-caller-identity
```

**Expected output**:

```json
{
  "UserId": "AIDAI...",
  "Account": "123456789012",
  "Arn": "arn:aws:iam::123456789012:user/your-username"
}
```

### Bước 6.4: Cấu hình environment variables

```bash
# Copy file .env.example sang .env
cp .env.example .env

# Mở file .env để chỉnh sửa
nano .env
```

Cập nhật các giá trị sau:

```bash
AWS_ACCOUNT_ID=123456789012  # Lấy từ output của aws sts get-caller-identity
AWS_REGION=us-east-1

# Bucket names (phải unique globally, thêm account ID vào tên)
DRIFT_ANALYZER_BUCKET=drift-analyzer-data-123456789012
ATHENA_OUTPUT_BUCKET=drift-analyzer-athena-123456789012

# Các giá trị khác giữ nguyên tạm thời (sẽ config sau khi deploy infrastructure)
```

Lưu file: `Ctrl + O`, `Enter`, sau đó `Ctrl + X` để thoát.

---

## 7. Kiểm tra cài đặt

### Test script để kiểm tra tất cả components

Chạy script test:

```bash
python scripts/test_environment.py
```

**Expected output**:

```
✓ Python version: 3.11.x
✓ boto3 installed: 1.34.20
✓ AWS credentials configured
✓ AWS account: 123456789012
✓ Terraform installed: v1.7.x
✓ Driftctl installed: 0.40.x

All checks passed! ✓
```

---

## 8. Xử lý lỗi thường gặp

### Lỗi 1: `pip install` bị lỗi SSL

**Giải pháp**:

```bash
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
```

### Lỗi 2: `command not found: terraform`

**Giải pháp**:

```bash
# Kiểm tra Homebrew path
echo $PATH

# Nếu không thấy /opt/homebrew/bin, thêm vào:
echo 'export PATH="/opt/homebrew/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

### Lỗi 3: AWS credentials không hoạt động

**Giải pháp**:

```bash
# Kiểm tra file credentials
cat ~/.aws/credentials

# Nếu rỗng hoặc sai, chạy lại:
aws configure
```

### Lỗi 4: Python virtual environment không kích hoạt

**Giải pháp**:

```bash
# Đảm bảo bạn đang ở thư mục project
cd /Users/vannghia/company-mobile-app-project/hackerthon

# Kích hoạt lại
source venv/bin/activate

# Kiểm tra
which python
# Output phải là: /Users/vannghia/company-mobile-app-project/hackerthon/venv/bin/python
```

### Lỗi 5: Không thể import boto3

**Giải pháp**:

```bash
# Đảm bảo virtual environment được kích hoạt
source venv/bin/activate

# Cài lại boto3
pip install --force-reinstall boto3
```

---

## 🎉 Hoàn thành Setup!

Bạn đã sẵn sàng để:

1. ✅ Chạy Python scripts
2. ✅ Deploy infrastructure với Terraform
3. ✅ Test AWS connections
4. ✅ Run drift detection

**Bước tiếp theo**: Đọc [QUICKSTART.md](./QUICKSTART.md) để chạy project lần đầu tiên!

---

## 📞 Cần Trợ Giúp?

- **AWS Documentation**: https://docs.aws.amazon.com/cli/
- **Terraform Documentation**: https://developer.hashicorp.com/terraform/docs
- **Python Virtual Environments**: https://docs.python.org/3/tutorial/venv.html

---

## 📝 Checklist Cuối Cùng

Trước khi tiếp tục, đảm bảo bạn đã:

- [ ] Python 3.11+ đã cài đặt
- [ ] AWS CLI đã cài đặt và configured
- [ ] Terraform đã cài đặt
- [ ] Driftctl đã cài đặt
- [ ] Virtual environment đã tạo và activate
- [ ] Dependencies Python đã cài đặt (pip install -r requirements.txt)
- [ ] File .env đã được tạo và cấu hình
- [ ] Test script chạy thành công

Nếu tất cả đã ✓, bạn sẵn sàng! 🚀
