from pathlib import Path
import json
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'/'part-09'

def js(name):
    p=E/name
    return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}

local=js('local_benchmark.json')
glue=js('glue_spark_benchmark.json')
glue_td=js('glue_spark_teardown.json')
red=js('redshift_benchmark.json')
red_td=js('redshift_teardown.json')
summary={
    'local_scales':[x.get('rows') for x in local.get('scales',[])],
    'local_max_scale':max([x.get('rows',0) for x in local.get('scales',[])] or [0]),
    'glue_passed':glue.get('passed') is True,
    'glue_teardown_passed':glue_td.get('passed') is True,
    'redshift_passed':red.get('passed') is True,
    'redshift_teardown_passed':red_td.get('passed') is True,
}
if local.get('scales'):
    top=max(local['scales'],key=lambda x:x['rows'])
    summary.update({
        'local_10m_query_speedup':top['query_speedup'],
        'local_10m_bytes_reduction_pct':top['bytes_reduction_pct'],
        'local_10m_dq_overhead_pct':top['dq_overhead_pct'],
        'skew_improvement_pct':local.get('skew',{}).get('improvement_pct'),
    })
if glue:
    summary.update({
        'glue_rows':glue.get('source_rows'),
        'glue_execution_seconds':glue.get('execution_time_seconds'),
        'glue_dpu_seconds':glue.get('dpu_seconds'),
        'glue_target_partitions':glue.get('spark_metrics',{}).get('target_partitions'),
    })
if red:
    summary.update({
        'redshift_baseline_median_ms':red.get('baseline_median_ms'),
        'redshift_tuned_median_ms':red.get('tuned_median_ms'),
        'redshift_query_speedup':red.get('query_speedup'),
        'redshift_improvement_pct':red.get('improvement_pct'),
        'redshift_tuning_improved_query':red.get('tuning_improved_query'),
    })
junit=E/'pytest-junit.xml'
if junit.exists():
    root=ET.parse(junit).getroot()
    suites=[root] if root.tag=='testsuite' else list(root.findall('testsuite'))
    summary['pytest_tests']=sum(int(x.attrib.get('tests',0)) for x in suites)
    summary['pytest_failures']=sum(int(x.attrib.get('failures',0)) for x in suites)
    summary['pytest_errors']=sum(int(x.attrib.get('errors',0)) for x in suites)
else:
    summary['pytest_tests']=summary['pytest_failures']=summary['pytest_errors']=0
summary['passed']=all([
    summary['local_max_scale']>=10_000_000,
    summary['glue_passed'], summary['glue_teardown_passed'],
    summary['redshift_passed'], summary['redshift_teardown_passed'],
    summary['pytest_failures']==0, summary['pytest_errors']==0,
])
(E/'part9_test_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
