from __future__ import annotations

from pathlib import Path
import json

ALLOWED_ENVIRONMENTS = ("dev", "test", "prod")
REQUIRED_FIELDS = {
    "environment",
    "resource_prefix",
    "data_policy",
    "allows_real_pii",
    "approval_required",
    "promotion_from",
    "cross_environment_references",
    "required_variables",
}
PROMOTION_PATHS = {("dev", "test"), ("test", "prod")}


def load_environment(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def expected_variable_prefix(environment: str) -> str:
    return f"P09_{environment.upper()}_"


def validate_environment(config: dict) -> list[str]:
    errors: list[str] = []
    missing = sorted(REQUIRED_FIELDS - set(config))
    if missing:
        errors.append("missing_fields:" + ",".join(missing))
        return errors

    env = str(config["environment"])
    if env not in ALLOWED_ENVIRONMENTS:
        errors.append(f"invalid_environment:{env}")
        return errors

    if config["resource_prefix"] != f"p09-{env}":
        errors.append("resource_prefix_environment_mismatch")
    if config["data_policy"] != "synthetic_only":
        errors.append("portfolio_data_must_be_synthetic_only")
    if config["allows_real_pii"] is not False:
        errors.append("real_pii_must_be_disabled")

    prefix = expected_variable_prefix(env)
    variables = list(config["required_variables"])
    if not variables:
        errors.append("required_variables_empty")
    for name in variables:
        if not str(name).startswith(prefix):
            errors.append(f"cross_environment_variable:{name}")

    refs = list(config["cross_environment_references"])
    if refs:
        errors.append("cross_environment_references_not_allowed")

    expected_sources = {"dev": [], "test": ["dev"], "prod": ["test"]}
    if list(config["promotion_from"]) != expected_sources[env]:
        errors.append("promotion_source_mismatch")
    if env in {"test", "prod"} and config["approval_required"] is not True:
        errors.append("approval_required_for_test_or_prod")
    if env == "dev" and config["approval_required"] is not False:
        errors.append("dev_should_not_require_release_approval")
    return errors


def can_promote(source: str, target: str) -> bool:
    return (source, target) in PROMOTION_PATHS


def validate_environment_set(configs: list[dict]) -> dict:
    by_env = {str(config.get("environment")): config for config in configs}
    missing_envs = [env for env in ALLOWED_ENVIRONMENTS if env not in by_env]
    results = {env: validate_environment(by_env[env]) for env in by_env if env in ALLOWED_ENVIRONMENTS}
    prefixes = [cfg.get("resource_prefix") for cfg in configs]
    duplicate_prefixes = len(prefixes) != len(set(prefixes))
    passed = not missing_envs and not duplicate_prefixes and all(not errors for errors in results.values())
    return {
        "environments": sorted(by_env),
        "missing_environments": missing_envs,
        "duplicate_resource_prefixes": duplicate_prefixes,
        "validation_errors": results,
        "promotion_paths": ["dev->test", "test->prod"],
        "direct_dev_to_prod_allowed": can_promote("dev", "prod"),
        "passed": passed,
    }
