output "source_queue_arn" {
  value = aws_sqs_queue.source.arn
}

output "dlq_arn" {
  value = aws_sqs_queue.dlq.arn
}

output "alert_topic_arn" {
  value = aws_sns_topic.dlq_alerts.arn
}

output "audit_table_name" {
  value = aws_dynamodb_table.audit.name
}

output "max_receive_count" {
  value = var.max_receive_count
}
