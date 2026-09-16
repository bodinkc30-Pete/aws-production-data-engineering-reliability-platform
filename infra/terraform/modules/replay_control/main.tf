
resource "aws_dynamodb_table" "audit" {
  name                        = var.audit_table_name
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "replay_id"
  deletion_protection_enabled = var.deletion_protection_enabled

  attribute {
    name = "replay_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Project     = "p09"
    Environment = var.environment
    Purpose     = "replay-audit-ledger"
  }
}

resource "aws_dynamodb_table" "locks" {
  name                        = var.lock_table_name
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "scope_lock_id"
  deletion_protection_enabled = var.deletion_protection_enabled

  attribute {
    name = "scope_lock_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Project     = "p09"
    Environment = var.environment
    Purpose     = "replay-overlap-lock"
  }
}
