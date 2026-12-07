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
