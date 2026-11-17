"""Read-only expurgated identity/preservation proof for the authorized beta update.
No activation code, password, key, cookie, full historical state or request exported.
"""
import os,json,sqlite3,hashlib,subprocess,sys,datetime,httpx
from pathlib import Path
ROOT=Path('/var/lib/talevyr-beta');SPACES=Path('/var/lib/talevyr-beta-spaces');OUT=Path('/var/lib/talevyr-faithful-intentions/publication');OUT.mkdir(parents=True,exist_ok=True,mode=0o700);os.umask(0o077)
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,default=str).encode()).hexdigest()
baseline_path=OUT/'before.json'
baseline=json.loads(baseline_path.read_text()) if sys.argv[1]=='after' and baseline_path.exists() else {}
def dbhash(p,tables):
 result={}
 if not p.exists():return result
 with sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True)as c:
  available={r[0]for r in c.execute("select name from sqlite_master where type='table'")}
  for t in tables:
   assert t.replace('_','').isalnum()
   if t in available:
    columns=[r[1] for r in c.execute('PRAGMA table_info('+t+')')]
    prior=next((part[t] for part in [baseline.get('control',{}),baseline.get('finance',{})] if t in part),{})
    selected=prior.get('columns',columns)
    assert set(selected)<=set(columns),'Preexisting columns must not disappear'
    assert all(col.replace('_','').isalnum() for col in selected)
    rows=c.execute('SELECT '+','.join(selected)+' FROM '+t).fetchall()
    result[t]={'count':len(rows),'sha256':digest(sorted(rows,key=repr)),'columns':selected}
 return result
control=dbhash(ROOT/'control.sqlite',['users','memberships','membership_state','participants','participant_state','gm','codes','parties','party_setup','party_policy','party_sources','saves','save_bindings','contributions','contribution_views'])
finance=dbhash(ROOT/'finance.sqlite',['attempts','financial_context','credentials','grants','selections'])
engines={}
for folder in sorted(SPACES.iterdir()):
 p=folder/'data/game.sqlite'
 if p.exists():
  with sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True)as c:
   names={r[0]for r in c.execute("select name from sqlite_master where type='table'")};rows=c.execute('SELECT id,revision,workspace_state FROM sessions ORDER BY id').fetchall() if 'sessions' in names else[]
   engines[folder.name]={'sessions':len(rows),'canonicalHash':digest(rows)}
identities={}
for role,p,unit in [('portal',ROOT/'identity.json','talevyr-beta.service'),('transport',ROOT/'transport/identity.json','talevyr-beta-provider.service'),('consumer',ROOT/'contribution-worker-identity.json','talevyr-beta-contributions.service')]:
 x=json.loads(p.read_text());pid=int(subprocess.check_output(['systemctl','show','--property=MainPID','--value',unit],text=True));cwd=str(Path('/proc/'+str(pid)+'/cwd').resolve());identities[role]={'pid':pid,'sha':x['sha'],'cwd':cwd,'pidMatches':pid==x['pid'],'moduleHashesMatch':all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==d for f,d in x['modules'].items()),'startedUtc':subprocess.check_output(['systemctl','show','--property=ActiveEnterTimestamp','--value',unit],text=True).strip()}
response=httpx.get('https://talevyr.intelmusic.tech/healthz',timeout=10,trust_env=False);response.raise_for_status();health=response.json()
proof={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'control':control,'finance':finance,'engines':engines,'identity':identities,'publicHealth':health,'observation':'VPS via real public DNS/TLS; not authenticated exterior observation','historicalPids':{unit:subprocess.check_output(['systemctl','show','--property=MainPID','--value',unit],text=True).strip()for unit in ['talevyr.service','talevyr-prompt12.service']}}
path=OUT/(sys.argv[1]+'.json');path.write_text(json.dumps(proof,indent=2));print(json.dumps({'path':str(path),'sha':health.get('sha'),'nativeSessions':sum(x['sessions']for x in engines.values()),'controlCounts':{t:x['count']for t,x in control.items()},'financialAttempts':finance.get('attempts',{}).get('count')}))
if sys.argv[1]=='after':
 before=json.loads((OUT/'before.json').read_text());preserved={k:before[k]==proof[k]for k in ['control','finance','engines','historicalPids']};(OUT/'preservation.json').write_text(json.dumps(preserved,indent=2));print(json.dumps({'preserved':preserved}));assert all(preserved.values()),'Preserve and diagnose; never restore old data automatically'
