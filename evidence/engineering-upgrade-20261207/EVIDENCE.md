# P07 offline engineering upgrade - 7 December 2026

Baseline e986b10. Fresh baseline: 640 pytest and 24 dbt tests. Recovery reconciliation had eight false-pass cases in 11 new tests; fixed using finite Decimal amounts and unique, nonblank transaction keys with exact key-to-amount parity. Six new curated handoff tests pass. Locked regression runtime (Python 3.12) passed 657 tests after dbt artifact preparation. The separate Airflow environment and other policy jobs retain their existing dependency configuration.

Local drill p07-local-e318e723ac90: injected failure rolls back, one retry recovers two rows, rerun inserts zero, backfill adds one, conflicting replay is rejected without retry. Three rows total 350.00. Local JSON log events are not delivered cloud alerts. No production concurrency, performance improvement, or real AWS execution claim. Existing Glue/S3/Redshift historical evidence retained; direct curated-output cloud integration remains deferred.

- [Baseline log](before-regression.txt)
- [Red tests](recovery-red.txt)
- [Green tests](recovery-green.txt)
- [Locked regression](locked-regression.txt)
- [Actual operations drill](ops-drill.jsonl)

![Before actual browser log viewer](before-log-view.png)
![After actual browser log viewer](after-log-view.png)
![Local operations drill log viewer](ops-log-view.png)

## CI configuration incident

[Failed run 47807024078](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/47807024078): invalid workflow, line 35 column 31, unrecognized named-value runner in runner.temp at job-level env. No jobs started. Move external environment configuration to a Bash step using RUNNER_TEMP and GITHUB_ENV; add a regression check for placement and ordering. Hosted rerun passed.

![Actual GitHub Actions failure](ci-failed.png)


Local retest revealed one phone-heuristic false positive inside a canonical uv SHA-256 digest. Only the phone heuristic now excludes canonical hash fields in uv.lock; all other checks retain raw input. Added a regression proving real phone-pattern strings outside such hashes still trigger detection, including in malformed hashes and other files. Tree safety scan returned zero findings. Full locked regression: 659 passed. Previous 657-pass screenshot is retained as the earlier checkpoint.

## Hosted CI recovery

[Run 47810797324](https://github.com/bodinkc30-Pete/aws-production-data-engineering-reliability-platform/actions/runs/47810797324) on dd9a362: 29 executed jobs succeeded; OIDC claim proof and authenticated Terraform skipped. Terraform validation, KMS/secret lifecycle, backup/restore, orchestration and operational policy jobs passed; this is hosted local/static evidence, not a fresh AWS deployment.

![Actual GitHub Actions recovered](ci-recovered.png)

## SHA-256 (committed evidence bytes)
- after-log-view.png: adda70a4280e71004174202f0c44f708625f8c41b5f2ca7ac617de0cbb4ca2f7
- before-log-view.png: 5d4baced824cc9b3affc46092d6972e82bba0fb62131d46d56ede9a68852eecb
- before-regression.txt: 337c50a9b2b0647fbee52bf7625399cc3b100a92a678c1bcb5f61864bbfaea72
- ci-failed.png: 12d8eda15b1aa957887286370eccf897f6bced873c65251c5eb3462923a9e221
- ci-fix-regression.txt: 7cf5433a50927143af7076a7ece7be07260b34148c25ce209408de3150bba9d2
- ci-recovered.png: 6af26050f879aee57b26a52518cbdf48a687d915aa7807cef318d854506e9432
- hosted-ci.json: c343ba66e9a26f30c0924821b41fa55265be7700ebbc2ceda4e9206385d69da2
- locked-regression.txt: d9d05887504e4bbd296c7291031a97adeb9fd2313efa70197b37492d8c84d38b
- ops-drill.jsonl: 190ea8068c0ec98c651f14f22ed75f95e7265422ae38d4e5853f54c73c5d38bf
- ops-log-view.png: c2cd4405ae98176ff30ff7ec3057fd89170ea342cf90e537d47da15c6c4db5bc
- recovery-green.txt: 9dd34e2b7c4c08100f3ec70aa54093f46ee98666cb6cd7968bd3376f82912d41
- recovery-red.txt: a2c03163a4ac7bb2f8c17fa2b9a7aed475d184f4bab86ec77c4bcfbc06c11f58
