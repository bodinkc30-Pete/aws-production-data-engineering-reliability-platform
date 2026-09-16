# Part 10 — Retention & Encryption Posture

## S3 controls from Terraform

- Public access blocking is enabled for ACLs and bucket policies.
- Server-side encryption uses `AES256`.
- Bucket versioning is enabled.
- Portfolio lifecycle expiration defaults to 14 days.
- Noncurrent object versions expire after 3 days.
- Data zones are raw, bronze, silver, gold, rejected, and quarantine.

## Governance interpretation

The 14-day lifecycle is a portfolio cost-control setting, not a claim about a real financial institution's regulatory retention period. Production retention must be defined by applicable business, legal, and regulatory policy.

No customer-managed KMS key is created solely to produce portfolio evidence. The repository records the encryption posture that is actually configured rather than claiming controls that were not deployed.
