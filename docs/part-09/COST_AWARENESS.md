# Part 9 Cost Awareness

## Cost controls used

- Local 100K / 1M / 10M benchmarking creates no AWS compute cost.
- Local runtime datasets are deleted after measurement.
- Glue proof used one bounded Glue 5.0 job with 2 x G.1X workers, 10-minute timeout, and `MaxRetries=0`.
- Glue temporary job and S3 runtime objects were removed after evidence capture.
- Redshift proof used temporary private Serverless capacity at 4 RPU base/max.
- A daily serverless usage limit with `deactivate` breach action bounded the experiment.
- Redshift workgroup, namespace, temporary IAM role, and S3 runtime prefix were removed after evidence capture.

## Measurement discipline

Cost engineering is evaluated together with runtime. DQ/profiling overhead is measured rather than treated as free, partitioning is assessed using both query time and bytes touched, and physical tuning is accepted only when measurement supports the claim.

The Redshift tuned table was 6.55% slower for the tested workload. The result is retained rather than hidden because avoiding ineffective tuning is itself a cost and reliability control.

## Final live verification

Authenticated final AWS checks reported `resources_remaining = 0` for Part 9 Redshift runtime resources. This repository does not claim an exact AWS bill or remaining credit balance; billing review is kept separate from engineering evidence.
