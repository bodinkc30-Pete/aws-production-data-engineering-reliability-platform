# Part 9 — Performance, Scale & Cost Engineering

## Purpose

Part 9 measures performance rather than assuming it. The evidence covers representative scale, partitioning, skew, Spark runtime, Redshift physical design, DQ/profiling overhead, bytes processed, throughput, and cost-aware teardown.

## Evidence boundary

- Local benchmarks are synthetic and executed on the ROG laptop.
- AWS Glue and Redshift results are authenticated AWS runtime evidence.
- No local or synthetic result is presented as production-company scale.
- A tuning change is not called an improvement unless the measured workload becomes faster.

## Local scale benchmark

| Rows | Partitioned-query speedup | Target bytes reduction | DQ overhead |
| ---: | ---: | ---: | ---: |
| 100K | 5.41x | 91.53% | 68.89% |
| 1M | 2.70x | 91.72% | 70.24% |
| 10M | 2.30x | 91.72% | 98.36% |

At 10M rows, the unpartitioned query measured about 0.0636s and the partitioned query about 0.0277s. Runtime files were removed after measurement.
## Skew experiment

A controlled 80% hot-key distribution across eight partitions measured max/mean imbalance at 6.59x before salting and 1.01x after salting, an 84.68% improvement. This is a local distribution simulation, not claimed as a Spark runtime result.

## AWS Glue Spark proof

A temporary Glue 5.0 job processed 1,000,000 synthetic rows using 2 x G.1X workers. Spark repartitioned from 2 source partitions to 10 target `event_date` partitions.

- Glue execution: 69s
- Spark partitioned write: 6.41s
- DPUSeconds: 139
- S3 partition directories: 10
- temporary Glue job and runtime S3 objects: removed after evidence capture

## Redshift tuning proof

A temporary private Redshift Serverless environment used 4 RPU base/max. The same 1,000,000-row Parquet source was loaded into a baseline table and a tuned table.

- baseline: `DISTSTYLE EVEN`, no explicit sort key
- tuned: `DISTSTYLE EVEN`, `SORTKEY(event_date, shop_id)`
- both tables: 1,000,000 rows
- amount reconciliation delta: approximately 0.000000678
- seven alternating query runs per table
Observed median query duration was 51.241 ms for baseline and 54.595 ms for the tuned table. The tested sort key was therefore 6.55% slower for this workload (`0.9386x` speedup).

This negative tuning result is retained intentionally. It demonstrates that physical design must be benchmarked against the actual workload instead of being treated as automatically beneficial.

`SVV_TABLE_INFO` and EXPLAIN output were captured as supporting evidence that the physical table designs differed as intended.

## Cost and teardown

Performance work was local-first. AWS compute was created only for bounded runtime evidence. Glue used no automatic retries and a 10-minute timeout. Redshift used temporary private Serverless capacity and a daily deactivate guardrail during the experiment.

The final authenticated AWS check confirmed:

- Part 9 Redshift workgroup absent
- Part 9 Redshift namespace absent
- temporary IAM role absent
- Part 9 Redshift S3 runtime objects = 0
- resources remaining = 0

Part 9 therefore demonstrates both performance measurement and cost-safe cleanup rather than leaving benchmark infrastructure running.
