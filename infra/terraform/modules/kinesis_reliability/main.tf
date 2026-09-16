resource "aws_kinesis_stream" "this" {
  name                = var.stream_name
  shard_count         = var.shard_count
  retention_period    = var.retention_hours
  encryption_type     = "KMS"
  kms_key_id          = var.kms_key_id
  shard_level_metrics = var.shard_level_metrics

  stream_mode_details {
    stream_mode = "PROVISIONED"
  }

  tags = {
    Project     = "project-09"
    Environment = var.environment
    Part        = "18"
  }
}

resource "aws_dynamodb_table" "checkpoints" {
  name         = var.checkpoint_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "shard_id"

  attribute {
    name = "shard_id"
    type = "S"
  }
}

resource "aws_dynamodb_table" "dedup" {
  name         = var.dedup_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "event_id"

  attribute {
    name = "event_id"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }
}

resource "aws_cloudwatch_metric_alarm" "iterator_age" {
  alarm_name          = "p09-${var.environment}-kinesis-iterator-age"
  namespace           = "AWS/Kinesis"
  metric_name         = "GetRecords.IteratorAgeMilliseconds"
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = var.retention_hours * 60 * 60 * 1000 * 0.5
  treat_missing_data  = "notBreaching"
  dimensions          = { StreamName = aws_kinesis_stream.this.name }
}

resource "aws_cloudwatch_metric_alarm" "write_throttle" {
  alarm_name          = "p09-${var.environment}-kinesis-write-throttle"
  namespace           = "AWS/Kinesis"
  metric_name         = "WriteProvisionedThroughputExceeded"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  comparison_operator = "GreaterThanThreshold"
  threshold           = 0
  treat_missing_data  = "notBreaching"
  dimensions          = { StreamName = aws_kinesis_stream.this.name }
}

resource "aws_cloudwatch_metric_alarm" "read_throttle" {
  alarm_name          = "p09-${var.environment}-kinesis-read-throttle"
  namespace           = "AWS/Kinesis"
  metric_name         = "ReadProvisionedThroughputExceeded"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  comparison_operator = "GreaterThanThreshold"
  threshold           = 0
  treat_missing_data  = "notBreaching"
  dimensions          = { StreamName = aws_kinesis_stream.this.name }
}
