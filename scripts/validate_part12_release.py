from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.release.repo_hygiene import run_hygiene

report = run_hygiene(ROOT)
out = ROOT / "evidence" / "part-12" / "repository_hygiene.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")

print(json.dumps({
    "files_scanned": report["files_scanned"],
    "checks": report["checks"],
    "passed": report["passed"],
}, indent=2))
raise SystemExit(0 if report["passed"] else 1)
