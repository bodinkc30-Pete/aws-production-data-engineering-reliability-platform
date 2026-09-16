# Part 3 Closure Report — Glue, Spark & Data Transformation

**Project:** Project 09 — AWS Production Data Engineering & Reliability Platform  
**Acceptance mode:** Mandatory 3-round end-of-Part review  
**Status:** CLOSED — 3-round acceptance passed

## What was built

- AWS Glue 5.0 PySpark Bronze → Silver transformation for six representative datasets.
- Bronze source-fidelity/provenance columns.
- Controlled string normalization and numeric `try_cast`.
- Value-status/raw-value companion fields for truth preservation.
- Duplicate detection and schema-compatible bad-data integration fixture.
- Quarantine output with standard error/provenance fields.
- Glue Data Catalog database plus Bronze/Silver Crawlers.
- DQDL rules for NULL / EMPTY / WHITESPACES_ONLY / completeness / uniqueness.
- CloudWatch runtime/log evidence.
- Athena semantic verification for legitimate zero preservation.

## Runtime and tests

Glue Job Run: `SUCCEEDED`; execution time 123 seconds. Component contract tests: 8/8 PASS.

Payments integration result: 7 input → 3 Silver + 4 Quarantine; duplicate rows = 1; parse-to-NULL rows = 1.

Glue DQ Bronze: expected FAIL behavior, score 0.75. Glue DQ Silver: 6/6 rules PASS, score 1.0.

Athena: Silver payments rows = 3; legitimate zero rows = 1; NULL amount rows = 0.
## Defects/issues found during Part review

1. Initial Glue script was incomplete before first run. It was completed before AWS execution.
2. Crawler `SampleSize=1` caused `bronze_payments` metadata to report 5 records while runtime DQ read 7. Sampling was removed; recrawl corrected metadata to 7/3 Bronze/Silver.
3. `.keep` and `_metrics` paths became noise Catalog tables. Exclusions plus explicit cleanup were added; final Catalog contains exactly 12 meaningful tables.
4. Local DQ parser expected `Outcome` while AWS returned `Result`. Parser was corrected locally; AWS DQ was not rerun unnecessarily.
5. CloudWatch contained internal Glue warning `Logger setup failed for exception analysis`. Review classified it as non-fatal because the Glue job completed `SUCCEEDED`, expected outputs exist, and no Python traceback/PythonException was present.

## Fix / prevention controls

- No Crawler sample-size shortcut in canonical orchestration.
- Crawler exclusions are encoded in source control.
- Catalog noise cleanup is built into the normal orchestration flow.
- AWS CLI transient retry is limited to throttling/service-unavailable/request-timeout/too-many-requests.
- Glue job automatic retry remains disabled for permanent data/schema defects.
- DQ parser uses AWS `RuleResults[].Result`.
- Runtime counts are reconciled with Silver + Quarantine counts.

## Cost and safety

Glue job is bounded to `G.1X`, two workers, 10-minute timeout and `MaxRetries=0`. No EC2, NAT Gateway, RDS, Redshift or Route 53 resource was introduced by Part 3.

Cost Explorer remains unavailable to the Project 6 execution profile, so this report does not claim the actual account credit/billing balance.
## 3-round closure review

### Round 1 — Requirements / Structure
Checks Roadmap Part 3 requirements, Addendum Truth Preservation controls, code completeness, DQDL semantics, Crawler exclusions, quarantine standard, retry/error strategy and script compilation.

### Round 2 — Runtime / Data / Failure
Checks Glue runtime status, input/Silver/Quarantine reconciliation, duplicate and parse-to-NULL detection, Bronze expected DQ failure, Silver DQ pass, Catalog record counts, final 12-table state, legitimate-zero preservation and CloudWatch application-error scan.

### Round 3 — Evidence / Security / Cost / Git readiness
Checks bounded Glue configuration, no active Glue execution, Crawlers ready, DQ runs completed, sensitive-pattern scan, README/docs and machine-readable evidence inventory.

Final machine result: `evidence/part-03/part3_validation_3round.json`.

## Evidence captured

Machine-readable evidence includes Glue run/job detail, Catalog and Crawler state, Bronze/Silver schemas, S3 object manifests, metrics, Quarantine output, DQ evaluations, CloudWatch logs, Athena validation, Catalog cleanup and full recrawl results.

No AWS Console GUI screenshot was fabricated. The available remote interface in this execution path did not expose a direct screen-capture action; machine-readable AWS evidence is used for formal acceptance and can be supplemented later with sanitized console screenshots without changing technical acceptance.

## JD capabilities proven

AWS Glue, PySpark/Spark, S3 Bronze/Silver, Glue Data Catalog/Crawler, ETL transformation, source fidelity, schema/type normalization, DQDL, completeness/uniqueness, missing-data semantics, deduplication, quarantine, logging, troubleshooting, reliability controls and cost-aware cloud execution.