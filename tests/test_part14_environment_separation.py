from copy import deepcopy
from pathlib import Path

from src.environments.environment_policy import (
    can_promote,
    load_environment,
    validate_environment,
    validate_environment_set,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "environments"


def load_all():
    return [load_environment(CONFIG / f"{env}.json") for env in ("dev", "test", "prod")]


def test_valid_environment_set_passes():
    report = validate_environment_set(load_all())
    assert report["passed"] is True
    assert report["missing_environments"] == []
    assert report["duplicate_resource_prefixes"] is False


def test_dev_rejects_production_identifier():
    dev = load_environment(CONFIG / "dev.json")
    broken = deepcopy(dev)
    broken["resource_prefix"] = "p09-prod"
    assert "resource_prefix_environment_mismatch" in validate_environment(broken)


def test_missing_required_variable_is_rejected():
    test_cfg = load_environment(CONFIG / "test.json")
    broken = deepcopy(test_cfg)
    broken["required_variables"] = []
    assert "required_variables_empty" in validate_environment(broken)


def test_cross_environment_variable_is_rejected():
    dev = load_environment(CONFIG / "dev.json")
    broken = deepcopy(dev)
    broken["required_variables"] = ["P09_PROD_BUCKET"]
    errors = validate_environment(broken)
    assert any(item.startswith("cross_environment_variable:") for item in errors)


def test_cross_environment_reference_is_rejected():
    prod = load_environment(CONFIG / "prod.json")
    broken = deepcopy(prod)
    broken["cross_environment_references"] = ["dev.raw"]
    assert "cross_environment_references_not_allowed" in validate_environment(broken)


def test_promotion_path_is_sequential_only():
    assert can_promote("dev", "test") is True
    assert can_promote("test", "prod") is True
    assert can_promote("dev", "prod") is False


def test_portfolio_data_policy_remains_synthetic_only():
    for config in load_all():
        assert config["data_policy"] == "synthetic_only"
        assert config["allows_real_pii"] is False
