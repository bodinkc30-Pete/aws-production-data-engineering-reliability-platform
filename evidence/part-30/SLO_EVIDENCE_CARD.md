# Part 30 SLO Evidence Card

Evaluation window: 20 periods.

| SLI | Threshold | SLO | Result |
|---|---:|---:|---|
| Freshness | <= 60 min | 95% | BREACH: 2 bad periods / 1 allowed |
| Completeness | >= 99% | 95% | HEALTHY, but repeated near-threshold degradation detected |
| Accuracy | >= 99.5% | 95% | BREACH: 2 bad periods / 1 allowed |
| Volume | 0.80–1.20 expected ratio | 95% | HEALTHY |
| Pipeline availability | 100% per period | 99% | HEALTHY |

Technical status: **HEALTHY**  
Data status: **BREACH**  
Overall status: **BREACH**

Alert-noise proof: 5 repeated freshness breach events produced 2 notifications and 3 suppressed duplicates under the three-period cooldown. Suppressed alerts remain in the breach timeline.

Action on SLO breach: page owner, block publication and begin RCA. Technical success never overrides a data SLO breach.
