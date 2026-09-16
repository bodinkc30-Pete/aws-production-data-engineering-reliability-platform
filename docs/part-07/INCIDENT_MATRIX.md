# Part 7 Incident Matrix

| Incident | Mode | Technical | Data | Publication | Result |
|---|---|---|---|---|---|
| Missing S3 file | `LOCAL_REAL_FILE_CHECK` | FAILED | FAIL | BLOCKED | PASS |
| Empty / corrupt CSV | `LOCAL_REAL_PARSER` | FAILED | FAIL | BLOCKED | PASS |
| Missing column | `LOCAL_REAL_DATA_FIXTURE` | FAILED | FAIL | BLOCKED | PASS |
| Schema / datatype drift | `LOCAL_REAL_DATA_FIXTURE` | FAILED | FAIL | BLOCKED | PASS |
| Duplicate payment | `LOCAL_REAL_DATA_FIXTURE` | FAILED | FAIL | BLOCKED | PASS |
| Duplicate event | `LOCAL_REAL_DATA_FIXTURE` | FAILED | FAIL | BLOCKED | PASS |
| Late event | `LOCAL_REAL_DATA_FIXTURE` | FAILED | FAIL | BLOCKED | PASS |
| API timeout / 5xx | `DETERMINISTIC_SERVICE_SIMULATION` | FAILED | FAIL | BLOCKED | PASS |
| Database unavailable | `DETERMINISTIC_SERVICE_SIMULATION` | FAILED | FAIL | BLOCKED | PASS |
| IAM AccessDenied | `DETERMINISTIC_SERVICE_SIMULATION` | FAILED | FAIL | BLOCKED | PASS |
| Glue job failure | `DETERMINISTIC_SERVICE_SIMULATION` | FAILED | FAIL | BLOCKED | PASS |
| Spark skew / OOM | `DETERMINISTIC_SERVICE_SIMULATION` | FAILED | FAIL | BLOCKED | PASS |
| Redshift load / query failure | `DETERMINISTIC_SERVICE_SIMULATION` | FAILED | FAIL | BLOCKED | PASS |
| Partial load | `LOCAL_DETERMINISTIC_RECONCILIATION` | FAILED | FAIL | BLOCKED | PASS |
| Slow query | `LOCAL_DETERMINISTIC_PERFORMANCE_SIGNAL` | SUCCEEDED | PASS | PUBLISHED | PASS |
| Reconciliation mismatch | `LOCAL_DETERMINISTIC_RECONCILIATION` | FAILED | FAIL | BLOCKED | PASS |
| Silent data failure signature | `LOCAL_REAL_DATA_FIXTURE` | SUCCEEDED | FAIL | BLOCKED | PASS |

## Interpretation

All 17 incident classes retain deterministic detection evidence.
Authenticated AWS control-plane corroboration exists for missing S3 object, Glue missing job, and Redshift Data API failure.
API timeout, DB unavailable, Spark skew/OOM, and IAM AccessDenied remain explicitly disclosed simulations; permissions were not changed just to force a denial.
The signature silent-data-failure row proves technical SUCCESS does not imply data SUCCESS.
