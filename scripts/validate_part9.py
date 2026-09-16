from pathlib import Path
import json,re

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'/'part-09'
D=ROOT/'docs'/'part-09'
README=(ROOT/'README.md').read_text(encoding='utf-8-sig')

def js(name):
    p=E/name
    return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}

local=js('local_benchmark.json')
glue=js('glue_spark_benchmark.json')
glue_td=js('glue_spark_teardown.json')
red=js('redshift_benchmark.json')
red_td=js('redshift_teardown.json')
final=js('redshift_resource_final.json')
summary=js('part9_test_summary.json')
round1={
    'required_docs_exist':all((D/n).exists() for n in ['PART_09_PERFORMANCE_SCALE_COST_ENGINEERING.md','COST_AWARENESS.md','PART_09_CLOSURE_REPORT.md']),
    'local_scales_complete':[x.get('rows') for x in local.get('scales',[])]==[100_000,1_000_000,10_000_000],
    'partition_metrics_present':all('query_speedup' in x and 'bytes_reduction_pct' in x for x in local.get('scales',[])),
    'skew_metrics_present':local.get('skew',{}).get('improvement_pct') is not None,
    'dq_overhead_measured':all('dq_overhead_pct' in x for x in local.get('scales',[])),
    'cost_notes_present':(D/'COST_AWARENESS.md').exists(),
}
round2={
    'glue_runtime_passed':glue.get('passed') is True,
    'glue_one_million_rows':glue.get('source_rows')==1_000_000,
    'glue_partitioning_proof':glue.get('spark_metrics',{}).get('target_partitions')==10 and glue.get('s3_output',{}).get('partition_directory_count')==10,
    'glue_teardown_zero':glue_td.get('passed') is True and glue_td.get('objects_remaining')==0,
    'redshift_runtime_passed':red.get('passed') is True,
    'redshift_same_data':red.get('baseline_rows')==red.get('tuned_rows')==1_000_000 and abs(float(red.get('baseline_amount_sum',0))-float(red.get('tuned_amount_sum',1)))<0.001,
    'redshift_benchmark_measured':red.get('baseline_median_ms',0)>0 and red.get('tuned_median_ms',0)>0,
    'redshift_teardown_zero':red_td.get('passed') is True,
}
visuals=[
    ROOT/'docs'/'images'/'10-performance'/'part9-scale-partition-benchmark.png',
    ROOT/'docs'/'images'/'10-performance'/'part9-skew-glue-performance.png',
    ROOT/'docs'/'images'/'10-performance'/'part9-redshift-tuning-cost.png',
]
patterns=[
    re.compile(r'AKIA[0-9A-Z]{16}'), re.compile(r'ASIA[0-9A-Z]{16}'),
    re.compile(r'p09-de-rel-\d{12}-ap-southeast-1',re.I),
    re.compile(r'arn:aws:[^\s\"\']*:\d{12}:'),
]
secret_hits=[]
for p in [ROOT/'README.md',D/'PART_09_PERFORMANCE_SCALE_COST_ENGINEERING.md',D/'COST_AWARENESS.md',D/'PART_09_CLOSURE_REPORT.md']:
    if p.exists():
        text=p.read_text(encoding='utf-8-sig')
        if any(rx.search(text) for rx in patterns): secret_hits.append(str(p.relative_to(ROOT)))
round3={
    'pytest_final_pass':summary.get('pytest_failures')==0 and summary.get('pytest_errors')==0 and summary.get('pytest_tests',0)>=10,
    'summary_passed':summary.get('passed') is True,
    'redshift_live_final_zero':final.get('passed') is True and final.get('resources_remaining')==0,
    'visuals_three_png':all(p.exists() and p.stat().st_size>10000 for p in visuals),
    'readme_embeds_visuals':all(p.name in README for p in visuals),
    'readme_part9_closed':'Part 9 | Performance, Scale & Cost Engineering | CLOSED' in README,
    'closure_closed':(D/'PART_09_CLOSURE_REPORT.md').exists() and '`CLOSED`' in (D/'PART_09_CLOSURE_REPORT.md').read_text(encoding='utf-8-sig'),
    'sensitive_scan_clean':not secret_hits,
}
result={
    'round1_requirements_structure':round1,
    'round2_runtime_performance':round2,
    'round3_evidence_security_cost':round3,
    'secret_hits':secret_hits,
    'round1_passed':all(round1.values()),
    'round2_passed':all(round2.values()),
    'round3_passed':all(round3.values()),
}
result['passed']=result['round1_passed'] and result['round2_passed'] and result['round3_passed']
(E/'part9_validation_3round.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
raise SystemExit(0 if result['passed'] else 2)
