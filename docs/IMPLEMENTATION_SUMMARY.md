# 📝 Tổng Hợp: AWS State Collector với JSONL Format & Auto-Splitting

## ✅ Đã Hoàn Thành

### 1. **Lambda Function: AWS State Collector**

Location: `lambda/aws_state_collector/handler.py`

#### Đặc điểm chính:

- ✅ **Thu thập TẤT CẢ thông tin** từ AWS resources (không bỏ sót field nào)
- ✅ **Format JSONL** (JSON Lines) - mỗi dòng là 1 JSON object
- ✅ **Auto-splitting** files khi vượt quá 50,000 ký tự
- ✅ **7 loại resources** được collect:
  - EC2 Instances (+ attributes, status)
  - S3 Buckets (+ encryption, versioning, policy, ACL, lifecycle, logging, replication, notification, website, CORS, public access block)
  - RDS Instances (+ snapshots, parameters, option groups)
  - VPC Resources (VPCs, subnets, security groups, route tables, NACLs, IGWs, NAT GWs, VPC endpoints)
  - IAM Resources (roles, users, policies + attached policies, inline policies, policy documents)
  - Lambda Functions (+ configuration, policy, tags)
  - Load Balancers (ALB/NLB + attributes, target groups, listeners, tags)

#### Cách hoạt động của Auto-Splitting:

```python
# Threshold
MAX_FILE_SIZE = 50000  # 50k characters per file

# Logic
for resource in resources:
    json_line = json.dumps(resource) + '\n'

    if current_size + len(json_line) > MAX_FILE_SIZE:
        # Upload current batch
        upload_batch(content, f'prefix_part_{batch_number:03d}.jsonl')
        batch_number += 1
        current_size = 0

    current_batch.append(json_line)
    current_size += len(json_line)
```

#### Output Structure:

```
s3://bucket/desired-state/
└── 2025-10-31/
    ├── ec2_instances/
    │   ├── 20251031_120000_part_001.jsonl  (max 50k chars)
    │   └── 20251031_120000_part_002.jsonl  (max 50k chars)
    ├── s3_buckets/
    │   └── 20251031_120000_part_001.jsonl
    ├── rds_instances/
    │   └── 20251031_120000_part_001.jsonl
    ├── vpc_resources/
    │   ├── 20251031_120000_part_001.jsonl
    │   └── 20251031_120000_part_002.jsonl
    ├── iam_resources/
    │   └── 20251031_120000_part_001.jsonl
    ├── lambda_functions/
    │   └── 20251031_120000_part_001.jsonl
    └── load_balancers/
        └── 20251031_120000_part_001.jsonl
```

#### Example JSONL Content:

```jsonl
{"InstanceId":"i-abc123","InstanceType":"t3.medium","State":{"Code":16,"Name":"running"},...,"_metadata":{"resource_type":"ec2_instance","collected_at":"2025-10-31T12:00:00"}}
{"InstanceId":"i-def456","InstanceType":"t3.large","State":{"Code":16,"Name":"running"},...,"_metadata":{"resource_type":"ec2_instance","collected_at":"2025-10-31T12:00:00"}}
```

Mỗi dòng = 1 JSON object hoàn chỉnh, có thể parse độc lập.

---

### 2. **Test Script**

Location: `lambda/aws_state_collector/test_collector.py`

#### Chức năng:

- ✅ Test thu thập từng loại resource
- ✅ Test JSONL splitting logic với dummy data
- ✅ Hiển thị summary (số lượng resources, types, samples)
- ✅ Validation AWS credentials & S3 bucket config

#### Cách chạy:

```bash
cd lambda/aws_state_collector

# Test collection
export DRIFT_ANALYZER_BUCKET=your-bucket
python test_collector.py

# Test splitting logic
python test_collector.py --test-split
```

---

### 3. **Documentation**

Location: `lambda/aws_state_collector/README.md`

#### Nội dung:

- Mô tả chi tiết collector
- Đặc điểm JSONL format & auto-splitting
- Danh sách resources được collect
- Cấu trúc output
- Environment variables
- IAM permissions required
- Local testing guide
- Deployment instructions
- Monitoring & troubleshooting

---

### 4. **Updated Quickstart Guide**

Location: `QUICKSTART.md`

#### Bước 6 mới (chi tiết):

- ✅ Hướng dẫn test AWS State Collector locally
- ✅ Test JSONL splitting
- ✅ Upload và verify files trên S3
- ✅ Phân tích JSONL data với `jq`
- ✅ Tips và best practices

---

## 🎯 Lợi Ích của JSONL Format + Auto-Splitting

### 1. **Performance**

- **Streaming processing**: Đọc từng dòng thay vì load toàn bộ file
- **Memory efficient**: Không cần load tất cả vào RAM
- **Parallel processing**: Mỗi file có thể xử lý độc lập

### 2. **Scalability**

- **No file size limits**: Auto-split khi quá lớn
- **Easy partitioning**: Theo date, resource type, region
- **Glue Crawler friendly**: Tự động infer schema từ JSONL

### 3. **Developer Experience**

- **Simple format**: Mỗi dòng = 1 object
- **jq compatible**: Query/filter dễ dàng với `jq`
- **Line-oriented**: Dễ grep, count, tail, head

### 4. **Data Quality**

- **Complete data**: Lấy TẤT CẢ fields từ AWS API
- **No data loss**: Dict copy toàn bộ response
- **Additional details**: Gọi thêm API cho attributes, policies, tags

---

## 🔧 Cách Sử Dụng

### Test Local (Không upload S3)

```bash
cd lambda/aws_state_collector
python test_collector.py
```

### Run với S3 Upload

```bash
# Tạo bucket
aws s3 mb s3://drift-analyzer-data-dev

# Set env
export DRIFT_ANALYZER_BUCKET=drift-analyzer-data-dev
export AWS_REGION=us-east-1

# Run
python handler.py
```

### Verify Output

```bash
# List files
aws s3 ls s3://drift-analyzer-data-dev/desired-state/$(date +%Y-%m-%d)/ --recursive

# Download sample
aws s3 cp \
  s3://drift-analyzer-data-dev/desired-state/$(date +%Y-%m-%d)/ec2_instances/*.jsonl \
  /tmp/ec2.jsonl

# Parse with jq
cat /tmp/ec2.jsonl | jq '.InstanceId'
cat /tmp/ec2.jsonl | jq 'select(.State.Name == "running") | .InstanceId'

# Count lines (= number of instances)
wc -l /tmp/ec2.jsonl
```

---

## 📊 Ví Dụ Thực Tế

### Scenario: 100 EC2 instances, mỗi instance ~1000 characters

**Tính toán**:

- Total characters: 100 \* 1000 = 100,000
- File limit: 50,000 characters/file
- **Result**: 2 files
  - `20251031_120000_part_001.jsonl` (50 instances, ~50K chars)
  - `20251031_120000_part_002.jsonl` (50 instances, ~50K chars)

**Files created**:

```
s3://bucket/desired-state/2025-10-31/ec2_instances/
├── 20251031_120000_part_001.jsonl  (50 instances)
└── 20251031_120000_part_002.jsonl  (50 instances)
```

---

## 🚀 Next Steps

### Bước tiếp theo để hoàn chỉnh hệ thống:

1. **Glue Crawler Configuration**

   - Tạo Glue Crawler để crawl JSONL files
   - Tự động create/update Glue Data Catalog tables
   - Schedule chạy sau khi Lambda hoàn thành

2. **Athena Queries**

   - Query Glue tables với SQL
   - Filter, aggregate, join resources
   - Export results cho embedding pipeline

3. **Embedding Pipeline Lambda**

   - Đọc từ S3 hoặc Athena query results
   - Transform to chunks
   - Generate Titan embeddings
   - Store in OpenSearch Vector DB

4. **EventBridge Orchestration**

   - Schedule: Trigger Lambda daily
   - Chain: Lambda → Glue Crawler → Embedding Pipeline
   - Error handling & notifications

5. **CI/CD Integration**
   - Webhook trigger trên MR/Push
   - Run Driftctl scan
   - Compare with desired state từ Vector DB
   - Claude 3.5 analysis
   - Comment results trên MR

---

## 📚 Files Summary

| File                                           | Purpose              | Status            |
| ---------------------------------------------- | -------------------- | ----------------- |
| `lambda/aws_state_collector/handler.py`        | Main Lambda function | ✅ Complete       |
| `lambda/aws_state_collector/test_collector.py` | Test script          | ✅ Complete       |
| `lambda/aws_state_collector/README.md`         | Documentation        | ✅ Complete       |
| `QUICKSTART.md`                                | User guide (updated) | ✅ Complete       |
| `.env.example`                                 | Config template      | ✅ Already exists |
| `requirements.txt`                             | Python dependencies  | ✅ Already exists |

---

## ✨ Key Features Implemented

1. ✅ **Complete data collection** - Không bỏ sót field nào
2. ✅ **JSONL format** - Line-oriented, streaming-friendly
3. ✅ **Auto-splitting** - Files không bao giờ quá 50k chars
4. ✅ **7 resource types** - EC2, S3, RDS, VPC, IAM, Lambda, ELB
5. ✅ **Additional API calls** - Attributes, policies, tags, configurations
6. ✅ **Metadata enrichment** - `_metadata` field với resource_type và timestamp
7. ✅ **Error handling** - Continue on error, log warnings
8. ✅ **Test suite** - Comprehensive testing script
9. ✅ **Documentation** - README với examples và troubleshooting
10. ✅ **Quickstart guide** - Step-by-step với expected outputs

---

## 🎉 Ready to Use!

Bạn có thể bắt đầu test ngay bây giờ:

```bash
cd lambda/aws_state_collector
export DRIFT_ANALYZER_BUCKET=your-bucket-name
python test_collector.py
```

Hoặc đọc hướng dẫn chi tiết trong:

- `lambda/aws_state_collector/README.md`
- `QUICKSTART.md` (Bước 6)
