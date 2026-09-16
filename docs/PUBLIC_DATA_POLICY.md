# Public Data Policy

This repository is intended for public portfolio use.

Company and client names may appear only as business context, public JD attribution, or portfolio framing. Their presence does not imply publication of employer/client production data or ownership of those production systems.

## Allowed

- Company/client names used as context
- Public job-description references
- Synthetic or sanitized retail, vending, payment, and financial fixtures
- Generalized architecture, engineering patterns, tests, and portfolio evidence
- Sanitized screenshots and CI evidence

## Forbidden

- Credentials, access keys, secrets, tokens, OTPs, or private keys
- AWS account identifiers or other private cloud-account identifiers
- Personal email addresses, phone numbers, addresses, or other PII
- Real bank/card/account/tax/national identifiers
- Real customer-level or transaction-level records
- Non-public pricing, contracts, commercial terms, internal financials, or confidential operating metrics

## Publication model

The public repository is published from a sanitized current-tree snapshot. Private source history is not exported when historical commits contain private cloud-account identifiers or other non-public evidence metadata.

The automated gate is:

`python scripts/validate_public_release_safety.py --tree-only`

A clean public repository can also be checked with `--history`.
