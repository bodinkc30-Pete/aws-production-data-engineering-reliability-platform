output "bucket_name" {
  value = module.data_lake.bucket_name
}

output "bucket_arn" {
  value = module.data_lake.bucket_arn
}

output "glue_role_arn" {
  value = module.glue_access.role_arn
}

output "glue_policy_arn" {
  value = module.glue_access.policy_arn
}

output "zones" {
  value = module.data_lake.zones
}
