output "lf_tag_keys" {
  value = [
    aws_lakeformation_lf_tag.data_domain.key,
    aws_lakeformation_lf_tag.sensitivity.key,
  ]
}

output "activation_warning" {
  value = "Remove IAM_ALLOWED_PRINCIPALS and review a Terraform plan before applying Lake Formation governance."
}
