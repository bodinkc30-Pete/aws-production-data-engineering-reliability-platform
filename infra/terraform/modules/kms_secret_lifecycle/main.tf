data "aws_iam_policy_document" "kms_key" {
  statement {
    sid       = "EnableAccountRoot"
    actions   = ["kms:*"]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = [var.account_root_arn]
    }
  }

  statement {
    sid = "AllowDedicatedKeyAdministration"
    actions = [
      "kms:Create*", "kms:Describe*", "kms:Enable*", "kms:List*",
      "kms:Put*", "kms:Update*", "kms:Revoke*", "kms:Disable*",
      "kms:Get*", "kms:Delete*", "kms:TagResource", "kms:UntagResource",
      "kms:ScheduleKeyDeletion", "kms:CancelKeyDeletion"
    ]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = [var.key_admin_role_arn]
    }
  }
}

resource "aws_kms_key" "secret" {
  description             = "P09 ${var.environment} application secret key"
  enable_key_rotation     = true
  rotation_period_in_days = var.kms_rotation_period_days
  deletion_window_in_days = 30
  policy                  = data.aws_iam_policy_document.kms_key.json

  tags = {
    Project     = "P09"
    Environment = var.environment
    Owner       = "kms-security-admin"
    Purpose     = "secrets-manager"
  }
}

resource "aws_kms_alias" "secret" {
  name          = "alias/p09/${var.environment}/app-runtime"
  target_key_id = aws_kms_key.secret.key_id
}

resource "aws_secretsmanager_secret" "runtime" {
  name                    = "p09/${var.environment}/app/runtime"
  description             = "P09 ${var.environment} runtime secret metadata only; value supplied out-of-band."
  kms_key_id              = aws_kms_key.secret.arn
  recovery_window_in_days = 7

  tags = {
    Project     = "P09"
    Environment = var.environment
    Owner       = "platform-security"
  }
}

resource "aws_kms_grant" "runtime_decrypt" {
  name              = "p09-${var.environment}-runtime-secret-decrypt"
  key_id            = aws_kms_key.secret.key_id
  grantee_principal = var.app_runtime_role_arn
  operations        = ["Decrypt", "DescribeKey"]
  retire_on_delete  = true

  constraints {
    encryption_context_subset = {
      SecretARN = aws_secretsmanager_secret.runtime.arn
    }
  }
}

data "aws_iam_policy_document" "runtime_retrieval" {
  statement {
    sid       = "ReadOnlyEnvironmentSecret"
    actions   = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"]
    resources = [aws_secretsmanager_secret.runtime.arn]
  }

  statement {
    sid       = "DecryptOnlyViaSecretsManager"
    actions   = ["kms:Decrypt", "kms:DescribeKey"]
    resources = [aws_kms_key.secret.arn]
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["secretsmanager.ap-southeast-1.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "kms:EncryptionContext:SecretARN"
      values   = [aws_secretsmanager_secret.runtime.arn]
    }
  }
}

resource "aws_iam_role_policy" "runtime_retrieval" {
  name   = "p09-${var.environment}-secret-retrieval"
  role   = var.app_runtime_role_name
  policy = data.aws_iam_policy_document.runtime_retrieval.json
}

resource "aws_secretsmanager_secret_rotation" "runtime" {
  count               = var.rotation_lambda_arn == null ? 0 : 1
  secret_id           = aws_secretsmanager_secret.runtime.id
  rotation_lambda_arn = var.rotation_lambda_arn
  rotate_immediately  = false
  rotation_rules {
    automatically_after_days = var.secret_rotation_days
  }
}
