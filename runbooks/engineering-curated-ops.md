# Local curated warehouse incident runbook

Scope: synthetic CSV to PyArrow Parquet to DuckDB. No actual Glue/S3/Redshift or external notification calls.

1. Run the local drill: `uv run --locked python scripts/run_engineering_curated_ops.py` (set UV_PROJECT_ENVIRONMENT outside the repository).
2. Record the run_id, initial row count, and injected failure. Check rollback left zero inserted rows.
3. The simulated transient DB_UNAVAILABLE fault permits a bounded retry. This drill retries once after closing and reopening the local database. Production backoff is not implemented here.
4. Rerun the same immutable batch; inserted count must be zero. Backfill the separate late fixture; verify three rows totaling 350.00.
5. A conflicting replay must raise CONFLICTING_REPLAY and receive NO_RETRY_FIX_ROOT_CAUSE. Do not overwrite the existing amount. Correct the upstream source with an approved workflow.
6. Inspect ALERT_LOCAL JSON records and final VERIFIED event. Alerts here are local log events, not delivered SNS or CloudWatch notifications.
7. Real AWS execution, native console evidence and external notifications remain separate acceptance tasks.

The manifest checks accidental corruption, not authenticity against an attacker able to rewrite both file and manifest. This single-writer lab is not a production concurrency or recovery SLA claim.
