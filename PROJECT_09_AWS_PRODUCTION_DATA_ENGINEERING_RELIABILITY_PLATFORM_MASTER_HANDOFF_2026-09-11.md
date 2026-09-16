# PROJECT 09 — AWS Production Data Engineering & Reliability Platform
## MASTER PROJECT HANDOFF / SOURCE OF TRUTH
**Version:** 2026-09-11  
**Project ID:** P09  
**Canonical Project Name:** Project 09 — AWS Production Data Engineering & Reliability Platform  
**Canonical Naming Rule:** Use this project name in the Master Handoff, README title, architecture title, portfolio documentation, evidence indexes, and other formal project references. Retail / E-commerce / Vending / Payment and Synthetic Banking / Financial remain domain use cases / JD expansions, not the project-name identity.  
**Primary Cloud:** AWS  
**Primary Career Target:** Data Engineer / Cloud Data Engineer  
**Secondary Capability Track:** Data Tester / ETL Tester / Data QA / Data Quality / Data Reliability  
**Anchor JD:** SUN VENDING TECHNOLOGY PUBLIC COMPANY LIMITED — Data Engineer (Hybrid)  
**Banking Expansion Context:** Arise by INFINITAS / Krungthai ecosystem, KTC, banking and financial-data engineering roles  
**Execution Rule:** Complete one whole Part at a time. No A/B/C subdivision.

---

# 0. AUTO-START INSTRUCTION FOR THE RECEIVING CHAT

> **This file itself is the first-chat instruction.**
>
> When this file is uploaded into the Project 09 chat, the receiving assistant must:
>
> 1. Read this entire file before changing code, cloud resources, folders, documentation, or configuration.
> 2. Treat this file as the canonical **Source of Truth / Master Handoff** for Project 09 unless the user explicitly replaces it with a newer master file.
> 2a. Treat `PROJECT_09_MISSING_DATA_INTEGRITY_TRUTH_PRESERVATION_ADDENDUM_2026-09-11.md` as a mandatory cross-cutting standard merged into this Source of Truth. It adds no Part and may not weaken any existing requirement.
> 3. Preserve the project boundary: Project 09 is an **AWS production-grade Data Engineering & Reliability platform project** with an industry-neutral project identity. Retail / E-commerce / Vending / Payment remains the anchor domain use case, with Synthetic Banking / Financial as a JD-expansion domain use case; neither domain family should redefine the canonical project name.
> 4. Preserve SUN VENDING as the **Anchor JD**. Banking requirements are an expansion and must not remove or weaken the SUN VENDING requirements.
> 5. Work **one complete Part at a time**: Part 0 → close acceptance → Part 1 → close acceptance → … → Part 11.
> 6. **Do not split a Part into 0A/0B/0C or similar user-facing sub-parts.**
> 7. Within the active Part, perform all implementation, run, test, troubleshooting, evidence capture, documentation, and acceptance work that reasonably belongs to that Part.
> 8. Use remote/computer control when available and authorized. Actions outside the user's order, major destructive changes, large moves/deletes, new installs/uninstalls, or major configuration changes still require confirmation. Never handle passwords, OTPs, credentials, or financial transactions on the user's behalf.
> 9. Never claim a service, test, skill, or hands-on experience was completed unless it was actually built/run/tested and evidence exists.
> 10. If a cloud billing/identity/OTP/card verification step requires the user, stop only at that exact step, explain precisely what the user must do, and continue after confirmation.
> 11. Before declaring a Part closed, enforce the **Part Closure Gate** in this file.
> 12. At the end of every completed Part, report: what was built, tests run, failures injected, fixes/recovery, screenshots captured, README/docs updated, JD capabilities proven, and whether the Part is formally CLOSED.
>
> **Automatic first task after reading:** Start **Project 09 — Part 0** as a whole Part, following this file. Do not jump to later Parts.

If the platform requires a text message in addition to the attachment, the exact fallback first message is:

> `อ่านไฟล์นี้ทั้งไฟล์ ถือเป็น Source of Truth ของ Project 09 และเริ่มทำ Part 0 ให้เสร็จทั้งหมดตามกติกาในไฟล์ โดยไม่แบ่งเป็น Part ย่อย`

---

# 1. PROJECT PURPOSE

Build a **production-grade AWS Data Engineering portfolio project** that demonstrates two things at the same time:

1. Direct alignment with the SUN VENDING Data Engineer JD:
   - Data Pipeline
   - ETL / ELT
   - Sales
   - Vending / machine data
   - Payment transactions
   - AWS S3
   - AWS Glue
   - Amazon Redshift
   - Database / Data Warehouse design
   - ERD
   - Python
   - SQL
   - analytical and stakeholder communication
   - troubleshooting and production support

2. Banking / financial-data readiness:
   - transactions
   - accounts
   - settlement
   - lending/deposit concepts
   - batch + streaming
   - Data Quality
   - reconciliation
   - governance
   - security
   - monitoring
   - incident / RCA / recovery
   - auditability
   - testing / QA discipline

**Core principle:** Cloud tools are not the goal. The project must prove transferable Data Engineering fundamentals.

---

# 2. PORTFOLIO STORY

```text
RaveUp / PawChoice-derived business patterns
        +
Synthetic Vending Domain
        +
Synthetic Financial Domain
        ↓
Files / API / Database / Event Streams
        ↓
Amazon S3
Raw / Bronze / Silver / Gold / Quarantine
        ↓
Glue Data Catalog + Glue / PySpark
        ↓
Data Contracts + DQ + Reconciliation + Tests
        ↓
Amazon Redshift
        ↓
Business / Financial Data Products
        ↓
Monitoring + Alerts + Incident + RCA + Recovery
        ↓
Governance + Security + CI/CD + IaC
```

The README must let a hiring manager understand this story within seconds.

---

# 3. BUSINESS DATA SCOPE

## 3.1 Portfolio-safe real-world-derived patterns
Use sanitized or synthetic derivatives of the user's actual business patterns where appropriate:

- Orders / sales
- Shop analytics
- Campaign / ads
- Product / SKU
- Influencer / creator
- LIVE commerce
- Payment / compensation
- Campaign performance

**Never publish real PII or company-confidential data.**

## 3.2 Synthetic vending domain
At minimum:

- vending_machine
- machine_event
- machine_sale
- machine_inventory
- store / location
- product / SKU
- payment event

## 3.3 Synthetic financial extension
At minimum:

- customer
- account
- merchant
- transaction
- card transaction
- payment
- settlement
- daily account balance
- deposit
- loan
- loan repayment

All public banking data must be synthetic and clearly labeled as such.

---

# 4. CORE DATA ENGINEERING CAPABILITIES — MANDATORY

Project 09 must contain hands-on evidence for as many of these as applicable:

- SQL
- Python
- ETL / ELT
- Data ingestion
- File / API / database integration
- Batch processing
- Streaming / event processing
- Data cleaning / standardization
- Data transformation
- Data modeling
- ERD / PK / FK / relationships
- Dimensional modeling
- Data Lake
- Data Warehouse
- Spark / distributed processing
- Incremental loading
- CDC concepts / implementation where appropriate
- Watermark / checkpoint / bookmarks
- Idempotency
- Backfill
- Retry and error handling
- Schema evolution / schema drift
- Data contracts
- Data Quality
- Reconciliation
- Orchestration / scheduling / dependencies
- Logging
- Monitoring / observability
- Alerts
- SLA / SLO / freshness
- Troubleshooting
- RCA
- Incident management
- Recovery / rollback / rerun
- Prevention of recurrence
- Performance tuning
- Scalability
- Cost awareness
- Security / least privilege
- PII masking / tokenization
- Governance
- Metadata / catalog
- Lineage
- Git / GitHub
- CI/CD
- Terraform / Infrastructure as Code
- DEV / TEST / PROD concepts
- Documentation / runbook
- Architecture diagram
- Stakeholder / business communication

---

# 5. DATA TESTING / QA FOUNDATION — MANDATORY

Project 09 must intentionally import the useful discipline of Data Tester / ETL Tester / Data QA into Data Engineering.

Mandatory capabilities include:

- Requirement analysis
- Test strategy
- Test plan
- Test scenarios
- Test cases
- Test data design
- Expected vs actual results
- SQL data validation
- Python test automation / pytest
- ETL / ELT testing
- Source-to-target testing
- Schema testing
- Data contract testing
- Transformation-rule testing
- Data Quality testing
- Referential-integrity testing
- Completeness
- Accuracy proxy / reconciliation accuracy
- Consistency
- Uniqueness
- Validity
- Freshness / timeliness
- Boundary testing
- Negative testing
- Integration testing
- End-to-end testing
- Regression testing
- Incremental-load testing
- Idempotency testing
- CDC testing where applicable
- Late-arriving-data testing
- Duplicate-file testing
- Missing-file testing
- Corrupt-file testing
- API failure testing
- Database failure testing
- Permission / security testing
- Performance testing
- Volume testing
- Stress testing where justified
- Recovery testing
- Restartability testing
- Alert testing
- Monitoring validation
- UAT-style business acceptance
- Defect logging
- Severity / impact
- Root cause
- Retest
- Regression
- Test evidence
- Test summary / sign-off

Do not add generic Web UI QA tools unless a real project requirement justifies them.

---

# 6. PIPELINE QUALITY MODEL

A pipeline is not considered good merely because the job status is `SUCCESS`.

A production-quality pipeline must be evaluated on:

```text
Correctness
Completeness
Accuracy
Consistency
Uniqueness
Validity
Freshness
Reliability
Recoverability
Observability
Scalability
Performance
Security
Governance
Auditability
```

**Silent data failure is a first-class incident.**

Example:

```text
Technical Run = SUCCESS
Ad Spend = missing
Reconciliation = FAIL

Result:
DO NOT PUBLISH GOLD
Create Data Quality Incident
```

---

# 7. ENGINEERING LIFECYCLE — MANDATORY

Use this lifecycle throughout the project:

```text
DESIGN
→ BUILD
→ RUN
→ TEST
→ BREAK INTENTIONALLY
→ DETECT
→ DIAGNOSE
→ CONTAIN
→ FIX
→ RECOVER
→ VERIFY
→ RCA
→ PREVENT RECURRENCE
→ MONITOR
→ CAPTURE EVIDENCE
→ EXPLAIN EVIDENCE
→ PUBLISH TO README
```

Every bug worth fixing should produce an appropriate new test, guardrail, monitor, data rule, or runbook improvement.

---

# 8. AWS TARGET ARCHITECTURE — AWS Production Data Engineering & Reliability Platform

Core stack:

```text
Sources
  ├─ CSV / JSON / Excel-derived portfolio-safe files
  ├─ REST API
  ├─ MySQL / PostgreSQL
  ├─ Vending events
  └─ Financial transaction events

        ↓

Amazon S3
  ├─ raw
  ├─ bronze
  ├─ silver
  ├─ gold
  ├─ rejected
  └─ quarantine

        ↓

AWS Glue
  ├─ Crawler
  ├─ Data Catalog
  ├─ Glue Jobs
  ├─ PySpark
  ├─ Job Bookmarks / Incremental
  └─ Glue Data Quality

        ↓

Reconciliation + Data Contracts + Automated Tests

        ↓

Amazon Redshift
  ├─ staging
  ├─ core
  ├─ marts
  ├─ audit
  └─ control

        ↓

CloudWatch + Alerts + Incident / RCA / Recovery
```

Additional services when justified by evidence:

- EventBridge
- Step Functions
- Kinesis
- Athena
- Lake Formation
- KMS
- Secrets Manager
- EMR
- Apache Iceberg
- MWAA
- DMS / CDC

Do not add a service merely because it is trendy.

---

# 9. TARGET DATA MODEL

Minimum warehouse/domain model should include appropriate versions of:

## Retail / vending
- dim_date
- dim_product
- dim_sku
- dim_store
- dim_machine
- dim_creator
- fact_order_item
- fact_shop_daily
- fact_campaign_daily
- fact_vending_sale
- fact_vending_event
- fact_inventory_movement
- fact_creator_payment

## Financial extension
- dim_customer
- dim_account
- dim_merchant
- dim_financial_product
- dim_channel
- dim_branch
- fact_transaction
- fact_card_transaction
- fact_payment
- fact_settlement
- fact_account_balance_daily
- fact_deposit_balance
- fact_loan
- fact_loan_repayment

Model choices must be justified in README / docs.

---

# 10. FINANCIAL TRANSACTION LIFECYCLE

Where applicable, model states such as:

```text
AUTHORIZED
→ POSTED
→ SETTLED
```

Alternative paths:

```text
AUTHORIZED → DECLINED
POSTED → REVERSED
SETTLED → REFUND
```

Tests must cover duplicates, replay, late reversal, settlement mismatch, unknown account/merchant, invalid amount, and rerun idempotency.

---

# 11. PART ROADMAP — 12 PARTS

## Part 0 — Requirements, JD Mapping & Project Architecture
Must finish:

- Business problem
- SUN VENDING anchor JD mapping
- Banking JD expansion mapping
- Responsibilities → Evidence matrix
- Source inventory
- P0/P1/P2 scope
- Architecture
- Security/privacy boundary
- Testing strategy
- Reliability strategy
- Acceptance criteria
- Screenshot / evidence plan
- Repository/folder plan
- Cost-awareness plan
- Definition of Done

**Evidence:** architecture draft, JD matrix, acceptance matrix, screenshot plan.

---

## Part 1 — Realistic Source Systems & Portfolio-Safe Data
Must finish:

- Sanitized/synthetic business datasets
- Orders / shop / campaign / product / creator / LIVE / payment patterns
- Vending dataset
- Financial synthetic dataset
- Data dictionary
- Source contracts
- Known edge cases
- PII classification
- Golden dataset / fixtures
- Bad-data fixtures for testing

**Evidence:** source samples, schema/profile output, redaction proof, data dictionary.

---

## Part 2 — AWS Infrastructure & Raw Ingestion
Must finish:

- AWS environment foundation
- S3 zones
- IAM least privilege
- encryption
- Terraform
- ingestion from files / API / database where feasible
- audit metadata
- source registry
- run IDs / timestamps
- raw landing validation

**Evidence:** S3 structure, IAM policy proof, Terraform validation/plan, successful ingestion, denied-access test where appropriate.

---

## Part 3 — Glue, Spark & Data Transformation
Must finish:

- Glue Crawler
- Glue Data Catalog
- Glue / PySpark jobs
- Bronze → Silver
- schema validation
- normalization
- deduplication
- rejected/quarantine handling
- transformation rules
- logs
- retry/error paths

**Evidence:** successful Glue run, Catalog, transformation before/after, quarantine example, log evidence.

---

## Part 4 — Redshift Warehouse & Data Modeling
Must finish:

- ERD
- dimensional model
- staging/core/marts
- facts/dimensions
- SQL transformations
- keys/constraints strategy
- business marts
- audit/control tables
- query examples

**Evidence:** ERD, Redshift model, fact/dim query result, business output.

---

## Part 5 — Data Testing, QA & Data Quality Engineering
Must finish:

- Test Strategy
- Test Plan
- Test Scenarios
- Test Cases
- SQL validation
- pytest automation
- schema / contract tests
- transformation tests
- DQ rules
- source-to-target validation
- reconciliation
- integration tests
- E2E tests
- negative tests
- regression tests
- UAT-style checks
- defect template
- test summary

**Evidence:** PASS and FAIL examples, test report, DQ report, defect example, regression proof.

---

## Part 6 — Batch, Incremental, Streaming & Orchestration
Must finish:

- scheduled batch
- incremental loading
- Glue bookmarks / watermarks
- idempotency
- backfill
- retry
- dependency management
- EventBridge / Step Functions and/or MWAA if justified
- Kinesis event lab where included
- streaming validation

**Evidence:** incremental proof, rerun/no-duplicate proof, backfill proof, orchestration, stream run.

---

## Part 7 — Pipeline Reliability & Failure Lab
Intentionally break the system with representative cases:

- missing S3 file
- empty/corrupt CSV
- missing column
- schema drift
- duplicate payment
- duplicate event
- late event
- API timeout / 5xx
- DB unavailable
- IAM AccessDenied
- Glue job failure
- Spark skew/OOM where feasible
- Redshift load/query failure
- partial load
- slow query
- reconciliation mismatch
- silent data failure

For each incident:

```text
Expected behavior
→ actual behavior
→ detection
→ defect/incident record
```

**Evidence:** failure screenshot/log for every major incident class.

---

## Part 8 — Monitoring, Incident, RCA & Recovery
Must finish:

- CloudWatch metrics/logs
- success/failure
- last success
- duration
- rows read/written/rejected
- DQ pass rate
- freshness
- retry count
- failure step
- error type
- alerting
- incident workflow
- RCA
- retry vs no-retry classification
- rollback / rerun / backfill
- reconciliation after recovery
- prevention control
- runbook update

**Evidence:** Alert → Log → Root Cause → Fix → Recovery → Regression → Prevention.

---

## Part 9 — Performance, Scale & Cost Engineering
Must finish:

- representative volume tests
- 100K → 1M → 10M+ where affordable
- Spark partitioning
- Parquet / S3 partitioning
- skew investigation
- Redshift tuning
- runtime
- throughput
- bytes processed
- query duration
- before/after comparison
- cost-awareness notes

**Evidence:** benchmark table/charts/screenshots and before/after tuning proof.

---

## Part 10 — Security, Governance & Banking Controls
Must finish:

- IAM
- least privilege
- KMS
- Secrets Manager
- Lake Formation where justified
- masking/tokenization
- sensitive-data classification
- owner/steward
- metadata/catalog
- business glossary
- lineage
- retention/access concepts
- positive and negative permission tests
- auditability
- banking/financial governance simulation

**Evidence:** catalog, lineage, classification, access matrix, denied-access test.

---

## Part 11 — Production Acceptance, CI/CD & Portfolio Evidence
Must finish:

- full E2E production-style run
- full regression
- CI/CD
- GitHub Actions
- Terraform validate/plan/deploy flow as appropriate
- DEV/TEST/PROD concept
- final architecture
- final DQ report
- final reconciliation report
- final incident/RCA examples
- recovery proof
- performance proof
- security/governance proof
- runbook
- final README
- JD → Evidence mapping
- interview talking points
- portfolio-safe screenshots

**Evidence:** complete GitHub-ready evidence package.

---

# 12. PART CLOSURE GATE — NON-NEGOTIABLE

A Part is not CLOSED until all applicable gates pass:

```text
IMPLEMENTED
+
RUN VERIFIED
+
UNIT / COMPONENT TESTS PASSED
+
INTEGRATION TESTS PASSED
+
DATA QUALITY VERIFIED
+
RECONCILIATION VERIFIED
+
FAILURE TESTED when applicable
+
RECOVERY VERIFIED when applicable
+
REGRESSION VERIFIED
+
SECURITY CHECKED when applicable
+
EVIDENCE CAPTURED
+
SENSITIVE DATA REDACTED
+
README / DOCS UPDATED
+
JD CAPABILITY MAPPED
```

If one required gate is missing, report the Part as **OPEN / ACCEPTANCE PENDING**, not complete.

---

# 13. SCREENSHOT / EVIDENCE POLICY — MANDATORY

Capture evidence during the Part, not at the end of the project.

Recommended repository structure:

```text
docs/images/
├─ 01-architecture/
├─ 02-ingestion/
├─ 03-transformation/
├─ 04-data-quality/
├─ 05-warehouse/
├─ 06-testing/
├─ 07-monitoring/
├─ 08-incidents/
├─ 09-recovery/
├─ 10-performance/
├─ 11-security-governance/
├─ 12-cicd-iac/
└─ 13-final-results/
```

Use descriptive filenames, for example:

```text
aws-glue-normal-run-success.png
aws-dq-duplicate-payment-fail.png
cloudwatch-root-cause-investigation.png
aws-payment-recovery-pass.png
aws-idempotency-regression-test.png
redshift-reconciliation-pass.png
aws-iam-pii-access-denied.png
github-actions-data-tests-pass.png
```

Every major capability should have visual or machine-readable evidence.

---

# 14. README EVIDENCE STORY

The final README must use **Project 09 — AWS Production Data Engineering & Reliability Platform** as its official title and must show:

```text
Business Problem
→ Architecture
→ Sources
→ Pipeline Running
→ Warehouse / ERD
→ Data Quality PASS
→ Data Quality FAIL
→ Reconciliation
→ Incremental / Idempotency
→ Intentional Failure
→ Detection / Alert
→ Log Investigation
→ Root Cause
→ Fix
→ Recovery
→ Regression Test
→ Prevention
→ Monitoring
→ Performance Before/After
→ Security / Governance
→ CI/CD + Terraform
→ Final Business Output
→ JD Capability Matrix
```

README must not be a wall of code.

---

# 15. FAILURE EVIDENCE TEMPLATE

Every major intentional failure should be documented in this structure:

```text
Incident:
Impact:
Expected:
Actual:
How detected:
Logs / metrics:
Immediate cause:
Root cause:
Containment:
Fix:
Recovery:
Reconciliation after recovery:
Retest:
Regression test added:
Preventive control:
Screenshot references:
JD capability proven:
```

---

# 16. EXAMPLE — DUPLICATE PAYMENT INCIDENT

```text
NORMAL
Payment pipeline PASS
Reconciliation PASS

BREAK
Inject duplicate transaction

DETECT
Uniqueness / reconciliation rule FAIL

DIAGNOSE
CloudWatch + SQL validation reveal duplicate processing

ROOT CAUSE
Retry path was not idempotent

FIX
MERGE / unique key / processed-event control

RECOVER
Correct affected data and rerun

VERIFY
Duplicate count = 0
Financial total reconciles

REGRESSION
Automated retry/idempotency test added

PREVENT
DQ + uniqueness + run ledger + monitoring
```

Capture evidence at every meaningful stage.

---

# 17. RETRY CLASSIFICATION

Retry only transient failures:

- network timeout
- API 503
- temporary service unavailability

Do not blindly retry permanent failures:

- wrong schema
- missing required column
- corrupt file
- bad credential
- access denied
- invalid business rule

Permanent failures should fail/quarantine/alert and require correction.

---

# 18. QUARANTINE STANDARD

Bad rows must not silently disappear.

Each quarantined record should retain fields such as:

```text
source
run_id
record_key
error_code
error_reason
detected_at
original_payload_reference
resolution_status
```

---

# 19. RECONCILIATION STANDARD

Use appropriate combinations of:

- row count
- distinct business keys
- amount sum
- quantity sum
- min/max business date
- null count
- duplicate count
- hash/checksum
- business totals
- source-to-target comparison

For financial flows, publication may be blocked when required reconciliation fails.

---

# 20. MONITORING STANDARD

At minimum capture:

- pipeline status
- last successful run
- runtime
- records read
- records written
- records rejected
- DQ pass rate
- freshness
- retry count
- failure step
- error type
- stream lag where applicable
- throughput
- cost/performance indicators where available

---

# 21. SECURITY / PRIVACY STANDARD

Never commit or screenshot:

- credentials
- passwords
- access keys
- OTPs
- connection strings
- private hostnames when sensitive
- personal emails
- personal phone numbers
- addresses
- bank account details
- tax identifiers
- real customer/creator PII
- confidential company financial information

Portfolio-safe transformations may include:

- synthetic names
- tokenized IDs
- masked account numbers
- generalized location
- synthetic amounts preserving realistic distributions
- synthetic customer/merchant/account identities

---

# 22. JD ALIGNMENT RULE

## Anchor JD — SUN VENDING
Project 09 must retain evidence for:

- AWS Glue
- S3
- Redshift
- Data Pipeline
- ETL / ELT
- Sales
- Vending machine data
- Payment transaction data
- Python
- SQL
- ERD
- DB / DW design
- troubleshooting
- analytical communication

## Banking expansion
Add evidence for:

- batch + streaming
- transaction processing
- settlement
- reconciliation
- Data Quality
- governance
- security
- monitoring
- incident/RCA
- recovery
- financial modeling
- lineage/catalog
- CI/CD and testing

**Rule:** banking expansion must never erase the anchor retail/vending/payment story.

**Canonical naming rule:** Retail / Vending / Payment and Banking / Financial are domain use cases and JD-alignment scopes. The formal project identity remains **Project 09 — AWS Production Data Engineering & Reliability Platform**.

---

# 23. RESUME / PORTFOLIO CLAIM RULE

Use only evidence-backed claims.

Allowed after completion:
- "Built and tested..."
- "Implemented..."
- "Simulated..."
- "Designed and validated..."

Do not claim:
- real bank production experience
- real regulatory submission experience
- enterprise production ownership
- a cloud service that was not actually used
- performance scale that was not actually tested

Label synthetic banking/regulatory data clearly.

---

# 24. FINAL PROJECT DEFINITION

Project 09 — **AWS Production Data Engineering & Reliability Platform** — is complete only when it demonstrates:

> **AWS Production Data Engineering + Retail/Vending/Payment + Financial Data Extension + Data Testing/QA + Data Quality + Reconciliation + Reliability + Failure/Recovery + Security/Governance + CI/CD/IaC + Portfolio Evidence**

Target hiring-manager impression:

> The candidate can build a pipeline, test the data, detect silent failures, investigate logs, recover from incidents, prevent recurrence, explain the data model, and prove the work with visible evidence.

---

# 25. NEXT EXECUTION COMMAND

The receiving chat should begin with:

```text
PROJECT 09 — PART 0
Requirements, JD Mapping & Project Architecture
```

Complete Part 0 in full. Do not start Part 1 until Part 0 passes the Part Closure Gate.

---

# 26. MANDATORY CROSS-CUTTING STANDARD — MISSING DATA INTEGRITY & TRUTH PRESERVATION

**Status:** Mandatory across Part 0–11. This standard supplements every applicable Part without adding or subdividing Parts.

**Canonical rule:** Missingness must never be silently erased or converted into an apparent observed fact.

## Truth-preservation invariants

```text
Observed ≠ Estimated
Missing ≠ Zero
Unknown ≠ False
Empty String ≠ NULL
Not Applicable ≠ Missing Error
Invalid ≠ Missing
Redacted ≠ Unknown
Synthetic ≠ Real
Technical SUCCESS ≠ Data SUCCESS
```

Preserve distinct semantic states where justified: `NULL/MISSING`, `EMPTY_STRING`, `WHITESPACE_ONLY`, `ZERO`, `FALSE`, `UNKNOWN`, `NOT_APPLICABLE`, `NOT_COLLECTED`, `SOURCE_DELAYED`, `INVALID`, `REDACTED`, `ESTIMATED`, and `SYNTHETIC`. Never collapse these states without an explicit documented business rule.

## Field criticality and default action

| Class | Default action when missing |
|---|---|
| Critical Required | FAIL / BLOCK PUBLISH |
| Required | FAIL or QUARANTINE |
| Conditional Required | Conditional FAIL |
| Optional | PASS + metric |
| Derived | NULL when inputs are insufficient unless a documented rule exists |
| Delayed | PENDING + freshness monitor |
| Not Applicable | Preserve explicit state/reason |

## Part insertion map

- **Part 0:** Missing Data Integrity NFR, truth invariants, field criticality, DQ publication gate, evidence plan.
- **Part 1:** baseline NULL/empty/whitespace/zero profiles, value-status taxonomy where justified, bad-data fixtures, Golden Dataset normal + edge cases.
- **Part 2:** S3 Raw/Bronze source fidelity; audit metadata; no destructive imputation; arrival/freshness foundation.
- **Part 3:** DQDL NULL/EMPTY/WHITESPACES_ONLY, `IsComplete`/`Completeness`, parse-to-NULL detection, schema drift/missing-column controls, quarantine and non-destructive normalization.
- **Part 4:** SQL NULL-semantics tests, missingness-aware reconciliation, NULL-preserving derived metrics, no unsafe blanket `COALESCE(...,0)`.
- **Part 5:** dedicated Missing Data Test Suite with expected/actual, severity, SQL, pytest, retest and regression.
- **Part 6:** late-arriving/bookmark/checkpoint/replay/idempotency tests, missing-event vs zero-event distinction and backfill validation.
- **Part 7:** signature silent-failure incident: technical SUCCESS + required business field missing → DQ FAIL → Gold BLOCKED; plus required missingness corruption scenarios.
- **Part 8:** null/empty/invalid-rate metrics, drift/anomaly detection, separate technical/data status, recovery/backfill, post-recovery reconciliation and RCA prevention.
- **Part 9:** measure runtime/cost impact of profiling and DQ checks.
- **Part 10:** distinguish `REDACTED` from missing/unknown, glossary/lineage for normalization or imputation decisions, critical-data ownership.
- **Part 11:** README Truth Preservation / Silent Data Failure case study from baseline through prevention.

## Minimum missingness reconciliation

At minimum compare source/target row counts plus per-column NULL, empty and whitespace counts, unknown/not-applicable counts, required-field failures and quarantine count. For financial/business flows also compare applicable amounts, balances, transaction counts, distinct business keys and business-date bounds.

## Mandatory failure coverage

Project 09 must eventually test: required numeric NULL, required empty/whitespace string, zero→NULL, NULL→zero, optional NULL false-positive, conditional-required missingness, removed required column, parse-to-NULL datatype drift, missing join references, late-record skip, retry/replay duplicate or missing state, equal-row-count but missingness mismatch, missing-rate anomaly, and estimated value presented as actual.

## AI / imputation governance

Default: do not infer missing business facts. Raw observed state remains unchanged. Downstream analytical/ML imputation is allowed only when justified and traceable, with observed and estimated/imputed values and provenance kept distinguishable.

The complete mandatory standard is preserved in `PROJECT_09_MISSING_DATA_INTEGRITY_TRUTH_PRESERVATION_ADDENDUM_2026-09-11.md`.
