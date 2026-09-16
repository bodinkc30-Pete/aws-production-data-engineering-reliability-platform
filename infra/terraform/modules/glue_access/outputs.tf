output "role_arn" {
  value = aws_iam_role.glue.arn
}

output "policy_arn" {
  value = aws_iam_policy.glue_s3.arn
}
