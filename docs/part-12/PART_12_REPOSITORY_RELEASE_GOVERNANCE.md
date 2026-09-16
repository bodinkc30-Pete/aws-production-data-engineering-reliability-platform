# Part 12 — Repository Release & GitHub Remote Governance

## Decision
Project 09 will use a **Private GitHub repository first** because the user authorized continuation without explicitly choosing public visibility. Private-first is reversible; accidental public disclosure is not.

## History safety finding
The current working tree is sanitized, but a full Git-history scan found historical AWS identifiers in old evidence blobs. No AWS access key or secret access key pattern was found.

The historical identifiers include account-level and infrastructure identifiers that should not be exported merely to preserve local commit history.

## Remote release model
The canonical local repository remains untouched and retains its complete engineering history.

GitHub receives a **sanitized release history** created from clean snapshots only. Historical local commits containing identifiers are not pushed.

The remote release history starts with the completed canonical v1 snapshot and then adds the current Phase 2 repository-governance snapshot.
## Release policy
- `v1.0.0` represents the completed canonical Part 0–11 platform.
- Phase 2 remains a separate extension beginning at Part 12.
- Remote `main` contains only sanitized release snapshots.
- Converting the repository to Public requires a fresh full-tree scan and an explicit visibility change.
- Local canonical Git history is never rewritten as part of this release method.

## Repository hygiene gates
Before every remote publication:
1. scan current files for credentials and AWS identifiers;
2. reject oversized portfolio artifacts;
3. validate relative README links;
4. reject runtime/generated files that should be ignored;
5. run regression/acceptance tests;
6. require `git diff --check` and a clean release snapshot.

## Evidence boundary
The remote repository is portfolio evidence, not proof of real-bank production ownership. Synthetic banking/financial scenarios remain explicitly synthetic.## Final remote result

The sanitized release workflow is now active in a **Private** GitHub repository. The remote was created from a new two-commit release history rather than the canonical engineering history.

`v1.0.0` represents the sanitized canonical Part 0–11 snapshot. The current remote `main` carries the sanitized Phase 2 snapshot.

Remote GitHub Actions completed successfully for regression and Terraform validation. The authenticated Terraform deployment job remained skipped because it is manual-only by design.

A fresh clone of the remote was rescanned: current-tree sensitive findings = `0`; history sensitive findings = `0` across `395` text blobs.

Part 12 therefore closes without rewriting or exporting the historical local commits that contained retired AWS identifiers.
