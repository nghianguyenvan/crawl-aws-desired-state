# ✅ Checklist: Test AWS State Collector

## Chuẩn Bị

- [ ] Virtual environment đã activate (`source venv/bin/activate`)
- [ ] AWS credentials đã configure (`aws sts get-caller-identity` thành công)
- [ ] Dependencies đã cài (`pip install -r requirements.txt`)

---

## Test Steps

### 1. Navigate to Directory

```bash
cd /Users/vannghia/company-mobile-app-project/hackerthon/lambda/aws_state_collector
```

- [ ] Đã vào đúng directory

### 2. Set Environment Variables

```bash
export DRIFT_ANALYZER_BUCKET=drift-analyzer-test-$(date +%s)
export AWS_REGION=us-east-1
export LOG_LEVEL=INFO
```

- [ ] Đã set environment variables
- [ ] Check: `echo $DRIFT_ANALYZER_BUCKET` hiển thị bucket name

### 3. Run Test Script

```bash
python test_collector.py
```

**Expected**:

- [ ] Thấy "AWS Account: ..." và "User/Role: ..."
- [ ] Thấy "Testing AWS State Collector" header
- [ ] Thấy [1/7] đến [7/7] với ✓ hoặc ✗
- [ ] Thấy "Testing completed!" ở cuối

### 4. Check Results

Xem những gì đã collect:

```bash
# Nếu test thành công, bạn sẽ thấy summary:
# ✓ Collected X EC2 instances
# ✓ Collected X S3 buckets
# ✓ Collected X RDS instances
# ... etc
```

- [ ] EC2 instances: Số lượng hiển thị (có thể 0 nếu không có)
- [ ] S3 buckets: Số lượng hiển thị (thường > 0)
- [ ] Các resource types khác có số lượng hợp lý

### 5. (Optional) Test JSONL Splitting

```bash
python test_collector.py --test-split
```

- [ ] Thấy "Created X JSONL files" với X >= 2
- [ ] Thấy "Expected files: ~2 (50K limit per file)"

---

## Nếu Có Upload S3 Thật

### 6. Create S3 Bucket (nếu chưa có)

```bash
aws s3 mb s3://drift-analyzer-data-dev
```

- [ ] Bucket created hoặc already exists

### 7. Set Bucket & Run

```bash
export DRIFT_ANALYZER_BUCKET=drift-analyzer-data-dev
python handler.py
```

**Expected output**:

```json
{
  "statusCode": 200,
  "body": {
    "timestamp": "20251031_120000",
    "date": "2025-10-31",
    "resources_collected": {
      "ec2_instances": {"count": 3, "files": 1},
      "s3_buckets": {"count": 15, "files": 1},
      ...
    }
  }
}
```

- [ ] statusCode = 200
- [ ] resources_collected hiển thị count và files

### 8. Verify S3 Files

```bash
# List files
aws s3 ls s3://drift-analyzer-data-dev/desired-state/$(date +%Y-%m-%d)/ --recursive

# Download sample
aws s3 cp \
  s3://drift-analyzer-data-dev/desired-state/$(date +%Y-%m-%d)/ec2_instances/*.jsonl \
  /tmp/test.jsonl

# View content (mỗi dòng = 1 JSON)
head -3 /tmp/test.jsonl | jq .
```

- [ ] Thấy files trong S3 với pattern `*_part_001.jsonl`
- [ ] Download thành công
- [ ] `jq .` parse được JSON

### 9. Analyze JSONL Data

```bash
# Count resources
wc -l /tmp/test.jsonl

# Extract specific fields
cat /tmp/test.jsonl | jq -r '.InstanceId'
cat /tmp/test.jsonl | jq -r '._metadata.resource_type'

# Filter running instances
cat /tmp/test.jsonl | jq 'select(.State.Name == "running") | .InstanceId'
```

- [ ] Count matches expected
- [ ] Fields extract correctly
- [ ] Filter works

---

## Troubleshooting

### "Access Denied" errors

```bash
# Check AWS identity
aws sts get-caller-identity

# Check IAM permissions
aws iam get-user
```

### "Bucket does not exist" errors

```bash
# List buckets
aws s3 ls

# Create bucket
aws s3 mb s3://your-bucket-name
```

### Import errors

```bash
# Check boto3
python -c "import boto3; print(boto3.__version__)"

# Reinstall if needed
pip install --upgrade boto3
```

---

## ✅ Success Criteria

Tất cả điều sau đây phải đúng:

- ✅ Test script chạy không lỗi
- ✅ Hiển thị số lượng resources cho mỗi type
- ✅ Files JSONL được tạo với đúng format (mỗi dòng = 1 JSON)
- ✅ Auto-splitting hoạt động (files không quá 50k chars)
- ✅ Metadata có `_metadata.resource_type` và `collected_at`

---

## 📝 Notes

- **Test script không upload S3**: Chỉ collect data và show summary
- **Handler upload S3**: Cần bucket thật và credentials có quyền write
- **JSONL format**: Streaming-friendly, dễ parse với `jq`
- **Auto-splitting**: Transparent, không cần config gì thêm

---

## 🎉 Done!

Khi tất cả checklist ✅, bạn đã:

1. ✅ Thu thập được TẤT CẢ AWS resources
2. ✅ Lưu dạng JSONL với auto-splitting
3. ✅ Verify data quality và format

**Next**: Glue Crawler để catalog JSONL files → Athena queries → Embedding pipeline!

---

**Questions?** Check:

- `lambda/aws_state_collector/README.md`
- `docs/IMPLEMENTATION_SUMMARY.md`
- `QUICKSTART.md` (Bước 6)
