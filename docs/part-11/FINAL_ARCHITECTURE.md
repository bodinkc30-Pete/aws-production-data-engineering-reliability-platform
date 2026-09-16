# Final Architecture — Project 09

## Identity

Project 09 is an AWS Production Data Engineering & Reliability Platform. Retail, e-commerce, vending and payment are anchor use cases; banking/financial datasets are synthetic expansion scenarios.

## Data path

```text
Synthetic/portfolio-safe sources
        |
        v
S3 Raw -> Bronze -> Glue/Spark -> Silver + Quarantine -> Gold / Warehouse
                    |                    |                    |
                    v                    v                    v
               Glue Catalog          DQ evidence        Redshift / marts
                    |                    |                    |
                    +------ Monitoring / reconciliation ----+
                                      |
                                      v
                         Incident -> RCA -> Recovery
```

## Control plane

- Terraform defines S3 lake controls and Glue runtime IAM resources.
- GitHub Actions runs regression and Terraform validation on push/PR.
- Authenticated Terraform plan/apply is manual-only and environment-gated.
- CloudWatch evidence covers incident detection and recovery behavior.
- Portfolio evidence is sanitized before Git publication.
