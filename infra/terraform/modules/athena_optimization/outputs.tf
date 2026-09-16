output "database_name" {
  value = aws_glue_catalog_database.this.name
}

output "table_name" {
  value = aws_glue_catalog_table.projected.name
}

output "workgroup_name" {
  value = aws_athena_workgroup.this.name
}

output "bytes_scanned_cutoff_per_query" {
  value = var.bytes_scanned_cutoff_per_query
}

output "projection_enabled" {
  value = aws_glue_catalog_table.projected.parameters["projection.enabled"]
}
