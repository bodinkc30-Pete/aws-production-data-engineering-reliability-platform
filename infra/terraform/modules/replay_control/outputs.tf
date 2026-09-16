
output "audit_table_arn" {
  value = aws_dynamodb_table.audit.arn
}

output "lock_table_arn" {
  value = aws_dynamodb_table.locks.arn
}

output "audit_table_name" {
  value = aws_dynamodb_table.audit.name
}

output "lock_table_name" {
  value = aws_dynamodb_table.locks.name
}
