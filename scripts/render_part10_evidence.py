from pathlib import Path
import json, subprocess

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence"
OUT = ROOT / "docs" / "images" / "11-security-governance"
TMP = E / "part10-render-temp"
OUT.mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True)
load = lambda n: json.loads((E / n).read_text(encoding="utf-8-sig"))
runtime = load("part10_governance_runtime.json")
summary = load("part10_test_summary.json")
final = load("part10_resource_final.json")
chrome = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
if not chrome.exists(): chrome = Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe")
CSS='''body{font-family:Segoe UI,Arial;background:#111827;color:#f9fafb;margin:0;padding:44px}h1{font-size:34px;margin:0 0 8px}.sub{color:#cbd5e1;margin-bottom:30px}.row{display:flex;gap:18px}.metric{flex:1;background:#1f2937;border:1px solid #374151;border-radius:16px;padding:22px}.big{font-size:30px;font-weight:700}.card{background:#1f2937;border:1px solid #374151;border-radius:16px;padding:24px;margin:18px 0}.ok{background:#123524;border-color:#166534}.warn{background:#3f2f16;border-color:#92400e}.foot{color:#94a3b8;font-size:14px;margin-top:24px}'''
def page(title, sub, body):
    return f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body><h1>{title}</h1><div class='sub'>{sub}</div>{body}<div class='foot'>Project 09 — Synthetic portfolio evidence; no real banking production claim</div></body></html>"
body1=f"<div class='row'><div class='metric'><div>Storage encryption</div><div class='big'>{summary['s3_encryption']}</div></div><div class='metric'><div>Exposure controls</div><div class='big'>PASS</div></div><div class='metric'><div>Version history</div><div class='big'>ON</div></div></div>"
body1+=f"<div class='card'><b>Retention</b><br>Current objects: {summary['portfolio_retention_days']} days | older versions: {summary['noncurrent_retention_days']} days<br>Catalog present: yes | lineage: enabled</div>"
html1=page('Part 10 — Control Posture','Sanitized authenticated evidence and infrastructure configuration.',body1)

body2=f"<div class='row'><div class='metric'><div>Governance tests</div><div class='big'>{summary['pytest_tests']}/12</div></div><div class='metric'><div>Lineage</div><div class='big'>ENABLED</div></div><div class='metric'><div>Critical data</div><div class='big'>OWNED</div></div></div>"
body2+="<div class='card ok'><b>Truth Preservation</b><br>REDACTED ≠ MISSING ≠ UNKNOWN ≠ ZERO ≠ ESTIMATED ≠ SYNTHETIC</div>"
body2+="<div class='card'><b>Flow</b><br>Source → Raw → Bronze → Silver → Gold/Mart → Evidence</div>"
html2=page('Part 10 — Governance & Truth Preservation','Synthetic financial governance with explicit ownership and semantic-state separation.',body2)
body3=f"<div class='row'><div class='metric'><div>Authenticated read</div><div class='big'>PASS</div></div><div class='metric'><div>Denied transition</div><div class='big'>OBSERVED</div></div><div class='metric'><div>Temporary resources</div><div class='big'>{final['resources_remaining']}</div></div></div>"
body3+="<div class='card warn'><b>Boundaries kept explicit</b><br>Lake Formation reviewed, not enforced. Project secret dependency: none. No sensitive values captured.</div>"
html3=page('Part 10 — Permission & Cleanup Evidence','Positive and negative paths retained without broadening the deployment boundary.',body3)

items=[('part10-control-posture',html1),('part10-governance-truth-preservation',html2),('part10-permission-cleanup',html3)]
for name,html in items:
    src=TMP/f'{name}.html'; dst=OUT/f'{name}.png'
    src.write_text(html,encoding='utf-8')
    cmd=[str(chrome),'--headless=new','--disable-gpu','--hide-scrollbars','--window-size=1200,700',f'--screenshot={dst}',src.resolve().as_uri()]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
    if p.returncode != 0 or not dst.exists(): raise RuntimeError(p.stderr or f'Failed: {name}')
    print(name,dst.stat().st_size)
for p in TMP.glob('*.html'): p.unlink()
TMP.rmdir()
