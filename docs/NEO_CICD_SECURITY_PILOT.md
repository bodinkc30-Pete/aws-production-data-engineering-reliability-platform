# NEO CI/CD security pilot

Branch-scoped GitHub-hosted scan candidate only. No local service or deployment. HIGH/CRITICAL findings block this pilot; the existing release pipeline is unchanged. No scan has been executed yet. Review report and approved exceptions before adopting as a release gate. Terraform config only; no AWS credentials, plan or apply.

Trivy action v0.36.0 pinned to full commit SHA; review transitive dependencies and current security advisories before execution. Source: https://github.com/aquasecurity/trivy-action/releases/tag/v0.36.0

Hosted pilot triggers on the dedicated upgrade branch. No main deployment; manual dispatch remains available once workflow is registered on the default branch. Findings must be reviewed before enabling release gating.

## Hosted baseline and first remediation (2026-12-14)

Hosted run 49291309633 failed with six HIGH Terraform findings; report artifact 16751967958. Four checks (AWS-0086, AWS-0087, AWS-0091, AWS-0093) require explicit recovery bucket public-access controls. Added all four controls and an offline regression test. The two AWS-0132 findings refer to existing SSE-S3 (AES256) rather than customer-managed SSE-KMS. Retain the existing encryption contract pending key ownership, role grants, recovery region, migration, and cost review. Do not ignore these findings or declare the security gate passed. No infrastructure was applied. Re-scan on this branch before evaluating any release.

Baseline run: https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/49291309633
