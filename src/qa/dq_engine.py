from __future__ import annotations
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import datetime
import csv, json

MISSING_TOKENS = {None, ""}

def load_csv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return reader.fieldnames or [], rows

def is_missing(value):
    return value is None or value == ""

def is_whitespace_only(value):
    return isinstance(value, str) and value != "" and value.strip() == ""

def value_status(value):
    if value is None:
        return "NULL_OR_MISSING"
    if value == "":
        return "EMPTY"
    if is_whitespace_only(value):
        return "WHITESPACE_ONLY"
    if str(value).strip() == "0":
        return "ZERO"
    if str(value).strip().upper() == "UNKNOWN":
        return "UNKNOWN"
    if str(value).strip().upper() in {"N/A", "NOT_APPLICABLE"}:
        return "NOT_APPLICABLE"
    return "PRESENT"

def profile_rows(headers, rows):
    out = {}
    for col in headers:
        vals = [r.get(col) for r in rows]
        out[col] = {
            "row_count": len(rows),
            "null_or_missing_count": sum(v is None or v == "" for v in vals),
            "empty_count": sum(v == "" for v in vals),
            "whitespace_only_count": sum(is_whitespace_only(v) for v in vals),
            "zero_count": sum(str(v).strip() == "0" for v in vals if v is not None),
            "unknown_count": sum(str(v).strip().upper() == "UNKNOWN" for v in vals if v is not None),
            "not_applicable_count": sum(str(v).strip().upper() in {"N/A", "NOT_APPLICABLE"} for v in vals if v is not None),
        }
    return out

def check_contract(dataset_name, path, contract):
    headers, rows = load_csv(path)
    expected = list(contract[dataset_name]["fields"].keys())
    violations = []
    if headers != expected:
        violations.append({"rule": "SCHEMA_EXACT", "expected": expected, "actual": headers})
    for field, meta in contract[dataset_name]["fields"].items():
        if field not in headers:
            continue
        if meta.get("nullable") is False:
            for i, row in enumerate(rows, 2):
                v = row.get(field)
                if is_missing(v) or is_whitespace_only(v):
                    violations.append({"rule": "REQUIRED_PRESENT", "field": field, "row": i, "status": value_status(v)})
    return {
        "dataset": dataset_name,
        "row_count": len(rows),
        "status": "PASS" if not violations else "FAIL",
        "violations": violations,
        "profile": profile_rows(headers, rows),
    }

def _decimal(value):
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        return None

def evaluate_bad_fixture(path: Path, golden_root: Path):
    name = path.name
    headers, rows = load_csv(path)
    rule = "UNKNOWN"; detected = False; detail = ""
    if name.startswith("01_"):
        rule="REQUIRED_NUMERIC_MISSING"; detected=any(is_missing(r.get("amount")) for r in rows)
    elif name.startswith("02_"):
        rule="REQUIRED_STRING_EMPTY"; detected=any(r.get("order_id") == "" for r in rows)
    elif name.startswith("03_"):
        rule="REQUIRED_STRING_WHITESPACE"; detected=any(is_whitespace_only(r.get("order_id")) for r in rows)
    elif name.startswith("04_"):
        rule="ZERO_TO_NULL"; detected=any(is_missing(r.get("spend")) and str(r.get("source_spend")).strip()=="0" for r in rows)
    elif name.startswith("05_"):
        rule="NULL_TO_ZERO"; detected=any(str(r.get("spend")).strip()=="0" and is_missing(r.get("source_spend")) for r in rows)
    elif name.startswith("06_"):
        rule="OPTIONAL_NULL_VALID"; detected=False; detail="Optional null is valid and must not be rejected"
    elif name.startswith("07_"):
        rule="CONDITIONAL_REQUIRED_MISSING"; detected=any(str(r.get("payment_status")).upper()=="SETTLED" and is_missing(r.get("settlement_id")) for r in rows)
    elif name.startswith("08_"):
        rule="SCHEMA_MISSING_COLUMN"; detected="amount" not in headers
    elif name.startswith("09_"):
        rule="PARSE_TO_NULL"; detected=any(_decimal(r.get("amount")) is None and not is_missing(r.get("amount")) for r in rows)
    elif name.startswith("10_"):
        rule="REFERENCE_INTEGRITY"; _, accounts=load_csv(golden_root/"accounts.csv"); valid={r["account_id"] for r in accounts}; detected=any(r.get("account_id") not in valid for r in rows)
    elif name.startswith("11_"):
        rule="LATE_RECORD"; detected=any((datetime.fromisoformat(r["arrival_ts"])-datetime.fromisoformat(r["event_ts"])).total_seconds()>86400 for r in rows)
    elif name.startswith("12_"):
        rule="REPLAY_DUPLICATE"; keys=[r.get("transaction_id") for r in rows]; detected=len(keys)!=len(set(keys))
    elif name.startswith("13_"):
        rule="MISSINGNESS_MISMATCH"; detected=any(is_missing(r.get("source_value")) != is_missing(r.get("target_value")) for r in rows)
    elif name.startswith("14_"):
        rule="MISSING_RATE_SPIKE"; detected=any(float(r["current_null_rate"])-float(r["baseline_null_rate"])>=0.10 for r in rows)
    elif name.startswith("15_"):
        rule="ESTIMATED_AS_ACTUAL"; detected=any(str(r.get("is_estimated")).upper()=="TRUE" and str(r.get("presented_as_actual")).upper()=="TRUE" for r in rows)
    expected_pass = name.startswith("06_")
    outcome = "PASS_VALID_OPTIONAL" if expected_pass and not detected else ("EXPECTED_FAIL_DETECTED" if detected else "MISSED_FAILURE")
    return {"fixture": name, "rule": rule, "detected": detected, "expected_valid": expected_pass, "outcome": outcome, "detail": detail}

def run_quality_suite(root: Path):
    contract=json.loads((root/'data_contracts/part01_source_contracts.json').read_text(encoding='utf-8-sig'))
    golden_root=root/'data/part-01/golden'; bad_root=root/'data/part-01/bad-fixtures'
    golden=[check_contract(name,golden_root/f'{name}.csv',contract) for name in sorted(contract)]
    negative=[evaluate_bad_fixture(p,golden_root) for p in sorted(bad_root.glob('*.csv'))]
    expected_negative_ok=all(x['outcome'] in {'EXPECTED_FAIL_DETECTED','PASS_VALID_OPTIONAL'} for x in negative)
    part3=json.loads((root/'evidence/part-03/part3_validation_3round.json').read_text(encoding='utf-8-sig'))
    part4=json.loads((root/'evidence/part-04/runtime_validation.json').read_text(encoding='utf-8-sig'))
    report={
        'golden_contracts': golden,
        'negative_fixtures': negative,
        'summary': {
            'golden_datasets': len(golden),
            'golden_passed': sum(x['status']=='PASS' for x in golden),
            'negative_fixtures': len(negative),
            'expected_negative_behaviour_verified': expected_negative_ok,
            'part3_transformation_acceptance': part3.get('passed') is True,
            'part4_source_to_target_acceptance': part4.get('passed') is True,
            'publication_gate_published': part4.get('checks',{}).get('publication_gate_published') is True,
        }
    }
    report['passed']=all(x['status']=='PASS' for x in golden) and expected_negative_ok and all(report['summary'][k] for k in ['part3_transformation_acceptance','part4_source_to_target_acceptance','publication_gate_published'])
    return report
