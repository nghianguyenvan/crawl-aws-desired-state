# 🚀 Quick Start Guide - Chạy Dự Án Lần Đầu

Hướng dẫn này giúp bạn chạy dự án **LLM-Based IaC Drift Analyzer** từng bước một.

**⚠️ Lưu ý**: Đảm bảo bạn đã hoàn thành [SETUP.md](./SETUP.md) trước khi bắt đầu!

---

## 📋 Checklist Trước Khi Bắt Đầu

- [ ] Python 3.11+ đã cài đặt
- [ ] AWS CLI configured với credentials hợp lệ
- [ ] Terraform đã cài đặt
- [ ] Virtual environment đã tạo và activate
- [ ] Dependencies đã cài đặt (`pip install -r requirements.txt`)
- [ ] File `.env` đã được tạo từ `.env.example`

---

## Bước 1: Kích Hoạt Virtual Environment

```bash
cd /Users/vannghia/company-mobile-app-project/hackerthon

# Kích hoạt virtual environment
source venv/bin/activate

# Prompt sẽ hiển thị (venv) ở đầu
```

---

## Bước 2: Kiểm Tra Môi Trường

Chạy script test để đảm bảo mọi thứ đã sẵn sàng:

```bash
python scripts/test_environment.py
```

**Expected output**:

```
✅ All checks passed! (8/8)
```

Nếu có lỗi, xem lại [SETUP.md](./SETUP.md) phần "Xử lý lỗi thường gặp".

---

## Bước 3: Test AWS Connection

Kiểm tra kết nối với AWS services:

```bash
python scripts/test_aws_connection.py
```

**Expected output**:

```
✅ All tests passed! (6/6)
```

**Nếu gặp lỗi Bedrock Access**:

- Vào AWS Console: https://console.aws.amazon.com/bedrock/
- Click **Get started**
- Enable model access cho:
  - ✓ Claude 3.5 Sonnet
  - ✓ Titan Embeddings

---

## Bước 4: Tạo Sample Terraform Files (Demo)

Tạo một số file Terraform mẫu để test parser:

```bash
mkdir -p sample_terraform
```

Tạo file `sample_terraform/main.tf`:

```bash
cat > sample_terraform/main.tf << 'EOF'
# Sample Terraform configuration for testing

provider "aws" {
  region = "us-east-1"
}

resource "aws_s3_bucket" "example" {
  bucket = "my-tf-test-bucket-12345"

  tags = {
    Name        = "My bucket"
    Environment = "Dev"
  }
}

resource "aws_s3_bucket_versioning" "example" {
  bucket = aws_s3_bucket.example.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_instance" "web" {
  ami           = "ami-0c55b159cbfafe1f0"
  instance_type = "t2.micro"

  tags = {
    Name = "HelloWorld"
  }
}
EOF
```

---

## Bước 5: Test Terraform Parser

Parse Terraform files và tạo JSON chunks:

```bash
python scripts/terraform_parser.py sample_terraform -o iac_output.json
```

**Expected output**:

```
🔍 Scanning Terraform directory: sample_terraform
📁 Found 1 Terraform files
  Parsing: main.tf ✓ (3 resources)

📦 Total resources extracted: 3
✅ Saved 3 chunks to: iac_output.json
```

Xem kết quả:

```bash
cat iac_output.json | head -50
```

---

## Bước 6: Test AWS State Collector (Local)

**Mục đích**: Test thu thập AWS resources và chuyển sang JSONL format với auto-splitting.

### 6.1: Test thu thập resources

```bash
cd lambda/aws_state_collector

# Set environment variables
export DRIFT_ANALYZER_BUCKET=drift-analyzer-test-$(date +%s)
export AWS_REGION=us-east-1
export LOG_LEVEL=INFO

# Run test script
python test_collector.py
```

**Expected output**:

```
AWS Account: 123456789012
User/Role: arn:aws:iam::123456789012:user/your-user
S3 Bucket: drift-analyzer-test-1234567890

================================================================================
Testing AWS State Collector
================================================================================

[1/7] Testing EC2 collection...
✓ Collected 3 EC2 instances
  Sample: i-1234567890abcdef0

[2/7] Testing S3 collection...
✓ Collected 15 S3 buckets
  Sample: my-application-bucket

[3/7] Testing RDS collection...
✓ Collected 2 RDS instances
  Sample: production-db

[4/7] Testing VPC collection...
✓ Collected 42 VPC resources
  Types: {'vpc': 2, 'subnet': 8, 'security_group': 15, 'route_table': 4, ...}

[5/7] Testing IAM collection...
✓ Collected 28 IAM resources
  Types: {'iam_role': 12, 'iam_user': 8, 'iam_policy': 8}

[6/7] Testing Lambda collection...
✓ Collected 5 Lambda functions
  Sample: my-lambda-function

[7/7] Testing Load Balancer collection...
✓ Collected 1 Load Balancers
  Sample: my-application-alb

================================================================================
Testing completed!
================================================================================
```

### 6.2: Test JSONL splitting logic

Test xem auto-splitting có hoạt động khi vượt 50k characters:

```bash
python test_collector.py --test-split
```

**Expected output**:

```
[JSONL Split Test]
Creating large dummy data to test splitting...
✓ Created 2 JSONL files
  Total resources: 100
  Approx size per resource: 1KB
  Expected files: ~2 (50K limit per file)
```

### 6.3: Kiểm tra format JSONL trong S3

Nếu bạn đã có S3 bucket thật và muốn upload:

```bash
# Tạo bucket (nếu chưa có)
aws s3 mb s3://drift-analyzer-data-dev

# Set bucket name
export DRIFT_ANALYZER_BUCKET=drift-analyzer-data-dev

# Run handler để upload thật
python handler.py
```

Kiểm tra files đã upload:

```bash
# List files
aws s3 ls s3://drift-analyzer-data-dev/desired-state/ --recursive

# Download một file JSONL sample
aws s3 cp \
  s3://drift-analyzer-data-dev/desired-state/2025-10-31/ec2_instances/20251031_120000_part_001.jsonl \
  /tmp/sample.jsonl

# Xem nội dung (mỗi dòng là 1 JSON object)
cat /tmp/sample.jsonl | head -3 | jq .
```

**Example JSONL output**:

```json
{"InstanceId":"i-1234567890abcdef0","InstanceType":"t3.medium","State":{"Code":16,"Name":"running"},"LaunchTime":"2025-10-15T10:30:00","Tags":[{"Key":"Environment","Value":"production"}],"_metadata":{"resource_type":"ec2_instance","collected_at":"2025-10-31T12:00:00"}}
{"InstanceId":"i-0987654321fedcba0","InstanceType":"t3.large","State":{"Code":16,"Name":"running"},"LaunchTime":"2025-10-20T14:20:00","Tags":[{"Key":"Environment","Value":"staging"}],"_metadata":{"resource_type":"ec2_instance","collected_at":"2025-10-31T12:00:00"}}
```

### 6.4: Phân tích data đã collect

Đếm số lượng resources theo type:

```bash
# Count EC2 instances
aws s3 cp s3://drift-analyzer-data-dev/desired-state/2025-10-31/ec2_instances/20251031_120000_part_001.jsonl - | wc -l

# Xem các instance IDs
aws s3 cp s3://drift-analyzer-data-dev/desired-state/2025-10-31/ec2_instances/20251031_120000_part_001.jsonl - | jq -r '.InstanceId'

# Xem S3 bucket names
aws s3 cp s3://drift-analyzer-data-dev/desired-state/2025-10-31/s3_buckets/20251031_120000_part_001.jsonl - | jq -r '.BucketName'
```

**💡 Tips**:

- JSONL format rất hiệu quả cho streaming processing
- Mỗi file tối đa 50k characters → dễ load vào memory
- Có thể dùng `jq` để query/filter JSONL files
- Glue Crawler sẽ tự động infer schema từ JSONL files

---

## Bước 7: Deploy Infrastructure với Terraform (Optional)

**⚠️ Cảnh báo**: Bước này sẽ tạo AWS resources thực và có thể phát sinh chi phí!

### 7.1: Cấu hình Terraform variables

```bash
cd terraform

# Copy variables template
cp terraform.tfvars.example terraform.tfvars

# Edit với thông tin của bạn
nano terraform.tfvars
```

Nội dung file `terraform.tfvars`:

```hcl
aws_region     = "us-east-1"
aws_account_id = "123456789012"  # Lấy từ: aws sts get-caller-identity
environment    = "dev"
project_name   = "drift-analyzer"
```

### 7.2: Initialize Terraform

```bash
terraform init
```

### 7.3: Review plan

```bash
terraform plan
```

Xem kỹ resources sẽ được tạo:

- S3 buckets
- Lambda functions
- Glue Crawler
- EventBridge rules
- IAM roles

### 7.4: Apply (tạo resources)

```bash
terraform apply
```

Nhập `yes` khi được hỏi.

**Thời gian**: ~5-10 phút.

---

## Bước 8: Test End-to-End Workflow

### 8.1: Manual trigger Lambda State Collector

```bash
aws lambda invoke \
  --function-name drift-analyzer-state-collector \
  --payload '{}' \
  response.json

cat response.json
```

### 8.2: Kiểm tra S3 bucket

```bash
# List objects trong S3
aws s3 ls s3://drift-analyzer-data-YOUR-ACCOUNT-ID/desired-state/ --recursive

# Download một file để xem
aws s3 cp s3://drift-analyzer-data-YOUR-ACCOUNT-ID/desired-state/2025-01-31/ec2_instances/20250131_120000.json .
cat 20250131_120000.json | jq .
```

### 8.3: Trigger Glue Crawler

```bash
aws glue start-crawler --name drift-analyzer-crawler
```

Đợi ~2-5 phút, sau đó kiểm tra:

```bash
# Check crawler status
aws glue get-crawler --name drift-analyzer-crawler

# List tables trong Glue Data Catalog
aws glue get-tables --database-name drift_analyzer_db
```

### 8.4: Query với Athena

Vào AWS Console → Athena → Query editor:

```sql
SELECT
    instance_id,
    instance_type,
    state,
    tags
FROM drift_analyzer_db.ec2_instances
LIMIT 10;
```

---

## Bước 9: Clean Up (Xóa Resources)

**Quan trọng**: Để tránh phát sinh chi phí, xóa resources sau khi test xong.

```bash
cd terraform

# Destroy all resources
terraform destroy
```

Nhập `yes` khi được hỏi.

**Lưu ý**: S3 buckets có data sẽ không bị xóa tự động. Xóa thủ công:

```bash
# Empty bucket trước
aws s3 rm s3://drift-analyzer-data-YOUR-ACCOUNT-ID --recursive

# Xóa bucket
aws s3 rb s3://drift-analyzer-data-YOUR-ACCOUNT-ID
```

---

## 🎯 Demo Scenarios

### Demo 1: Phát hiện Drift Đơn Giản

1. **Deploy infrastructure bằng Terraform**:

   ```bash
   cd sample_terraform
   terraform init
   terraform apply
   ```

2. **Thay đổi thủ công trong AWS Console**:

   - Vào EC2 → chọn instance
   - Thêm tag mới: `ManualChange = true`

3. **Chạy drift detection**:

   ```bash
   driftctl scan --from tfstate://terraform.tfstate
   ```

4. **Kết quả**: Sẽ hiển thị tag mới không có trong Terraform state.

### Demo 2: End-to-End với LLM Analysis

1. Collect AWS state → S3
2. Glue Crawler → Data Catalog
3. Parse IaC configs → Embeddings
4. Run drift detection
5. Query vector DB cho context
6. Send to Claude 3.5 → Natural language report

---

## 📊 Monitoring và Logs

### CloudWatch Logs

```bash
# Lambda State Collector logs
aws logs tail /aws/lambda/drift-analyzer-state-collector --follow

# Glue Crawler logs
aws logs tail /aws-glue/crawlers --follow
```

### EventBridge Rules

```bash
# List rules
aws events list-rules --name-prefix drift-analyzer

# Check rule targets
aws events list-targets-by-rule --rule drift-analyzer-daily-state-collection
```

---

## 🐛 Troubleshooting

### Issue 1: Lambda timeout

**Solution**: Tăng timeout trong Terraform:

```hcl
resource "aws_lambda_function" "state_collector" {
  timeout = 900  # 15 minutes
}
```

### Issue 2: Glue Crawler không tìm thấy data

**Solution**: Kiểm tra S3 path và permissions:

```bash
# Verify data exists
aws s3 ls s3://YOUR-BUCKET/desired-state/

# Check Glue Crawler IAM role permissions
aws iam get-role-policy --role-name drift-analyzer-glue-crawler-role --policy-name s3-access
```

### Issue 3: Bedrock API errors

**Solution**: Enable model access trong AWS Console:

- Console → Bedrock → Model access
- Request access cho Claude và Titan models
- Đợi ~5 phút để approve

---

## 🎉 Next Steps

Sau khi hoàn thành quick start, bạn có thể:

1. **Customize parsers**: Thêm support cho CloudFormation, Pulumi
2. **Enhance LLM prompts**: Improve drift analysis quality
3. **Build web UI**: Visualization cho drift reports
4. **CI/CD integration**: GitHub Actions / GitLab CI
5. **Multi-account support**: Scan nhiều AWS accounts

---

## 📚 Tài Liệu Tham Khảo

- [Architecture Overview](./docs/architecture-overview.md)
- [Glue Crawler Implementation](./docs/glue-crawler-implementation.md)
- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [Terraform Documentation](https://www.terraform.io/docs)
- [Driftctl Documentation](https://docs.driftctl.com/)

---

## ✅ Success Checklist

Đảm bảo bạn đã:

- [ ] Test environment scripts chạy thành công
- [ ] AWS connection tests pass
- [ ] Terraform parser tạo được JSON chunks
- [ ] Lambda state collector chạy local OK
- [ ] (Optional) Deploy infrastructure với Terraform
- [ ] (Optional) Test end-to-end workflow
- [ ] Clean up resources sau khi demo

**Chúc mừng! Bạn đã sẵn sàng cho VPBank Hackathon 2025! 🏆**
