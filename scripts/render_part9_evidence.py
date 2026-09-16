from pathlib import Path
import json, subprocess

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence" / "part-09"
OUT = ROOT / "docs" / "images" / "10-performance"
TMP = ROOT / "evidence" / "part-09" / "render-temp"
OUT.mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True)
load = lambda n: json.loads((E/n).read_text(encoding="utf-8-sig"))
local, glue = load("local_benchmark.json"), load("glue_spark_benchmark.json")
red, final = load("redshift_benchmark.json"), load("redshift_resource_final.json")
chrome = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
if not chrome.exists(): chrome = Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe")
CSS='''body{font-family:Segoe UI,Arial;background:#111827;color:#f9fafb;margin:0;padding:44px}h1{font-size:34px;margin:0 0 8px}.sub{color:#cbd5e1;margin-bottom:32px}.card{background:#1f2937;border:1px solid #374151;border-radius:16px;padding:26px;margin:18px 0}.row{display:flex;gap:18px}.metric{flex:1;background:#111827;border-radius:12px;padding:18px}.big{font-size:34px;font-weight:700}.barbg{height:28px;background:#374151;border-radius:8px;overflow:hidden;margin-top:8px}.bar{height:100%;background:#60a5fa}.warn{background:#3f2f16;border-color:#92400e}.ok{background:#123524;border-color:#166534}.foot{color:#94a3b8;font-size:14px;margin-top:24px}'''
def page(title, sub, body):
    return f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body><h1>{title}</h1><div class='sub'>{sub}</div>{body}<div class='foot'>Project 09 — AWS Production Data Engineering & Reliability Platform | Synthetic portfolio evidence</div></body></html>"
scales=local['scales']
body="<div class='row'>"
for x,label in zip(scales,['100K','1M','10M']):
    body += f"<div class='metric'><div>{label} rows</div><div class='big'>{x['query_speedup']:.2f}×</div><div>partitioned query speedup</div><div class='barbg'><div class='bar' style='width:{min(100,x['bytes_reduction_pct']):.1f}%'></div></div><div>{x['bytes_reduction_pct']:.2f}% fewer target bytes</div></div>"
body += "</div>"
body += f"<div class='card'><b>Measured at 10M rows</b><br>Unpartitioned query: {scales[-1]['query_unpartitioned_s']:.4f}s → partitioned: {scales[-1]['query_partitioned_s']:.4f}s<br>DQ/profiling scan: {scales[-1]['dq_scan_s']:.4f}s | overhead vs baseline: {scales[-1]['dq_overhead_pct']:.2f}%<br>Write throughput: {scales[-1]['throughput_rows_per_s']:,.0f} rows/s</div>"
html1=page('Part 9 — Scale & Partition Benchmark','Local synthetic PyArrow benchmark: 100K → 1M → 10M rows',body)

skew=local['skew']
body2=f"<div class='row'><div class='metric'><div>Before salting</div><div class='big'>{skew['baseline_max_to_mean']:.2f}×</div><div>max / mean partition</div></div><div class='metric'><div>After salting</div><div class='big'>{skew['salted_max_to_mean']:.2f}×</div><div>max / mean partition</div></div></div>"
body2+=f"<div class='card ok'><b>Skew improvement: {skew['improvement_pct']:.2f}%</b><br>Controlled 80% hot-key distribution across 8 partitions.</div>"
body2+=f"<div class='card'><b>AWS Glue 5.0 authenticated runtime</b><br>{glue['source_rows']:,} rows | G.1X × {glue['workers']} workers | {glue['spark_metrics']['source_partitions']} → {glue['spark_metrics']['target_partitions']} partitions<br>Execution: {glue['execution_time_seconds']}s | Spark write: {glue['spark_metrics']['write_seconds']:.2f}s | DPUSeconds: {glue['dpu_seconds']:.0f}<br>Temporary Glue job and S3 runtime objects removed after evidence capture.</div>"
html2=page('Part 9 — Skew Reduction & Glue Spark Proof','Performance engineering includes distribution, not only raw speed.',body2)
body3=f"<div class='row'><div class='metric'><div>Baseline median</div><div class='big'>{red['baseline_median_ms']:.3f} ms</div><div>EVEN / no explicit sort key</div></div><div class='metric'><div>Tuned median</div><div class='big'>{red['tuned_median_ms']:.3f} ms</div><div>EVEN / SORTKEY(event_date, shop_id)</div></div></div>"
body3+=f"<div class='card warn'><b>Observed tuning result: {abs(red['improvement_pct']):.2f}% slower</b><br>Speedup = {red['query_speedup']:.4f}× across {red['benchmark_runs_per_table']} alternating runs per table.<br>This is retained as a valid result: tuning is workload-dependent and must be measured.</div>"
body3+=f"<div class='card ok'><b>Correctness & cost safety</b><br>Rows: {red['baseline_rows']:,} = {red['tuned_rows']:,}<br>Amount reconciliation delta: {red['amount_sum_delta']:.9f}<br>Live final AWS resources remaining: {final['resources_remaining']} | teardown: PASS</div>"
html3=page('Part 9 — Redshift Tuning & Cost Evidence','Authenticated Redshift Serverless benchmark at 1M synthetic rows.',body3)

items=[('part9-scale-partition-benchmark',html1),('part9-skew-glue-performance',html2),('part9-redshift-tuning-cost',html3)]
for name,html in items:
    src=TMP/f'{name}.html'; dst=OUT/f'{name}.png'
    src.write_text(html,encoding='utf-8')
    cmd=[str(chrome),'--headless=new','--disable-gpu','--hide-scrollbars','--window-size=1200,700',f'--screenshot={dst}',src.resolve().as_uri()]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
    if p.returncode != 0 or not dst.exists(): raise RuntimeError(p.stderr or f'Failed: {name}')
    print(name,dst.stat().st_size)
for p in TMP.glob('*.html'): p.unlink()
TMP.rmdir()
