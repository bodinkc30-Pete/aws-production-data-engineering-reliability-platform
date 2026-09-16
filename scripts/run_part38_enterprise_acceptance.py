from pathlib import Path
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.release.enterprise_acceptance_v2 import evaluate_repository, load_json

policy = load_json(ROOT / "config" / "enterprise_acceptance_v2.json")
junit = Path(os.environ.get("P09_PART38_REGRESSION_JUNIT", ROOT / "evidence" / "part-38" / "cross_wave_regression.xml"))
if not junit.is_absolute():
    junit = ROOT / junit
report = evaluate_repository(ROOT, policy, junit)
out = ROOT / "evidence" / "part-38" / "e2e_acceptance_v2.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
