from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / "evidence" / "part-02"
TF = ROOT / "infra" / "terraform"
DOC = ROOT / "docs" / "part-02" / "PART_02_AWS_INFRA_AND_RAW_INGESTION.md"

def read_text_auto(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")

required = [
    TF / "versions.tf", TF / "variables.tf", TF / "main.tf", TF / "iam.tf", TF / "outputs.tf",
    ROOT / "config" / "source_registry.json",
    ROOT / "scripts" / "ingest_raw_to_s3.py",
    ROOT / "scripts" / "validate_raw_landing.py",
    EVID / "terraform_plan.txt", EVID / "terraform_validate.txt",
    EVID / "raw_ingestion_run.json", EVID / "raw_landing_validation.json",
    EVID / "security_validation.json", EVID / "iam_role_proof.json", EVID / "iam_attached_policies.json",
    DOC,
]
checks = {"required_artifacts": all(p.exists() for p in required)}
ingestion = json.loads((EVID / "raw_ingestion_run.json").read_text(encoding="utf-8"))
landing = json.loads((EVID / "raw_landing_validation.json").read_text(encoding="utf-8"))
security = json.loads((EVID / "security_validation.json").read_text(encoding="utf-8-sig"))
registry = json.loads((ROOT / "config" / "source_registry.json").read_text(encoding="utf-8"))
checks["ingestion_23_of_23"] = ingestion.get("uploaded") == 23 and ingestion.get("attempted") == 23
checks["raw_landing_passed"] = landing.get("passed") is True
checks["security_passed"] = security.get("passed") is True
checks["anonymous_access_denied"] = security.get("anonymous_get_denied") is True
checks["encryption_enabled"] = security.get("encryption") == "AES256"
checks["versioning_enabled"] = security.get("versioning") == "Enabled"
checks["lifecycle_enabled"] = security.get("lifecycle_status") == "Enabled"
checks["audit_metadata_defined"] = registry.get("audit_metadata") == ["source","run_id","ingested_at","object_key"]
checks["no_custom_domain"] = registry.get("custom_domain_required") is False and registry.get("route53_required") is False

validate_text = (EVID / "terraform_validate.txt").read_text(encoding="utf-8-sig")
plan_text = read_text_auto(EVID / "terraform_plan.txt")
checks["terraform_validate_passed"] = "Success! The configuration is valid." in validate_text
checks["terraform_plan_clean_shape"] = "Plan: 15 to add, 0 to change, 0 to destroy." in plan_text

tf_text = "\n".join(p.read_text(encoding="utf-8") for p in TF.glob("*.tf"))
checks["no_expensive_always_on_compute"] = all(x not in tf_text for x in ["aws_instance", "aws_nat_gateway", "aws_db_instance", "aws_redshift_cluster"])

result = {"part":"Part 2 - AWS Infrastructure & Raw Ingestion","checks":checks,"passed":all(checks.values()),"uploaded_objects":ingestion.get("uploaded"),"custom_domain_required":False}
(EVID / "part2_validation.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
raise SystemExit(0 if result["passed"] else 1)

