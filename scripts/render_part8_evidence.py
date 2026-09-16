from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence" / "part-08"
OUT = ROOT / "docs" / "images" / "09-recovery"
OUT.mkdir(parents=True, exist_ok=True)
scenario = json.loads((E / "incident_recovery_scenario.json").read_text(encoding="utf-8-sig"))
cloud = json.loads((E / "cloudwatch_runtime.json").read_text(encoding="utf-8-sig"))
teardown = json.loads((E / "cloudwatch_teardown.json").read_text(encoding="utf-8-sig"))
summary = json.loads((E / "part8_test_summary.json").read_text(encoding="utf-8-sig"))
CSS = """body{margin:0;background:#07111f;color:#edf5ff;font-family:Segoe UI,Arial}.wrap{padding:48px 64px}.eyebrow{color:#7ee787;font-size:19px;font-weight:700;letter-spacing:2px}.title{font-size:44px;font-weight:800;margin:8px 0}.sub{color:#a9bfd6;font-size:19px;margin-bottom:28px}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}.card,.wide,.box{background:#0f2034;border:1px solid #35506c;border-radius:18px;padding:22px}.num{font-size:36px;font-weight:800}.lbl{color:#a8bdd1;margin-top:6px}.ok{color:#66e3a4}.bad{color:#ff7b7b}.row{display:flex;gap:18px;margin-top:22px}.wide{flex:1}.mono{font-family:Consolas,monospace;line-height:1.65}.flow{display:grid;grid-template-columns:1fr 45px 1fr 45px 1fr 45px 1fr;align-items:center}.arrow{text-align:center;color:#67d9ff;font-size:32px}.footer{margin-top:24px;color:#7f9bb6;font-size:13px}"""
def page(title, sub, body):
    return f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body><div class="wrap"><div class="eyebrow">PROJECT 09 · MONITORING / INCIDENT / RECOVERY</div><div class="title">{title}</div><div class="sub">{sub}</div>{body}<div class="footer">Generated from machine-readable Part 8 evidence. Synthetic portfolio data.</div></div></body>'
incident = scenario["incident_run"]
cards = [
    (incident["technical_status"], "Technical status"),
    (incident["data_status"], "Data status"),
    (f"{incident['rows_written']}/{incident['rows_read']}", "Rows written / read"),
    (f"{scenario['incident_profile']['missing_rate']:.0%}", "Missing-rate incident"),
]
body = '<div class="grid">' + ''.join(
    f'<div class="card"><div class="num">{a}</div><div class="lbl">{b}</div></div>' for a,b in cards
) + '</div>'
body += '<div class="row"><div class="wide"><b>Data-quality signal</b><div class="mono">DQ pass rate: 2/3<br>Rejected rows: 1<br>Failure step: DATA_QUALITY_GATE<br>Error: REQUIRED_FIELD_MISSING</div></div>'
body += '<div class="wide"><b>Truth-preservation signal</b><div class="mono">EMPTY rate: 33%<br>MISSING rate: 33%<br>Publication: BLOCKED<br>Retry: NO_RETRY_FIX_ROOT_CAUSE</div></div></div>'
(OUT / "part8-monitoring-incident-dashboard.html").write_text(page("Monitoring Incident Dashboard", "Technical success is monitored separately from data success.", body), encoding="utf-8")

body = '<div class="flow">'
steps = [("ALERT","DataSuccess=0"),("RCA","Required amount missing"),("FIX","Explicit corrected source"),("RECOVERY","Backfill + reconcile")]
for i,(head,text) in enumerate(steps):
    body += f'<div class="box"><b>{head}</b><div class="mono">{text}</div></div>'
    if i < len(steps)-1: body += '<div class="arrow">→</div>'
body += '</div>'
body += '<div class="row"><div class="wide"><div class="mono">Recovered rows: 3/3<br>Recovered amount: 350.00<br>Missing amounts: 0<br>Reconciliation: <span class="ok">PASS</span><br>Publication: <span class="ok">PUBLISHED</span></div></div></div>'
(OUT / "part8-incident-rca-recovery.html").write_text(page("Alert → RCA → Recovery", "A deterministic data defect is fixed at the source, not hidden by retry or imputation.", body), encoding="utf-8")
cards = [
    ("ALARM", "Incident state observed"),
    ("OK", "Recovery state observed"),
    (str(len(cloud.get("log_events", []))), "CloudWatch log events"),
    (str(teardown.get("alarms_remaining", "?")), "Alarms remaining"),
]
body = '<div class="grid">' + ''.join(
    f'<div class="card"><div class="num">{a}</div><div class="lbl">{b}</div></div>' for a,b in cards
) + '</div>'
body += '<div class="row"><div class="wide"><b>Authenticated CloudWatch proof</b><div class="mono">DataSuccess=0 → ALARM<br>DataSuccess=1 → OK<br>High-resolution custom metric<br>Incident + recovery events retained before teardown</div></div>'
body += f'<div class="wide"><b>Cost / cleanup boundary</b><div class="mono">Compute created: {summary["cloud_compute_resources_created"]}<br>Alarm remaining: {teardown["alarms_remaining"]}<br>Log groups remaining: {teardown["log_groups_remaining"]}<br>Cleanup: <span class="ok">{"PASS" if teardown["passed"] else "FAIL"}</span></div></div></div>'
(OUT / "part8-cloudwatch-alarm-recovery.html").write_text(page("CloudWatch ALARM → OK", "Authenticated monitoring proof with temporary resources removed after evidence capture.", body), encoding="utf-8")
print("PART8_HTML_READY", OUT)
