# Final Data Quality Report

## Acceptance result

- Golden synthetic datasets: **23 / 23 contracts PASS**.
- Negative fixtures: **15 total**.
- Expected failure signatures detected: **14 / 14**.
- Valid optional-null case: **1 / 1 PASS**.
- Missed failures: **0**.
- Part 5 canonical suite: **67 tests, 0 failures, 0 errors**.
- UAT and regression evidence: **PASS**.

## Truth Preservation

DQ distinguishes NULL/MISSING, EMPTY_STRING, WHITESPACE_ONLY, ZERO, UNKNOWN, NOT_APPLICABLE, NOT_COLLECTED, SOURCE_DELAYED, INVALID, REDACTED, ESTIMATED and SYNTHETIC where applicable.

A legitimate numeric zero is preserved as an observed value. Parse-to-NULL, duplicate, schema drift and missing required fields are treated as defects rather than silently normalized.

## Publication rule

Technical execution success is insufficient. Required data-quality gates and reconciliation must pass before publication.

## Portfolio boundary

All banking/financial scenarios are synthetic. This report is portfolio engineering evidence, not a claim of production banking ownership or regulatory submission experience.
