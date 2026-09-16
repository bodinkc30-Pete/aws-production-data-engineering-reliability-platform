# Part 35 — KMS & Secret Lifecycle Hardening

## Goal
Part 35 deepens encryption and credential lifecycle controls beyond AWS-managed defaults without storing any secret values in Git.

## Ownership model
The KMS security administrator owns key lifecycle administration and is separated from the application runtime role. Platform security owns secret metadata and rotation policy; the application runtime role is read-only.

## KMS boundary
The Terraform design uses a customer-managed symmetric KMS key with automatic key rotation. Runtime usage is limited to `Decrypt` and `DescribeKey` and the grant is constrained by the Secrets Manager `SecretARN` encryption context.

The runtime IAM policy also requires `kms:ViaService` for Secrets Manager and the matching `SecretARN` context. Encryption-context values are non-secret metadata and must never contain credentials.

## Secret boundary
Each environment has a separate secret name: `dev`, `test`, and `prod` are not interchangeable. The application reads only `AWSCURRENT`; direct use of `AWSPREVIOUS` is blocked by the local policy model.

No `aws_secretsmanager_secret_version` resource exists in this Part. Secret values are intentionally supplied only through a future approved runtime path and are never committed to the repository.

## Rotation model
KMS key rotation is modeled at 90 days. Secret rotation policy is modeled at 30 days and uses `AWSCURRENT`, `AWSPREVIOUS`, and `AWSPENDING` lifecycle labels.

If an application cache points to an older version after rotation, the local runtime returns `ROTATION_REFRESH_REQUIRED`, refreshes `AWSCURRENT`, and retries once. It does not silently continue using a stale version.

## Application retrieval pattern
1. Resolve the secret name from the runtime environment.
2. Request `AWSCURRENT` only.
3. Require `secretsmanager:GetSecretValue` for the specific secret.
4. Require KMS decrypt authorization for the customer-managed key and matching SecretARN context.
5. Cache briefly, then refresh on rotation/version mismatch.
6. Never emit the secret value to logs, evidence, exceptions, or Git.

## Failure behavior
The failure lab blocks denied secret reads, missing KMS grants, wrong-environment secret names, and stale cached versions after rotation.

## Audit and truth boundary
Audit evidence stores principal, environment, secret name, version stage, decision, and reason only. It does not store secret material or long-lived credentials.

The AWS session was expired during implementation. Therefore this Part claims deterministic local lifecycle behavior plus validated Terraform design and remote CI proof only; it does not claim authenticated AWS KMS/Secrets Manager enforcement.
