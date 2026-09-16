# Part 36 — Backup, Restore & Disaster Recovery Engineering

## Goal
Part 36 proves that critical data, metadata, configuration, and control state can be recovered through a deterministic, verifiable restore process instead of assuming that backups are sufficient.

## Recovery objectives
The Part 36 policy defines an RPO of 60 minutes and an RTO of 120 minutes. A restore may technically recover data but still record an RTO breach if recovery exceeds the target.

## Backup inventory
The recovery inventory covers four critical asset classes:

- pipeline configuration through Git release and versioned configuration artifacts;
- Terraform/control state through a versioned remote-state design;
- catalog metadata through versioned metadata export and recreation;
- S3 data through object versioning plus an AWS Backup design.

Each asset has an explicit recovery order so control state and metadata are restored before data processing resumes.

## Restore sequence
The restore sequence is intentionally gated:

1. Declare the incident.
2. Freeze writes.
3. Select a valid recovery point.
4. Restore control state.
5. Restore metadata.
6. Restore data.
7. Reconcile restored truth.
8. Resume writes only after reconciliation passes.

## Reconciliation gate
A restore is not treated as data success unless row counts, checksums, and metadata all match. Incomplete restores remain blocked and writes do not resume.

This preserves the Project 09 truth rule: technical success does not imply data success, and missing data must not be silently interpreted as zero.

## Failure laboratory
The local failure lab exercises five signature incidents:

- missing backup or deleted data with no valid recovery point;
- corrupted control state with no recoverable state backup;
- unavailable primary path when the recovery region is unavailable;
- incomplete restore with row-count/checksum mismatch;
- stale recovery point that violates the 60-minute RPO.

Each scenario must fail with a distinct reason code so operators can identify the recovery blocker from evidence instead of guessing.

## Regional recovery strategy
The primary region is modeled as `ap-southeast-1` and the recovery region as `ap-southeast-2`. Promotion is deliberately manual in this Part; automatic DNS or production traffic failover is not claimed.

The restore drill demonstrates a primary-path-unavailable scenario that uses the recovery region and still requires reconciliation before the recovery is accepted.

## Terraform design
The validated Terraform module includes S3 versioning, encrypted recovery storage, an AWS Backup vault, backup plan, backup selection, retention policy, and recovery-region attribution.

Terraform is validated locally only. The module was not applied to AWS during this Part.

## Evidence and portfolio boundary
Part 36 records a timed deterministic restore drill, failure-lab evidence, Terraform validation, targeted tests, full regression, repository hygiene, and CI results.

The implementation does not create persistent AWS resources, does not claim authenticated AWS Backup execution, and records incremental AWS resource cost as zero for this Part.

The portfolio-safe claim is therefore: **deterministic local disaster-recovery behavior plus validated Terraform design and CI verification**.

## Data Engineer responsibilities demonstrated
This Part demonstrates recovery planning, RPO/RTO reasoning, backup inventory design, state and metadata recovery, failure isolation, post-restore reconciliation, regional recovery planning, infrastructure-as-code validation, and evidence-backed operational reliability.

An interview explanation should distinguish three separate outcomes: backup exists, restore technically completes, and restored data is actually reconciled. Only the final state represents a successful recovery for Project 09.
