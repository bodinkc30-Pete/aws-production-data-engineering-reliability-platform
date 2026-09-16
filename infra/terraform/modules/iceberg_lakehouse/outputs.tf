output "database_name" {
  value = aws_glue_catalog_database.lakehouse.name
}

output "table_name" {
  value = aws_glue_catalog_table.orders.name
}

output "table_arn" {
  value = aws_glue_catalog_table.orders.arn
}

output "table_location" {
  value = local.table_location
}

output "managed_optimizers_enabled" {
  value = local.optimizers_enabled
}
