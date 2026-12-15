# NEO security QA integration candidate

Central reusable workflow and source pinned to b2e22066be52edfd3610a0cce9703a9dfca82e26. Root and recovery Terraform validate with readonly provider lock, backend disabled, then independent config scan.

Original jobs unchanged; gate checks their GitHub needs results. HIGH/CRITICAL threshold and ignore-unfixed=false preserved. This is security-pilot CI aggregation only, not all project workflows or production readiness. No live cloud operations, registry push, deployment or required status check. P07 runtime KMS/IAM and recovery acceptance remains unverified; P08 full integration and remaining vulnerability remediation remain separate. Review before merge.
