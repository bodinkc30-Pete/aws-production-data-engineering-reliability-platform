# JD Responsibilities → Evidence Matrix

| Responsibility / capability | Domain | Planned implementation | Required evidence | Target Part | Part 0 status |
|---|---|---|---|---:|---|
| Data pipeline / ETL-ELT | Anchor | S3 → Glue/PySpark → Redshift | run + logs + row counts | 2–6 | Planned |
| AWS S3 | Anchor | raw/bronze/silver/gold/rejected/quarantine | bucket/prefix evidence + ingestion | 2 | Planned |
| AWS Glue | Anchor | crawler, catalog, jobs, bookmarks, DQ | job/catalog/DQ evidence | 3,5,6 | Planned |
| Amazon Redshift | Anchor | staging/core/marts/audit/control | ERD + SQL + business output | 4 | Planned |
| Sales/vending/payment data | Anchor | synthetic/portfolio-safe domain models | samples + model + queries | 1,4 | Planned |
| Python | Anchor | ingestion, validation, testing, utilities | code + tests | 1–11 | Planned |
| SQL | Anchor | warehouse, validation, reconciliation | SQL + results | 4–11 | Planned |
| ERD / DB / DW design | Anchor | dimensional facts/dimensions | ERD + rationale | 4 | Planned |
| Troubleshooting / support | Anchor | failure lab + runbooks | logs → RCA → recovery | 7,8 | Planned |
| Analytical communication | Anchor | README evidence story + business outputs | concise explanations | 11 | Planned |
| Batch processing | Expansion | scheduled/incremental pipeline | schedule + successful runs | 6 | Planned |
| Streaming/event processing | Expansion | Kinesis event lab when justified | event/lag/validation evidence | 6 | Planned |
| Transaction lifecycle / settlement | Expansion | synthetic financial lifecycle | state tests + reconciliation | 1,4,5 | Planned |
| Data Quality | Both | contracts/rules/quarantine | PASS + FAIL DQ reports | 3,5 | Planned |
| Reconciliation | Both | source-to-target + business totals | PASS + blocked-publish FAIL | 5,8 | Planned |
| Monitoring / observability | Both | CloudWatch metrics/logs/alerts | dashboard/log/alert evidence | 8 | Planned |
| Incident / RCA / recovery | Both | failure injection and runbook | incident → recovery → regression | 7,8 | Planned |
| Security / governance | Both | IAM/KMS/Secrets/masking/catalog/lineage | allow/deny + classification | 10 | Planned |
| Terraform / IaC | Both | AWS environment definitions | validate/plan/deploy evidence | 2,11 | Planned |
| CI/CD | Both | GitHub Actions tests/validation | passing workflow evidence | 11 | Planned |

**Rule:** `Planned` is not an experience claim. Status becomes Implemented/Tested/Evidence-backed only after the corresponding Part is actually built, run, tested, and captured.
