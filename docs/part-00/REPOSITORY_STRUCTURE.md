# Repository / Folder Plan

```text
PROJECT-09-AWS-PRODUCTION-DATA-ENGINEERING-RELIABILITY-PLATFORM/
├─ config/                 # non-secret project configuration
├─ data/                   # portfolio-safe source/fixtures by later Parts
├─ data_contracts/         # contracts and schema expectations
├─ docs/                   # architecture, part docs, runbooks, evidence story
│  ├─ part-00/
│  └─ images/01..13-*/
├─ evidence/               # machine-readable validation/reports
├─ infra/terraform/        # AWS IaC
├─ monitoring/             # metric/alert definitions and dashboards-as-code
├─ scripts/                # validation and operational helpers
├─ src/                    # ingestion/transformation/application code
├─ sql/                    # Redshift + validation + reconciliation SQL
├─ tests/                  # unit/integration/E2E/DQ/recovery/performance tests
├─ .github/workflows/      # CI/CD in later Part
├─ README.md
└─ PROJECT_09_..._MASTER_HANDOFF_2026-09-11.md
```

## Design intent
- Separate source code, infrastructure, SQL, tests, monitoring and evidence.
- Keep secrets outside Git.
- Keep bad-data fixtures deliberate and safe for regression/failure testing.
- Keep evidence attributable to a Part and capability.
- Avoid adding empty technology folders for services that are not justified; core folders above support the committed roadmap.
