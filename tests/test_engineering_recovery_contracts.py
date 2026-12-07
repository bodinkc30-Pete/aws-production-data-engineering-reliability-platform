"""Fault injection against the actual recovery reconciliation gate."""
import pytest
from src.monitoring.incident_ops import reconcile_recovery


def row(key, amount):
    return {"transaction_id": key, "amount": amount}


@pytest.mark.parametrize("candidate", [
    [row("A", "20"), row("B", "10")],
    [row("X", "10"), row("Y", "20")],
    [row("A", "10"), row("A", "20")],
])
def test_balanced_but_wrong_candidate(candidate):
    assert not reconcile_recovery([row("A", "10"), row("B", "20")], candidate).passed


@pytest.mark.parametrize("amount", ["bad", "NaN", "Infinity", "-Infinity", " "])
def test_invalid_amount_never_reconciles(amount):
    rows = [row("A", amount)]
    assert not reconcile_recovery(rows, rows).passed


def test_duplicate_keys_on_both_sides():
    rows = [row("A", "10"), row("A", "20")]
    assert not reconcile_recovery(rows, rows).passed


def test_missing_key_on_both_sides():
    rows = [row("", "10")]
    assert not reconcile_recovery(rows, rows).passed


def test_valid_reordered_rows():
    source = [row("A", "0"), row("B", "20.00")]
    assert reconcile_recovery(source, [row("B", "20"), row("A", "0.00")]).passed


def test_ci_external_environment_is_configured_before_sync():
    from pathlib import Path
    import yaml

    root = Path(__file__).resolve().parents[1]
    workflow = yaml.safe_load((root / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    job = workflow["jobs"]["regression"]
    assert "runner." not in str(job.get("env", {}))
    steps = job["steps"]
    config = next(i for i, step in enumerate(steps) if step.get("name") == "Configure external locked environment")
    sync = next(i for i, step in enumerate(steps) if step.get("name") == "Install locked regression dependencies")
    assert config < sync
    assert "$RUNNER_TEMP" in steps[config]["run"]
    assert "$GITHUB_ENV" in steps[config]["run"]
