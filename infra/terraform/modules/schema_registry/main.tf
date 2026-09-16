resource "aws_glue_registry" "this" {
  registry_name = var.registry_name
  description   = "Project 09 versioned data contracts"
  tags          = var.tags
}

resource "aws_glue_schema" "this" {
  schema_name       = var.schema_name
  registry_arn      = aws_glue_registry.this.arn
  data_format       = "JSON"
  compatibility     = var.compatibility
  schema_definition = var.schema_definition
  description       = "Project 09 streaming/CDC contract guarded by CI compatibility tests"
  tags              = var.tags
}
