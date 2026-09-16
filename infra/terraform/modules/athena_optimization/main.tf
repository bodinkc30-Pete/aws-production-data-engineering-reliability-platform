resource "aws_glue_catalog_database" "this" {
  name = var.database_name
}

resource "aws_glue_catalog_table" "projected" {
  name          = var.table_name
  database_name = aws_glue_catalog_database.this.name
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    classification                        = "parquet"
    "projection.enabled"                  = "true"
    "projection.event_date.type"          = "date"
    "projection.event_date.range"         = var.projection_date_range
    "projection.event_date.format"        = "yyyy-MM-dd"
    "projection.event_date.interval"      = "1"
    "projection.event_date.interval.unit" = "DAYS"
    "projection.region.type"              = "enum"
    "projection.region.values"            = join(",", var.regions)
    "storage.location.template"           = "${var.data_location}event_date=$${event_date}/region=$${region}/"
  }

  partition_keys {
    name = "event_date"
    type = "string"
  }

  partition_keys {
    name = "region"
    type = "string"
  }

  storage_descriptor {
    location      = var.data_location
    input_format  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"

    columns {
      name = "event_id"
      type = "string"
    }
    columns {
      name = "customer_id"
      type = "string"
    }
    columns {
      name = "amount"
      type = "double"
    }
    columns {
      name = "status"
      type = "string"
    }

    columns {
      name = "event_ts"
      type = "timestamp"
    }
    columns {
      name = "product_id"
      type = "string"
    }
    columns {
      name = "channel"
      type = "string"
    }
    columns {
      name = "payload_hash"
      type = "string"
    }

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
    }
  }
}

resource "aws_athena_workgroup" "this" {
  name        = "p09-${var.environment}-optimized"
  description = "Project 09 bounded Athena optimization workgroup."

  configuration {
    bytes_scanned_cutoff_per_query     = var.bytes_scanned_cutoff_per_query
    enforce_workgroup_configuration    = true
    publish_cloudwatch_metrics_enabled = true

    engine_version {
      selected_engine_version = var.selected_engine_version
    }

    result_configuration {
      output_location = var.result_output_location

      encryption_configuration {
        encryption_option = "SSE_KMS"
        kms_key_arn       = var.kms_key_arn
      }
    }
  }

  tags = merge(var.tags, {
    Project = "P09"
    Part    = "24"
  })
}
