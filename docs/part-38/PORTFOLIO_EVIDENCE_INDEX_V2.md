# Portfolio Evidence Index v2

## Extended Phase 2 waves
| Wave | Parts | Evidence theme |
|---|---:|---|
| Platform foundation | 12-16 | GitHub release governance, PR controls, environments, Terraform state/drift, OIDC/IAM boundaries |
| Ingestion & CDC | 17-22 | event ingestion, Kinesis, DMS CDC, schema evolution, replay/backfill, DLQ operations |
| Lakehouse & analytics | 23-25 | Iceberg, Athena optimization, dbt transformation/testing/docs |
| Warehouse & reconciliation | 26-28 | SCD2/MERGE, workload engineering, cross-engine reconciliation |
| Orchestration & observability | 29-33 | Airflow/MWAA patterns, SLI/SLO, incident routing, lineage, data-contract CI/CD |
| Security, resilience & FinOps | 34-37 | Lake Formation, KMS/secrets, DR/restore, cost attribution/anomaly/teardown |

## Machine-readable acceptance
- `evidence/part-38/cross_wave_regression.xml`
- `evidence/part-38/e2e_acceptance_v2.json`
- `evidence/part-38/failure_lab.json`
- `evidence/part-38/policy_validation.json`
- `evidence/part-38/part38_validation_3round.json` after closure

## Claim classes
Evidence is labeled conceptually as planned, simulated, local-compatible, authenticated AWS runtime, or production-style portfolio evidence. A design or local test is not silently promoted to authenticated AWS runtime evidence.
