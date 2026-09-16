# Part 10 — Permission Test Results

## Positive path

Authenticated AWS read operations succeeded for the project S3 security posture and Glue Catalog metadata.

## Negative path

An authenticated attempt to transition into the temporary Part 10 test role was rejected by AWS with `AccessDenied`. The project records this as a real denied-access result and does not broaden the deployment role solely to make the test succeed.

## Secrets Manager boundary

The temporary synthetic secret was not created successfully. CloudTrail lookup for the temporary name shows only a later describe operation used for cleanup verification. No create/delete event is claimed.

Secrets Manager therefore remains a reviewed control boundary rather than a deployed application dependency in this synthetic pipeline. The repository must never contain live secret material.
