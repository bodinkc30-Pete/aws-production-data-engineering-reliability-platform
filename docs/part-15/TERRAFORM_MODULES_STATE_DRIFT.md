# Part 15 — Terraform Modules, State & Drift

## Closure status
Part 15 is implemented as a **Local-compatible runtime** with deterministic failure simulations.
No remote-state bucket, live lockfile, or persistent AWS resource was created for this Part.

## Module refactor
The root Terraform stack now composes two reusable modules:

- `modules/data_lake` — S3 bucket, public-access block, AES256 encryption, versioning, lifecycle, and logical zone markers.
- `modules/glue_access` — Glue service role plus S3 permissions scoped to the data-lake bucket ARN.

The previous root-level `iam.tf` implementation was removed to avoid duplicate ownership.
Root outputs now expose module outputs instead of direct resource references.

## State strategy
Local Terraform state remains Git-ignored for portfolio-safe development.
The remote backend is supplied only as an unapplied S3 backend template.
State keys are environment-specific: `project-09/{environment}/terraform.tfstate`.
The selected locking design uses the S3 backend `use_lockfile = true` capability.

## Drift and plan review
`terraform plan -detailed-exitcode` is the drift/change signal:

- `0` → no drift.
- `1` → plan error; fix before proceeding.
- `2` → drift or requested change; review and reconcile before apply.

Plan JSON review treats delete and replacement actions as destructive.
Destructive changes return `BLOCK_AND_REVIEW`; non-destructive drift returns `REVIEW_AND_RECONCILE`.
Automatic apply remains disabled by policy.

## Failure proof
Part 15 proves four required negative paths:

1. Invalid Terraform environment input is rejected by variable validation.
2. PROD using a DEV state key is rejected as a state/environment mismatch.
3. Detailed exit code `2` is treated as drift/change requiring reconciliation.
4. Delete or replacement actions are classified as destructive and blocked from automatic apply.

## Evidence
- `evidence/part-15/part15_pytest.xml`
- `evidence/part-15/part15_full_regression.xml`
- `evidence/part-15/failure_lab.json`
- `evidence/part-15/invalid_module_input.txt`
- `evidence/part-15/terraform_validate.txt`
- `evidence/part-15/repository_hygiene.json`
