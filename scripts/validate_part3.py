from __future__ import annotations
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / 'evidence' / 'part-03'
OUT = EVID / 'part3_validation_3round.json'


def read_json(name: str):
    return json.loads((EVID / name).read_text(encoding='utf-8-sig'))


def read_text(path: Path):
    return path.read_text(encoding='utf-8-sig')


def aws_json(*args):
    cmd = ['aws', *args, '--profile', 'project06-deployer', '--region', 'ap-southeast-1', '--output', 'json']
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    if p.returncode:
        raise RuntimeError(p.stderr.strip())
    return json.loads(p.stdout or '{}')

glue_code = read_text(ROOT/'src/glue/p09_bronze_silver.py')
run_code = read_text(ROOT/'scripts/run_part3_glue.py')
bronze_dqdl = read_text(ROOT/'data_contracts/part-03/bronze_payments_truth.dqdl')
silver_dqdl = read_text(ROOT/'data_contracts/part-03/silver_payments_truth.dqdl')

required_files = [
    ROOT/'src/glue/p09_bronze_silver.py', ROOT/'scripts/run_part3_glue.py',
    ROOT/'scripts/run_part3_dq.py', ROOT/'scripts/clean_part3_catalog.py',
    ROOT/'data_contracts/part-03/bronze_payments_truth.dqdl',
    ROOT/'data_contracts/part-03/silver_payments_truth.dqdl',
    ROOT/'data/part-03/integration-fixtures/payments_truth_cases.csv',
]
round1 = {
    'required_artifacts_exist': all(p.exists() for p in required_files),
    'bronze_source_fidelity_markers': all(x in glue_code for x in ['__source_file','__run_id','__ingested_at','__processed_at']),
    'truth_status_columns': '__value_status' in glue_code and '__raw' in glue_code,
    'parse_to_null_detection': 'try_cast' in glue_code and 'PARSE_TO_NULL' in glue_code,
    'deduplication_and_quarantine': 'DUPLICATE_KEY' in glue_code and 'quarantine_path' in glue_code,
    'quarantine_standard_fields': all(x in glue_code for x in ['error_code','error_reason','resolution_status','original_payload_reference']),
    'crawler_no_sampling': 'SampleSize' not in run_code,
    'crawler_exclusions_present': '**/.keep' in run_code and '**/_metrics/**' in run_code,
    'catalog_cleanup_in_main_flow': 'cleanup_catalog_noise' in run_code,
    'transient_retry_only': all(x in run_code for x in ['Throttling','ServiceUnavailable','RequestTimeout','TooManyRequests']),
    'bronze_dq_semantics': all(x in bronze_dqdl for x in ['NULL','EMPTY','WHITESPACES_ONLY','Completeness']),
    'silver_dq_completeness_uniqueness': all(x in silver_dqdl for x in ['IsComplete','Completeness','IsUnique']),
}

job = read_json('glue_job_run.json')['job']['job_run']
metrics = read_json('payments_metrics.json')
dq = read_json('dq_evaluation.json')['summary']
recrawl = read_json('catalog_recrawl.json')['summary']
final_catalog = read_json('catalog_final.json')['TableList']
athena = read_json('athena_zero_query_results.json')
vals = [c.get('VarCharValue') for c in athena['ResultSet']['Rows'][1]['Data']]
bronze_table = read_json('bronze_payments_table.json')['Table']
silver_table = read_json('silver_payments_table.json')['Table']
expected_tables = {f'{layer}_{name}' for layer in ('bronze','silver') for name in ('campaign_daily','orders','payments','shop_daily','transactions','vending_sales')}
actual_tables = {t['Name'] for t in final_catalog}
log_text = read_text(EVID/'cloudwatch_error_log.json')

round2 = {
    'glue_job_succeeded': job.get('JobRunState') == 'SUCCEEDED',
    'component_metrics_reconcile': metrics.get('input_rows') == metrics.get('silver_rows') + metrics.get('quarantine_rows') == 7,
    'expected_quarantine_count': metrics.get('quarantine_rows') == 4,
    'duplicate_detected': metrics.get('duplicate_rows') == 1,
    'parse_to_null_detected': metrics.get('parse_to_null_rows') == 1,
    'bronze_dq_expected_failure': dq.get('bronze_has_failure') is True,
    'silver_dq_all_pass': dq.get('silver_all_passed') is True,
    'catalog_record_counts_fixed': str(recrawl.get('bronze_payments_record_count')) == '7' and str(recrawl.get('silver_payments_record_count')) == '3',
    'final_catalog_exact_12_tables': actual_tables == expected_tables,
    'legitimate_zero_preserved': vals == ['3','1','0'],
    'bronze_amount_source_type_string': next(c for c in bronze_table['StorageDescriptor']['Columns'] if c['Name']=='amount')['Type'] == 'string',
    'silver_amount_normalized_double': next(c for c in silver_table['StorageDescriptor']['Columns'] if c['Name']=='amount')['Type'] == 'double',
    'silver_provenance_columns': all(x in {c['Name'] for c in silver_table['StorageDescriptor']['Columns']} for x in ['amount__raw','amount__value_status','__dq_errors','__record_key']),
    'no_python_fatal_traceback_in_cloudwatch': 'Traceback (most recent call last)' not in log_text and 'PythonException' not in log_text,
}

job_detail = read_json('glue_job_detail.json')['JobRun']
job_config = aws_json('glue','get-job','--job-name','p09-bronze-silver')['Job']
bronze_crawler = aws_json('glue','get-crawler','--name','p09-bronze-crawler')['Crawler']
silver_crawler = aws_json('glue','get-crawler','--name','p09-silver-crawler')['Crawler']
dq_all = read_json('dq_evaluation.json')['evaluations']
job_runs = aws_json('glue','get-job-runs','--job-name','p09-bronze-silver','--max-results','10').get('JobRuns', [])
running_states = {'STARTING','RUNNING','STOPPING','WAITING'}
scan_targets = [ROOT/'src/glue/p09_bronze_silver.py', ROOT/'scripts/run_part3_glue.py', ROOT/'scripts/run_part3_dq.py', ROOT/'docs/part-03/PART_03_CLOSURE_REPORT.md', ROOT/'README.md']
secret_patterns = [r'AKIA[0-9A-Z]{16}', r'ASIA[0-9A-Z]{16}', r'aws_secret_access_key\s*=', r'aws_session_token\s*=']
secret_hits = []
for p in scan_targets:
    if p.exists():
        text = read_text(p)
        for pat in secret_patterns:
            if re.search(pat, text, re.I): secret_hits.append({'file': str(p.relative_to(ROOT)), 'pattern': pat})

closure_text = read_text(ROOT/'docs/part-03/PART_03_CLOSURE_REPORT.md') if (ROOT/'docs/part-03/PART_03_CLOSURE_REPORT.md').exists() else ''
readme_text = read_text(ROOT/'README.md') if (ROOT/'README.md').exists() else ''
round3 = {
    'glue_cost_bounded': job_detail.get('WorkerType') == 'G.1X' and job_detail.get('NumberOfWorkers') == 2 and job_detail.get('Timeout') == 10 and job_config.get('MaxRetries') == 0,
    'no_glue_job_currently_running': not any(r.get('JobRunState') in running_states for r in job_runs),
    'crawlers_ready': bronze_crawler.get('State') == 'READY' and silver_crawler.get('State') == 'READY',
    'dq_runs_completed': all(v['evaluation'].get('Status') == 'SUCCEEDED' for v in dq_all.values()),
    'sensitive_scan_clean': not secret_hits,
    'closure_report_present': bool(closure_text),
    'nonfatal_warning_documented': 'Logger setup failed' in closure_text and 'non-fatal' in closure_text.lower(),
    'readme_part3_updated': 'Part 3' in readme_text and 'Glue DQ Bronze' in readme_text,
    'machine_readable_evidence_present': len(list(EVID.glob('*'))) >= 20,
}

result = {'round1_requirements_structure': round1, 'round2_runtime_data': round2, 'round3_evidence_security_cost': round3, 'secret_hits': secret_hits}
result['round1_passed'] = all(round1.values()); result['round2_passed'] = all(round2.values()); result['round3_passed'] = all(round3.values())
result['passed'] = result['round1_passed'] and result['round2_passed'] and result['round3_passed']
OUT.write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
raise SystemExit(0 if result['passed'] else 1)