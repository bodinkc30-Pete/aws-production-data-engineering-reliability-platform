import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "src" / "glue" / "p09_bronze_silver.py"
FIXTURE = ROOT / "data" / "part-03" / "integration-fixtures" / "payments_truth_cases.csv"


class Part3TransformationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding="utf-8")
        with FIXTURE.open(encoding="utf-8", newline="") as handle:
            cls.rows = list(csv.DictReader(handle))

    def test_pipeline_outputs_are_declared(self):
        self.assertIn('bronze.write.mode("overwrite").parquet(bronze_path)', self.source)
        self.assertIn('quarantine.write.mode("overwrite").parquet(quarantine_path)', self.source)
        self.assertIn('good.write.mode("overwrite").parquet(silver_path)', self.source)
        self.assertIn("job.commit()", self.source)

    def test_truth_preservation_markers_exist(self):
        for token in ("MISSING", "EMPTY_STRING", "WHITESPACE_ONLY", "PARSE_TO_NULL"):
            self.assertIn(token, self.source)
        self.assertNotIn("fillna(0", self.source)
    def test_fixture_has_legitimate_zero(self):
        self.assertTrue(any(row["amount"] == "0.00" for row in self.rows))

    def test_fixture_has_empty_required_value(self):
        self.assertTrue(any(row["payment_id"] == "" for row in self.rows))

    def test_fixture_has_whitespace_only_value(self):
        self.assertTrue(any(row["transaction_id"].strip() == "" and row["transaction_id"] != "" for row in self.rows))

    def test_fixture_has_parse_failure(self):
        self.assertTrue(any(row["amount"] == "NOT_A_NUMBER" for row in self.rows))

    def test_fixture_has_duplicate_business_key(self):
        ids = [row["payment_id"] for row in self.rows if row["payment_id"]]
        self.assertLess(len(set(ids)), len(ids))

    def test_quarantine_standard_fields_exist(self):
        for field in (
            "record_key", "error_code", "error_reason", "detected_at",
            "original_payload_reference", "resolution_status",
        ):
            self.assertIn(field, self.source)


if __name__ == "__main__":
    unittest.main()