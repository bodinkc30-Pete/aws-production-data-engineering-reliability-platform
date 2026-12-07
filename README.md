## Offline engineering upgrade - 7 December 2026

Locked Python 3.12 regression runtime; 659 local tests passed (640 baseline + 19 new). Eight recovery reconciliation defects fixed, and a separate local PyArrow Parquet-to-DuckDB handoff demonstrates transactional rollback, retry, idempotent rerun, late-record backfill and conflict rejection. [Engineering evidence](evidence/engineering-upgrade-20261207/EVIDENCE.md) | [Incident runbook](runbooks/engineering-curated-ops.md). Local alerts only; no fresh AWS execution. Hosted CI recovered: 29 jobs passed, 2 authenticated conditional jobs skipped ([run 47810797324](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/47810797324)).

## Current public checkpoint (reviewed 2026-09-18)

## Evidence follow-up - 3 December 2026

Fresh local regression: 640/640 passed after correcting missing dbt artifact preparation and isolating dependency files from the safety scanner. Initial failed run preserved. [Local RCA and recovery proof](docs/maintenance/LOCAL_REGRESSION_RECOVERY_20261203.md).

Hosted CI 47082593016 on 3 Dec: 640 tests passed, Terraform validate passed; authenticated Terraform and OIDC skipped. All 29 historical PNGs visually reviewed. No new AWS runtime claimed. [Evidence and limitations](docs/maintenance/FOLLOWUP_ACCEPTANCE_20261203.md).


The latest public hosted-CI run **35141237575** at commit **4913eed** completed the regression suite with **640 passed**. The OIDC claim-proof step was skipped in that run, so this is not fresh proof of an AWS deployment.

The maintenance baseline records **612 regression tests** at **v2.0.1**; that older checkpoint is retained for traceability. The historical Part 11 “no remote” statement refers to an earlier milestone and should not be read as the current CI status.

# AWS Production Data Engineering & Reliability Platform

> AWS Data Engineering portfolio for **Retail / Vending / Payment** data, centered on **SQL + Python** pipelines and production-style reliability on AWS.

## Data Engineer focus

**Core stack:** SQL | Python | AWS Glue | Amazon S3 | Amazon Redshift | ETL / ELT | Data Warehouse | Data Modeling / ERD

**Supporting stack:** PySpark | dbt | Airflow | Terraform / IaC | Kinesis | DMS / CDC | Data Quality | CI/CD | Monitoring | Reliability

**Business flow:** multi-source retail, vending and payment data -> ingestion -> transformation -> quality validation -> warehouse / marts -> analytics and operational monitoring.

This repository is designed to demonstrate the responsibilities commonly expected from an AWS Data Engineer: building and maintaining data pipelines, transforming data with SQL/Python, loading a warehouse, validating data quality, and operating reliable workflows.


## Recruiter quick evidence

| JD-relevant skill | Evidence in this repository | Direct proof |
|---|---|---|
| SQL + Data Warehouse | Staging, core/mart transforms, warehouse modeling and reconciliation | [Warehouse SQL](sql/part-04/02_transform_core_and_marts.sql) |
| Python + AWS Glue / PySpark | Raw-to-Bronze-to-Silver transformation logic | [Glue/PySpark job](src/glue/p09_bronze_silver.py) |
| Amazon S3 + Redshift | AWS ingestion and warehouse implementation evidence | [S3 ingestion](docs/part-02/PART_02_AWS_INFRA_AND_RAW_INGESTION.md) / [Redshift warehouse](docs/part-04/PART_04_CLOSURE_REPORT.md) |
| dbt + ELT | Staging, intermediate and mart SQL models with tests/docs | [dbt model](analytics/dbt/p09_analytics/models/intermediate/int_order_enriched.sql) |
| Airflow orchestration | Pipeline DAG, dependencies and operational workflow | [Airflow DAG](dags/part29_p09_pipeline.py) |
| Data Quality | SQL validation, reconciliation and quality gates | [Data Quality SQL](sql/part-05/data_quality_validation.sql) |
| Terraform / IaC | AWS infrastructure definitions and validation | [Terraform](infra/terraform) |
| CI/CD + Reliability | Regression, policy, finalization and maintenance-health gates | [GitHub Actions](.github/workflows/ci.yml) |

These links point to implemented portfolio evidence. They do not claim ownership of an employer production environment.

[View verified GitHub presentation screenshots](docs/maintenance/GITHUB_PORTFOLIO_PRESENTATION_EVIDENCE.md).

**Public data policy:** company/client names may be shown as business context, but non-public company data, real customer/transaction records, PII, credentials, private cloud identifiers, and confidential commercial terms are forbidden. See [Public Data Policy](docs/PUBLIC_DATA_POLICY.md).

## Project identity

- **Primary cloud:** AWS
- **Primary career target:** Data Engineer / Cloud Data Engineer
- **Anchor JD:** SUN VENDING TECHNOLOGY PUBLIC COMPANY LIMITED - Data Engineer (Hybrid)
- **Anchor use case:** Retail / E-commerce / Vending / Payment
- **JD-aligned core:** Data Pipeline, ETL / ELT, SQL, Python, AWS Glue, Amazon S3, Amazon Redshift, Data Warehouse, ERD / Data Modeling
- **JD expansion use case:** Synthetic Banking / Financial data
- **Secondary track:** Data Tester / ETL Tester / Data QA / Data Quality / Data Reliability

The formal project identity is industry-neutral. Domain datasets are evidence use cases, not the project name.

## Engineering lifecycle

`DESIGN -> BUILD -> RUN -> TEST -> BREAK -> DETECT -> DIAGNOSE -> CONTAIN -> FIX -> RECOVER -> VERIFY -> RCA -> PREVENT -> MONITOR -> CAPTURE EVIDENCE`

A technical job status of `SUCCESS` does not by itself mean data is trustworthy.

## Truth Preservation

This platform preserves the distinction between missing, empty, whitespace-only, zero, false, unknown, not-applicable, delayed, invalid, redacted, estimated and synthetic values.

Core invariants: `Observed != Estimated` | `Missing != Zero` | `Unknown != False` | `Synthetic != Real` | `Technical SUCCESS != Data SUCCESS`.

## Architecture

See [docs/part-00/ARCHITECTURE.md](docs/part-00/ARCHITECTURE.md).
## Current status

| Part | Scope | Status |
|---|---|---|
| Part 0 | Requirements, JD Mapping & Project Architecture | CLOSED / REVALIDATED |
| Part 1 | Realistic Source Systems & Portfolio-Safe Data | CLOSED |
| Part 2 | AWS Infrastructure & Raw Ingestion | CLOSED |
| Part 3 | Glue, Spark & Data Transformation | CLOSED - 3-round acceptance passed |
| Part 4 | Redshift Warehouse & Data Modeling | CLOSED - 3-round acceptance passed |
| Part 5 | Data Testing, QA & Data Quality Engineering | CLOSED - 3-round acceptance passed |
| Part 6 | Batch, Incremental, Streaming & Orchestration | CLOSED - 3-round acceptance passed |
| Part 7 | Pipeline Reliability & Failure Lab | CLOSED - 3-round acceptance passed |
| Part 8 | Monitoring, Incident, RCA & Recovery | CLOSED - 3-round acceptance passed |
| Part 9 | Performance, Scale & Cost Engineering | CLOSED - 3-round acceptance passed |
| Part 10 | Security, Governance & Banking Controls | CLOSED - 3-round acceptance passed |
| Part 11 | Production Acceptance, CI/CD & Portfolio Evidence | CLOSED - 3-round acceptance passed |

## Part 1 evidence

- 23 Golden synthetic datasets and 15 Truth Preservation bad-data fixtures
- Source contracts, data dictionary, PII classification and missingness baseline
- 8/8 automated tests PASS
- Sensitive-data scan PASS

## Part 2 evidence

- Terraform validate/plan and private encrypted S3 lake
- Six S3 zones: Raw / Bronze / Silver / Gold / Rejected / Quarantine
- 23/23 source datasets uploaded with audit metadata
- Anonymous GET denied; public access block PASS
- Part 2 validator 13/13 PASS
- No custom domain / Route 53 required

See [docs/part-02/PART_02_CLOSURE_REPORT.md](docs/part-02/PART_02_CLOSURE_REPORT.md).
## Part 3 evidence

- AWS Glue 5.0 PySpark job: `SUCCEEDED`
- Six representative datasets transformed Raw เนยโ€ Bronze เนยโ€ Silver
- Payments integration: 7 input เนยโ€ 3 Silver + 4 Quarantine
- Duplicate detection: 1 row; parse-to-NULL detection: 1 row
- Glue DQ Bronze: expected FAIL behavior, score 0.75
- Glue DQ Silver: 6/6 PASS, score 1.0
- Athena proof: 3 Silver payment rows, 1 legitimate zero, 0 NULL amounts
- Final Glue Catalog: exactly 12 meaningful Bronze/Silver tables
- Crawler sampling mismatch diagnosed and corrected by full recrawl
- Catalog noise tables removed and prevention encoded in orchestration
- CloudWatch runtime/log evidence captured and reviewed

See [docs/part-03/PART_03_GLUE_SPARK_TRANSFORMATION.md](docs/part-03/PART_03_GLUE_SPARK_TRANSFORMATION.md) and [docs/part-03/PART_03_CLOSURE_REPORT.md](docs/part-03/PART_03_CLOSURE_REPORT.md).

## Part 4 evidence เนโฌโ€ Redshift Warehouse & Data Modeling

- Redshift Serverless runtime bounded to 4 RPU base / 4 RPU max, private access and SSL required
- 23 / 23 Golden sources loaded by exact S3 object to prevent bad-fixture contamination
- 61 DDL + 46 staging COPY + 67 core/mart/audit statements completed
- 57 warehouse tables and 27 / 27 required core target models populated
- Sourceเนยโ€staging row counts reconciled for all 23 datasets
- Orders / payments / transactions / settlements / vending Golden totals each reconciled to `300.00`
- Required modeled FK nulls = 0; reconciliation PASS; publication gate = `PUBLISHED`
- Truth-preserving N/A branch row used because no branch source exists; no branch invented
- After evidence capture: Portfolio Redshift workgroups = 0, namespaces = 0, temporary runtime IAM role absent

![Part 4 Redshift runtime evidence](docs/images/05-warehouse/part4-redshift-runtime-evidence.png)

*Runtime proof: bounded private Redshift Serverless execution, statement counts, model count and source coverage.*

![Part 4 reconciliation and publication evidence](docs/images/05-warehouse/part4-reconciliation-publication.png)

*Reliability proof: technical execution is not enough; source truth reconciles before warehouse publication.*

![Part 4 warehouse model and control flow](docs/images/05-warehouse/part4-warehouse-erd.png)

*Modeling proof: 23-source staging feeds core dimensions/facts and business marts with explicit truth-preservation controls.*

See [docs/part-04/MODELING_DECISIONS.md](docs/part-04/MODELING_DECISIONS.md), [docs/part-04/ERD.md](docs/part-04/ERD.md) and [docs/part-04/PART_04_CLOSURE_REPORT.md](docs/part-04/PART_04_CLOSURE_REPORT.md).

## Part 5 evidence - Data Testing, QA & Data Quality Engineering

- pytest automation: **67 / 67 PASS**, 0 failures, 0 errors
- Golden source contracts: **23 / 23 PASS**
- Negative lab: **15 / 15 expected behaviours verified**; 14 defects detected + 1 valid optional NULL accepted
- Missed negative failures: **0**
- Missingness regression, schema/contract, SQL, transformation, source-to-target, reconciliation, integration, E2E, regression and UAT-style coverage
- Regression report: `PASS`; UAT-style report: `PASS`
- Part 5 creates no AWS compute and reuses committed Part 3/4 runtime evidence
- Initial pytest collection failure is retained as troubleshooting evidence; corrected canonical JUnit result is 67/67 PASS

![Part 5 quality test summary](docs/images/06-testing/part5-quality-test-summary.png)

*QA proof: automated coverage spans source contracts, transformations, SQL/source-to-target reconciliation and UAT-style acceptance.*

![Part 5 negative test lab](docs/images/06-testing/part5-negative-test-lab.png)

*Negative-test proof: bad data is successful only when the control detects it; optional missingness is not treated as a false positive.*

![Part 5 defect regression proof](docs/images/06-testing/part5-defect-regression-proof.png)

*Production-thinking proof: failure -> diagnosis -> fix -> retest -> regression -> retained evidence.*

See [docs/part-05/TEST_STRATEGY.md](docs/part-05/TEST_STRATEGY.md), [docs/part-05/TEST_PLAN.md](docs/part-05/TEST_PLAN.md), [docs/part-05/TEST_SUMMARY.md](docs/part-05/TEST_SUMMARY.md) and [docs/part-05/PART_05_CLOSURE_REPORT.md](docs/part-05/PART_05_CLOSURE_REPORT.md).

## Part 6 evidence - Batch, Incremental, Streaming & Orchestration

- Stateful watermark/checkpoint incremental engine with idempotent replay
- Local Part 6 pytest: **16 / 16 PASS**
- Batch 1 accepted 3 records; rerun accepted 0 new rows and detected 3 duplicates
- Batch 2 accepted 1 new row and detected 1 duplicate
- Failure before checkpoint leaves watermark unchanged
- Late data detected before backfill; backfill does not rewind watermark
- `ZERO_EVENT` remains distinct from `MISSING_EVENT`
- Step Functions execution: `SUCCEEDED` with `publication=PUBLISHED`
- EventBridge schedule: `rate(1 day)`, one target, intentionally disabled during evidence capture for cost safety
- Kinesis ON_DEMAND validation: **3 put / 3 read**, including one explicit zero event
- Authenticated teardown evidence: state machines 0, rules 0, streams 0, Part 6 IAM roles 0, temp S3 objects 0, cleanup errors 0

![Part 6 incremental and idempotency](docs/images/07-monitoring/part6-incremental-idempotency.png)

*Incremental proof: checkpoint safety, replay idempotency, late-data handling and safe backfill.*

![Part 6 orchestration and streaming](docs/images/07-monitoring/part6-orchestration-streaming.png)

*Orchestration proof: scheduled-batch wiring, successful Step Functions execution and Kinesis round-trip.*

![Part 6 teardown and cost safety](docs/images/07-monitoring/part6-teardown-cost-safety.png)

*Cost-control proof: temporary runtime resources were removed after evidence capture.*

See [docs/part-06/PART_06_BATCH_INCREMENTAL_STREAMING_ORCHESTRATION.md](docs/part-06/PART_06_BATCH_INCREMENTAL_STREAMING_ORCHESTRATION.md) and [docs/part-06/PART_06_CLOSURE_REPORT.md](docs/part-06/PART_06_CLOSURE_REPORT.md).


## Part 7 evidence - Pipeline Reliability & Failure Lab

- Failure Lab covers **17 / 17** Master Handoff incident classes
- Missing-data corruption coverage: **15 / 15** fixtures verified
- Part 7 pytest: **11 / 11 PASS**
- 17 machine-readable incident logs retain expected behavior, actual behavior, detection and incident record
- Signature silent-data-failure proof: technical `SUCCEEDED` + required field `MISSING` -> DQ `FAIL` -> Gold `BLOCKED`
- Authenticated AWS failure proof: **3 / 3 PASS** (S3 404, Glue EntityNotFound, Redshift Data API failure)
- No Glue DPU or Redshift Serverless compute was created solely to manufacture failure evidence
- Authenticated final resource check: Part 7 Glue jobs 0, Redshift workgroups 0
- IAM AccessDenied, API timeout, DB unavailable and Spark skew/OOM remain explicitly disclosed deterministic simulations where forcing a real failure would require permission changes or unnecessary infrastructure

![Part 7 failure coverage](docs/images/08-incidents/part7-failure-coverage.png)

*Reliability proof: all required failure classes are detected with explicit simulation boundaries.*

![Part 7 silent data failure signature](docs/images/08-incidents/part7-silent-failure-signature.png)

*Truth-preservation proof: technical job completion does not imply data correctness or publication eligibility.*

![Part 7 incident detection matrix](docs/images/08-incidents/part7-incident-matrix.png)

*Failure-lab proof: real/local failures and deterministic service simulations are distinguished rather than conflated.*

![Part 7 authenticated AWS failure proof](docs/images/08-incidents/part7-authenticated-aws-failure-proof.png)

*Cloud proof: authenticated low-cost S3, Glue and Redshift control-plane failures were observed without creating compute solely to fail.*

See [docs/part-07/PART_07_PIPELINE_RELIABILITY_FAILURE_LAB.md](docs/part-07/PART_07_PIPELINE_RELIABILITY_FAILURE_LAB.md), [docs/part-07/INCIDENT_MATRIX.md](docs/part-07/INCIDENT_MATRIX.md) and [docs/part-07/PART_07_CLOSURE_REPORT.md](docs/part-07/PART_07_CLOSURE_REPORT.md).

## Part 8 evidence - Monitoring, Incident, RCA & Recovery

- Local monitoring/recovery tests: **8 / 8 PASS**
- Technical SUCCEEDED is tracked separately from data FAIL
- Incident publication gate: BLOCKED
- NULL / EMPTY / INVALID / missing-rate telemetry implemented
- Deterministic data defect: NO_RETRY_FIX_ROOT_CAUSE
- Controlled corrected-source backfill: reconciliation PASS, publication PUBLISHED
- Canonical Part 8 pytest: **13 / 13 PASS**
- Authenticated CloudWatch proof: `DataSuccess=0 -> ALARM -> recovery -> DataSuccess=1 -> OK`
- CloudWatch incident + recovery log events: **2**
- Authenticated final resource check: alarms 0, log groups 0, resources remaining 0

![Part 8 monitoring incident dashboard](docs/images/09-recovery/part8-monitoring-incident-dashboard.png)

*Monitoring proof: technical success is tracked separately from data success, with missingness and DQ signals visible.*

![Part 8 alert RCA recovery](docs/images/09-recovery/part8-incident-rca-recovery.png)

*Recovery proof: deterministic data defects are fixed through explicit source correction, backfill and reconciliation rather than retry or imputation.*

![Part 8 CloudWatch alarm recovery](docs/images/09-recovery/part8-cloudwatch-alarm-recovery.png)

*Cloud proof: authenticated CloudWatch monitoring observed `ALARM -> OK`, then temporary alarm/log resources were removed.*

See [docs/part-08/PART_08_MONITORING_INCIDENT_RCA_RECOVERY.md](docs/part-08/PART_08_MONITORING_INCIDENT_RCA_RECOVERY.md), [docs/part-08/INCIDENT_RCA.md](docs/part-08/INCIDENT_RCA.md), and [docs/part-08/RUNBOOK.md](docs/part-08/RUNBOOK.md).
## Part 9 evidence - Performance, Scale & Cost Engineering

- Local synthetic scale benchmark: **100K -> 1M -> 10M rows**
- 10M partitioned query: **2.30x faster** with **91.72% fewer target bytes**
- DQ/profiling overhead measured explicitly: **98.36%** at the 10M local synthetic scale
- Hot-key skew max/mean: **6.59x -> 1.01x** after salting (**84.68% improvement**)
- Authenticated AWS Glue 5.0 proof: **1,000,000 rows**, 2 -> 10 partitions, **69s**, **139 DPUSeconds**
- Authenticated Redshift Serverless proof: **1,000,000 rows** in baseline and tuned tables
- Redshift baseline median: **51.241 ms**; tuned median: **54.595 ms**
- Tuned physical design was **6.55% slower** for this workload; result retained as evidence that tuning must be measured
- Canonical Part 9 pytest: **10 / 10 PASS**
- Authenticated final Redshift resource check: **resources remaining 0**

![Part 9 scale partition benchmark](docs/images/10-performance/part9-scale-partition-benchmark.png)

![Part 9 skew Glue performance](docs/images/10-performance/part9-skew-glue-performance.png)

![Part 9 Redshift tuning cost](docs/images/10-performance/part9-redshift-tuning-cost.png)

See [docs/part-09/PART_09_PERFORMANCE_SCALE_COST_ENGINEERING.md](docs/part-09/PART_09_PERFORMANCE_SCALE_COST_ENGINEERING.md), [docs/part-09/COST_AWARENESS.md](docs/part-09/COST_AWARENESS.md), and [docs/part-09/PART_09_CLOSURE_REPORT.md](docs/part-09/PART_09_CLOSURE_REPORT.md).
## Part 10 evidence - Security, Governance & Banking Controls

- Canonical Part 10 governance pytest: **12 / 12 PASS**
- S3 controls verified: **AES256**, versioning enabled, public exposure controls enabled
- Lifecycle evidence: **14-day current / 3-day noncurrent** portfolio retention
- Glue Catalog present with crawler lineage enabled
- Business glossary, critical-data ownership, data access matrix, lineage/provenance and traceability artifacts completed
- Truth Preservation keeps semantic states distinct and preserves observed-vs-estimated provenance
- Positive authenticated AWS reads passed; a negative role-transition path produced a real `AccessDenied`
- Lake Formation is reviewed but **not claimed as enforced**
- Temporary test resources: **0 remaining** in the final live check
- No sensitive values are captured in portfolio evidence

![Part 10 control posture](docs/images/11-security-governance/part10-control-posture.png)

![Part 10 governance truth preservation](docs/images/11-security-governance/part10-governance-truth-preservation.png)

![Part 10 permission and cleanup](docs/images/11-security-governance/part10-permission-cleanup.png)

See [docs/part-10/PART_10_SECURITY_GOVERNANCE_BANKING_CONTROLS.md](docs/part-10/PART_10_SECURITY_GOVERNANCE_BANKING_CONTROLS.md), [docs/part-10/BUSINESS_GLOSSARY.md](docs/part-10/BUSINESS_GLOSSARY.md), [docs/part-10/DATA_ACCESS_MATRIX.md](docs/part-10/DATA_ACCESS_MATRIX.md), and [docs/part-10/PART_10_CLOSURE_REPORT.md](docs/part-10/PART_10_CLOSURE_REPORT.md).

## Truth Preservation / Silent Data Failure Case Study

A controlled synthetic incident proves that **technical `SUCCEEDED` does not imply data success**.

1. **Baseline** เนโฌโ€ 2 records, missing required amount rate `0.0`, amount total `300.00`, publication `PUBLISHED`.
2. **Injection** เนโฌโ€ a third record arrives with the required amount missing.
3. **DQ failure** เนโฌโ€ technical status remains `SUCCEEDED`, but data status becomes `FAIL`; missing rate rises to `0.3333`.
4. **Containment** เนโฌโ€ publication becomes `BLOCKED`; the missing monetary fact is not converted to zero and is not inferred.
5. **Monitoring / RCA** เนโฌโ€ the missing-rate anomaly is detected; root cause is a deterministic source-data defect, so automatic retry is rejected.
6. **Fix / backfill** เนโฌโ€ an explicit corrected synthetic source record is received and backfilled.
7. **Reconciliation** เนโฌโ€ source and target return to 3 rows, amount totals reconcile at `350.00`, and missing required amounts return to `0`.
8. **Regression / prevention** เนโฌโ€ the incident signature is retained in automated tests and strengthens required-field contracts, DQ publication gates, monitoring, reconciliation and the recovery runbook.

Evidence: [Part 8 monitoring and recovery](docs/part-08/PART_08_MONITORING_INCIDENT_RCA_RECOVERY.md), [final incident/RCA/recovery](docs/part-11/FINAL_INCIDENT_RCA_RECOVERY.md), and machine-readable recovery evidence under `evidence/part-08/`.
## Part 11 evidence - Production Acceptance, CI/CD & Portfolio Evidence

- Final full-project regression: **164 / 164 PASS**
- Production-style E2E acceptance: **PASS** across DQ, regression, UAT, silent-failure containment, recovery/reconciliation, performance and security/governance gates
- Final source portfolio: **23 Golden datasets / 15 bad-data fixtures**
- GitHub Actions workflow includes regression, production-style acceptance and Terraform fmt/validate on CI paths
- Authenticated Terraform plan/apply is **manual-only** and GitHub Environment gated; AWS identifiers and credentials are not hardcoded
- Terraform `fmt -check` and `validate`: **PASS**
- Final local Terraform plan is **not claimed PASS** because the AWS login session had expired
- Remote GitHub Actions execution is **not claimed** because this repository has no Git remote configured
- SUN VENDING remains the **Anchor JD**; banking/financial scenarios remain synthetic expansion evidence

![Part 11 final acceptance](docs/images/13-final-results/part11-final-acceptance.png)

![Part 11 silent failure recovery](docs/images/13-final-results/part11-silent-failure-recovery.png)

![Part 11 CI/CD portfolio boundary](docs/images/13-final-results/part11-cicd-portfolio-boundary.png)

See [Final Acceptance Report](docs/part-11/FINAL_ACCEPTANCE_REPORT.md), [Portfolio Evidence Index](docs/part-11/PORTFOLIO_EVIDENCE_INDEX.md), [JD to Evidence Mapping](docs/part-11/JD_TO_EVIDENCE_MAPPING.md), and [Part 11 Closure Report](docs/part-11/PART_11_CLOSURE_REPORT.md).

**Canonical roadmap complete:** Part 0 through Part 11 are closed. This platform is portfolio-ready within the explicitly documented evidence boundaries.
## Extended Phase 2 ? Implemented Evidence

Extended Phase 2 deepens the canonical Part 0-11 platform with production-style controls while preserving the distinction between deterministic local/CI evidence, validated AWS design, and authenticated AWS runtime evidence.

| Part | Scope | Status |
|---:|---|---|
| Part 12 | Repository Release & GitHub Remote Governance | **CLOSED** |
| Part 13 | Branch Protection, PR Quality Gates & CODEOWNERS | **CLOSED** |
| Part 14 | DEV / TEST / PROD Environment Separation | **CLOSED** |
| Part 15 | Terraform Modules, State & Drift Engineering | **CLOSED** |
| Part 16 | OIDC Federation & IAM Boundaries | **CLOSED** |
| Part 17 | Event-Driven S3 Ingestion | **CLOSED** |
| Part 18 | Kinesis Streaming Reliability | **CLOSED** |
| Part 19 | DMS CDC Engineering | **CLOSED** |
| Part 20 | Schema Registry & Contract Evolution | **CLOSED** |
| Part 21 | Replay, Backfill & Reprocessing | **CLOSED** |
| Part 22 | Dead Letter / Poison Event Operational Routing | **CLOSED** |
| Part 23 | Apache Iceberg Lakehouse | **CLOSED** |
| Part 24 | Athena Optimization & Partition Projection | **CLOSED** |
| Part 25 | dbt Core Transformation, Tests & Documentation | **CLOSED** |
| Part 26 | Redshift SCD2 / MERGE Dimensional Modeling | **CLOSED** |
| Part 27 | Redshift Workload & Materialized View Engineering | **CLOSED** |
| Part 28 | Cross-Engine Reconciliation | **CLOSED** |
| Part 29 | Airflow / MWAA Orchestration | **CLOSED** |
| Part 30 | Data Observability, SLI / SLO & Error Budgets | **CLOSED** |
| Part 31 | Automated Incident Routing & Runbook Automation | **CLOSED** |
| Part 32 | OpenLineage Metadata & Impact Analysis | **CLOSED** |
| Part 33 | Data Contract CI/CD & Breaking-Change Prevention | **CLOSED** |
| Part 34 | Lake Formation Fine-Grained Governance | **CLOSED** |
| Part 35 | KMS & Secret Lifecycle Hardening | **CLOSED** |
| Part 36 | Backup, Restore & Disaster Recovery | **CLOSED** |
| Part 37 | FinOps, Cost Anomaly & Resource Attribution | **CLOSED** |
| Part 38 | Enterprise Acceptance v2 & Portfolio Release | **CLOSED ? 3-round acceptance** |

### Enterprise Acceptance v2

Extended Phase 2 is **CLOSED**: Parts 12-38 are individually closed and Part 38 cross-wave acceptance is the final release gate.

Part 38 aggregates Parts 12-37 closure records, Parts 17-37 failure labs, full cross-wave regression, CI/CD, portfolio documentation, JD mapping, security/DR/FinOps evidence and explicit claim boundaries. Final Phase 2 closure is not declared until the Part 38 implementation commit and separate closure commit both pass remote GitHub Actions.

See [Part 38 Final Enterprise Acceptance v2](docs/part-38/FINAL_ENTERPRISE_ACCEPTANCE_V2.md), [Portfolio Evidence Index v2](docs/part-38/PORTFOLIO_EVIDENCE_INDEX_V2.md), [JD to Evidence Mapping v2](docs/part-38/JD_TO_EVIDENCE_MAPPING_V2.md), and [Phase 2 Release Notes](RELEASE_NOTES_PHASE2_v2.0.0.md).

## Cost controls

This platform avoids unnecessary always-on infrastructure. Part 3 uses bounded Glue execution (`G.1X`, 2 workers, 10-minute timeout, no automatic Glue job retry). Part 4 used temporary private Redshift Serverless at 4 RPU base/max with a 1 RPU-hour daily deactivate limit, then removed the workgroup, namespace and temporary runtime IAM role after evidence capture. No custom domain is required.

This repository does not claim a current credit balance or exact bill amount; billing review is kept separate from engineering evidence.

## Evidence policy

Machine-readable AWS evidence is captured during each Part and sanitized before publication. Credentials, access keys, OTPs, personal data, and confidential company information must never be committed or shown.

## Source of Truth

`PROJECT_09_AWS_PRODUCTION_DATA_ENGINEERING_RELIABILITY_PLATFORM_FINAL_HANDOFF_2026-09-16.md`

The platform is COMPLETE. Part 0-38 are CLOSED and Extended Phase 2 is CLOSED. The 2026-09-11 handoff remains historical only; do not restart Part 0 or invent Part 39 without an explicitly approved new roadmap. See [Maintenance Runbook](docs/maintenance/MAINTENANCE_RUNBOOK.md). The internal immutable maintenance baseline is v2.0.1 at commit 653e230. The public GitHub repository is published from a sanitized current-tree snapshot and intentionally excludes private Git history containing historical cloud-account identifiers.

## Evidence audit — 4 December 2026

dbt preparation completed and 640 regression tests passed. The acceptance log reports recovery_and_reconciliation_passed=true. The workflow overview includes policy checks; a skipped OIDC claim job is not counted as an authenticated cloud check.

[Evidence register, execution scope and remaining gaps](docs/maintenance/evidence-audit-20261204/EVIDENCE.md) | [Original CI run](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/47111254816) | [Selected execution log](docs/maintenance/evidence-audit-20261204/selected-execution-log.txt)

![Actual GitHub Actions screenshot](docs/maintenance/evidence-audit-20261204/ci-direct.png)

The linked register distinguishes native UI screenshots, log-view captures, simulations and unverified production controls.
