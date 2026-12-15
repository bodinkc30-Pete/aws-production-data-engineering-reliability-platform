# NEO security QA integration candidate (draft; not deployed)

Central reusable workflow and source pinned to b2e22066be52edfd3610a0cce9703a9dfca82e26. Root and recovery Terraform validate with backend disabled and readonly provider lock, then Trivy config scan. Both jobs must pass the security QA gate. The HIGH/CRITICAL threshold and ignore-unfixed=false remain unchanged. The security workflow runs on pull requests targeting main, main pushes and the named pilot branches.

The existing project CI runs its unconditional regression and policy jobs on pull requests. The two cloud-authentication/identity jobs are manual-dispatch only, excluded from required PR checks. Do not dispatch them during this pilot. A PR check or scan pass does not authorize any AWS plan, apply, key policy change, migration or deployment.

This candidate includes infrastructure and IAM changes from the prior SSE-KMS pilot, not just CI changes. Draft acceptance remains BLOCKED until the owner reviews a deployment-independent merge strategy, exact environment prerequisites, and runtime KMS/IAM/backup recovery risks. No Main protection change at this stage. Required check names must be taken from actual fresh PR evidence, including all unconditional original jobs, provider-validation, security-scan and neo-qa / qa. No human approval or release authorization inferred from CI.
