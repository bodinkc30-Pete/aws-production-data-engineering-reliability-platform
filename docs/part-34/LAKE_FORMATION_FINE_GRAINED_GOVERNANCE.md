# Part 34 — Lake Formation Fine-Grained Data Governance

## Goal
Part 34 turns the reviewed governance model from Part 10 into an enforceable policy model plus a deployable Lake Formation Terraform design. It covers data lake administration, LF-Tags, table/column boundaries, governed sharing and sanitized audit evidence.

## Truth boundary
The runtime proof in this Part is deterministic local enforcement. The Terraform configuration is validated against the AWS provider but is not applied. **authenticated AWS enforcement** is therefore not claimed.

No persistent AWS resource is created by Part 34 and no Lake Formation account setting is mutated during local/CI proof.

## Activation preconditions
Before any future AWS apply, the operator must:

1. remove `IAM_ALLOWED_PRINCIPALS` from resources intended to be Lake Formation governed;
2. clear permissive default database/table create permissions;
3. verify that data lake administrators are separate from ordinary consumer principals;
4. review `terraform plan` before any account-level Lake Formation change.

These conditions are required because declaring individual Lake Formation grants is not sufficient while permissive legacy/default access remains active.

## Administrator and LF-Tag model
The model uses a dedicated `role:data-lake-admin` alias only for administration. Consumer grants use different principals.

Two LF-Tag dimensions are modeled:

- `DataDomain = retail | finance`
- `Sensitivity = internal | restricted`

`retail.orders` is tagged `retail/internal`; `finance.payments` is tagged `finance/restricted`.

## Table and column access
`role:retail-analyst` receives named-column SELECT access to `order_id`, `amount`, `status` and `source_system` on `retail.orders`. It cannot read `customer_id` and cannot read `finance.payments`.

`role:finance-analyst` receives LF-TBAC SELECT access only when both `DataDomain=finance` and `Sensitivity=restricted` match.

Every named grant carries the schema version used during review. If the table schema version changes, the old grant is denied as `STALE_GRANT_AFTER_SCHEMA_CHANGE` until it is reviewed again.

## Governed sharing
The external-consumer alias receives only `order_id`, `amount` and `status` from `retail.orders`. The Terraform design models cross-account permissions with grant option, matching Lake Formation sharing requirements.

No real account ID or IAM ARN is stored in repository evidence. Runtime reports use sanitized aliases only.

## Positive and negative access proof
`scripts/run_part34_access_proof.py` records allowed and denied decisions in `evidence/part-34/access_proof.json`.

Expected positive paths include retail `amount`, finance restricted data through matching LF-Tags, and the limited external share. Negative paths cover restricted columns, cross-domain table access and tag mismatch.

## Failure behavior
`scripts/run_part34_failure_lab.py` proves:

- unauthorized column access is denied;
- unauthorized table access is denied;
- an LF-Tag grant for the wrong data domain does not authorize access;
- a reviewed grant becomes stale after schema version change and is blocked.

## Terraform design
`infra/terraform/modules/lake_formation_governance` uses Lake Formation data-lake settings, LF-Tags, resource tag attachment, `table_with_columns`, LF-tag policy grants and governed cross-account grant options.

## AWS design references
- AWS Lake Formation LF-TBAC: https://docs.aws.amazon.com/lake-formation/latest/dg/granting-catalog-perms-TBAC.html
- Cross-account data sharing: https://docs.aws.amazon.com/lake-formation/latest/dg/cross-account-permissions.html
- Terraform `aws_lakeformation_permissions`: https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lakeformation_permissions

## Portfolio-safe claim
Implemented deterministic fine-grained data-governance enforcement with sanitized positive/negative access evidence and a validated Lake Formation Terraform design for LF-Tags, table/column permissions and governed sharing. This is not a claim that Lake Formation was deployed or authenticated AWS enforcement was executed.
