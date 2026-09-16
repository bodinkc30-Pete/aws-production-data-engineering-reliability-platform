output "kms_key_arn" {
  value = aws_kms_key.secret.arn
}

output "secret_arn" {
  value = aws_secretsmanager_secret.runtime.arn
}

output "runtime_grant_id" {
  value = aws_kms_grant.runtime_decrypt.grant_id
}

output "rotation_configured" {
  value = var.rotation_lambda_arn != null
}
