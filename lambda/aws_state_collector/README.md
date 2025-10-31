# AWS State Collector Lambda

## Mô tả

Lambda function thu thập **TẤT CẢ** thông tin từ AWS infrastructure và lưu vào S3 dạng JSONL (JSON Lines).

## Đặc điểm chính

### 1. Thu thập toàn bộ thông tin

- **KHÔNG bỏ sót field nào** từ AWS API response
- Sử dụng `dict(resource)` để lấy toàn bộ data structure
- Gọi thêm các API bổ sung để lấy chi tiết (attributes, policies, tags, configurations)

### 2. Format JSONL với auto-splitting

- Lưu dạng **JSONL** (mỗi dòng là 1 JSON object)
- **Tự động split files** khi vượt quá 50,000 ký tự
- File naming: `prefix_part_001.jsonl`, `prefix_part_002.jsonl`, ...

### 3. Resources được thu thập

#### EC2 Instances

- Toàn bộ instance data từ `describe_instances()`
- Instance attributes: userData, sourceDestCheck
- Instance status (system & instance checks)

#### S3 Buckets

- Bucket metadata
- Location, Encryption, Versioning
- Policy, ACL, Tags
- Lifecycle, Logging, Replication
- Notification, Website, CORS
- Public Access Block configuration

#### RDS Instances

- Toàn bộ DB instance data
- DB snapshots
- Parameter groups & parameters
- Option groups

#### VPC Resources

- VPCs, Subnets, Security Groups
- Route Tables, Network ACLs
- Internet Gateways, NAT Gateways
- VPC Endpoints

#### IAM Resources

- Roles (với attached & inline policies)
- Users (với policies & groups)
- Customer managed policies (với policy documents)

#### Lambda Functions

- Function configuration
- Function policy
- Tags

#### Load Balancers (ALB/NLB)

- Load balancer details
- Attributes, Target Groups
- Listeners
- Tags

## Cấu trúc output

### File organization

```
s3://drift-analyzer-data/
└── desired-state/
    └── 2025-10-31/
        ├── ec2_instances/
        │   ├── 20251031_120000_part_001.jsonl
        │   └── 20251031_120000_part_002.jsonl
        ├── s3_buckets/
        │   └── 20251031_120000_part_001.jsonl
        ├── rds_instances/
        │   └── 20251031_120000_part_001.jsonl
        ├── vpc_resources/
        │   └── 20251031_120000_part_001.jsonl
        ├── iam_resources/
        │   └── 20251031_120000_part_001.jsonl
        ├── lambda_functions/
        │   └── 20251031_120000_part_001.jsonl
        └── load_balancers/
            └── 20251031_120000_part_001.jsonl
```

### JSONL format example

```jsonl
{"InstanceId": "i-1234567890abcdef0", "InstanceType": "t3.medium", ...other fields..., "_metadata": {"resource_type": "ec2_instance", "collected_at": "2025-10-31T12:00:00"}}
{"InstanceId": "i-0987654321fedcba0", "InstanceType": "t3.large", ...other fields..., "_metadata": {"resource_type": "ec2_instance", "collected_at": "2025-10-31T12:00:00"}}
```

Mỗi dòng là một JSON object hoàn chỉnh, dễ dàng parse và stream processing.

## Environment Variables

```bash
DRIFT_ANALYZER_BUCKET=drift-analyzer-data  # S3 bucket name
AWS_REGION=us-east-1                       # AWS region
LOG_LEVEL=INFO                             # Logging level
```

## IAM Permissions Required

Lambda function cần các permissions sau:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:Describe*",
        "s3:ListAllMyBuckets",
        "s3:GetBucket*",
        "s3:GetPublicAccessBlock",
        "rds:Describe*",
        "iam:List*",
        "iam:Get*",
        "lambda:List*",
        "lambda:Get*",
        "elasticloadbalancing:Describe*"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:PutObjectAcl"],
      "Resource": "arn:aws:s3:::drift-analyzer-data/*"
    }
  ]
}
```

## Local Testing

### Prerequisites

```bash
# Install dependencies
pip install -r requirements.txt

# Configure AWS credentials
aws configure

# Set environment variables
export DRIFT_ANALYZER_BUCKET=your-bucket-name
export AWS_REGION=us-east-1
```

### Run locally

```bash
cd lambda/aws_state_collector
python handler.py
```

Kết quả sẽ được lưu vào S3 bucket được config.

## Deployment

### Package Lambda

```bash
cd lambda/aws_state_collector
zip -r deployment.zip . -x "*.pyc" -x "__pycache__/*"
```

### Deploy via AWS CLI

```bash
aws lambda update-function-code \
  --function-name aws-state-collector \
  --zip-file fileb://deployment.zip
```

## Monitoring

### CloudWatch Logs

Check logs group: `/aws/lambda/aws-state-collector`

### Metrics to watch

- Duration: Nên < 5 phút (tùy số lượng resources)
- Memory: Recommend 512MB - 1024MB
- Errors: Check CloudWatch Logs nếu có lỗi

## Troubleshooting

### "Access Denied" errors

- Kiểm tra IAM role permissions
- Đảm bảo Lambda có quyền đọc AWS resources

### "Timeout" errors

- Tăng Lambda timeout (max 15 phút)
- Hoặc split thành nhiều Lambda functions cho từng resource type

### Files quá lớn

- Threshold hiện tại: 50k characters/file
- Có thể điều chỉnh biến `MAX_FILE_SIZE` trong code

## Performance Tips

1. **Parallel execution**: Deploy nhiều instances cho account lớn
2. **Regional deployment**: Deploy Lambda ở mỗi region cần collect
3. **Scheduled triggers**: Chạy vào off-peak hours
4. **Error handling**: Tất cả errors được log nhưng không stop execution
