locals {
  routes = {
    critical = { severities = ["SEV1", "SEV2"] }
    warning  = { severities = ["SEV3"] }
    info     = { severities = ["SEV4"] }
  }
}

resource "aws_cloudwatch_event_bus" "incidents" {
  name = "p09-${var.environment}-incident-events"
  tags = var.tags
}

resource "aws_sns_topic" "route" {
  for_each          = local.routes
  name              = "p09-${var.environment}-incidents-${each.key}"
  kms_master_key_id = var.kms_key_arn
  tags              = var.tags
}

resource "aws_sqs_queue" "delivery_dlq" {
  name                      = "p09-${var.environment}-incident-routing-dlq"
  message_retention_seconds = 1209600
  kms_master_key_id         = var.kms_key_arn
  tags                      = var.tags
}

resource "aws_cloudwatch_event_rule" "route" {
  for_each       = local.routes
  name           = "p09-${var.environment}-incident-${each.key}"
  event_bus_name = aws_cloudwatch_event_bus.incidents.name
  event_pattern = jsonencode({
    "detail-type" = ["P09 Data Platform Incident"]
    detail = {
      severity = each.value.severities
    }
  })
  tags = var.tags
}

resource "aws_cloudwatch_event_target" "route" {
  for_each       = local.routes
  event_bus_name = aws_cloudwatch_event_bus.incidents.name
  rule           = aws_cloudwatch_event_rule.route[each.key].name
  target_id      = "sns-${each.key}"
  arn            = aws_sns_topic.route[each.key].arn

  retry_policy {
    maximum_event_age_in_seconds = var.maximum_event_age_seconds
    maximum_retry_attempts       = var.maximum_retry_attempts
  }

  dead_letter_config {
    arn = aws_sqs_queue.delivery_dlq.arn
  }
}

data "aws_iam_policy_document" "sns_publish" {
  for_each = local.routes

  statement {
    sid       = "AllowEventBridgePublish"
    actions   = ["SNS:Publish"]
    resources = [aws_sns_topic.route[each.key].arn]

    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com"]
    }

    condition {
      test     = "ArnEquals"
      variable = "aws:SourceArn"
      values   = [aws_cloudwatch_event_rule.route[each.key].arn]
    }
  }
}

resource "aws_sns_topic_policy" "route" {
  for_each = local.routes
  arn      = aws_sns_topic.route[each.key].arn
  policy   = data.aws_iam_policy_document.sns_publish[each.key].json
}

data "aws_iam_policy_document" "dlq" {
  statement {
    sid       = "AllowEventBridgeDLQ"
    actions   = ["sqs:SendMessage"]
    resources = [aws_sqs_queue.delivery_dlq.arn]

    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com"]
    }

    condition {
      test     = "ArnEquals"
      variable = "aws:SourceArn"
      values   = [for rule in aws_cloudwatch_event_rule.route : rule.arn]
    }
  }
}

resource "aws_sqs_queue_policy" "delivery_dlq" {
  queue_url = aws_sqs_queue.delivery_dlq.id
  policy    = data.aws_iam_policy_document.dlq.json
}
