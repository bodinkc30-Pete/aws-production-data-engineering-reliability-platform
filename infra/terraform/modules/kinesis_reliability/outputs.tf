output "stream_arn" {
  value = aws_kinesis_stream.this.arn
}

output "stream_name" {
  value = aws_kinesis_stream.this.name
}

output "checkpoint_table_name" {
  value = aws_dynamodb_table.checkpoints.name
}

output "dedup_table_name" {
  value = aws_dynamodb_table.dedup.name
}

output "iterator_age_alarm_name" {
  value = aws_cloudwatch_metric_alarm.iterator_age.alarm_name
}

output "write_throttle_alarm_name" {
  value = aws_cloudwatch_metric_alarm.write_throttle.alarm_name
}

output "read_throttle_alarm_name" {
  value = aws_cloudwatch_metric_alarm.read_throttle.alarm_name
}
