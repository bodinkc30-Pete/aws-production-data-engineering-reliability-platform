data "aws_caller_identity" "current" {}

locals {
  database_name      = "${var.database_name}_${var.environment}"
  table_location     = "s3://${var.bucket_name}/lakehouse/${var.environment}/${var.table_name}/"
  optimizers_enabled = var.optimizer_role_arn != null
}

resource "aws_glue_catalog_database" "lakehouse" {
  name        = local.database_name
  description = "Project 09 ${var.environment} Iceberg lakehouse catalog database"
}

resource "aws_glue_catalog_table" "orders" {
  name          = var.table_name
  database_name = aws_glue_catalog_database.lakehouse.name
  description   = "Project 09 Iceberg v2 orders table"

  open_table_format_input {
    iceberg_input {
      metadata_operation = "CREATE"
      version            = 2

      iceberg_table_input {
        location = local.table_location
        properties = {
          "write.format.default"         = "parquet"
          "write.target-file-size-bytes" = tostring(var.target_file_size_bytes)
          "format-version"               = "2"
        }

        schema {
          schema_id = 0
          type      = "struct"

          fields {
            id       = 1
            name     = "order_id"
            required = true
            type     = jsonencode("string")
          }
          fields {
            id       = 2
            name     = "tenant_id"
            required = true
            type     = jsonencode("string")
          }
          fields {
            id       = 3
            name     = "event_ts"
            required = true
            type     = jsonencode("timestamp")
          }
          fields {
            id       = 4
            name     = "amount"
            required = true
            type     = jsonencode("double")
          }
        }
        partition_spec {
          spec_id = 0
          fields {
            field_id  = 1000
            name      = "event_day"
            source_id = 3
            transform = "day"
          }
        }
      }
    }
  }
}

resource "aws_glue_catalog_table_optimizer" "compaction" {
  count         = local.optimizers_enabled ? 1 : 0
  catalog_id    = data.aws_caller_identity.current.account_id
  database_name = aws_glue_catalog_database.lakehouse.name
  table_name    = aws_glue_catalog_table.orders.name
  type          = "compaction"

  configuration {
    role_arn = var.optimizer_role_arn
    enabled  = true
    compaction_configuration {
      iceberg_configuration {
        strategy        = "binpack"
        min_input_files = var.compaction_min_input_files
      }
    }
  }
}

resource "aws_glue_catalog_table_optimizer" "retention" {
  count         = local.optimizers_enabled ? 1 : 0
  catalog_id    = data.aws_caller_identity.current.account_id
  database_name = aws_glue_catalog_database.lakehouse.name
  table_name    = aws_glue_catalog_table.orders.name
  type          = "retention"

  configuration {
    role_arn = var.optimizer_role_arn
    enabled  = true
    retention_configuration {
      iceberg_configuration {
        snapshot_retention_period_in_days = var.snapshot_retention_days
        number_of_snapshots_to_retain     = var.snapshots_to_retain
        clean_expired_files               = true
      }
    }
  }
}
