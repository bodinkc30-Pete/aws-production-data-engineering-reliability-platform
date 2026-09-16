locals {
  prefix = "p09-${var.environment}-cdc"
}

resource "aws_dms_replication_subnet_group" "this" {
  replication_subnet_group_description = "Project 09 DMS CDC ${var.environment}"
  replication_subnet_group_id          = "${local.prefix}-subnets"
  subnet_ids                           = var.subnet_ids
}

resource "aws_dms_replication_instance" "this" {
  allocated_storage           = 20
  apply_immediately           = true
  auto_minor_version_upgrade  = true
  kms_key_arn                 = var.kms_key_arn
  multi_az                    = false
  publicly_accessible         = false
  replication_instance_class  = "dms.t3.micro"
  replication_instance_id     = "${local.prefix}-instance"
  replication_subnet_group_id = aws_dms_replication_subnet_group.this.id
  vpc_security_group_ids      = var.vpc_security_group_ids
}

resource "aws_dms_endpoint" "source" {
  endpoint_id                     = "${local.prefix}-source"
  endpoint_type                   = "source"
  engine_name                     = "postgres"
  kms_key_arn                     = var.kms_key_arn
  secrets_manager_access_role_arn = var.secrets_access_role_arn
  secrets_manager_arn             = var.source_secret_arn
  ssl_mode                        = "require"
}

resource "aws_dms_endpoint" "target" {
  endpoint_id                     = "${local.prefix}-target"
  endpoint_type                   = "target"
  engine_name                     = "postgres"
  kms_key_arn                     = var.kms_key_arn
  secrets_manager_access_role_arn = var.secrets_access_role_arn
  secrets_manager_arn             = var.target_secret_arn
  ssl_mode                        = "require"
}

resource "aws_dms_replication_task" "cdc" {
  migration_type           = "cdc"
  replication_instance_arn = aws_dms_replication_instance.this.replication_instance_arn
  replication_task_id      = "${local.prefix}-task"
  source_endpoint_arn      = aws_dms_endpoint.source.endpoint_arn
  target_endpoint_arn      = aws_dms_endpoint.target.endpoint_arn

  table_mappings = jsonencode({
    rules = [{
      "rule-type"      = "selection"
      "rule-id"        = "1"
      "rule-name"      = "replicate-public-orders"
      "object-locator" = { "schema-name" = "public", "table-name" = "orders" }
      "rule-action"    = "include"
    }]
  })

  replication_task_settings = jsonencode({
    TargetMetadata = {
      TargetSchema       = "public"
      SupportLobs        = true
      FullLobMode        = false
      LimitedSizeLobMode = true
      LobMaxSize         = 32
    }
    FullLoadSettings      = { TargetTablePrepMode = "DO_NOTHING" }
    ControlTablesSettings = { TaskRecoveryTableEnabled = true }
    Logging               = { EnableLogging = true }
    ValidationSettings    = { EnableValidation = true }
  })
}
