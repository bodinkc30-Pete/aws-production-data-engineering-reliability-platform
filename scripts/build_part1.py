from pathlib import Path
import csv, json, shutil, hashlib, subprocess, sys

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "part-01" / "golden"
BAD = ROOT / "data" / "part-01" / "bad-fixtures"
DOC = ROOT / "docs" / "part-01"
EVID = ROOT / "evidence" / "part-01"
CONTRACT = ROOT / "data_contracts"
TESTDIR = ROOT / "tests" / "part1"
for p in [GOLD, BAD, DOC, EVID, CONTRACT, TESTDIR]:
    p.mkdir(parents=True, exist_ok=True)
for p in [GOLD, BAD, DOC, EVID, TESTDIR]:
    for c in list(p.iterdir()):
        if c.is_file(): c.unlink()
        elif c.is_dir(): shutil.rmtree(c)

def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)

def synthetic_row(fields, idx):
    row = {}
    for field in fields:
        if field == "is_synthetic": row[field] = "TRUE"
        elif field.endswith("_id"): row[field] = field.upper().replace("_ID", "") + f"{idx:03d}"
        elif field in {"amount","gross_amount","revenue","spend","gmv","closing_balance","principal_amount","settlement_amount","unit_price"}: row[field] = f"{100*idx:.2f}"
        elif field in {"quantity","orders","units","minutes","impressions","clicks","on_hand_qty","capacity_qty"}: row[field] = str(idx)
        elif "date" in field: row[field] = f"2026-09-0{idx}"
        elif field.endswith("_ts"): row[field] = f"2026-09-0{idx}T0{idx}:00:00"
        elif field == "currency": row[field] = "THB"
        elif field == "status": row[field] = "ACTIVE"
        else: row[field] = f"{field.upper()}_{idx}"
    return row

schemas = {
    "products": ["product_id","sku","product_name","category","unit_price","is_synthetic"],
    "orders": ["order_id","order_date","product_id","quantity","gross_amount","payment_status","is_synthetic"],
    "shop_daily": ["business_date","shop_id","orders","units","revenue","ad_spend","is_synthetic"],
    "campaign_daily": ["business_date","campaign_id","impressions","clicks","spend","revenue","is_synthetic"],
    "creators": ["creator_id","creator_tier","status","display_alias","is_synthetic"],
    "live_sessions": ["live_id","creator_id","business_date","minutes","orders","gmv","is_synthetic"],
    "creator_payments": ["creator_payment_id","creator_id","amount","payment_cycle","status","is_synthetic"],
    "vending_machines": ["machine_id","location_code","machine_model","status","is_synthetic"],
    "vending_sales": ["sale_id","machine_id","business_ts","product_id","quantity","amount","payment_method","is_synthetic"],
    "machine_events": ["event_id","machine_id","event_ts","event_type","event_value","is_synthetic"],
    "machine_inventory": ["machine_id","product_id","business_ts","on_hand_qty","capacity_qty","is_synthetic"],
    "customers": ["customer_id","customer_segment","kyc_status","profile_status","is_synthetic"],
    "accounts": ["account_id","customer_id","account_type","currency","status","is_synthetic"],
    "merchants": ["merchant_id","merchant_category","region_code","status","is_synthetic"],
    "transactions": ["transaction_id","account_id","merchant_id","transaction_ts","amount","state","is_synthetic"],
    "card_transactions": ["card_txn_id","transaction_id","card_token","authorization_status","amount","is_synthetic"],
    "payments": ["payment_id","transaction_id","payment_ts","amount","payment_status","is_synthetic"],
    "settlements": ["settlement_id","payment_id","settlement_date","settlement_amount","status","is_synthetic"],
    "account_balances_daily": ["business_date","account_id","closing_balance","currency","is_synthetic"],
    "deposits": ["deposit_id","account_id","deposit_date","amount","status","is_synthetic"],
    "loans": ["loan_id","customer_id","principal_amount","status","origination_date","is_synthetic"],
    "loan_repayments": ["repayment_id","loan_id","payment_date","amount","status","is_synthetic"],
}
for name, fields in schemas.items():
    rows = [synthetic_row(fields, 1), synthetic_row(fields, 2)]
    if name == "campaign_daily": rows[1]["spend"] = "0"
    if name == "shop_daily": rows[1]["ad_spend"] = ""
    write_csv(GOLD / f"{name}.csv", fields, rows)

semantic_fields = ["state_id","semantic_state","example_value","meaning","is_synthetic"]
semantic_rows = [
    {"state_id":"SS001","semantic_state":"MISSING","example_value":"","meaning":"value not present or not known","is_synthetic":"TRUE"},
    {"state_id":"SS002","semantic_state":"EMPTY_STRING","example_value":"","meaning":"present string with zero length","is_synthetic":"TRUE"},
    {"state_id":"SS003","semantic_state":"WHITESPACE_ONLY","example_value":"   ","meaning":"whitespace only","is_synthetic":"TRUE"},
    {"state_id":"SS004","semantic_state":"ZERO","example_value":"0","meaning":"observed numeric zero","is_synthetic":"TRUE"},
    {"state_id":"SS005","semantic_state":"UNKNOWN","example_value":"UNKNOWN","meaning":"explicitly unknown","is_synthetic":"TRUE"},
    {"state_id":"SS006","semantic_state":"NOT_APPLICABLE","example_value":"NOT_APPLICABLE","meaning":"field does not apply","is_synthetic":"TRUE"},
    {"state_id":"SS007","semantic_state":"NOT_COLLECTED","example_value":"NOT_COLLECTED","meaning":"source did not collect","is_synthetic":"TRUE"},
    {"state_id":"SS008","semantic_state":"SOURCE_DELAYED","example_value":"SOURCE_DELAYED","meaning":"expected but not arrived","is_synthetic":"TRUE"},
    {"state_id":"SS009","semantic_state":"INVALID","example_value":"INVALID","meaning":"value violates rules","is_synthetic":"TRUE"},
    {"state_id":"SS010","semantic_state":"REDACTED","example_value":"REDACTED","meaning":"privacy removal","is_synthetic":"TRUE"},
    {"state_id":"SS011","semantic_state":"ESTIMATED","example_value":"ESTIMATED","meaning":"derived not observed","is_synthetic":"TRUE"},
    {"state_id":"SS012","semantic_state":"SYNTHETIC","example_value":"SYNTHETIC","meaning":"generated test value","is_synthetic":"TRUE"},
]
write_csv(GOLD / "semantic_states.csv", semantic_fields, semantic_rows)

key_fields = {name: [fields[0]] for name, fields in schemas.items()}
key_fields.update({"orders":["order_id","product_id","quantity","gross_amount"],"transactions":["transaction_id","account_id","amount","state"],"payments":["payment_id","transaction_id","amount"],"settlements":["settlement_id","payment_id","settlement_amount"]})
contracts = {}; dictionary = []
for name, fields in {**schemas, "semantic_states": semantic_fields}.items():
    critical = set(key_fields.get(name, [fields[0]]))
    cfields = {}
    for field in fields:
        cls = "Critical Required" if field in critical else ("Required" if field == "is_synthetic" else "Optional")
        cfields[field] = {"class": cls, "nullable": cls == "Optional"}
        dictionary.append({"dataset":name,"field":field,"class":cls,"description":field.replace("_"," ").title()})
    contracts[name] = {"format":"csv","synthetic":True,"fields":cfields}
(CONTRACT / "part01_source_contracts.json").write_text(json.dumps(contracts, indent=2), encoding="utf-8")
write_csv(DOC / "DATA_DICTIONARY.csv", ["dataset","field","class","description"], dictionary)

pii_rows = [
    {"data_element":"customer_id","classification":"TOKENIZED_SYNTHETIC_ID","public_repo":"ALLOWED","rule":"No real customer identity"},
    {"data_element":"creator_id","classification":"TOKENIZED_SYNTHETIC_ID","public_repo":"ALLOWED","rule":"No real creator identity"},
    {"data_element":"card_token","classification":"SYNTHETIC_TOKEN","public_repo":"ALLOWED","rule":"Never store PAN/card number"},
    {"data_element":"location_code","classification":"GENERALIZED_LOCATION","public_repo":"ALLOWED","rule":"No personal address"},
    {"data_element":"account_id","classification":"SYNTHETIC_ID","public_repo":"ALLOWED","rule":"Never store real bank account"},
    {"data_element":"credentials","classification":"SECRET","public_repo":"FORBIDDEN","rule":"Never commit or screenshot"},
]
write_csv(DOC / "PII_CLASSIFICATION.csv", ["data_element","classification","public_repo","rule"], pii_rows)

profiles = {}
for path in sorted(GOLD.glob("*.csv")):
    with path.open(newline="", encoding="utf-8") as f: rows = list(csv.DictReader(f))
    profiles[path.stem] = {}
    for col in rows[0].keys():
        vals = [r[col] for r in rows]
        profiles[path.stem][col] = {
            "row_count":len(vals), "null_or_missing_count":sum(v=="" for v in vals),
            "empty_count":sum(v=="" for v in vals), "whitespace_only_count":sum(v!="" and v.strip()=="" for v in vals),
            "zero_count":sum(v.strip() in {"0","0.0","0.00"} for v in vals), "unknown_count":sum(v=="UNKNOWN" for v in vals),
            "not_applicable_count":sum(v=="NOT_APPLICABLE" for v in vals),
        }
(EVID / "baseline_missingness_profile.json").write_text(json.dumps(profiles, indent=2), encoding="utf-8")

bad = {
 "01_required_numeric_null.csv":(["transaction_id","amount","expected"],[{"transaction_id":"BAD01","amount":"","expected":"FAIL_BLOCK"}]),
 "02_required_string_empty.csv":(["order_id","expected"],[{"order_id":"","expected":"FAIL_QUARANTINE"}]),
 "03_required_string_whitespace.csv":(["order_id","expected"],[{"order_id":"   ","expected":"FAIL_QUARANTINE"}]),
 "04_zero_incorrectly_to_null.csv":(["campaign_id","spend","source_spend","expected"],[{"campaign_id":"C-ZERO","spend":"","source_spend":"0","expected":"RECON_FAIL"}]),
 "05_null_incorrectly_to_zero.csv":(["campaign_id","spend","source_spend","expected"],[{"campaign_id":"C-NULL","spend":"0","source_spend":"","expected":"RECON_FAIL"}]),
 "06_optional_null_valid.csv":(["customer_id","optional_note","expected"],[{"customer_id":"CUS-OPT","optional_note":"","expected":"PASS_WITH_METRIC"}]),
 "07_conditional_required_missing.csv":(["payment_id","payment_status","settlement_id","expected"],[{"payment_id":"PAY-COND","payment_status":"SETTLED","settlement_id":"","expected":"FAIL"}]),
}
bad.update({
 "08_missing_required_column.csv":(["transaction_id","account_id","expected"],[{"transaction_id":"BAD08","account_id":"ACC001","expected":"SCHEMA_FAIL"}]),
 "09_parse_to_null.csv":(["transaction_id","amount","expected"],[{"transaction_id":"BAD09","amount":"NOT_A_NUMBER","expected":"PARSE_TO_NULL_FAIL"}]),
 "10_unexpected_missing_reference.csv":(["transaction_id","account_id","amount","expected"],[{"transaction_id":"BAD10","account_id":"ACC-NOT-FOUND","amount":"10.00","expected":"REF_INTEGRITY_FAIL"}]),
 "11_late_record.csv":(["event_id","event_ts","arrival_ts","expected"],[{"event_id":"LATE01","event_ts":"2026-08-31T23:59:00","arrival_ts":"2026-09-02T10:00:00","expected":"LATE_BACKFILL"}]),
 "12_replay_duplicate.csv":(["transaction_id","amount","expected"],[{"transaction_id":"DUP01","amount":"10.00","expected":"ONE_ROW_ONLY"},{"transaction_id":"DUP01","amount":"10.00","expected":"ONE_ROW_ONLY"}]),
 "13_equal_rows_missingness_mismatch.csv":(["row_id","source_value","target_value","expected"],[{"row_id":"1","source_value":"","target_value":"0","expected":"RECON_FAIL"},{"row_id":"2","source_value":"5","target_value":"5","expected":"RECON_FAIL"}]),
 "14_missing_rate_spike.csv":(["run_id","baseline_null_rate","current_null_rate","expected"],[{"run_id":"RUN01","baseline_null_rate":"0.01","current_null_rate":"0.40","expected":"ALERT"}]),
 "15_estimated_presented_as_actual.csv":(["metric","actual_value","estimated_value","is_estimated","presented_as_actual","expected"],[{"metric":"ad_spend","actual_value":"","estimated_value":"300000","is_estimated":"TRUE","presented_as_actual":"TRUE","expected":"GOVERNANCE_FAIL"}]),
})
for name, (fields, rows) in bad.items(): write_csv(BAD / name, fields, rows)

(DOC / "KNOWN_EDGE_CASES.md").write_text("""# Part 1 Known Edge Cases

The source layer preserves NULL/missing, empty string, whitespace-only, legitimate zero, UNKNOWN, NOT_APPLICABLE, NOT_COLLECTED, SOURCE_DELAYED, INVALID, REDACTED, ESTIMATED and SYNTHETIC states.

The 15 mandatory failure fixtures cover missing critical values, parse-to-NULL, missing columns, late data, replay duplicates, reference gaps, equal-row-count missingness mismatch, rate spikes and estimated-as-actual governance failure.

Canonical invariants: Observed ≠ Estimated; Missing ≠ Zero; Unknown ≠ False; Empty String ≠ NULL; Not Applicable ≠ Missing Error; Invalid ≠ Missing; Redacted ≠ Unknown; Synthetic ≠ Real; Technical SUCCESS ≠ Data SUCCESS.
""", encoding="utf-8")

(DOC / "PART_01_SOURCE_SYSTEMS_AND_DATA.md").write_text(f"""# Part 1 — Realistic Source Systems & Portfolio-Safe Data

Golden datasets: {len(schemas)+1}. Bad-data fixtures: {len(bad)}.

Domains: Retail/E-commerce, Vending/Payment, and Synthetic Banking/Financial. All public records are synthetic and deterministic.

Artifacts include source contracts, data dictionary, PII classification, baseline NULL/empty/whitespace/zero profile, Golden Dataset and mandatory bad-data fixtures.

Truth Preservation: raw observed state is never silently imputed. Missing, zero, unknown, redacted, estimated and synthetic states remain semantically distinct.

AWS cost boundary: Part 1 is local-only and creates no AWS resource. No custom domain or Route 53 is required by Project 09.
""", encoding="utf-8")

source_inventory = {
    "portfolio_safe_files":["orders","shop_daily","campaign_daily","products","creators","live_sessions","creator_payments"],
    "vending_payment":["vending_machines","vending_sales","machine_events","machine_inventory"],
    "synthetic_financial":["customers","accounts","merchants","transactions","card_transactions","payments","settlements","account_balances_daily","deposits","loans","loan_repayments"],
    "truth_preservation":["semantic_states"]
}
(DOC / "SOURCE_INVENTORY.json").write_text(json.dumps(source_inventory, indent=2), encoding="utf-8")

print(json.dumps({
    "status":"PART1_BUILD_COMPLETE",
    "golden_datasets": len(list(GOLD.glob("*.csv"))),
    "bad_fixtures": len(list(BAD.glob("*.csv"))),
    "aws_resources_created": 0,
    "custom_domain_required": False,
}, indent=2))
