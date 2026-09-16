output "event_bus_name" {
  value = aws_cloudwatch_event_bus.incidents.name
}

output "sns_topic_arns" {
  value = { for name, topic in aws_sns_topic.route : name => topic.arn }
}

output "delivery_dlq_arn" {
  value = aws_sqs_queue.delivery_dlq.arn
}
