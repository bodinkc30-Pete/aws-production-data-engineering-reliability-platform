# Part 8 Retry / No-Retry Classification Matrix

| Error type | Retry? | Max | Required action |
|---|---:|---:|---|
| API_TIMEOUT | Yes | 3 | bounded retry with backoff |
| HTTP_5XX | Yes | 3 | bounded retry; escalate if exhausted |
| DB_UNAVAILABLE | Yes | 3 | retry only while dependency is transiently unavailable |
| THROTTLING | Yes | 3 | retry with backoff / pacing |
| REQUIRED_FIELD_MISSING | No | 0 | block publication; correct source truth |
| SCHEMA_DRIFT | No | 0 | update contract / transform intentionally |
| IAM_ACCESS_DENIED | No | 0 | correct authorization; never brute-force retry |
| RECONCILIATION_MISMATCH | No | 0 | diagnose data divergence before rerun |

## Rule

Retry is for transient technical conditions only. Deterministic data, schema, authorization, or reconciliation defects require root-cause correction before another run.

The retry decision must be stored with the incident record together with retry count, failure step, error type, and final recovery action.
