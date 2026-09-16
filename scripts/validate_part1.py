from pathlib import Path
import json, hashlib, subprocess, sys

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "part-01" / "golden"
BAD = ROOT / "data" / "part-01" / "bad-fixtures"
DOC = ROOT / "docs" / "part-01"
EVID = ROOT / "evidence" / "part-01"

required = [
    ROOT / "data_contracts" / "part01_source_contracts.json",
    DOC / "DATA_DICTIONARY.csv",
    DOC / "PII_CLASSIFICATION.csv",
    DOC / "KNOWN_EDGE_CASES.md",
    DOC / "PART_01_SOURCE_SYSTEMS_AND_DATA.md",
    DOC / "SOURCE_INVENTORY.json",
    EVID / "baseline_missingness_profile.json",
    ROOT / "tests" / "part1" / "test_part1_data.py",
]
checks = {}
checks["required_artifacts"] = all(p.exists() for p in required)
checks["golden_dataset_count"] = len(list(GOLD.glob("*.csv"))) >= 22
checks["bad_fixture_count"] = len(list(BAD.glob("*.csv"))) >= 15
contracts = json.loads((ROOT / "data_contracts" / "part01_source_contracts.json").read_text(encoding="utf-8"))
checks["contracts_cover_golden"] = set(contracts) == {p.stem for p in GOLD.glob("*.csv")}
profile = json.loads((EVID / "baseline_missingness_profile.json").read_text(encoding="utf-8"))
checks["baseline_missingness_profile"] = all(k in profile["campaign_daily"]["spend"] for k in ["null_or_missing_count","empty_count","whitespace_only_count","zero_count","unknown_count","not_applicable_count"])
edge = (DOC / "KNOWN_EDGE_CASES.md").read_text(encoding="utf-8")
checks["truth_invariants"] = all(x in edge for x in ["Missing ≠ Zero","Observed ≠ Estimated","Technical SUCCESS ≠ Data SUCCESS"])
part1_doc = (DOC / "PART_01_SOURCE_SYSTEMS_AND_DATA.md").read_text(encoding="utf-8")
checks["no_route53_required"] = "No custom domain or Route 53 is required" in part1_doc
checks["local_only_no_aws"] = "Part 1 is local-only and creates no AWS resource" in part1_doc

proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests" / "part1"), "-p", "test_*.py", "-v"], capture_output=True, text=True)
(EVID / "unittest_output.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
checks["unittest_passed"] = proc.returncode == 0

manifest_files = required + list(GOLD.glob("*.csv")) + list(BAD.glob("*.csv")) + [EVID / "unittest_output.txt"]
manifest = []
for path in manifest_files:
    if path.exists():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest.append(f"{digest}  {path.relative_to(ROOT).as_posix()}")
(EVID / "file_manifest.sha256.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
result = {
    "part": "Part 1 — Realistic Source Systems & Portfolio-Safe Data",
    "checks": checks,
    "passed": all(checks.values()),
    "golden_dataset_count": len(list(GOLD.glob("*.csv"))),
    "bad_fixture_count": len(list(BAD.glob("*.csv"))),
    "aws_resources_created": 0,
    "custom_domain_required": False,
}
(EVID / "part1_validation.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
print(proc.stdout + proc.stderr)
raise SystemExit(0 if result["passed"] else 1)
