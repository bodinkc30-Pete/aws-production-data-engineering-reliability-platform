# Part 2 — AWS Infrastructure & Raw Ingestion

## Goal
Provision the minimum AWS foundation required to demonstrate secure raw ingestion without keeping expensive resources running unnecessarily.

## Planned runtime resources
- One private S3 data-lake bucket
- Zones: raw, bronze, silver, gold, rejected, quarantine
- S3 public-access block
- S3 server-side encryption (AES256)
- Short lifecycle retention for portfolio cost control
- Least-privilege Glue service role scoped to the Project 09 bucket

## Raw ingestion
`python scripts/ingest_raw_to_s3.py` uploads the 23 Golden CSV datasets with source, run_id and ingested_at metadata. Raw values are preserved; no destructive imputation occurs.

## Validation
`python scripts/validate_raw_landing.py` verifies object count, non-zero objects, raw-prefix placement and audit metadata.

## Truth Preservation
Raw/Bronze preserves source fidelity. Missing, blank, whitespace, zero, unknown and other semantic states are not silently collapsed.

## Cost and domain guardrail
No custom domain is required. Route 53 is not used. No EC2, NAT Gateway, always-on database, or other always-running compute is part of Part 2.

## Current runtime status
AWS CLI is installed but is not authenticated in the terminal session. Terraform may be initialized and validated locally, but no AWS apply will be claimed until authentication is available and runtime evidence is captured.
