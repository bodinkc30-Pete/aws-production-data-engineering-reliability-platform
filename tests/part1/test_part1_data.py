import csv, json, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "data" / "part-01" / "golden"
BAD = ROOT / "data" / "part-01" / "bad-fixtures"

class Part1DataTests(unittest.TestCase):
    def test_required_domain_datasets(self):
        names = {p.stem for p in GOLD.glob("*.csv")}
        required = {"orders","products","campaign_daily","vending_machines","vending_sales","payments","transactions","settlements","accounts","loans","loan_repayments"}
        self.assertTrue(required <= names)
        self.assertGreaterEqual(len(names), 22)

    def test_public_rows_are_synthetic(self):
        for path in GOLD.glob("*.csv"):
            with path.open(newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    self.assertEqual(row.get("is_synthetic"), "TRUE", path.name)

    def test_contracts_cover_all_golden_datasets(self):
        contracts = json.loads((ROOT / "data_contracts" / "part01_source_contracts.json").read_text(encoding="utf-8"))
        self.assertEqual(set(contracts), {p.stem for p in GOLD.glob("*.csv")})

    def test_bad_fixture_count(self):
        self.assertGreaterEqual(len(list(BAD.glob("*.csv"))), 15)

    def test_truth_semantic_states_present(self):
        with (GOLD / "semantic_states.csv").open(newline="", encoding="utf-8") as f:
            states = {r["semantic_state"] for r in csv.DictReader(f)}
        required = {"MISSING","EMPTY_STRING","WHITESPACE_ONLY","ZERO","UNKNOWN","NOT_APPLICABLE","NOT_COLLECTED","SOURCE_DELAYED","INVALID","REDACTED","ESTIMATED","SYNTHETIC"}
        self.assertTrue(required <= states)

    def test_legitimate_zero_preserved(self):
        with (GOLD / "campaign_daily.csv").open(newline="", encoding="utf-8") as f:
            spends = [r["spend"] for r in csv.DictReader(f)]
        self.assertIn("0", spends)

    def test_missingness_profile_dimensions(self):
        profile = json.loads((ROOT / "evidence" / "part-01" / "baseline_missingness_profile.json").read_text(encoding="utf-8"))
        sample = profile["campaign_daily"]["spend"]
        for key in ["null_or_missing_count","empty_count","whitespace_only_count","zero_count","unknown_count","not_applicable_count"]:
            self.assertIn(key, sample)

    def test_estimated_not_actual_fixture(self):
        path = BAD / "15_estimated_presented_as_actual.csv"
        with path.open(newline="", encoding="utf-8") as f:
            row = next(csv.DictReader(f))
        self.assertEqual(row["is_estimated"], "TRUE")
        self.assertEqual(row["presented_as_actual"], "TRUE")
        self.assertEqual(row["expected"], "GOVERNANCE_FAIL")

if __name__ == "__main__":
    unittest.main()
