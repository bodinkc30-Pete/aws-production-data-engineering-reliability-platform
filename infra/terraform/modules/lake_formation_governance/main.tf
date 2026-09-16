resource "aws_lakeformation_data_lake_settings" "governance" {
  admins                                = var.data_lake_admin_arns
  allow_full_table_external_data_access = false
}

resource "aws_lakeformation_lf_tag" "data_domain" {
  key    = "DataDomain"
  values = ["retail", "finance"]
}

resource "aws_lakeformation_lf_tag" "sensitivity" {
  key    = "Sensitivity"
  values = ["internal", "restricted"]
}

resource "aws_lakeformation_resource_lf_tags" "retail_orders" {
  table {
    database_name = var.retail_database_name
    name          = var.retail_orders_table_name
  }
  lf_tag {
    key   = aws_lakeformation_lf_tag.data_domain.key
    value = "retail"
  }
  lf_tag {
    key   = aws_lakeformation_lf_tag.sensitivity.key
    value = "internal"
  }
}

resource "aws_lakeformation_resource_lf_tags" "finance_payments" {
  table {
    database_name = var.finance_database_name
    name          = var.finance_payments_table_name
  }
  lf_tag {
    key   = aws_lakeformation_lf_tag.data_domain.key
    value = "finance"
  }
  lf_tag {
    key   = aws_lakeformation_lf_tag.sensitivity.key
    value = "restricted"
  }
}

resource "aws_lakeformation_permissions" "retail_analyst_columns" {
  principal   = var.retail_analyst_principal
  permissions = ["SELECT"]
  table_with_columns {
    database_name = var.retail_database_name
    name          = var.retail_orders_table_name
    column_names  = ["order_id", "amount", "status", "source_system"]
  }
  depends_on = [aws_lakeformation_data_lake_settings.governance]
}

resource "aws_lakeformation_permissions" "finance_lf_tbac" {
  principal   = var.finance_analyst_principal
  permissions = ["SELECT"]
  lf_tag_policy {
    resource_type = "TABLE"
    expression {
      key    = aws_lakeformation_lf_tag.data_domain.key
      values = ["finance"]
    }
    expression {
      key    = aws_lakeformation_lf_tag.sensitivity.key
      values = ["restricted"]
    }
  }
  depends_on = [
    aws_lakeformation_resource_lf_tags.finance_payments,
    aws_lakeformation_data_lake_settings.governance
  ]
}

resource "aws_lakeformation_permissions" "external_describe" {
  principal                     = var.external_account_id
  permissions                   = ["DESCRIBE"]
  permissions_with_grant_option = ["DESCRIBE"]
  table {
    database_name = var.retail_database_name
    name          = var.retail_orders_table_name
  }
}

resource "aws_lakeformation_permissions" "external_columns" {
  principal                     = var.external_account_id
  permissions                   = ["SELECT"]
  permissions_with_grant_option = ["SELECT"]
  table_with_columns {
    database_name = var.retail_database_name
    name          = var.retail_orders_table_name
    column_names  = ["order_id", "amount", "status"]
  }
  depends_on = [
    aws_lakeformation_resource_lf_tags.retail_orders,
    aws_lakeformation_data_lake_settings.governance
  ]
}
