# Existing-key SSE-KMS candidate (not deployed)

This separate branch proposes customer-managed SSE-KMS for both bucket modules. Prior SSE-S3 evidence remains historical. An existing key ARN in the bucket region is required; neither key creation nor key policy mutation is included. Glue identity policy is scoped to the specific lake key, S3 service and object encryption context. S3 Bucket Keys are deliberately not enabled because the condition uses object ARN context. The key policy must independently permit the role. The Terraform execution identity needs appropriate KMS/S3 permissions. No IAM permissions are granted to external backup/restore roles by this module.

Before deployment: verify key ownership, region, enabled state, key policy and grants; validate backup/restore permissions, vault encryption and cross-region key strategy; confirm object migration (default encryption does not rewrite historical objects), cost and rollback. Validate allowed/denied operations in an authorized isolated account. Existing remote state gates remain; AWS exchange restricted to main. Do not enable or run apply without approval. Static checks do not certify runtime security.

References: https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html and https://docs.aws.amazon.com/aws-backup/latest/devguide/s3-backups.html

## Hosted provider validation candidate

Dedicated branch runs Terraform 1.16.1 format/init/validate with backend disabled. Root uses the existing provider lockfile in readonly mode; the standalone recovery module resolves its declared provider range. No plan, apply, AWS credentials or state changes. Runtime/key-policy acceptance remains separate.

Provider lock verification: hosted run 49294921532 successfully generated signed Linux/Windows hashes for existing AWS provider 6.64.0; root and recovery module init (readonly) and validate passed. Downloaded artifact 16754336480; verified original hashes preserved and only additional h1 hashes added. Committed reviewed root lock; CI copies it to the standalone recovery module, preserving the existing module-lock ignore policy. No backend or AWS API operation. Final branch CI must validate committed lock.
