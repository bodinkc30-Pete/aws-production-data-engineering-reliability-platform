# Part 16 โ€” OIDC Federation & Environment IAM Boundaries

## Scope

Part 16 replaces long-lived CI credential assumptions with a GitHub OIDC design and enforces separate DEV / TEST / PROD deployment boundaries.

The remote proof repository is `bodinkc30-Pete/aws-production-data-engineering-reliability-platform`.

## GitHub OIDC boundary

- Issuer: `https://token.actions.githubusercontent.com`
- Audience: `sts.amazonaws.com`
- Subject mode: immutable repository owner/repository IDs.
- Environment is part of the subject: `...:environment:<dev|test|prod>`.
- OIDC token permission is job-scoped with `id-token: write`; it is not a workflow-wide default.
- Deployment role ARN is designed as a GitHub environment variable, not a long-lived AWS credential secret.

## Environment isolation

GitHub environments `dev`, `test`, and `prod` exist remotely. Each currently has `REMOTE_STATE_ENABLED=false`, so Terraform apply remains blocked until remote state is explicitly activated.
## IAM design

The reusable Terraform module `infra/terraform/modules/github_oidc_deploy_role` requires an existing GitHub OIDC provider ARN and creates one environment-bound deploy role.

Controls include exact `aud` and `sub` conditions, `sts:AssumeRoleWithWebIdentity`, a 3600-second maximum session, environment-specific S3 scope, and named Glue role/policy resources. Wildcard actions/resources and cross-environment resource references are rejected by Part 16 tests.

## Failure tests

The deterministic failure lab verifies that DEV cannot promote directly to PROD, a missing trust condition fails validation, excessive action scope is detected, and excessive resource scope is detected.

## Authenticated remote proof

GitHub Actions run `34828540582` completed successfully. The `oidc-claim-proof` job requested a real GitHub OIDC token and verified:

- `aud = sts.amazonaws.com`
- `environment = dev`
- `sub = repo:bodinkc30-Pete@302559130/aws-production-data-engineering-reliability-platform@1373516053:environment:dev`

This proves authenticated GitHub OIDC issuance and immutable environment-scoped claims for the remote repository.
## Evidence boundary

Authenticated GitHub OIDC proof is not the same as authenticated AWS runtime. The local AWS CLI session expired before Part 16 closure, so `AssumeRoleWithWebIdentity` against an actual AWS deploy role was **not** executed and is not claimed as passed.

The `terraform-authenticated` GitHub Actions job was intentionally skipped with `aws_exchange=false`. No new AWS IAM/OIDC resource was created during this Part.

Portfolio-safe claim for Part 16: **GitHub OIDC federation design, environment-scoped trust/IAM policy validation, and authenticated GitHub OIDC claim proof**.

Do not claim: **authenticated AWS STS role assumption** until a later evidence run proves it.

## Validation

- Targeted Part 16 tests: 12/12 passed.
- Full local regression: 206/206 passed.
- Failure lab: passed.
- Standalone OIDC Terraform module validation: passed.
- Remote GitHub Actions run `34828540582`: success.
- Remote `oidc-claim-proof`: success.
- AWS STS exchange: not run; session expired.
