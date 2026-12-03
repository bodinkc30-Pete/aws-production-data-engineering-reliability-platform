# Portfolio P07 — evidence review, 2026-12-03

AI-assisted public repository review at owner's request. Development project 09; historical image labels retained. Reviewed source commit [9dd3aae](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/commit/9dd3aae6c38068d378ccdf433a5a8d4eb7cd25c7). Workstation offline. No fresh AWS or local execution, no private data accessed.

## Verified hosted evidence
[Run 35319231297](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/35319231297), completed 2026-09-18, success. [Regression job](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/35319231297/job/105517723838) log: `640 passed in 2.97s`. Terraform validate job succeeded; authenticated Terraform job skipped. CI contains separate policies for DMS CDC, streaming, schema, replay/backfill, observability, Airflow, lineage, governance, disaster recovery and FinOps. These policy/local jobs are not fresh AWS deployment proof.

## Interview evidence register
| Topic | Source and boundary |
|---|---|
| Warehouse / reconciliation | [Redshift closure](../part-04/PART_04_CLOSURE_REPORT.md), [summary](../images/05-warehouse/part4-reconciliation-publication.png). Historical bounded AWS results: 23/23 source counts matched; synthetic control amounts 300.00; publication gated on DQ and reconciliation. |
| Failure detection | [Machine-readable incident](../../evidence/part-07/incidents/silent_data_failure.json), [summary](../images/08-incidents/part7-silent-failure-signature.png). Local synthetic fixture: technical SUCCEEDED, required amount missing, data FAIL, Gold BLOCKED. |
| Root cause and recovery | [Scenario record](../../evidence/part-08/incident_recovery_scenario.json). Controlled missing amount; no blind retry; corrected source backfill; 3/3 rows, 350.00 source and target, 0 missing values; publication PUBLISHED. |
| Monitoring | [CloudWatch summary](../images/09-recovery/part8-cloudwatch-alarm-recovery.png), [runbook](../part-08/RUNBOOK.md). Historical authenticated ALARM -> OK; 2 events; temporary alarm and log group removed per record. |
| Performance | [Redshift tuning summary](../images/10-performance/part9-redshift-tuning-cost.png). Historical 1M synthetic rows; baseline median 51.241 ms, tuned 54.595 ms (6.55% slower). Do not claim a speedup. |
| SQL / Python | [SQL transforms](../../sql/part-04/02_transform_core_and_marts.sql), [Glue PySpark](../../src/glue/p09_bronze_silver.py), [DQ SQL](../../sql/part-05/data_quality_validation.sql). |
| Security / infrastructure | [Terraform](../../infra/terraform), [public data policy](../PUBLIC_DATA_POLICY.md). Distinguish policy validation from deployed enforcement. |

The four selected images were visually inspected on 2026-12-03; they are rendered historical evidence summaries, not direct AWS Console screenshots. Other 25 historical PNGs remain in the original public repository and are not individually certified in this review. No new screenshot or test was fabricated.

## Incident record: who / when / what / why / how / result
Historical portfolio lab, original operator and capture time not independently authenticated. Public review date 2026-12-03. Synthetic required amount missing despite technical success; detect with required-field gate; block Gold; correct source, backfill and reconcile before publishing. Prevent recurrence with contract and missing-rate monitoring. No employer production or telecom-specific workload claimed.

## Candidate exercise (not assessed)
Explain missing vs legitimate zero, incremental checkpoint safety, DQ publication gating, rollback vs replay, and the slower Redshift result. Reproduce a missing-required-field scenario from synthetic fixtures; show before/after counts, incident JSON, RCA and CI or terminal proof. No score awarded.

## Open gates
Fresh regression on current workstation, remaining image/privacy review, direct AWS Console capture, current cloud resource/cost check and independent candidate demonstration remain pending. This document is a public evidence review, not production certification.
