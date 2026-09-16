from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sql_is_exposed_to_github_linguist():
    attrs = ROOT / ".gitattributes"
    assert attrs.exists()
    text = attrs.read_text(encoding="utf-8-sig")
    assert "*.sql linguist-detectable=true" in text


def test_readme_opens_with_jd_aligned_data_engineering_context():
    text = (ROOT / "README.md").read_text(encoding="utf-8-sig")
    top = "\n".join(text.splitlines()[:45])
    required = [
        "AWS Data Engineering",
        "SQL",
        "Python",
        "AWS Glue",
        "Amazon S3",
        "Amazon Redshift",
        "ETL / ELT",
        "Data Warehouse",
        "Retail / Vending / Payment",
    ]
    for token in required:
        assert token in top, token


def test_readme_has_recruiter_quick_evidence_with_real_paths():
    text = (ROOT / "README.md").read_text(encoding="utf-8-sig")
    top = "\n".join(text.splitlines()[:90])
    assert "## Recruiter quick evidence" in top
    required_paths = [
        "sql/part-04/02_transform_core_and_marts.sql",
        "src/glue/p09_bronze_silver.py",
        "analytics/dbt/p09_analytics/models/intermediate/int_order_enriched.sql",
        "dags/part29_p09_pipeline.py",
        "sql/part-05/data_quality_validation.sql",
        "infra/terraform",
        ".github/workflows/ci.yml",
    ]
    for relative in required_paths:
        assert relative in top, relative
        assert (ROOT / relative).exists(), relative


def test_readme_top_has_no_known_mojibake_markers():
    text = (ROOT / "README.md").read_text(encoding="utf-8-sig")
    top = "\n".join(text.splitlines()[:90])
    for marker in ("โ’", "โ ", "ยท", "โ€”"):
        assert marker not in top, marker


def test_verified_github_presentation_screenshots_exist():
    image_dir = ROOT / "docs" / "images" / "14-portfolio-presentation"
    required = [
        "github-repository-identity.png",
        "github-about-topics.png",
        "github-languages-sql.png",
        "github-recruiter-quick-evidence.png",
    ]
    for name in required:
        path = image_dir / name
        assert path.exists(), name
        assert path.stat().st_size > 1000, name


def test_readme_links_verified_github_presentation_evidence():
    readme = (ROOT / "README.md").read_text(encoding="utf-8-sig")
    relative = "docs/maintenance/GITHUB_PORTFOLIO_PRESENTATION_EVIDENCE.md"
    assert relative in readme
    assert (ROOT / relative).exists()
