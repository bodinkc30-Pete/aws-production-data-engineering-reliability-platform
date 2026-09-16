import json,re,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DDL=(ROOT/'sql/part-04/00_schema_and_tables.sql').read_text(encoding='utf-8')
COPY=(ROOT/'sql/part-04/01_copy_staging.sql').read_text(encoding='utf-8')
TRANS=(ROOT/'sql/part-04/02_transform_core_and_marts.sql').read_text(encoding='utf-8')
ERD=(ROOT/'docs/part-04/ERD.md').read_text(encoding='utf-8')
DEC=(ROOT/'docs/part-04/MODELING_DECISIONS.md').read_text(encoding='utf-8')
BASE=json.loads((ROOT/'evidence/part-04/expected_baseline.json').read_text(encoding='utf-8'))
TARGETS=['dim_date','dim_product','dim_sku','dim_store','dim_machine','dim_creator','fact_order_item','fact_shop_daily','fact_campaign_daily','fact_vending_sale','fact_vending_event','fact_inventory_movement','fact_creator_payment','dim_customer','dim_account','dim_merchant','dim_financial_product','dim_channel','dim_branch','fact_transaction','fact_card_transaction','fact_payment','fact_settlement','fact_account_balance_daily','fact_deposit_balance','fact_loan','fact_loan_repayment']
class Part4LocalTests(unittest.TestCase):
 def test_23_staging_tables(self): self.assertEqual(len(re.findall(r'create table if not exists staging\.',DDL,re.I)),23)
 def test_master_target_models_present(self):
  for n in TARGETS: self.assertIn('core.'+n,DDL)
 def test_23_copy_statements(self): self.assertEqual(len(re.findall(r'copy staging\.',COPY,re.I)),23)
 def test_copy_truth_options(self):
  self.assertEqual(COPY.lower().count('blanksasnull'),23); self.assertEqual(COPY.lower().count('emptyasnull'),23); self.assertEqual(COPY.lower().count('iam_role default'),23)
 def test_truth_preserving_model_limits(self):
  self.assertIn('SOURCE_NOT_PROVIDED_NO_BRANCH_INVENTED',TRANS); self.assertIn('SNAPSHOT_DERIVED_NOT_TRUE_MOVEMENT',TRANS); self.assertIn('DEPOSIT_EVENT_AS_POSITION_NOT_LEDGER_BALANCE',TRANS)
 def test_try_cast_used_for_conversion(self): self.assertGreaterEqual(TRANS.lower().count('try_cast'),20)
 def test_audit_and_publication_gate(self):
  for n in ['ctl_pipeline_run','ctl_reconciliation','ctl_publication_gate']: self.assertIn('audit.'+n,DDL)
  self.assertIn("'BLOCKED'",TRANS); self.assertIn("'PUBLISHED'",TRANS)
 def test_business_marts(self):
  for n in ['daily_commerce','vending_daily','financial_daily','creator_payment_summary']: self.assertIn('mart.'+n,DDL)
 def test_erd_and_decisions(self): self.assertIn('erDiagram',ERD); self.assertIn('Redshift informational PK',DEC)
 def test_baseline_23_sources_and_totals(self):
  self.assertEqual(BASE['source_count'],23); self.assertEqual(BASE['numeric_totals']['orders']['gross_amount'],'300.00'); self.assertEqual(BASE['numeric_totals']['payments']['amount'],'300.00')
if __name__=='__main__': unittest.main(verbosity=2)
