# 🎯 HƯỚNG DẪN CÀI ĐẶT MÔI TRƯỜNG - BƯỚC CUỐI

## ✅ Đã Hoàn Thành

- ✅ Python 3.9.6 (đã có sẵn)
- ✅ Virtual environment tạo tại: `/Users/vannghia/company-mobile-app-project/hackerthon/venv`
- ✅ Dependencies cơ bản đã cài: boto3, python-dotenv, click, tqdm

## 🔧 CẦN CÀI THÊM: AWS CLI

AWS CLI chưa được cài đặt. Đây là công cụ để tương tác với AWS.

### Cách 1: Cài bằng cURL (Khuyên dùng)

```bash
# Download AWS CLI installer
curl "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o "/tmp/AWSCLIV2.pkg"

# Install
sudo installer -pkg /tmp/AWSCLIV2.pkg -target /

# Verify installation
aws --version
```

### Cách 2: Cài bằng Homebrew (nếu đã có Homebrew)

Nếu bạn có Homebrew:

```bash
brew install awscli
aws --version
```

Nếu chưa có Homebrew, cài Homebrew trước:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

---

## 🔑 SAU KHI CÀI AWS CLI: Configure Credentials

### Bước 1: Lấy AWS Credentials

Bạn cần có:

- **AWS Access Key ID**
- **AWS Secret Access Key**

Cách lấy:

1. Đăng nhập AWS Console: https://console.aws.amazon.com
2. Vào **IAM** → **Users** → chọn user của bạn
3. Tab **Security credentials**
4. Click **Create access key**
5. Chọn **Command Line Interface (CLI)**
6. Copy Access Key ID và Secret Access Key

### Bước 2: Configure AWS CLI

```bash
aws configure
```

Nhập các thông tin:

```
AWS Access Key ID [None]: AKIAIOSFODNN7EXAMPLE
AWS Secret Access Key [None]: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
Default region name [None]: us-east-1
Default output format [None]: json
```

### Bước 3: Kiểm Tra

```bash
# Test AWS connection
aws sts get-caller-identity

# Nếu thành công, bạn sẽ thấy:
# {
#   "UserId": "AIDAIOSFODNN7EXAMPLE",
#   "Account": "123456789012",
#   "Arn": "arn:aws:iam::123456789012:user/your-username"
# }
```

---

## 🚀 CHẠY DEMO SAU KHI CÀI XONG AWS CLI

### Bước 1: Activate Virtual Environment

```bash
cd /Users/vannghia/company-mobile-app-project/hackerthon
source venv/bin/activate
```

Prompt sẽ thay đổi thành: `(venv) ...`

### Bước 2: Set Environment Variables

```bash
export DRIFT_ANALYZER_BUCKET=drift-test-$(date +%s)
export AWS_REGION=us-east-1
export LOG_LEVEL=INFO
```

### Bước 3: Run Test Script

```bash
cd lambda/aws_state_collector
python test_collector.py
```

**Expected Output**:

```
AWS Account: 123456789012
User/Role: arn:aws:iam::123456789012:user/your-user
S3 Bucket: drift-test-1730390400

================================================================================
Testing AWS State Collector
================================================================================

[1/7] Testing EC2 collection...
✓ Collected 3 EC2 instances
  Sample: i-1234567890abcdef0

[2/7] Testing S3 collection...
✓ Collected 15 S3 buckets
  Sample: my-bucket-name

[3/7] Testing RDS collection...
✓ Collected 2 RDS instances
  Sample: my-database

... (các resources khác)

================================================================================
Testing completed!
================================================================================
```

---

## 🎯 Nếu Muốn Test Upload S3 Thật

### Tạo S3 Bucket

```bash
# Tạo bucket mới
aws s3 mb s3://drift-analyzer-demo-$(date +%s)

# Set bucket name
export DRIFT_ANALYZER_BUCKET=drift-analyzer-demo-1730390400
```

### Run Handler để Upload

```bash
cd lambda/aws_state_collector
python handler.py
```

### Verify Files trên S3

```bash
# List files
aws s3 ls s3://$DRIFT_ANALYZER_BUCKET/desired-state/ --recursive

# Download sample file
aws s3 cp \
  s3://$DRIFT_ANALYZER_BUCKET/desired-state/$(date +%Y-%m-%d)/ec2_instances/*.jsonl \
  /tmp/test.jsonl

# View content với jq
cat /tmp/test.jsonl | head -3 | jq .

# Count resources
wc -l /tmp/test.jsonl
```

---

## 📋 Tóm Tắt Commands Để Copy-Paste

### 1. Cài AWS CLI (chọn 1 cách)

**Cách A: cURL**

```bash
curl "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o "/tmp/AWSCLIV2.pkg"
sudo installer -pkg /tmp/AWSCLIV2.pkg -target /
aws --version
```

**Cách B: Homebrew**

```bash
# Nếu chưa có Homebrew
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Cài AWS CLI
brew install awscli
aws --version
```

### 2. Configure AWS

```bash
aws configure
# Nhập: Access Key ID, Secret Key, Region (us-east-1), Format (json)
```

### 3. Test Connection

```bash
aws sts get-caller-identity
```

### 4. Run Demo

```bash
cd /Users/vannghia/company-mobile-app-project/hackerthon
source venv/bin/activate
export DRIFT_ANALYZER_BUCKET=drift-test-$(date +%s)
export AWS_REGION=us-east-1
cd lambda/aws_state_collector
python test_collector.py
```

---

## ❓ Troubleshooting

### "command not found: aws" SAU KHI CÀI

```bash
# Restart terminal hoặc reload shell
exec zsh

# Hoặc check PATH
echo $PATH | grep aws

# AWS CLI thường install tại:
ls -la /usr/local/bin/aws
```

### "Unable to locate credentials"

```bash
# Run lại
aws configure

# Hoặc check credentials file
cat ~/.aws/credentials
```

### Import Error khi chạy Python

```bash
# Make sure venv activated
source venv/bin/activate

# Reinstall packages
pip install boto3 python-dotenv click tqdm
```

---

## 🎉 KẾT QUẢ MONG ĐỢI

Sau khi hoàn thành tất cả:

✅ AWS CLI hoạt động: `aws --version` hiển thị version
✅ AWS credentials configured: `aws sts get-caller-identity` trả về account info
✅ Virtual environment activated: prompt hiển thị `(venv)`
✅ Test script chạy thành công: hiển thị số lượng resources collected

---

## 📚 Files Quan Trọng

| File                                   | Mô Tả              |
| -------------------------------------- | ------------------ |
| `COLLECTOR_READY.md`                   | Quick guide 3 bước |
| `TEST_CHECKLIST.md`                    | Detailed checklist |
| `lambda/aws_state_collector/README.md` | Full documentation |
| `docs/IMPLEMENTATION_SUMMARY.md`       | Technical summary  |

---

## 🚀 Next Steps

Sau khi test thành công:

1. ✅ AWS State Collector đang hoạt động
2. → Tiếp theo: Setup Glue Crawler
3. → Sau đó: Embedding Pipeline
4. → Cuối cùng: Drift Detection với Claude 3.5

**Hãy chạy test collector trước, sau đó chúng ta sẽ tiếp tục!**
