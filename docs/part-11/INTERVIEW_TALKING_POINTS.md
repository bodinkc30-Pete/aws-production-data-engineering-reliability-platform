# Interview Talking Points

## 1. What did you build?
I built an AWS production-style data engineering and reliability platform using synthetic retail/payment data with a synthetic financial-data extension. The main services demonstrated are S3, Glue/PySpark, Glue Catalog, Redshift, CloudWatch and Terraform.

## 2. What makes the pipeline production-oriented?
A successful job status is not enough. The project separately verifies data quality, reconciliation, freshness, reliability, recovery, observability, security boundaries and auditability before publication.

## 3. Give an example of a difficult data failure.
I injected a missing required amount into a technically successful run. The pipeline marked data status FAIL, blocked publication, raised a missing-rate signal, rejected automatic retry, then recovered only after an explicit corrected source record was backfilled and reconciled.

## 4. How did you test the system?
The repository contains automated contract, transformation, DQ, negative, incremental, idempotency, failure, monitoring, recovery, performance and governance tests. Full-project regression is part of the final acceptance and CI flow.

## 5. How did you handle performance?
I measured partitioning and skew at synthetic scales up to 10M rows, executed a bounded authenticated Glue Spark benchmark, and benchmarked Redshift Serverless. One tested Redshift sort-key design was 6.55% slower, and I retained that result to show that tuning must be measured rather than assumed.

## 6. How did you control cloud cost?
Cloud compute was temporary and bounded. The project uses local-first testing, temporary Glue/Redshift runtime resources, teardown verification and no always-on EC2/NAT/RDS/custom-domain requirement.
## 7. What should not be overclaimed?
This is portfolio evidence using synthetic data and bounded AWS runs. I would not present it as real banking production ownership, regulatory submission work or enterprise-scale production responsibility.

## 8. How does it map to the target JD?
The strongest direct mapping is to the SUN VENDING Data Engineer requirements: AWS Glue, S3, Redshift, pipelines, warehouse design, payment/transaction data, testing, monitoring and reliability. Financial-data scenarios broaden the same engineering controls without replacing the anchor use case.
