locals {
  common_tags = {
    Project         = var.project_name
    Environment     = var.environment
    ManagedBy       = "terraform"
    RecoveryDesign  = "part36"
    RecoveryRegion  = var.recovery_region
    ManualPromotion = "true"
  }
}

resource "aws_s3_bucket" "recovery" {
  bucket = var.recovery_bucket_name
  tags   = local.common_tags
}

resource "aws_s3_bucket_public_access_block" "recovery" {
  bucket                  = aws_s3_bucket.recovery.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "recovery" {
  bucket = aws_s3_bucket.recovery.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "recovery" {
  bucket = aws_s3_bucket.recovery.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = var.kms_key_arn
    }
  }
}

resource "aws_backup_vault" "critical" {
  name = "${var.project_name}-${var.environment}-critical-recovery"
  tags = local.common_tags
}

resource "aws_backup_plan" "critical" {
  name = "${var.project_name}-${var.environment}-critical-recovery"
  tags = local.common_tags

  rule {
    rule_name         = "daily-critical-recovery"
    target_vault_name = aws_backup_vault.critical.name
    schedule          = var.backup_schedule
    start_window      = 60
    completion_window = 180

    lifecycle {
      delete_after = var.retention_days
    }

    recovery_point_tags = local.common_tags
  }
}

resource "aws_backup_selection" "critical" {
  iam_role_arn = var.backup_role_arn
  name         = "${var.project_name}-${var.environment}-critical-selection"
  plan_id      = aws_backup_plan.critical.id
  resources    = concat([aws_s3_bucket.recovery.arn], var.protected_resource_arns)
}
