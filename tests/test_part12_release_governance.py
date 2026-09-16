from pathlib import Path

from src.release.repo_hygiene import (
    broken_readme_links,
    generated_tracked_files,
    markdown_relative_links,
    oversized_files,
    scan_sensitive_text,
)


def test_sensitive_scanner_detects_synthetic_access_key_pattern():
    synthetic = "AKIA" + "A" * 16
    assert "aws_access_key" in scan_sensitive_text(synthetic)


def test_sensitive_scanner_detects_synthetic_account_id_pattern():
    synthetic = "account_id: " + "123456" + "789012"
    assert "aws_account_id" in scan_sensitive_text(synthetic)


def test_oversized_artifact_gate(tmp_path: Path):
    p = tmp_path / "big.bin"
    p.write_bytes(b"x" * 6)
    result = oversized_files(tmp_path, [p], limit=5)
    assert result and result[0]["path"] == "big.bin"


def test_generated_runtime_artifact_gate(tmp_path: Path):
    p = tmp_path / "tmp" / "runtime.json"
    p.parent.mkdir()
    p.write_text("{}", encoding="utf-8")
    assert generated_tracked_files(tmp_path, [p]) == ["tmp/runtime.json"]


def test_markdown_relative_link_parser():
    text = "[doc](docs/example.md) ![img](docs/image.png) [web](https://example.com)"
    assert markdown_relative_links(text) == ["docs/example.md", "docs/image.png"]


def test_broken_readme_link_gate(tmp_path: Path):
    good = tmp_path / "docs" / "ok.md"
    good.parent.mkdir()
    good.write_text("ok", encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_text("[ok](docs/ok.md) [bad](docs/missing.md)", encoding="utf-8")
    assert broken_readme_links(tmp_path, readme) == ["docs/missing.md"]


def test_part12_templates_present():
    root = Path(__file__).resolve().parents[1]
    assert (root / ".github" / "PULL_REQUEST_TEMPLATE.md").exists()
    assert (root / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml").exists()
    assert (root / ".github" / "ISSUE_TEMPLATE" / "data_incident.yml").exists()
