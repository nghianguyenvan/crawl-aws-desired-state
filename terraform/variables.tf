variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "aws_account_id" {
  description = "AWS Account ID"
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project name"
  type        = string
  default     = "drift-analyzer"
}

variable "drift_bucket_name" {
  description = "S3 bucket name for drift analysis data"
  type        = string
  default     = ""
}

variable "glue_database_name" {
  description = "Glue database name"
  type        = string
  default     = "drift_analyzer_db"
}

variable "glue_crawler_name" {
  description = "Glue crawler name"
  type        = string
  default     = "drift-analyzer-crawler"
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 300
}

variable "lambda_memory_size" {
  description = "Lambda function memory size in MB"
  type        = number
  default     = 512
}

variable "schedule_expression" {
  description = "EventBridge schedule expression for state collection"
  type        = string
  default     = "cron(0 1 * * ? *)"  # Daily at 1 AM UTC
}

variable "tags" {
  description = "Additional tags"
  type        = map(string)
  default     = {}
}
