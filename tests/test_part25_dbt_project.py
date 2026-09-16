from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "analytics" / "dbt" / "p09_analytics"


def read(rel: str) -> str:
    return (PROJECT / rel).read_text(encoding="utf-8")


def test_project_has_three_model_layers():
    text = read("dbt_project.yml")
    for layer in ("staging:", "intermediate:", "marts:"):
        assert layer in text


def test_sources_are_declared():
    text = read("models/staging/sources.yml")
    assert "name: raw" in text
    assert "raw_customers" in text and "raw_orders" in text


def test_staging_uses_source_macro():
    assert "source('raw', 'raw_orders')" in read("models/staging/stg_orders.sql")


def test_intermediate_uses_ref_lineage():
    text = read("models/intermediate/int_order_enriched.sql")
    assert "ref('stg_orders')" in text and "ref('stg_customers')" in text


def test_mart_depends_on_intermediate():
    assert "ref('int_order_enriched')" in read("models/marts/fct_orders.sql")


def test_generic_tests_cover_required_types():
    text = read("models/staging/schema.yml")
    assert "not_null" in text and "unique" in text and "relationships:" in text


def test_singular_tests_exist():
    assert (PROJECT / "tests/assert_non_negative_amount.sql").exists()
    assert (PROJECT / "tests/assert_status_domain.sql").exists()


def test_docs_descriptions_present():
    combined = read("models/staging/schema.yml") + read("models/marts/schema.yml")
    assert combined.count("description:") >= 5


def test_exposure_proves_downstream_lineage():
    text = read("models/exposures.yml")
    assert "ref('fct_orders')" in text and "type: dashboard" in text


def test_profiles_uses_env_controlled_duckdb_path():
    assert "P09_DBT_DUCKDB_PATH" in read("profiles.yml")


def test_failure_lab_covers_all_roadmap_failures():
    data = json.loads((ROOT / "evidence/part-25/failure_lab.json").read_text(encoding="utf-8"))
    assert data["uniqueness_failure"]["failed_as_expected"]
    assert data["not_null_failure"]["failed_as_expected"]
    assert data["relationship_failure"]["failed_as_expected"]
    assert data["breaking_source_schema"]["failed_as_expected"]


def test_good_path_dbt_test_passed():
    text = (ROOT / "evidence/part-25/dbt_test.txt").read_text(encoding="utf-8")
    assert "PASS=24" in text and "ERROR=0" in text


def test_docs_generation_proved():
    assert (ROOT / "evidence/part-25/catalog.json").exists()
    assert (ROOT / "evidence/part-25/manifest.json").exists()


def test_lineage_summary_present():
    data = json.loads((ROOT / "evidence/part-25/lineage_summary.json").read_text(encoding="utf-8"))
    assert data["lineage_present"] and data["model_count"] == 4


def test_dbt_generated_runtime_is_ignored():
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "analytics/dbt/**/target/" in text
    assert "analytics/dbt/**/*.duckdb" in text


def test_failure_lab_inserts_include_synthetic_marker_column():
    text = (ROOT / "scripts/run_part25_failure_lab.py").read_text(encoding="utf-8")
    assert "NULL,'C001','2026-09-03 09:00:00',10.00,'PAID',TRUE" in text
    assert "'O999','C999','2026-09-03 10:00:00',10.00,'PAID',TRUE" in text
