from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cdc.engine import Change, initial_state, run_changes, evaluate_schema_change, reconcile

contract = json.loads((ROOT / "config" / "cdc_contract.json").read_text(encoding="utf-8-sig"))
required = contract["required_columns"]
base = {
    "o1": {"order_id": "o1", "status": "NEW", "amount": 100},
    "o2": {"order_id": "o2", "status": "NEW", "amount": 50},
}
changes = [
    Change("c1", 101, "INSERT", "o3", {"order_id": "o3", "status": "NEW", "amount": 25}),
    Change("c2", 102, "UPDATE", "o1", {"status": "PAID"}),
    Change("c3", 103, "DELETE", "o2"),
]
connection = run_changes(changes, initial_state(base), required, connection_lost=True)
first = run_changes([changes[0]], initial_state(base), required)
duplicate = run_changes([changes[0]], first["state"], required)
crashed = run_changes(changes, initial_state(base), required, fail_after_apply_index=0)
restarted = run_changes(changes, crashed["state"], required)
missed_delete = reconcile({"o1": base["o1"]}, base)

old_schema = {"order_id": "string", "status": "string", "amount": "number"}
additive = evaluate_schema_change(old_schema, {**old_schema, "channel": "string"}, set(old_schema))
breaking = evaluate_schema_change(old_schema, {"order_id": "string", "status": "number"}, set(old_schema))

expected = {
    "o1": {"order_id": "o1", "status": "PAID", "amount": 100},
    "o3": {"order_id": "o3", "status": "NEW", "amount": 25},
}
reconciliation = reconcile(expected, restarted["state"]["rows"])
report = {
    "part": 19,
    "runtime": "deterministic_simulation",
    "connection_loss_preserved_state": connection["status"] == "CONNECTION_LOST" and connection["state"]["checkpoint"] == 0,
    "duplicate_change_ignored": duplicate["results"][0]["status"] == "DUPLICATE_IGNORED",
    "missed_delete_detected": missed_delete["missed_delete_keys"] == ["o2"],
    "restart_from_checkpoint_recovered": restarted["status"] == "COMMITTED" and restarted["state"]["checkpoint"] == 103,
    "schema_addition_allowed": additive["compatible"] is True,
    "breaking_schema_rejected": breaking["compatible"] is False,
    "reconciliation_passed_after_recovery": reconciliation["passed"] is True,
}
report["passed"] = all(value for key, value in report.items() if key not in {"part", "runtime", "passed"})
out = ROOT / "evidence" / "part-19" / "failure_lab.json"
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
