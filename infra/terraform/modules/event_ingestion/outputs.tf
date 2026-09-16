output "processing_queue_arn" {
  value = aws_sqs_queue.processing.arn
}

output "processing_queue_url" {
  value = aws_sqs_queue.processing.id
}

output "consumer_dlq_arn" {
  value = aws_sqs_queue.consumer_dlq.arn
}

output "eventbridge_delivery_dlq_arn" {
  value = aws_sqs_queue.eventbridge_dlq.arn
}

output "event_rule_arn" {
  value = aws_cloudwatch_event_rule.s3_object_created.arn
}

output "idempotency_table_name" {
  value = aws_dynamodb_table.idempotency.name
}
