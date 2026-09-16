# Part 14 — DEV / TEST / PROD Environment Separation

## Goal
Make promotion explicit and prevent environment mixing across Project 09 Phase 2.

## Implemented model
- DEV resource prefix: `p09-dev`
- TEST resource prefix: `p09-test`
- PROD resource prefix: `p09-prod`
- environment-specific variable namespaces: `P09_DEV_*`, `P09_TEST_*`, `P09_PROD_*`
- portfolio data policy remains `synthetic_only` in all environments
- real PII is disabled in all environment configurations
- cross-environment references are rejected by policy

## Promotion rule
Only sequential promotion is allowed:

`DEV -> TEST -> PROD`

Direct `DEV -> PROD` promotion is rejected by the policy model.

## Approval boundary
DEV does not require release approval. TEST and PROD require explicit promotion approval in the environment policy model.

## Failure behavior proved
- production-style resource identifier placed in DEV is rejected
- missing required environment variable declaration is rejected
- unsafe cross-environment reference is rejected
- duplicate environment resource prefixes are rejected by set validation

## CI integration
GitHub Actions includes an `environment-policy` job that runs the same validator on push and pull request workflows.

## Evidence boundary
This Part proves configuration and promotion separation. It does not claim three continuously deployed AWS environments. No new AWS compute/resource was required for this Part.

## Evidence
- `config/environments/dev.json`
- `config/environments/test.json`
- `config/environments/prod.json`
- `evidence/part-14/environment_validation.json`
- `evidence/part-14/failure_lab.json`
- `evidence/part-14/part14_pytest.xml`
