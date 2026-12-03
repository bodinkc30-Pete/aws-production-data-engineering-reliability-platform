# P07 — Evidence audit, 4 December 2026

## What, why, who, where, when and how

- **What:** Full regression with dbt preparation and recovery/reconciliation acceptance.
- **Why:** let technical reviewers verify the data-engineering behavior rather than relying on a skill list.
- **Who:** evidence collected and documented with AI assistance at the repository owner's request. No independent candidate assessment is asserted.
- **Where:** existing GitHub-hosted CI; screenshots captured from a clean browser session on the owner's Windows workstation.
- **When:** source run and timestamps are linked below; evidence collection UTC: 2026-12-03T17:28:55+00:00.
- **How:** opened the original public Actions run page, captured its actual UI, verified run ID and source commit in the page, and selected relevant actual job-log excerpts. No fresh runtime or cloud deployment was triggered by the collection itself.

## Result

dbt preparation completed and 640 regression tests passed. The acceptance log reports recovery_and_reconciliation_passed=true. The workflow overview includes policy checks; a skipped OIDC claim job is not counted as an authenticated cloud check.

- [Original workflow run 47111254816](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/47111254816)
- [Original job 144270322457](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/47111254816/job/144270322457)
- Tested source commit: 88b22112120b3952756ec3f154d77db8944c1e1f.
- Repository HEAD at evidence collection: 88b22112120b3952756ec3f154d77db8944c1e1f. A subsequent evidence-only commit is not the source commit of the pictured run.

## Direct screenshot — actual GitHub Actions UI

![Direct GitHub Actions run screenshot](ci-direct.png)

The capture shows the actual public workflow overview, not a reconstructed UI. Workflow success is not proof that every possible production failure was tested.

## Selected execution output — browser log viewer

![Browser capture of selected actual execution output](execution-log-view.png)

[Selected timestamped execution log](selected-execution-log.txt). Only relevant public-safe log excerpts were retained; the complete log remains on the original CI job. P02's long E2E JSON is parsed to selected fields for readability. This is not a direct application or terminal screenshot.

## Scope and remaining evidence gaps

Hosted regression with policy/local runtime checks. Authenticated Terraform/OIDC not demonstrated by this proof.

**Next evidence:** Fresh authenticated AWS console/runtime/cost verification; real production alerts and HA.

Existing architecture diagrams and historical evidence remain unchanged. This audit does not certify production readiness or the candidate's independent competence. No private business data, raw customer files, credentials or new cloud resources were used.

## Integrity

| File | SHA-256 |
|---|---|
| ci-direct.png | 41e63e2c17f77880bf6648e94fd4b1be3db80cc6e7a655b5b5a06d9ac2795aee |
| execution-log-view.png | 0af4f89c5e208e33ecae37b14e0e7dea9e8cf24f1ae9dedc71f6dea1102e4d4b |
| selected-execution-log.txt | 5b2375461c25ff0462f1a8793d51f9c249cfd0cd1c815bb7806f8fc933bee463 |
