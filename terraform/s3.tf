# S3 Bucket for drift analysis data
resource "aws_s3_bucket" "drift_data" {
  bucket = local.drift_bucket_name
}

resource "aws_s3_bucket_versioning" "drift_data" {
  bucket = aws_s3_bucket.drift_data.id
  
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "drift_data" {
  bucket = aws_s3_bucket.drift_data.id
  
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "drift_data" {
  bucket = aws_s3_bucket.drift_data.id
  
  rule {
    id     = "transition-old-data"
    status = "Enabled"
    
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }
    
    transition {
      days          = 90
      storage_class = "GLACIER"
    }
    
    expiration {
      days = 365
    }
  }
}

# S3 Bucket for Athena results
resource "aws_s3_bucket" "athena_results" {
  bucket = "${local.drift_bucket_name}-athena-results"
}

resource "aws_s3_bucket_lifecycle_configuration" "athena_results" {
  bucket = aws_s3_bucket.athena_results.id
  
  rule {
    id     = "cleanup-old-results"
    status = "Enabled"
    
    expiration {
      days = 7
    }
  }
}

locals {
  drift_bucket_name = var.drift_bucket_name != "" ? var.drift_bucket_name : "${var.project_name}-${var.environment}-${data.aws_caller_identity.current.account_id}"
}
