# Lambda IAM Role
resource "aws_iam_role" "lambda_state_collector" {
  name = "${var.project_name}-lambda-state-collector"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

# CloudWatch Logs policy
resource "aws_iam_role_policy_attachment" "lambda_basic_execution" {
  role       = aws_iam_role.lambda_state_collector.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Custom policy for AWS resource read access
resource "aws_iam_role_policy" "lambda_aws_read" {
  name = "${var.project_name}-lambda-aws-read"
  role = aws_iam_role.lambda_state_collector.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "ec2:Describe*",
          "s3:List*",
          "s3:Get*",
          "rds:Describe*",
          "iam:List*",
          "iam:Get*",
          "vpc:Describe*"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject",
          "s3:GetObject"
        ]
        Resource = [
          "${aws_s3_bucket.drift_data.arn}/*"
        ]
      }
    ]
  })
}

# Lambda function - State Collector
resource "aws_lambda_function" "state_collector" {
  filename         = data.archive_file.state_collector.output_path
  function_name    = "${var.project_name}-state-collector"
  role            = aws_iam_role.lambda_state_collector.arn
  handler         = "handler.lambda_handler"
  source_code_hash = data.archive_file.state_collector.output_base64sha256
  runtime         = "python3.11"
  timeout         = var.lambda_timeout
  memory_size     = var.lambda_memory_size
  
  environment {
    variables = {
      DRIFT_ANALYZER_BUCKET = aws_s3_bucket.drift_data.id
      AWS_REGION           = var.aws_region
      LOG_LEVEL            = "INFO"
    }
  }
}

# Package Lambda code
data "archive_file" "state_collector" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda/aws_state_collector"
  output_path = "${path.module}/lambda_state_collector.zip"
}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "state_collector" {
  name              = "/aws/lambda/${aws_lambda_function.state_collector.function_name}"
  retention_in_days = 7
}
