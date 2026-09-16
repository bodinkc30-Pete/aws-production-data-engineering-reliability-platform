# Security Policy

## Portfolio boundary
Project 09 contains synthetic portfolio data and sanitized engineering evidence. Do not submit real credentials, OTPs, private customer data, confidential employer data, AWS account identifiers or infrastructure secrets in issues, pull requests or screenshots.

## Reporting
If a repository artifact appears to expose a credential or sensitive identifier, do not quote the value in a public issue. Report only the affected path and the type of exposure through a private channel available to the repository owner.

## Release hygiene
Every remote release must pass current-tree sensitive scanning, oversized-artifact checks, relative-link validation and generated-file checks before publication.

Historical local Git commits are not exported to the portfolio remote when they contain identifiers that have since been redacted.