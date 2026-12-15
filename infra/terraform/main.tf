module "data_lake" {
  source = "./modules/data_lake"

  bucket_name    = var.project_bucket_name
  retention_days = var.retention_days
  kms_key_arn    = var.kms_key_arn
}

module "glue_access" {
  source = "./modules/glue_access"

  environment = var.environment
  bucket_arn  = module.data_lake.bucket_arn
  kms_key_arn = var.kms_key_arn
  aws_region  = var.aws_region
}
