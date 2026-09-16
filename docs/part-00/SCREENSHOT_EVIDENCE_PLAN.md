# Screenshot & Evidence Plan

Evidence is captured during each Part, not reconstructed at project end.

| Evidence area | Folder | Examples |
|---|---|---|
| Architecture | `docs/images/01-architecture/` | baseline architecture, final architecture |
| Ingestion | `docs/images/02-ingestion/` | S3 layout, successful landing, denied access |
| Transformation | `docs/images/03-transformation/` | Glue run, before/after, quarantine |
| Data Quality | `docs/images/04-data-quality/` | PASS and intentional FAIL |
| Warehouse | `docs/images/05-warehouse/` | ERD, Redshift fact/dim results |
| Testing | `docs/images/06-testing/` | pytest/SQL/E2E/regression results |
| Monitoring | `docs/images/07-monitoring/` | CloudWatch metrics/logs/alerts |
| Incidents | `docs/images/08-incidents/` | detected failure + diagnosis |
| Recovery | `docs/images/09-recovery/` | rerun/backfill/reconciliation PASS |
| Performance | `docs/images/10-performance/` | before/after benchmark |
| Security/Governance | `docs/images/11-security-governance/` | access matrix/deny test/catalog |
| CI/CD & IaC | `docs/images/12-cicd-iac/` | Actions + Terraform validation |
| Final results | `docs/images/13-final-results/` | E2E output and JD matrix |

## Capture standard
Each major image must answer: what is shown, why it matters, which requirement/JD capability it proves, and whether sensitive information was redacted.

## Mandatory redaction
Never capture credentials, passwords, access keys, OTPs, connection strings, personal emails/phones/addresses, real bank details, tax identifiers, real customer/creator PII, or confidential company financial information.

## Part 0 evidence
- `project09-part0-architecture.svg`
- `JD_RESPONSIBILITY_EVIDENCE_MATRIX.md`
- `ACCEPTANCE_MATRIX.md`
- `part0_validation.json`
- `file_manifest.sha256.txt`

---

## Truth Preservation / Silent Data Failure signature evidence

When technically possible, capture the complete evidence chain:

`01-normal-baseline.png → 02-injected-missing-condition.png → 03-technical-run-status.png → 04-dq-failure.png → 05-quarantine-or-block.png → 06-alert-or-monitoring-spike.png → 07-root-cause-evidence.png → 08-fix-or-rule-change.png → 09-backfill-or-recovery.png → 10-reconciliation-pass.png → 11-regression-test-pass.png → 12-prevention-control.png`

A portfolio-worthy missing-data incident is not complete until evidence is sanitized, documented, and mapped to the relevant engineering/JD capability.
