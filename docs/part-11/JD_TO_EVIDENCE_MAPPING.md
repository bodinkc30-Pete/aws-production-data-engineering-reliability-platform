# JD → Evidence Mapping

Anchor JD: **SUN VENDING TECHNOLOGY PUBLIC COMPANY LIMITED — Data Engineer (Hybrid)**.
Banking/financial coverage is an expansion context and does not replace the anchor JD.

| Capability | Project evidence |
|---|---|
| Data pipeline | Raw → Bronze → Silver → Gold/Mart architecture and acceptance evidence |
| AWS S3 | encrypted/versioned lake zones, ingestion and raw-fidelity proof |
| AWS Glue | crawler, Data Catalog, Glue 5.0 jobs, transformation and DQ evidence |
| PySpark / distributed processing | Glue Spark transformations, partitioning and skew experiments |
| Amazon Redshift | warehouse model, reconciliation, business outputs and performance benchmark |
| Data warehouse design | staging/core/fact/dimension model and business-output queries |
| Payment / transaction data | retail/payment anchor datasets plus synthetic financial extension |
| Incremental loading | watermark/checkpoint, late-data, backfill and idempotency evidence |
| Data Quality | contracts, DQ rules, semantic-state profiling and publication gates |
| ETL / ELT testing | pytest automation, source-to-target and transformation-rule tests |
| Negative testing | 15 controlled bad-data fixtures and failure-lab incidents |
| Reconciliation | source/target rows, keys and monetary totals with publication gate |
| Monitoring | CloudWatch metrics/logs/alarms plus local observability evidence |
| Incident / RCA / recovery | failure injection, RCA, corrected-source backfill and recovery proof |
| Performance | 100K → 1M → 10M local scale, Glue Spark and Redshift benchmark |
| Capability | Project evidence |
|---|---|
| Security / governance | S3 controls, ownership, access matrix, classification, lineage and permission-boundary evidence |
| Catalog / lineage | Glue Catalog metadata plus Source → Raw → Bronze → Silver → Gold/Mart → Evidence traceability |
| CI/CD | GitHub Actions regression, acceptance and Terraform validation workflow |
| Infrastructure as Code | Terraform configuration, fmt/validate and guarded manual plan/apply model |
| DEV / TEST / PROD concept | environment-specific delivery model with production approval boundary |
| Reliability / recoverability | 17 incident classes, retry classification, recovery and prevention controls |
| Data QA discipline | regression, integration, UAT-style acceptance and closure gates |

## Banking / financial expansion
Synthetic accounts, deposits, loans, repayments, card transactions and settlement-style flows demonstrate financial-data controls without claiming real bank production experience or regulatory submission ownership.

## Claim boundary
The repository proves engineering capability through synthetic data and bounded authenticated AWS evidence. It must not be described as real enterprise production ownership.
