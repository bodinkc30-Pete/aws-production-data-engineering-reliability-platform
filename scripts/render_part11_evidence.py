from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'images' / '13-final-results'
OUT.mkdir(parents=True, exist_ok=True)
E2E = json.loads((ROOT/'evidence/part-11/e2e_acceptance.json').read_text(encoding='utf-8-sig'))
INC = json.loads((ROOT/'evidence/part-08/incident_recovery_scenario.json').read_text(encoding='utf-8-sig'))
W,H = 1200,700
BG='#111827'; CARD='#1f2937'; TXT='#f9fafb'; MUTED='#cbd5e1'; OK='#123524'; WARN='#3f2f16'
REG=Path(r'C:\Windows\Fonts\segoeui.ttf'); BOLD=Path(r'C:\Windows\Fonts\segoeuib.ttf')
def font(size,bold=False):
    p=BOLD if bold else REG
    return ImageFont.truetype(str(p),size) if p.exists() else ImageFont.load_default()
def text(d,xy,s,size=22,bold=False,fill=TXT): d.text(xy,s,font=font(size,bold),fill=fill)
def box(d,xy,fill=CARD): d.rounded_rectangle(xy,radius=18,fill=fill)
def base(title,subtitle):
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
    text(d,(50,42),title,36,True); text(d,(50,92),subtitle,20,False,MUTED)
    return im,d
# Final acceptance card
im,d=base('Part 11 - Final Acceptance','Production-style portfolio acceptance using synthetic/local plus prior authenticated AWS evidence')
metrics=[('Full regression',f"{E2E['full_regression']['tests']}/{E2E['full_regression']['tests']} PASS"),('Golden datasets',str(E2E['golden_datasets'])),('Negative fixtures',str(E2E['negative_fixtures']))]
for i,(k,v) in enumerate(metrics):
    x=50+i*370; box(d,(x,150,x+330,265)); text(d,(x+22,178),k,19,False,MUTED); text(d,(x+22,215),v,30,True)
box(d,(50,300,1150,545),OK); text(d,(80,330),'Acceptance gates',24,True)
lines=['DQ / regression / UAT: PASS','Silent data failure detected and publication blocked','Recovery + reconciliation: PASS','Performance evidence: PASS','Security / governance evidence: PASS']
for j,s in enumerate(lines): text(d,(80,375+j*28),s,20)
text(d,(50,635),'Synthetic portfolio evidence; no real-bank production claim.',16,False,MUTED)
im.save(OUT/'part11-final-acceptance.png')

# Silent data failure lifecycle
im,d=base('Project 09 - Silent Data Failure to Recovery','Technical success is not treated as data success')
stages=[('Baseline','300.00','missing 0%'),('Incident','300.00','missing 33.33%'),('Recovery','350.00','missing 0%')]
for i,(name,amt,miss) in enumerate(stages):
    x=50+i*370; box(d,(x,155,x+330,315), OK if name!='Incident' else WARN)
    text(d,(x+22,180),name,24,True); text(d,(x+22,222),f'Amount {amt}',22); text(d,(x+22,258),miss,20,False,MUTED)
box(d,(50,350,1150,540)); text(d,(80,378),'Control flow',24,True)
flow=['Technical SUCCEEDED + Data FAIL -> Publication BLOCKED','No zero-fill and no inferred monetary fact','Corrected source -> backfill -> DQ -> reconciliation -> publish','Regression signature retained to prevent recurrence']
for j,s in enumerate(flow): text(d,(80,420+j*30),s,20)
text(d,(50,635),'Source and target reconcile at 3 rows / 350.00 after recovery.',16,False,MUTED)
im.save(OUT/'part11-silent-failure-recovery.png')
# CI/CD and portfolio boundary
im,d=base('Part 11 - CI/CD and Portfolio Boundary','Automation is explicit about what ran locally and what still requires an authenticated remote environment')
cols=[('Push / PR','Regression + acceptance','Terraform fmt + validate'),('Manual TEST','Authenticated plan','GitHub Environment gated'),('Manual PROD','Plan then apply','Production approval boundary')]
for i,(a,b,c) in enumerate(cols):
    x=50+i*370; box(d,(x,155,x+330,335)); text(d,(x+22,180),a,24,True); text(d,(x+22,225),b,19); text(d,(x+22,262),c,18,False,MUTED)
box(d,(50,375,1150,575),WARN); text(d,(80,402),'Evidence boundary',24,True)
notes=['Terraform fmt / validate: PASS','Final local plan: not claimed PASS because AWS session expired','Remote GitHub Actions run: not claimed because no Git remote is configured','No AWS account ID, role ARN, credential or secret is hardcoded in the portfolio workflow']
for j,s in enumerate(notes): text(d,(80,444+j*28),s,18)
text(d,(50,635),'SUN VENDING remains the anchor JD; banking/financial is a synthetic expansion use case.',16,False,MUTED)
im.save(OUT/'part11-cicd-portfolio-boundary.png')

for p in sorted(OUT.glob('part11-*.png')):
    print(p.name, p.stat().st_size)
