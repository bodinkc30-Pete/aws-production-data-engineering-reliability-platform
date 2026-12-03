# P07 local regression incident and recovery — 3 December 2026

AI-assisted execution on the owner's ROG, using isolated tracked-source archives from public commit 2f019614c0fd68440b0580cf457b333b850657ae. AWS environment credentials excluded from the test process; no cloud deployment.

| Stage | Observed result |
|---|---|
| Initial pytest | 622 passed, 18 failed, 112.42s |
| Diagnosis | 17 OpenLineage tests require generated dbt manifest/catalog; public release validator also scanned the in-tree .venv third-party libraries |
| Fix | Extracted clean second archive; used the already installed Python environment outside the scanned source tree; executed the CI artifact-preparation script with an isolated DuckDB path |
| Preparation | Seed, run, 24 data tests and docs generation completed; manifest and catalog ready |
| Retest | 640 passed in 8.01s, exit 0 |

No application code, test assertions, safety rules or company data were modified. Failure was caused by lab setup, not demonstrated AWS production failure. Full private logs retained locally; selected sanitized actual output and browser log-view screenshot are public. Do not compare the initial and retest durations as a performance benchmark.

- [Selected log](review_20261203/local-recovery.txt)
- [Browser log-view capture](review_20261203/local-recovery.png)
- [Hosted regression reference](FOLLOWUP_ACCEPTANCE_20261203.md)
- Reproduction: create Python environment outside the clean source tree; install the dependencies in the CI workflow; set an isolated P09_DBT_DUCKDB_PATH; run scripts/prepare_part32_dbt_artifacts.py; then python -m pytest tests -q --disable-warnings -p no:cacheprovider.
- Prevention: follow the workflow's preparation order and isolate dependency installations from repository safety scans. No fresh authenticated Terraform or AWS console proof.
