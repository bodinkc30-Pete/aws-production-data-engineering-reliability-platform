# Pipeline Failure

1. Identify the failed stage and last committed checkpoint.
2. Separate transient dependency failures from deterministic data defects.
3. Retry only when the action is idempotent and inside the retry budget.
4. Quarantine retry storms instead of looping indefinitely.
5. Escalate replay/backfill through controlled approval.
