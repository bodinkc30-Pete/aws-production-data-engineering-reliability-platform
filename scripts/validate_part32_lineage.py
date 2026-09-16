from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EVIDENCE = ROOT / "evidence" / "part-32"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

cfg = read_json(ROOT / "config" / "lineage_metadata.json")
runtime = read_json(EVIDENCE / "openlineage_runtime.json")
lab = read_json(EVIDENCE / "failure_lab.json")
graph = read_json(EVIDENCE / "lineage_graph.json")
events = read_json(EVIDENCE / "openlineage_events.json")
impact = read_json(EVIDENCE / "change_impact_walkthrough.json")
ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
doc = (ROOT / "docs" / "part-32" / "OPENLINEAGE_METADATA_IMPACT_ANALYSIS.md").read_text(encoding="utf-8-sig")
errors = []
if cfg.get("openlineage_spec_version") != "1.53.0":
    errors.append("openlineage_version_not_pinned")
if not runtime.get("passed"):
    errors.append("runtime_not_passed")
if not lab.get("passed"):
    errors.append("failure_lab_not_passed")
if len(graph.get("nodes", {})) < 7 or len(graph.get("edges", [])) < 6:
    errors.append("lineage_graph_incomplete")
if not graph.get("field_edges"):
    errors.append("field_lineage_missing")
if len(events.get("run_events", [])) != 4:
    errors.append("run_events_missing")
if len(events.get("dataset_events", [])) != 4:
    errors.append("dataset_events_missing")
if impact.get("approval") != "BLOCK_UNTIL_CONTRACT_AND_CONSUMERS_UPDATED":
    errors.append("change_impact_not_blocking")
if "retail_order_reporting" not in " ".join(impact.get("affected_datasets", [])):
    errors.append("exposure_impact_missing")
if "incident" in cfg.get("aws_runtime_status", "").lower():
    errors.append("wrong_runtime_boundary")
if "metadata-lineage-policy:" not in ci:
    errors.append("ci_lineage_gate_missing")
if not (ROOT / "scripts" / "prepare_part32_dbt_artifacts.py").exists():
    errors.append("artifact_prepare_script_missing")
if "Build reproducible dbt lineage artifacts" not in ci or "Prepare Part 32 dbt artifacts for regression" not in ci:
    errors.append("ci_artifact_rebuild_missing")
requirements = (ROOT / "requirements" / "part32-openlineage.txt").read_text(encoding="utf-8-sig")
if "dbt-duckdb==1.11.0" not in requirements:
    errors.append("dbt_duckdb_not_pinned")
if "OpenLineage" not in doc or "Change-impact walkthrough" not in doc:
    errors.append("documentation_incomplete")
if cfg.get("persistent_resources_created") is not False:
    errors.append("persistent_resource_boundary_invalid")

result = {
    "part": 32,
    "openlineage_contract_valid": not any("openlineage" in e for e in errors),
    "graph_export_valid": "lineage_graph_incomplete" not in errors,
    "field_lineage_present": "field_lineage_missing" not in errors,
    "change_impact_valid": not any("impact" in e for e in errors),
    "failure_lab_valid": "failure_lab_not_passed" not in errors,
    "ci_lineage_gate_present": "ci_lineage_gate_missing" not in errors,
    "reproducible_artifact_build_present": not any(e in errors for e in ["artifact_prepare_script_missing", "ci_artifact_rebuild_missing", "dbt_duckdb_not_pinned"]),
    "persistent_resources_created": cfg.get("persistent_resources_created"),
    "errors": errors,
    "passed": not errors,
}
(EVIDENCE / "policy_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 1)
