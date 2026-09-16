# Part 36 Backup, Restore & Disaster Recovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove recoverability of critical data, metadata, configuration, and state with explicit RPO/RTO, restore sequencing, reconciliation, and regional recovery behavior.

**Architecture:** Add a deterministic recovery policy plus a local DR simulation engine. Terraform remains design-only and validates backup/versioning/recovery controls without creating persistent AWS resources. Evidence scripts exercise successful restore drills and signature failure cases, then CI gates Part 36.

**Tech Stack:** Python 3.12+, pytest, JSON, Terraform AWS provider, GitHub Actions.

**Spec:** `PROJECT_09_EXTENDED_ROADMAP_PHASE_2_2026-09-14.md` — Part 36.

## Global Constraints

- Complete one whole Extended Part at a time with the same 3-round closure gate.
- Never claim planned or simulated AWS behavior as authenticated AWS runtime.
- Use local-first validation; do not create persistent/high-cost AWS resources.
- Technical SUCCESS does not imply Data SUCCESS; restore must pass reconciliation.

---

### Task 1: Recovery policy and deterministic engine

**Files:**
- Create: `config/backup_restore_dr.json`
- Create: `src/recovery/__init__.py`
- Create: `src/recovery/backup_restore_dr.py`
- Test: `tests/test_part36_backup_restore_dr.py`

- [ ] Write failing tests for policy validation, RPO/RTO, restore ordering, backup inventory, successful restore, regional failover, and incomplete-restore blocking.
- [ ] Run Part 36 tests and confirm they fail because the module/config do not yet exist.
- [ ] Implement the smallest recovery engine that satisfies those tests.
- [ ] Re-run Part 36 tests until green.

### Task 2: Restore drill, failure lab, and policy validation

**Files:**
- Create: `scripts/run_part36_restore_drill.py`
- Create: `scripts/run_part36_failure_lab.py`
- Create: `scripts/validate_part36_backup_restore_dr.py`
- Create: `evidence/part-36/*` at runtime.

- [ ] Add failing tests asserting the scripts/gates exist and produce safe evidence.
- [ ] Implement a timed restore drill with reconciliation and a failure lab for deleted object/table, corrupted state, unavailable primary path, and incomplete restore.
- [ ] Generate sanitized evidence without copying protected data or credentials.
- [ ] Validate all Part 36 policy requirements and runtime evidence.

### Task 3: Terraform DR design and CI gate

**Files:**
- Create: `infra/terraform/modules/backup_restore_dr/{main.tf,variables.tf,outputs.tf,versions.tf}`
- Modify: `.github/workflows/ci.yml`
- Modify: `config/phase2.yaml`

- [ ] Add failing tests for versioning, backup vault/plan, recovery-region strategy, and CI job presence.
- [ ] Implement design-only Terraform controls and validate the module locally.
- [ ] Add `backup-restore-dr-policy` CI job and mark Part 36 IN_PROGRESS.
- [ ] Run targeted tests, full regression, Terraform validation, repository hygiene, and `git diff --check`.

### Task 4: Documentation, implementation commit, and 3-round closure

**Files:**
- Create: `docs/part-36/BACKUP_RESTORE_DISASTER_RECOVERY.md`
- Modify: `config/phase2.yaml` during closure.
- Create: `evidence/part-36/part36_validation_3round.json` and remote CI evidence during closure.

- [ ] Document RPO/RTO assumptions, restore sequence, regional strategy, failure handling, and truth classification.
- [ ] Commit implementation and push to `main`.
- [ ] Verify remote CI and record the successful run without secrets.
- [ ] Run 3-round closure gate, mark Part 36 CLOSED, commit, push, and leave the working tree clean.
