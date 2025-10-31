# EventBridge Rule - Daily state collection
resource "aws_cloudwatch_event_rule" "daily_state_collection" {
  name                = "${var.project_name}-daily-state-collection"
  description         = "Trigger AWS state collection daily"
  schedule_expression = var.schedule_expression
}

# EventBridge Target - State Collector Lambda
resource "aws_cloudwatch_event_target" "state_collector_lambda" {
  rule      = aws_cloudwatch_event_rule.daily_state_collection.name
  target_id = "StateCollectorLambda"
  arn       = aws_lambda_function.state_collector.arn
}

# Lambda permission for EventBridge
resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.state_collector.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.daily_state_collection.arn
}

# EventBridge Rule - Trigger Glue Crawler after Lambda success
resource "aws_cloudwatch_event_rule" "trigger_crawler" {
  name        = "${var.project_name}-trigger-crawler"
  description = "Trigger Glue Crawler after state collection"
  
  event_pattern = jsonencode({
    source      = ["aws.lambda"]
    detail-type = ["Lambda Function Invocation Result - Success"]
    detail = {
      requestContext = {
        functionArn = [aws_lambda_function.state_collector.arn]
      }
    }
  })
}

# IAM role for EventBridge to invoke Glue Crawler
resource "aws_iam_role" "eventbridge_glue" {
  name = "${var.project_name}-eventbridge-glue"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "events.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role_policy" "eventbridge_glue" {
  name = "${var.project_name}-eventbridge-glue-policy"
  role = aws_iam_role.eventbridge_glue.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "glue:StartCrawler"
      ]
      Resource = [
        "arn:aws:glue:${var.aws_region}:${var.aws_account_id}:crawler/${var.glue_crawler_name}"
      ]
    }]
  })
}

# EventBridge Target - Glue Crawler
resource "aws_cloudwatch_event_target" "glue_crawler" {
  rule      = aws_cloudwatch_event_rule.trigger_crawler.name
  target_id = "GlueCrawlerTarget"
  arn       = "arn:aws:glue:${var.aws_region}:${var.aws_account_id}:crawler/${aws_glue_crawler.drift_analyzer.name}"
  role_arn  = aws_iam_role.eventbridge_glue.arn
}
