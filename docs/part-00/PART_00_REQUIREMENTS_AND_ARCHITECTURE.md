# Part 0 — Requirements, JD Mapping & Project Architecture

## Business problem
Organizations ingest operational data from files, APIs, databases, machines, and event streams. A production data platform must turn those inputs into trusted data products while preventing silent data failure, supporting recovery, and providing evidence that data is complete, reconciled, secure, observable, and reproducible.

Project 09 solves this as an AWS-first portfolio platform. The public project name stays industry-neutral while the implementation keeps Retail/E-commerce/Vending/Payment as the anchor domain and Synthetic Banking/Financial as a JD-expansion domain.

## SUN VENDING anchor JD mapping
The anchor responsibilities remain AWS S3, AWS Glue, Redshift, data pipelines, ETL/ELT, sales/vending/payment data, Python, SQL, ERD/database/warehouse design, troubleshooting, and analytical communication. Evidence is defined in `JD_RESPONSIBILITY_EVIDENCE_MATRIX.md`.

## Banking JD expansion mapping
Financial use cases extend the platform with transaction lifecycle, settlement, reconciliation, batch/streaming, DQ, governance, security, monitoring, incident/RCA/recovery, financial modeling, lineage/catalog, CI/CD, and testing. They are domain use cases, not the project-name identity.

## Responsibilities → Evidence matrix
See `JD_RESPONSIBILITY_EVIDENCE_MATRIX.md`. Every capability is classified as planned, implemented, tested, and evidence-backed separately; Part 0 does not claim implementation of later AWS Parts.

## Source inventory
Planned source classes: portfolio-safe CSV/JSON/Excel-derived files, REST API, PostgreSQL/MySQL, vending machine events, payment events, and synthetic financial transaction events. Published datasets must be sanitized or synthetic.

## P0 / P1 / P2 scope
- **P0 — mandatory core:** S3, Glue/PySpark, Redshift, Python, SQL, dimensional modeling, DQ, reconciliation, incremental/idempotency, monitoring, failure/recovery, security basics, Terraform, CI/CD, evidence.
- **P1 — production-strength expansion:** orchestration, streaming lab, lineage/catalog depth, cost/performance tuning, governance controls, runbooks and incident workflow.
- **P2 — only when justified:** EMR, Iceberg, MWAA, DMS/CDC, Lake Formation depth or other services that produce meaningful evidence rather than tool-count inflation.

## Architecture
The target path is Sources → S3 zones → Glue/Catalog/PySpark → Contracts/DQ/Reconciliation/Tests → Redshift → CloudWatch/Incident/Recovery → Governance/Security/CI-CD/IaC. See `ARCHITECTURE.md` and the SVG evidence under `docs/images/01-architecture/`.

## Security / privacy boundary
No real customer PII, creator PII, credentials, access keys, OTPs, private connection strings, bank account details, tax IDs, or confidential company financial information may enter the public repository or screenshots. Financial/customer identities are synthetic or masked. IAM follows least privilege; secrets belong outside Git.

## Testing strategy
Testing is designed from requirements, not added at the end. Planned layers: schema/contract, transformation, SQL source-to-target, pytest automation, DQ dimensions, reconciliation, integration, E2E, negative/failure, incremental/idempotency, recovery/restartability, performance/volume, security permission tests, alert validation, regression, and UAT-style business acceptance.

## Reliability strategy
A successful technical run is insufficient. Reliability acceptance includes correctness, completeness, uniqueness, validity, freshness, reconciliation, observability, restartability, idempotency, controlled retry, quarantine, recovery, RCA, and recurrence prevention. Transient failures may retry; permanent data/schema/permission failures must fail or quarantine and alert.

## Missing Data Integrity & Truth Preservation NFR
Missingness is a first-class data-integrity concern. Project 09 must preserve the semantic difference between missing/NULL, empty string, whitespace-only, observed zero, false, unknown, not applicable, not collected, delayed, invalid, redacted, estimated and synthetic values. The only Raw/Bronze copy must never be overwritten by cleansing or imputation.

## Truth-preservation invariants
`Observed ≠ Estimated`, `Missing ≠ Zero`, `Unknown ≠ False`, `Empty String ≠ NULL`, `Not Applicable ≠ Missing Error`, `Invalid ≠ Missing`, `Redacted ≠ Unknown`, `Synthetic ≠ Real`, and `Technical SUCCESS ≠ Data SUCCESS`.

## Field criticality & DQ publication gate
Fields are classified as Critical Required, Required, Conditional Required, Optional, Derived, Delayed or Not Applicable. Missing Critical Required data must fail validation and block trusted/Gold publication. Required data fails or quarantines; Conditional Required is evaluated only when its condition is true; Optional absence is measured but does not fail by default; Derived fields remain NULL when inputs are insufficient unless a documented business rule exists; Delayed values remain pending with freshness monitoring.

A technical orchestration `SUCCESS` cannot override a failed data-quality or reconciliation gate.

## Acceptance criteria
Part 0 is accepted only when the canonical identity, requirements, JD matrix, source inventory, P0/P1/P2 scope, architecture, security boundary, testing strategy, reliability strategy, screenshot plan, repository plan, cost plan, and Definition of Done exist and an automated validation proves the artifacts are internally consistent.

## Screenshot / evidence plan
Evidence must be captured while work happens. Part 0 requires architecture visual, JD matrix, acceptance matrix, screenshot plan, validation output, and manifest. Later Parts add real service screenshots/logs/results. See `SCREENSHOT_EVIDENCE_PLAN.md`.

## Repository / folder plan
See `REPOSITORY_STRUCTURE.md`. The repository separates data contracts, source fixtures, infrastructure, transformations, warehouse SQL, monitoring, tests, docs, and portfolio evidence.

## Cost-awareness plan
AWS resources must be sized for portfolio evidence, tagged, observed, and stopped/deleted when not needed. Prefer bounded datasets and staged scale tests. No optional AWS service is added without evidence value. See `COST_AWARENESS_PLAN.md`.

## Definition of Done
A Part is CLOSED only when applicable implementation/run/test/DQ/reconciliation/failure/recovery/regression/security/evidence/redaction/docs/JD-mapping gates pass. For Part 0, implementation means design/repository artifacts and automated validation; cloud runtime gates are not yet applicable and must not be falsely claimed.
