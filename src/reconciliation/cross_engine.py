from __future__ import annotations

from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import hashlib
from typing import Any, Iterable


def _as_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def normalize_amount(value: Any, scale: str) -> Decimal | None:
    amount = _as_decimal(value)
    if amount is None:
        return None
    return amount.quantize(Decimal(scale), rounding=ROUND_HALF_UP)


def _amount_token(value: Any, scale: str) -> str:
    amount = normalize_amount(value, scale)
    return "<NULL>" if amount is None else format(amount, "f")


def canonical_payload(row: dict[str, Any], policy: dict[str, Any]) -> str:
    fields = [
        str(row.get(policy["business_key"], "")),
        str(row.get(policy["partition_field"], "")),
        _amount_token(row.get(policy["amount_field"]), policy["currency_scale"]),
        str(row.get(policy["semantic_state_field"], "")),
        str(row.get("status", "")),
        str(row.get("is_synthetic", "")),
    ]
    return "|".join(fields)


def canonical_hash(row: dict[str, Any], policy: dict[str, Any]) -> str:
    payload = canonical_payload(row, policy)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _duplicates(rows: Iterable[dict[str, Any]], key_field: str) -> list[str]:
    counts = Counter(str(row.get(key_field, "")) for row in rows)
    return sorted(key for key, count in counts.items() if count > 1)


def build_snapshot(
    rows: list[dict[str, Any]],
    policy: dict[str, Any],
    partitions: Iterable[str] | None = None,
) -> dict[str, Any]:
    key_field = policy["business_key"]
    amount_field = policy["amount_field"]
    state_field = policy["semantic_state_field"]
    scale = policy["currency_scale"]
    keys = [str(row.get(key_field, "")) for row in rows]
    normalized_amounts = [normalize_amount(row.get(amount_field), scale) for row in rows]
    amount_sum = sum((value for value in normalized_amounts if value is not None), Decimal("0"))
    partition_values = set(str(v) for v in partitions) if partitions is not None else {
        str(row.get(policy["partition_field"], "")) for row in rows
    }
    return {
        "row_count": len(rows),
        "distinct_key_count": len(set(keys)),
        "duplicate_keys": _duplicates(rows, key_field),
        "key_set": sorted(set(keys)),
        "amount_sum": format(amount_sum, "f"),
        "null_amount_count": sum(value is None for value in normalized_amounts),
        "zero_amount_count": sum(value == Decimal("0") for value in normalized_amounts if value is not None),
        "semantic_state_counts": dict(sorted(Counter(str(row.get(state_field, "")) for row in rows).items())),
        "partitions": sorted(partition_values),
        "hashes": {str(row.get(key_field, "")): canonical_hash(row, policy) for row in rows},
    }


def _row_map(rows: list[dict[str, Any]], key_field: str) -> dict[str, dict[str, Any]]:
    mapped: dict[str, dict[str, Any]] = {}
    for row in rows:
        key = str(row.get(key_field, ""))
        mapped.setdefault(key, row)
    return mapped


def _discrepancy(issue: str, **details: Any) -> dict[str, Any]:
    return {"issue": issue, **details}


def reconcile_pair(
    reference_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
    policy: dict[str, Any],
    reference_partitions: Iterable[str] | None = None,
    candidate_partitions: Iterable[str] | None = None,
) -> dict[str, Any]:
    reference = build_snapshot(reference_rows, policy, reference_partitions)
    candidate = build_snapshot(candidate_rows, policy, candidate_partitions)
    key_field = policy["business_key"]
    amount_field = policy["amount_field"]
    state_field = policy["semantic_state_field"]
    scale = policy["currency_scale"]
    amount_tolerance = Decimal(policy["amount_abs_tolerance"])

    ref_keys = set(reference["key_set"])
    cand_keys = set(candidate["key_set"])
    missing_keys = sorted(ref_keys - cand_keys)
    extra_keys = sorted(cand_keys - ref_keys)
    missing_partitions = sorted(set(reference["partitions"]) - set(candidate["partitions"]))
    extra_partitions = sorted(set(candidate["partitions"]) - set(reference["partitions"]))
    ref_map = _row_map(reference_rows, key_field)
    cand_map = _row_map(candidate_rows, key_field)
    hash_mismatches: list[str] = []
    semantic_mismatches: list[str] = []
    amount_mismatches: list[str] = []
    null_zero_mismatches: list[str] = []
    drilldown: list[dict[str, Any]] = []

    for partition in missing_partitions:
        drilldown.append(_discrepancy("MISSING_PARTITION", partition=partition))
    for partition in extra_partitions:
        drilldown.append(_discrepancy("EXTRA_PARTITION", partition=partition))
    for key in candidate["duplicate_keys"]:
        drilldown.append(_discrepancy("DUPLICATE_KEY", key=key, engine="candidate"))
    for key in missing_keys:
        drilldown.append(_discrepancy("MISSING_KEY", key=key))
    for key in extra_keys:
        drilldown.append(_discrepancy("EXTRA_KEY", key=key))

    for key in sorted(ref_keys & cand_keys):
        ref_row = ref_map[key]
        cand_row = cand_map[key]
        ref_amount = normalize_amount(ref_row.get(amount_field), scale)
        cand_amount = normalize_amount(cand_row.get(amount_field), scale)
        if ref_row.get(state_field) != cand_row.get(state_field):
            semantic_mismatches.append(key)
            drilldown.append(_discrepancy(
                "SEMANTIC_STATE_MISMATCH", key=key,
                reference=ref_row.get(state_field), candidate=cand_row.get(state_field)
            ))
        if (ref_amount is None) != (cand_amount is None):
            amount_mismatches.append(key)
            if (ref_amount is None and cand_amount == Decimal("0")) or (
                cand_amount is None and ref_amount == Decimal("0")
            ):
                null_zero_mismatches.append(key)
                drilldown.append(_discrepancy("NULL_VS_ZERO_MISMATCH", key=key))
        elif ref_amount is not None and abs(ref_amount - cand_amount) > amount_tolerance:
            amount_mismatches.append(key)
            drilldown.append(_discrepancy(
                "AMOUNT_MISMATCH", key=key,
                reference=format(ref_amount, "f"), candidate=format(cand_amount, "f")
            ))
        if canonical_hash(ref_row, policy) != canonical_hash(cand_row, policy):
            hash_mismatches.append(key)
            drilldown.append(_discrepancy("HASH_MISMATCH", key=key))

    aggregate_diff = abs(Decimal(reference["amount_sum"]) - Decimal(candidate["amount_sum"]))
    row_count_diff = abs(reference["row_count"] - candidate["row_count"])
    passed = all([
        row_count_diff <= int(policy["row_count_tolerance"]),
        len(missing_keys) + len(extra_keys) <= int(policy["key_mismatch_tolerance"]),
        not candidate["duplicate_keys"],
        not missing_partitions,
        not extra_partitions,
        aggregate_diff <= amount_tolerance,
        len(hash_mismatches) <= int(policy["hash_mismatch_tolerance"]),
        len(semantic_mismatches) <= int(policy["semantic_mismatch_tolerance"]),
        not null_zero_mismatches,
    ])
    return {
        "reference": reference,
        "candidate": candidate,
        "row_count_diff": row_count_diff,
        "missing_keys": missing_keys,
        "extra_keys": extra_keys,
        "missing_partitions": missing_partitions,
        "extra_partitions": extra_partitions,
        "aggregate_amount_diff": format(aggregate_diff, "f"),
        "amount_mismatches": amount_mismatches,
        "hash_mismatches": hash_mismatches,
        "semantic_mismatches": semantic_mismatches,
        "null_zero_mismatches": null_zero_mismatches,
        "drilldown": drilldown,
        "passed": passed,
    }


def reconcile_engines(
    engine_rows: dict[str, list[dict[str, Any]]],
    policy: dict[str, Any],
    partition_manifests: dict[str, Iterable[str]] | None = None,
) -> dict[str, Any]:
    reference_engine = policy["reference_engine"]
    partition_manifests = partition_manifests or {}
    reference_rows = engine_rows[reference_engine]
    reference_partitions = partition_manifests.get(reference_engine)
    matrix = {
        engine: build_snapshot(rows, policy, partition_manifests.get(engine))
        for engine, rows in engine_rows.items()
    }
    comparisons: dict[str, Any] = {}
    for engine, rows in engine_rows.items():
        if engine == reference_engine:
            continue
        comparisons[engine] = reconcile_pair(
            reference_rows,
            rows,
            policy,
            reference_partitions,
            partition_manifests.get(engine),
        )
    return {
        "reference_engine": reference_engine,
        "matrix": matrix,
        "comparisons": comparisons,
        "passed": all(result["passed"] for result in comparisons.values()),
    }
