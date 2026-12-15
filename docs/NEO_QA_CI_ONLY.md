# P07-A CI-only QA and temporary infrastructure hold

No Terraform, IAM, KMS, application, cloud configuration, or existing deployment workflow behavior changes. Original 29 unconditional CI jobs plus the PR infrastructure-change-hold feed the pinned reusable QA gate (b2e22066be52edfd3610a0cce9703a9dfca82e26). The two existing manual AWS identity/authenticated jobs are deliberately excluded; no manual dispatch is part of this rollout.

The hold rejects PRs whose net diff against the PR base changes paths under infra/. It is an interim merge policy until P07-B is independently reviewed; the hold is not a comprehensive security boundary (workflow callers are mutable), does not cover cloud changes outside Git or other paths, and does not authorize deployment. Push runs report that the PR hold is not applicable. A required human/security review and owner-approved policy revision are necessary before lifting this hold. No exemption or scan suppression is added.

Existing main infrastructure has historical Trivy HIGH findings (baseline run 49291309633). This CI-only change makes no security PASS claim; the strict HIGH/CRITICAL scan and provider validation on P07-B remain separate and required for its independent acceptance. Draft PR #1 is not to be merged. No AWS credential exchange, plan, apply, data migration, recovery or cloud provisioning in this pilot.

Proposed main protection: require actual GitHub Actions check contexts for all 29 original unconditional jobs, infrastructure-change-hold, and neo-qa / qa; strict up-to-date, PR-only, admin enforcement, no force push/deletion. Human approval remains separate. CI PASS does not authorize release.
