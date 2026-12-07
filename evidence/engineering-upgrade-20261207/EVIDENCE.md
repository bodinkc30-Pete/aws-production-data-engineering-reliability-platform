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

Hosted CI acceptance pending.

## SHA-256 (committed evidence bytes)
- after-log-view.png: adda70a4280e71004174202f0c44f708625f8c41b5f2ca7ac617de0cbb4ca2f7
- before-log-view.png: 5d4baced824cc9b3affc46092d6972e82bba0fb62131d46d56ede9a68852eecb
- before-regression.txt: 337c50a9b2b0647fbee52bf7625399cc3b100a92a678c1bcb5f61864bbfaea72
- locked-regression.txt: d9d05887504e4bbd296c7291031a97adeb9fd2313efa70197b37492d8c84d38b
- ops-drill.jsonl: 190ea8068c0ec98c651f14f22ed75f95e7265422ae38d4e5853f54c73c5d38bf
- ops-log-view.png: c2cd4405ae98176ff30ff7ec3057fd89170ea342cf90e537d47da15c6c4db5bc
- recovery-green.txt: 9dd34e2b7c4c08100f3ec70aa54093f46ee98666cb6cd7968bd3376f82912d41
- recovery-red.txt: a2c03163a4ac7bb2f8c17fa2b9a7aed475d184f4bab86ec77c4bcfbc06c11f58
