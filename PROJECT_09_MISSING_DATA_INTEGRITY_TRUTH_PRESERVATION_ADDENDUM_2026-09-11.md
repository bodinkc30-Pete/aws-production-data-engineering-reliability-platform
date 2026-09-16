# PROJECT 09 — MISSING DATA INTEGRITY & TRUTH PRESERVATION ADDENDUM
## For: AWS Production Data Engineering & Reliability Platform
**Version:** 2026-09-11  
**Status:** Mandatory cross-cutting addendum  
**Roadmap impact:** No new Part. Preserve Part 0–11.

# Receiving-chat command
When this file is uploaded into Project 09, the assistant must read it fully and merge its requirements into the existing Project 09 Source of Truth. Do not create a new Part and do not split existing Parts. Apply this standard across Parts 0–11. Preserve all existing SUN VENDING anchor-JD requirements, banking-expansion requirements, Data Engineering foundation, Data Testing/QA foundation, Failure/RCA/Recovery rules, screenshot policy, and GitHub README evidence requirements.

Fallback first message:

`อ่านไฟล์ Addendum นี้ทั้งไฟล์ แล้วรวมข้อกำหนด Missing Data Integrity & Truth Preservation เข้า Project 09 เดิม โดยไม่เพิ่มจำนวน Part และไม่แบ่ง Part ย่อย`

# Part-by-Part insertion map

## Part 0 — Requirements / Architecture
Add Missing Data Integrity as a non-functional requirement; truth-preservation invariants; field criticality; DQ publication gate; evidence plan.

## Part 1 — Sources / Portfolio-safe Data
Add baseline NULL/empty/whitespace/zero profiles; value-status taxonomy where justified; bad-data fixtures; Golden Dataset with normal + edge cases.

## Part 2 — AWS Infrastructure / Raw Ingestion
Add S3 Raw/Bronze source-fidelity rule; audit metadata (`source`, `run_id`, `ingested_at`, object key); no destructive imputation; source-arrival/freshness foundation.

## Part 3 — Glue / Spark
Add DQDL tests for NULL/EMPTY/WHITESPACES_ONLY; `IsComplete`/`Completeness` by criticality; parse-to-NULL detection; missing-column/schema-drift handling; quarantine; Bronze→Silver normalization.

## Part 4 — Redshift
Add SQL NULL-semantic tests; missingness-aware reconciliation; derived metrics stay NULL when inputs are insufficient unless an explicit rule exists; prohibit unsafe blanket `COALESCE(...,0)`.

## Part 5 — Data Testing / QA
Create a dedicated Missing Data Test Suite covering all mandatory scenarios in this addendum. Include test IDs, expected/actual, defect severity, SQL validation, pytest, retest, regression.

## Part 6 — Incremental / Streaming / Orchestration
Add late-arriving test, bookmark/checkpoint test, replay/idempotency, missing-event vs zero-event distinction, backfill validation.

## Part 7 — Failure Lab
Mandatory signature incident: **Technical pipeline SUCCESS + required business field missing → DQ FAIL → Gold BLOCKED.** Also test missing S3 field/file, blank string, parse-to-NULL, schema drift, NULL→0 corruption, and equal-row-count but missingness mismatch.

## Part 8 — Monitoring / RCA / Recovery
Add null-rate/empty-rate/invalid-rate metrics, anomaly/spike detection, separate technical/data status, recovery/backfill, post-recovery missingness reconciliation, RCA prevention control.

## Part 9 — Performance / Scale / Cost
Measure the cost/runtime impact of profiling and DQ checks; document critical full scans vs samples/aggregates where relevant.

## Part 10 — Security / Governance
Ensure `REDACTED` is not confused with MISSING/UNKNOWN; add glossary entries; lineage for normalization/imputation decisions; ownership of critical data elements.

## Part 11 — Final Portfolio
README must contain a **Truth Preservation / Silent Data Failure** case study: baseline → injection → Glue DQ fail → block/quarantine → CloudWatch → RCA → fix → backfill → reconciliation → regression → prevention.

# AWS-specific evidence targets
- S3 raw fidelity
- Glue DQDL NULL/EMPTY/WHITESPACE behavior
- Glue Completeness / IsComplete
- DQ anomaly/history where feasible
- Glue bookmarks / idempotency
- PySpark missing-data transformation rules
- Redshift NULL-safe SQL
- CloudWatch incident investigation
- quarantine/backfill
- post-recovery reconciliation

---

# Research Foundation — 15 Additional Deep-Research Rounds

This addendum was synthesized using a **roadmap + skill + implementation + testing + failure + evidence** research method. Every finding must become an engineering control, test, incident scenario, or portfolio artifact.

## Round 1 — Raw/Bronze source fidelity
**Finding:** Raw/Bronze should preserve source fidelity so downstream layers can be rebuilt, audited, and reprocessed.  
**Engineering consequence:** Never overwrite the only copy of source missingness during cleansing.  
**Skill:** Medallion architecture, auditability, replay/reprocessing.

## Round 2 — NULL is not the same as empty string
**Finding:** Data engines/file formats can distinguish `NULL`, `""`, and whitespace-only values. AWS Glue DQDL explicitly distinguishes NULL, EMPTY, and WHITESPACES_ONLY.  
**Engineering consequence:** Profile and test each state separately.  
**Skill:** Parsing semantics, source profiling, file-format behavior.

## Round 3 — Completeness is measurable, not merely Boolean
**Finding:** Data-quality tools support percentage-based completeness thresholds, not only all-or-nothing `NOT NULL`.  
**Engineering consequence:** Use field criticality and business thresholds.  
**Skill:** DQ metrics, thresholds, quality gates.

## Round 4 — Missingness can drift over time
**Finding:** Historical anomaly detection can identify unusual changes in completeness/quality metrics.  
**Engineering consequence:** Monitor null-rate/blank-rate trends, not only static thresholds.  
**Skill:** Data observability, anomaly detection, baselining.

## Round 5 — Schema drift can create hidden missing-data defects
**Finding:** New/removed/renamed/type-changed fields can alter missingness or silently coerce data. Azure Data Factory treats schema drift as an architectural decision.  
**Engineering consequence:** Contract-test required fields and explicitly decide when drift is accepted.  
**Skill:** Schema evolution, contract testing, defensive ETL.

## Round 6 — Quality controls need multiple actions
**Finding:** Databricks expectations can retain invalid rows/metrics, drop rows, or fail flows; advanced patterns include quarantine and missing-record detection.  
**Engineering consequence:** Use `WARN / QUARANTINE / FAIL / BLOCK PUBLISH` intentionally by criticality.  
**Skill:** Data-quality enforcement, quarantine design, control-flow thinking.

## Round 7 — SQL NULL semantics must be tested
**Finding:** SQL NULL participates in three-valued logic; ordinary comparisons with NULL do not behave like comparisons with normal values.  
**Engineering consequence:** Add SQL tests for `IS NULL`, null-safe joins/comparisons, aggregates, CASE, and filters.  
**Skill:** SQL correctness, reconciliation, query testing.

## Round 8 — Migration can preserve row count but corrupt meaning
**Finding:** Source and target can have identical row counts while converting NULL ↔ empty string ↔ zero ↔ sentinel values.  
**Engineering consequence:** Migration reconciliation must compare missingness profiles as well as counts/totals.  
**Skill:** ETL testing, migration testing, semantic reconciliation.

## Round 9 — Retry can create missing/duplicate-state errors
**Finding:** Incremental state/checkpoint mechanisms prevent reprocessing; retry policy must distinguish transient from permanent errors.  
**Engineering consequence:** Preserve processing state and make reruns idempotent.  
**Skill:** Incremental processing, checkpointing, retry classification, idempotency.

## Round 10 — Data Quality needs dimensions beyond completeness
**Finding:** Microsoft Purview describes accuracy, completeness, conformity, consistency, timeliness, and uniqueness.  
**Engineering consequence:** `NOT NULL` alone cannot certify trustworthy data.  
**Skill:** DQ framework design, business-quality reasoning.

## Round 11 — Assertions belong inside ETL, not only after ETL
**Finding:** ADF mapping data flows support assertions for custom validation/error tagging. Databricks supports enforced `NOT NULL` and `CHECK` constraints on Delta tables.  
**Engineering consequence:** Shift-left validation into the pipeline itself.  
**Skill:** Assertions, constraints, defensive pipeline design.

## Round 12 — Monitoring must capture data behavior and run behavior
**Finding:** Fabric monitoring exposes run history, status, duration, errors, diagnostics, retries, and performance; data-quality metrics must sit beside technical run metrics.  
**Engineering consequence:** A green orchestration status must not hide a red data-quality status.  
**Skill:** Observability, incident triage, SLI/SLO design.

## Round 13 — Statistical missingness has mechanisms
**Finding:** Statistical literature distinguishes MCAR, MAR, and MNAR. These are analytical assumptions, not labels an ETL job can infer with certainty from a single row.  
**Engineering consequence:** Teach the concepts, but do not pretend the pipeline automatically knows the true missingness mechanism.  
**Skill:** Statistical literacy, uncertainty, responsible analytics.

## Round 14 — Imputation can be valid downstream
**Finding:** scikit-learn provides imputation methods and `MissingIndicator` so models can retain information about which values were missing.  
**Engineering consequence:** Imputation is allowed in derived analytical/ML layers when justified and traceable; never rewrite raw observed state as if it were actual data.  
**Skill:** Feature engineering, imputation provenance, reproducibility.

## Round 15 — AI must distinguish observed from inferred
**Finding:** Pattern-completing systems can create plausible values when missingness is not constrained. In business/reporting workflows this can create false certainty.  
**Engineering consequence:** Enforce: `Observed ≠ Estimated`, `Missing ≠ Zero`, `Unknown ≠ False`, `Synthetic ≠ Real`.  
**Skill:** AI-assisted data governance, truth-preserving reporting, provenance.

---

# Canonical Standard — Missing Data Integrity & Truth Preservation

The project SHALL preserve the meaning and provenance of missing, unknown, estimated, inapplicable, redacted, and synthetic values across the pipeline.

## Semantic states

```text
NULL / MISSING          = value not present / not known
EMPTY_STRING ""         = present string with zero length
WHITESPACE_ONLY "   "   = present string containing only whitespace
ZERO 0                  = observed numeric value equal to zero
FALSE                    = observed Boolean false
UNKNOWN                  = explicitly unknown business value
NOT_APPLICABLE           = field does not apply
NOT_COLLECTED            = source process did not collect it
SOURCE_DELAYED           = expected but not yet arrived
INVALID                  = value exists but violates rules
REDACTED                 = intentionally removed for privacy/security
ESTIMATED                = derived/inferred, not observed
SYNTHETIC                = generated test/portfolio value
```

**Never collapse these states without an explicit documented business rule.**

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

---

# Skill Roadmap

## Level 1 — Semantics
Learn/demonstrate NULL vs blank vs zero vs unknown vs N/A, SQL three-valued logic, file parsing, nullable vs required.  
**Evidence:** SQL/CSV test cases + source profile.

## Level 2 — Data Contracts & Profiling
Required / conditional-required / optional / derived, nullability, baseline missing rates, critical-data elements.  
**Evidence:** contract + profile report.

## Level 3 — Preservation Across Layers
Raw/Bronze fidelity, non-destructive normalization, audit metadata, provenance.  
**Evidence:** source vs Bronze comparison.

## Level 4 — Data Quality Controls
Completeness, domain checks, conditional completeness, thresholds, WARN/QUARANTINE/FAIL/BLOCK.  
**Evidence:** PASS + FAIL DQ executions.

## Level 5 — Data Testing / QA
Test strategy/cases, SQL validation, pytest, boundary/negative/missing-record/regression tests.  
**Evidence:** test report + defect/retest/regression.

## Level 6 — Reconciliation
Null/blank/unknown/N-A counts plus rows, keys, amounts, hashes/checksums where useful.  
**Evidence:** source-target reconciliation report.

## Level 7 — Observability & Missingness Drift
Missing-rate metrics by field/run/date, historical baseline, spike alerts, freshness/source arrival.  
**Evidence:** monitoring history + alert.

## Level 8 — Failure, RCA & Recovery
Intentional missing field/schema/source/mapping failures, diagnosis, backfill, post-recovery reconciliation, prevention.  
**Evidence:** Failure → Root Cause → Fix → Recovery → Prevention.

## Level 9 — Responsible Imputation / AI
Raw unchanged; downstream imputation only when justified; `is_imputed`, method/version; missing indicators; no silent AI inference of official facts.  
**Evidence:** provenance-aware derived dataset + tests.

---

# Data Contract Classification

| Class | Meaning | Default action when missing |
|---|---|---|
| Critical Required | pipeline/business cannot safely continue | FAIL / BLOCK |
| Required | expected for a valid record | FAIL or QUARANTINE |
| Conditional Required | mandatory only when condition is true | Conditional FAIL |
| Optional | legitimately absent | PASS + metric |
| Derived | calculated from upstream fields | NULL if inputs insufficient unless documented rule exists |
| Delayed | expected later in lifecycle | PENDING + freshness monitor |
| Not Applicable | does not apply | preserve explicit state/reason |

---

# Missingness Reconciliation Minimum

```text
source_row_count
target_row_count
source_null_count_by_column
target_null_count_by_column
source_empty_count_by_column
target_empty_count_by_column
source_whitespace_count_by_column
target_whitespace_count_by_column
source_unknown_count
target_unknown_count
source_not_applicable_count
target_not_applicable_count
required_field_failure_count
quarantine_count
```

For financial/business flows also compare:

```text
sum_amount
sum_balance
transaction_count
distinct_business_key_count
min_business_date
max_business_date
```

---

# Mandatory Failure Scenarios

1. Required numeric field becomes NULL.
2. Required string field becomes empty string.
3. Required string field contains whitespace only.
4. Legitimate zero is incorrectly converted to NULL.
5. NULL is incorrectly converted to zero.
6. Optional NULL is incorrectly treated as failure.
7. Conditional-required field is missing only when its condition is true.
8. Upstream removes a required column.
9. Upstream changes datatype causing parse-to-NULL.
10. Join creates unexpected missing references.
11. Incremental load skips a late record.
12. Retry/replay creates duplicate and/or missing target state.
13. Row count passes but source-target missingness profile differs.
14. Missing-rate spikes above historical baseline.
15. AI/reporting layer attempts to present an estimated value as actual.

Every major defect follows:

```text
BREAK
→ DETECT
→ DIAGNOSE
→ ROOT CAUSE
→ FIX
→ RECOVER / BACKFILL
→ RECONCILE
→ RETEST
→ REGRESSION
→ PREVENT
→ CAPTURE EVIDENCE
```

---

# Screenshot / GitHub Evidence Standard

When technically possible, capture:

```text
01-normal-baseline.png
02-injected-missing-condition.png
03-technical-run-status.png
04-dq-failure.png
05-quarantine-or-block.png
06-alert-or-monitoring-spike.png
07-root-cause-evidence.png
08-fix-or-rule-change.png
09-backfill-or-recovery.png
10-reconciliation-pass.png
11-regression-test-pass.png
12-prevention-control.png
```

README story:

```text
Normal
→ Missing/Corruption Injected
→ Pipeline/DQ Behavior
→ Detection
→ Diagnosis
→ Root Cause
→ Fix
→ Recovery
→ Reconciliation
→ Regression
→ Prevention
```

A Part is not complete if a portfolio-worthy event occurred but its evidence was not captured, sanitized, and documented.

---

# AI / Imputation Governance Rule

Default: **Do not infer missing business facts.**

If an estimate is explicitly requested, keep observed and estimated fields separate:

```text
actual_ad_spend       = NULL
estimated_ad_spend    = 300000
is_estimated          = TRUE
estimation_method     = "documented_method"
estimation_version    = "v1"
estimated_at          = timestamp
```

For ML:

```text
raw_value             = NULL
model_input_value     = 35
is_imputed            = TRUE
imputation_method     = "median"
imputation_version    = "v1"
```

Never overwrite the only raw source copy with an imputed value.

---

# Reference Sources

- AWS Glue Data Quality: https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html
- AWS DQDL: https://docs.aws.amazon.com/glue/latest/dg/dqdl.html
- AWS Completeness: https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Completeness.html
- AWS IsComplete: https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-IsComplete.html
- AWS anomaly detection: https://docs.aws.amazon.com/glue/latest/dg/data-quality-anomaly-detection.html
- AWS job bookmarks: https://docs.aws.amazon.com/glue/latest/dg/monitor-continuations.html
- Microsoft Purview Data Quality: https://learn.microsoft.com/en-us/purview/data-governance-get-started
- Azure Data Factory schema drift: https://learn.microsoft.com/en-us/azure/data-factory/concepts-data-flow-schema-drift
- Azure Data Factory Assert: https://learn.microsoft.com/en-us/azure/data-factory/data-flow-assert
- Microsoft Fabric pipeline overview: https://learn.microsoft.com/en-us/fabric/data-factory/pipeline-overview
- Microsoft Fabric Monitoring Hub: https://learn.microsoft.com/en-us/fabric/data-factory/monitoring-hub-pipeline-runs
- Microsoft Fabric retries: https://learn.microsoft.com/en-us/fabric/data-factory/activity-retries
- Databricks reliability: https://docs.databricks.com/aws/en/lakehouse-architecture/reliability/best-practices
- Databricks expectations patterns: https://docs.databricks.com/aws/en/ldp/expectation-patterns
- Databricks constraints: https://docs.databricks.com/aws/en/tables/constraints
- scikit-learn MissingIndicator: https://scikit-learn.org/stable/modules/generated/sklearn.impute.MissingIndicator.html
- scikit-learn imputation: https://scikit-learn.org/stable/api/sklearn.impute.html
- Missing-data mechanisms review: https://pmc.ncbi.nlm.nih.gov/articles/PMC3016756/
- Missing-data in ML survey: https://pmc.ncbi.nlm.nih.gov/articles/PMC8549433/

---

# Accuracy Guardrail

This standard separates:

1. **Data Engineering truth preservation** — preserve observed/raw state and provenance.
2. **Data Quality / Data Testing** — detect, measure, gate, reconcile, monitor, recover.
3. **Statistical / ML imputation** — may be valid downstream when assumptions and provenance are explicit.

Do not turn “Missing Data Must Stay Missing” into the false rule “imputation is never allowed.”

> **Canonical rule: Missingness must never be silently erased or converted into an apparent observed fact.**