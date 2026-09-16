output "recovery_bucket_arn" {
  description = "Recovery bucket ARN in the validated Terraform design."
  value       = aws_s3_bucket.recovery.arn
}

output "backup_vault_name" {
  description = "Critical backup vault name."
  value       = aws_backup_vault.critical.name
}

output "backup_plan_id" {
  description = "Critical backup plan identifier."
  value       = aws_backup_plan.critical.id
}

output "recovery_region" {
  description = "Documented secondary region for manual recovery promotion."
  value       = var.recovery_region
}
