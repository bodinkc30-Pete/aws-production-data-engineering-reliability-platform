# Freshness Breach

1. Confirm source arrival time, watermark, and latest successful publication.
2. Distinguish source delay from pipeline failure.
3. Preserve Missing as Missing; do not reinterpret it as zero volume.
4. Retry only non-destructive health checks automatically.
5. Escalate replay or backfill through human approval.
