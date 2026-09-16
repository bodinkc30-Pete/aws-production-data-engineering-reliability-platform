from __future__ import annotations
from pathlib import Path
import json, sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.reliability.failure_lab import run_failure_lab

EVID = ROOT / "evidence" / "part-07"
INCIDENTS = EVID / "incidents"
EVID.mkdir(parents=True, exist_ok=True)
INCIDENTS.mkdir(parents=True, exist_ok=True)


def main() -> int:
    report = run_failure_lab(ROOT)
    for incident in report["incidents"]:
        payload = {
            "incident_id": f"P09-P7-{incident['slug'].upper()}",
            "status": "DETECTED" if incident["passed"] else "MISSED",
            "expected_behavior": incident["expected_behavior"],
            "actual_behavior": incident["actual_behavior"],
            "detection": incident["detection"],
            "incident": incident,
        }
        path = INCIDENTS / f"{incident['slug']}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (EVID / "part7_failure_lab_summary.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "incident_count": report["incident_count"],
        "missingness_fixture_count": report["missingness_fixture_count"],
        "all_incidents_detected": report["all_incidents_detected"],
        "signature_silent_failure_passed": report["signature_silent_failure_passed"],
        "cloud_runtime_service_proof_pending": report["cloud_runtime_service_proof_pending"],
        "passed": report["passed"],
    }, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
