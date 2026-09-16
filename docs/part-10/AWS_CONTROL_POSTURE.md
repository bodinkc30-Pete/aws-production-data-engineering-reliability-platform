# Part 10 — AWS Control Posture

| Control area | Verified state | Portfolio claim |
|---|---|---|
| S3 public exposure | Public-access block configured | Implemented |
| S3 encryption | AES256 server-side encryption configured | Implemented |
| S3 versioning | Enabled | Implemented |
| S3 lifecycle | 14-day object retention / 3-day noncurrent version retention | Implemented portfolio cost control |
| Glue Catalog | Bronze/Silver schemas and crawler metadata present | Implemented |
| Glue lineage | Crawler lineage enabled | Implemented |
| KMS | AWS-managed S3 key path observed | Reviewed/used through AWS-managed encryption path |
| Secrets Manager | Read-only service boundary reviewed; no project secret dependency deployed | Reviewed only |
| Lake Formation | Catalog not registered; credentials not used | Not enforced / not claimed |

## Claim discipline

The project does not claim customer-managed KMS, deployed Secrets Manager application credentials, or Lake Formation enforcement because those controls were not required or proven for the implemented synthetic pipeline.
