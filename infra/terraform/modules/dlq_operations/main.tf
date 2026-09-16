resource "aws_sqs_queue" "dlq" {
  name                      = "p09-${var.environment}-operational-dlq"
  message_retention_seconds = var.dlq_retention_seconds
  kms_master_key_id         = var.queue_kms_key_arn
  tags                      = var.tags
}

resource "aws_sqs_queue" "source" {
  name                       = "p09-${var.environment}-operational-source"
  visibility_timeout_seconds = var.visibility_timeout_seconds
  message_retention_seconds  = var.source_retention_seconds
  kms_master_key_id          = var.queue_kms_key_arn
  tags                       = var.tags

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = var.max_receive_count
  })
}

resource "aws_sqs_queue_redrive_allow_policy" "dlq" {
  queue_url = aws_sqs_queue.dlq.id
  redrive_allow_policy = jsonencode({
    redrivePermission = "byQueue"
    sourceQueueArns   = [aws_sqs_queue.source.arn]
  })
}

resource "aws_sns_topic" "dlq_alerts" {
  name              = "p09-${var.environment}-dlq-alerts"
  kms_master_key_id = var.queue_kms_key_arn
  tags              = var.tags
}

resource "aws_cloudwatch_metric_alarm" "dlq_visible" {
  alarm_name          = "p09-${var.environment}-dlq-visible"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "ApproximateNumberOfMessagesVisible"
  namespace           = "AWS/SQS"
  period              = 60
  statistic           = "Maximum"
  threshold           = var.dlq_alarm_threshold
  treat_missing_data  = "notBreaching"
  dimensions          = { QueueName = aws_sqs_queue.dlq.name }
  alarm_actions       = [aws_sns_topic.dlq_alerts.arn]
}

resource "aws_dynamodb_table" "audit" {
  name                        = "p09-${var.environment}-dlq-audit"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "message_id"
  deletion_protection_enabled = true
  tags                        = var.tags

  attribute {
    name = "message_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled     = true
    kms_key_arn = var.queue_kms_key_arn
  }
}
