import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TF = ROOT / "infra" / "terraform"


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_root_terraform_uses_modules():
    root_main = text(TF / "main.tf")
    assert 'module "data_lake"' in root_main
    assert 'module "glue_access"' in root_main
    assert 'resource "aws_s3_bucket"' not in root_main


def test_data_lake_module_has_core_controls():
    module = text(TF / "modules" / "data_lake" / "main.tf")
    assert "aws_s3_bucket_public_access_block" in module
    assert "aws_s3_bucket_server_side_encryption_configuration" in module
    assert "aws_s3_bucket_versioning" in module
    assert "aws_s3_bucket_lifecycle_configuration" in module


def test_glue_access_module_is_bucket_scoped():
    module = text(TF / "modules" / "glue_access" / "main.tf")
    assert "var.bucket_arn" in module
    assert 'resources = ["*"]' not in module


def test_state_contract_is_safe_and_explicit():
    state = json.loads(text(ROOT / "config" / "terraform_state.json"))
    assert state["local_state_gitignored"] is True
    assert state["remote_backend_status"] == "template_only_not_applied"
    assert state["drift_detection"]["command"] == "terraform plan -detailed-exitcode"


def test_remote_backend_template_uses_encryption_and_lockfile():
    backend = text(TF / "backend.s3.hcl.example")
    assert "encrypt        = true" in backend
    assert "use_lockfile   = true" in backend
