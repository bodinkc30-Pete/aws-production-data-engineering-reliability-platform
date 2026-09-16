resource "aws_sqs_queue" "consumer_dlq" {
  name                      = "p09-${var.environment}-ingestion-consumer-dlq"
  message_retention_seconds = var.dlq_retention_seconds
  kms_master_key_id         = var.queue_kms_key_arn
}

resource "aws_sqs_queue" "processing" {
  name                       = "p09-${var.environment}-ingestion"
  visibility_timeout_seconds = var.visibility_timeout_seconds
  message_retention_seconds  = var.main_retention_seconds
  kms_master_key_id          = var.queue_kms_key_arn

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.consumer_dlq.arn
    maxReceiveCount     = var.max_receive_count
  })
}

resource "aws_sqs_queue_redrive_allow_policy" "consumer_dlq" {
  queue_url = aws_sqs_queue.consumer_dlq.id
  redrive_allow_policy = jsonencode({
    redrivePermission = "byQueue"
    sourceQueueArns   = [aws_sqs_queue.processing.arn]
  })
}

resource "aws_sqs_queue" "eventbridge_dlq" {
  name                      = "p09-${var.environment}-eventbridge-delivery-dlq"
  message_retention_seconds = var.dlq_retention_seconds
  kms_master_key_id         = var.queue_kms_key_arn
}

resource "aws_s3_bucket_notification" "eventbridge" {
  bucket      = var.bucket_name
  eventbridge = true
}

resource "aws_cloudwatch_event_rule" "s3_object_created" {
  name        = "p09-${var.environment}-s3-object-created"
  description = "Route new raw-zone S3 objects to the ingestion queue."

  event_pattern = jsonencode({
    source        = ["aws.s3"]
    "detail-type" = ["Object Created"]
    detail = {
      bucket = { name = [var.bucket_name] }
      object = { key = [{ prefix = var.raw_prefix }] }
    }
  })
}

resource "aws_cloudwatch_event_target" "processing_queue" {
  rule      = aws_cloudwatch_event_rule.s3_object_created.name
  target_id = "processing-queue"
  arn       = aws_sqs_queue.processing.arn

  retry_policy {
    maximum_event_age_in_seconds = var.event_max_age_seconds
    maximum_retry_attempts       = var.event_retry_attempts
  }

  dead_letter_config {
    arn = aws_sqs_queue.eventbridge_dlq.arn
  }
}

data "aws_iam_policy_document" "processing_queue" {
  statement {
    sid       = "AllowEventBridgeDelivery"
    effect    = "Allow"
    actions   = ["sqs:SendMessage"]
    resources = [aws_sqs_queue.processing.arn]
    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com"]
    }
    condition {
      test     = "ArnEquals"
      variable = "aws:SourceArn"
      values   = [aws_cloudwatch_event_rule.s3_object_created.arn]
    }
  }
}

resource "aws_sqs_queue_policy" "processing" {
  queue_url = aws_sqs_queue.processing.id
  policy    = data.aws_iam_policy_document.processing_queue.json
}

data "aws_iam_policy_document" "eventbridge_dlq" {
  statement {
    sid       = "AllowEventBridgeDLQ"
    effect    = "Allow"
    actions   = ["sqs:SendMessage"]
    resources = [aws_sqs_queue.eventbridge_dlq.arn]
    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com"]
    }
    condition {
      test     = "ArnEquals"
      variable = "aws:SourceArn"
      values   = [aws_cloudwatch_event_rule.s3_object_created.arn]
    }
  }
}

resource "aws_sqs_queue_policy" "eventbridge_dlq" {
  queue_url = aws_sqs_queue.eventbridge_dlq.id
  policy    = data.aws_iam_policy_document.eventbridge_dlq.json
}

resource "aws_dynamodb_table" "idempotency" {
  name         = "p09-${var.environment}-ingestion-idempotency"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "event_key"

  attribute {
    name = "event_key"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }
}
