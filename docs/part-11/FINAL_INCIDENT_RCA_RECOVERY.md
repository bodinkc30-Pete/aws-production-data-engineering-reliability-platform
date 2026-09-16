# Final Incident / RCA / Recovery Evidence

## Signature incident
A controlled synthetic fixture introduced a missing required `amount` into a run whose technical execution still reported `SUCCEEDED`.

The data-quality result was `FAIL`, publication was `BLOCKED`, and the missing-rate anomaly rose from `0.0` to `0.3333`.

## Root cause
The source payload lacked a required business fact. The defect was deterministic, so automatic retry was rejected.

## Containment
The affected output remained blocked from publication. The record was treated as a data incident rather than converted to zero or silently imputed.

## Recovery
An explicit corrected synthetic source record was supplied, backfilled, revalidated by DQ, and reconciled before publication reopened.

## Recovery proof
- recovered rows: **3 / 3**
- source amount: **350.00**
- target amount: **350.00**
- missing required amounts after recovery: **0**
- post-recovery reconciliation: **PASS**

## Prevention
The incident strengthens required-field contracts, missing-rate monitoring, DQ publication gates, reconciliation, regression coverage and the incident runbook.
