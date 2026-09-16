# Part 38 Enterprise Acceptance v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: execute this plan task-by-task with TDD and fresh verification before completion claims.

**Goal:** Close Extended Phase 2 with one evidence-backed enterprise-style acceptance and portfolio release package.

**Architecture:** Add a deterministic release acceptance engine that aggregates Parts 12-37 closure evidence, representative failure-lab evidence, full-regression JUnit, CI status, and portfolio documentation. Keep authenticated AWS and billing claims bounded to evidence already captured; Part 38 itself creates no persistent AWS resources.

**Tech Stack:** Python 3.12+, pytest, JSON/JUnit evidence, GitHub Actions, Markdown.

**Spec:** `PROJECT_09_EXTENDED_ROADMAP_PHASE_2_2026-09-14.md` Part 38.

## Global Constraints

- Phase 2 completes only when Parts 12-38 are individually CLOSED and Part 38 cross-wave regression passes.
- Preserve planned/simulated/local-compatible/authenticated-AWS/production-style evidence distinctions.
- Never claim unsupported AWS billing, credits, production ownership, or authenticated runtime.
- No persistent/high-cost AWS resources are created for Part 38.

### Task 1: Acceptance engine and RED/GREEN tests
- Create `tests/test_part38_enterprise_acceptance_v2.py` first and verify RED.
- Create `config/enterprise_acceptance_v2.json` and `src/release/enterprise_acceptance_v2.py`.
- Validate closure records, failure evidence, claim boundaries, docs, and regression.

### Task 2: Acceptance/failure runners and CI
- Create `scripts/run_part38_enterprise_acceptance.py`.
- Create `scripts/run_part38_failure_lab.py` and `scripts/validate_part38_release.py`.
- Add `enterprise-acceptance-v2` GitHub Actions job.

### Task 3: Portfolio release package
- Create final acceptance report, evidence index, JD mapping v2, interview talking points, and visual package.
- Update README Extended Phase 2 evidence and final release boundary.
- Create Phase 2 release notes without overclaiming runtime or billing.

### Task 4: Three-round closure
- Run targeted tests, full cross-wave regression, failure lab, repository hygiene, and diff checks.
- Push implementation and require remote CI success.
- Set Part 38 and Phase 2 CLOSED only after acceptance evidence passes.
- Commit/push closure and verify closure CI on the exact final commit.
