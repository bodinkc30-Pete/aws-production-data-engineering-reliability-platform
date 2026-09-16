# Part 4 Closure Report — Redshift Warehouse & Data Modeling

**Project:** Project 09 — AWS Production Data Engineering & Reliability Platform  
**Part:** 4 — Redshift Warehouse & Data Modeling  
**Status:** CLOSED — 3-round acceptance passed  
**Runtime:** Amazon Redshift Serverless, ap-southeast-1

## Scope completed

Part 4 implements the warehouse layer required by the canonical Master Blueprint:
- ERD and dimensional model
- staging / core / marts schemas
- facts and dimensions for retail, vending, payment and synthetic financial use cases
- SQL transformations with explicit truth-preserving conversion
- key / constraint strategy
- business marts
- audit / control / reconciliation tables
- publication gate and query examples

The runtime proof used only synthetic / portfolio-safe data. No real bank production data is claimed.## Runtime evidence

- 23 / 23 Golden S3 source objects mapped uniquely before COPY.
- 61 DDL statements executed in 6 successful transactional batches.
- 46 staging load statements executed in 4 successful batches.
- 67 core / mart / audit statements executed in 6 successful batches.
- 57 warehouse tables present during runtime.
- 27 / 27 required core target models populated.
- Staging row counts matched the local Golden baseline for all 23 sources.
- Orders, payments, transactions, settlements and vending totals each reconciled to `300.00` for the Golden fixture.
- Required modeled foreign-key null checks returned `0`.
- Reconciliation checks returned PASS.
- Warehouse publication gate returned `PUBLISHED` only after DQ/reconciliation PASS.

## Truth preservation decisions

`dim_branch` intentionally contains a `N/A / NOT_APPLICABLE` row because the source package does not provide branch data. No synthetic branch was invented merely to make the schema look complete.

`fact_inventory_movement` is documented as snapshot-derived from machine inventory. It is not represented as a true event-level movement source.

COPY uses exact Golden S3 objects rather than whole prefixes because `raw/payments/` also contains a Part 3 failure fixture. This prevents silent test-data contamination of warehouse facts.## Cost / security controls

Redshift Serverless runtime was deliberately bounded:
- private workgroup (`publiclyAccessible=false`)
- SSL required
- base capacity = 4 RPU
- max capacity = 4 RPU
- daily usage limit = 1 RPU-hour with `deactivate` breach action
- IAM temporary database identity; no database password stored in the repository

After runtime evidence was captured, teardown was verified with:
- Project 09 Redshift workgroups = 0
- Project 09 Redshift namespaces = 0
- temporary Redshift IAM role = absent
- Redshift runtime resources remaining = 0

## Troubleshooting evidence

The first Data API authentication probe reached Redshift successfully but failed because the test SQL used `current_database` instead of `current_database()`. The corrected probe returned the IAM runtime user and database successfully. This is retained as troubleshooting evidence instead of being hidden.

A second prevention finding was more important: the Raw payments prefix contained both the Golden dataset and an intentional Part 3 bad-data fixture. Part 4 therefore switched to exact-object loading before warehouse execution.## Visual evidence for README

The AWS Console browser session was not authenticated, so no sign-in or credential action was taken. Instead, the README uses visual evidence rendered from committed AWS CLI / Redshift Data API results:

- `docs/images/05-warehouse/part4-redshift-runtime-evidence.png`
- `docs/images/05-warehouse/part4-reconciliation-publication.png`
- `docs/images/05-warehouse/part4-warehouse-erd.png`

These visuals are evidence summaries, not fabricated console screenshots. Their values are derived from the machine-readable files under `evidence/part-04/`.

## Three-round closure rule

1. **Requirements / Structure:** model scope, ERD, staging/core/marts, target dimensions/facts, constraints, audit/control and query examples.
2. **Runtime / Data:** transactional execution, 23-source row-count reconciliation, totals, FK resolution, marts, business queries and publication gate.
3. **Evidence / Security / Cost:** sanitized evidence, README visuals, no Project 09 Redshift runtime resource left active, and repository documentation updated.

Part 4 may be considered CLOSED only while all three rounds pass.