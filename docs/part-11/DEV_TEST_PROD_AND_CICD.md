# DEV / TEST / PROD and CI/CD Model

## DEV
Local development uses synthetic fixtures, unit/component tests, Terraform format/validate, and no always-on cloud compute requirement.

## TEST
Pull requests and main-branch changes run the full regression suite and production-style acceptance. Terraform validate runs without cloud credentials.

Authenticated Terraform `plan` is a manual path and requires an approved GitHub Environment plus externally configured AWS role and project bucket secret.

## PROD concept
`apply` is manual-only, environment-gated, and uses OIDC credentials. No cloud identifier or credential is committed to the repository.

## GitHub Actions controls
- default workflow permission: `contents: read`
- OIDC `id-token: write` only on the authenticated Terraform job
- push / pull request: regression + acceptance + Terraform validate
- manual workflow: Terraform plan or apply
- apply requires the `production` GitHub Environment

## Current local proof
`terraform fmt -check` and `terraform validate` pass. A later local plan attempt was not counted as PASS because the AWS login session had expired.

This document describes a portfolio production-style delivery model, not a claim of operating a real production banking environment.
