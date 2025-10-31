output "drift_bucket_name" {
  description = "S3 bucket name for drift data"
  value       = aws_s3_bucket.drift_data.id
}

output "drift_bucket_arn" {
  description = "S3 bucket ARN"
  value       = aws_s3_bucket.drift_data.arn
}

output "glue_database_name" {
  description = "Glue database name"
  value       = aws_glue_catalog_database.drift_analyzer.name
}

output "glue_crawler_name" {
  description = "Glue crawler name"
  value       = aws_glue_crawler.drift_analyzer.name
}

output "state_collector_lambda_arn" {
  description = "State collector Lambda ARN"
  value       = aws_lambda_function.state_collector.arn
}

output "state_collector_lambda_name" {
  description = "State collector Lambda function name"
  value       = aws_lambda_function.state_collector.function_name
}

output "eventbridge_rule_arn" {
  description = "EventBridge rule ARN"
  value       = aws_cloudwatch_event_rule.daily_state_collection.arn
}
