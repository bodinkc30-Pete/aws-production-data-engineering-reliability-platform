output "role_arn" {
  value = aws_iam_role.deploy.arn
}

output "role_name" {
  value = aws_iam_role.deploy.name
}

output "expected_subject" {
  value = local.subject
}

output "max_session_duration_seconds" {
  value = aws_iam_role.deploy.max_session_duration
}
