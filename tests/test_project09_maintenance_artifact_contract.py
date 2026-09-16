from pathlib import Path

from src.maintenance.health import validate_health_snapshot


def healthy_snapshot() -> dict:
    return {
        "schema_version": "1.0",
        "project": "P09",
        "mode": "MAINTENANCE_ONLY",
        "baseline": "v2.0.1@653e230",
        "provenance": {
            "source_commit": "a" * 40,
            "workflow_run_id": "123456",
            "workflow_sha": "a" * 40,
        },
        "gates": {"static_contract": {"passed": True}},
        "status": "HEALTHY",
        "failed_gates": [],
        "passed": True,
    }


def test_health_snapshot_contract_accepts_valid_payload():
    result = validate_health_snapshot(healthy_snapshot())
    assert result["passed"] is True
    assert result["errors"] == []

def test_health_snapshot_contract_rejects_scope_and_status_drift():
    payload = healthy_snapshot()
    payload["mode"] = "ACTIVE_DEVELOPMENT"
    payload["status"] = "HEALTHY"
    payload["passed"] = True
    result = validate_health_snapshot(payload)
    assert result["passed"] is False
    assert "MODE_INVALID" in result["errors"]


def test_health_snapshot_contract_rejects_sensitive_keys():
    payload = healthy_snapshot()
    payload["gates"]["unsafe"] = {"passed": True, "api_token": "do-not-store"}
    result = validate_health_snapshot(payload)
    assert result["passed"] is False
    assert "SENSITIVE_KEY_PRESENT" in result["errors"]


def test_ci_artifact_has_bounded_retention_and_contract_check():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    block = workflow.split("  maintenance-health:", 1)[1].split("\n  oidc-policy:", 1)[0]
    assert "retention-days: 14" in block
    assert "validate_project09_maintenance_snapshot.py" in block
