# Project 09 Maintenance Runbook

## Operating state

Project 09 is COMPLETE. Part 0-38 and Extended Phase 2 are CLOSED.
The immutable maintenance baseline is release `v2.0.1` at commit `653e230c5a80fff90232ad56b4e16ff393f95111`.
The baseline CI run is `35070068492` with conclusion `success`.

The project is now in `MAINTENANCE_ONLY` mode.
Do not restart Part 0, reopen a closed Part, or invent Part 39 without an explicitly approved new roadmap.

## Allowed maintenance

- Documentation corrections that preserve the evidence boundary.
- Dependency or CI compatibility fixes required to keep existing tests reproducible.
- Encoding, portability, hygiene, and link fixes.
- Security fixes that do not add a new project capability claim.
- Evidence metadata corrections when they reference already verified work.
- Fresh-clone verification and repository-health checks.

## Changes that require a new approved roadmap

- A new Part, Phase, platform, or major capability.
- New persistent AWS infrastructure or materially higher cloud cost.
- New production-ownership claims or a broader authenticated-runtime claim.
- Re-scoping the anchor JD or changing the canonical project identity.
- Replacing the immutable maintenance baseline.

## Health check sequence

Run maintenance verification in this order:

1. Confirm `main` is clean and tracking `p09proof/main`.
2. Run `python -m pytest tests/test_project09_finalization.py -q`.
3. Run `python scripts/validate_project09_finalization.py`.
4. Prepare Part 32 dbt artifacts before a full clean-runner regression when required.
5. Run the full test suite and require zero failures/errors.
6. Run `python scripts/validate_part12_release.py` for repository hygiene.
7. Confirm the latest relevant GitHub Actions run is successful.
8. Confirm no unsupported AWS billing, credit, or production ownership claim was introduced.
9. Confirm `part39_exists` remains `false` unless a new roadmap was explicitly approved.

## Release policy

`v2.0.0` is the immutable Extended Phase 2 closure release.
`v2.0.1` is the immutable post-release finalization and maintenance baseline.
Normal maintenance commits do not automatically move either baseline.
Create another patch release only when a maintenance change itself needs a new externally referenced stable point.

## Cost and cloud boundary

Routine maintenance must be local/CI-first.
Do not create persistent AWS resources merely to prove maintenance health.
Authenticated AWS checks must be read-only unless the user explicitly approves a bounded mutation.
Missing billing data is not zero cost, and no exact bill or credit balance may be claimed without verified evidence.

## One-command maintenance health check

For a quick local maintenance check, run:

```powershell
python scripts/run_project09_maintenance_health.py
```

For the complete local maintenance gate, including Part 32 artifact preparation, full regression, and repository hygiene, run:

```powershell
python scripts/run_project09_maintenance_health.py --full
```

To also verify the immutable baseline GitHub Actions run, add `--remote`:

```powershell
python scripts/run_project09_maintenance_health.py --full --remote
```

The command is read-only with respect to AWS. It never creates cloud resources or moves the immutable maintenance baseline.


## CI health snapshot

GitHub Actions runs the maintenance health contract in CI-safe mode:

`python scripts/run_project09_maintenance_health.py --ci --output "$RUNNER_TEMP/p09-maintenance-health.json"`

The JSON file is uploaded as a CI artifact for that workflow run. It is transient verification evidence and does not replace `evidence/final/maintenance_baseline.json`, move release `v2.0.1`, or redefine the immutable maintenance baseline.

## Maintenance health artifact contract

CI health snapshots use schema version `1.0` and include source provenance.
The snapshot records the checked source commit and, in GitHub Actions, the workflow run ID and workflow SHA.
CI validates the JSON contract before upload; a malformed, scope-drifted, or sensitive-key payload fails the maintenance-health job.
The workflow snapshot is an ephemeral CI artifact, not a replacement for the immutable `v2.0.1` baseline.
Maintenance health artifacts use a bounded retention of **14 days**.
Do not copy credentials, tokens, passwords, secrets, access keys, or private keys into a health snapshot.
