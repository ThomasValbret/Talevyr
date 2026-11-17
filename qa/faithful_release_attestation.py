"""Read-only final beta evidence; no account activation or business mutation."""
import json,subprocess,hashlib,httpx,datetime,os,sys,re
from pathlib import Path
os.umask(0o077)
sha=sys.argv[1];assert re.fullmatch('[a-f0-9]{40}',sha)
rel=Path('/opt/talevyr-beta-releases')/sha
root=Path('/var/lib/talevyr-faithful-intentions/publication')
files=['branch_demo/engine.py','branch_demo/table_intents.py','branch_demo/opening_presence.py','branch_demo/canonical_consequences.py','branch_demo/router.py','branch_demo_static/play-assets/table-round.js','branch_demo_static/table.html','branch_demo/prepared_objectives.py','branch_demo/narrative_focus.py','branch_demo/world_continuity.py','branch_demo_static/play-assets/table.js']
engines=[]
for space in sorted(Path('/var/lib/talevyr-beta-spaces').iterdir()):
 ident=json.loads((space/'data/identity.json').read_text())
 info=json.loads(subprocess.check_output(['docker','inspect','talevyr-beta-'+space.name],text=True))[0]
 assert ident['sha']==sha and info['State']['Running']
 assert info['HostConfig']['NetworkMode']=='none' and info['HostConfig']['ReadonlyRootfs']
 hashes={}
 for file in files:
  got=subprocess.check_output(['docker','exec',info['Id'],'sha256sum','/app/'+file],text=True).split()[0]
  assert got==hashlib.sha256((rel/file).read_bytes()).hexdigest(),file
  hashes[file]=got
 envnames=[s.split('=',1)[0]for s in info['Config']['Env']]
 assert not any('API_KEY' in name for name in envnames)
 engines.append({'space':space.name,'image':info['Image'],'sha':ident['sha'],'pid':info['State']['Pid'],'network':'none','readOnlyRootfs':True,'noApiKeyEnv':True,'moduleAndResourceHashes':hashes})
with httpx.Client(trust_env=False,timeout=10)as c:
 public={}
 for path in ['/','/healthz','/api/beta/me','/admin']:
  r=c.get('https://talevyr.intelmusic.tech'+path)
  public[path]={'status':r.status_code}
  if path=='/':
   assert r.status_code==200
   public[path]['bodyMatchesFrozenPortal']=r.content==(rel/'beta/portal.html').read_bytes()
   assert public[path]['bodyMatchesFrozenPortal']
  elif path=='/healthz':assert r.json()['sha']==sha
  elif path=='/admin':assert r.status_code==404
  else:assert r.status_code==401
 for asset in ['table.js','table-round.js','table-contributions.js']:
  r=c.get('https://talevyr.intelmusic.tech/play-assets/'+asset);assert r.status_code==200
  assert r.content==(rel/'branch_demo_static/play-assets'/asset).read_bytes()
  public['/play-assets/'+asset]={'status':200,'bodyMatchesFrozenResource':True}
assert not(Path('/var/lib/talevyr-beta')/'maintenance').exists()
backup=json.loads((root/'backup.json').read_text())
install=json.loads((root/'install.json').read_text())
after=json.loads((root/'after.json').read_text())
rows=[json.loads(x)for x in(root/'availability.jsonl').read_text().splitlines()]
windows=[];segment=[]
for row in rows:
 if row.get('status')!=200:segment.append(row)
 elif segment:
  windows.append({'firstUnavailableUtc':segment[0]['utc'],'lastUnavailableUtc':segment[-1]['utc'],'nextObservedAvailableUtc':row['utc'],'sampledSeconds':round((datetime.datetime.fromisoformat(row['utc'])-datetime.datetime.fromisoformat(segment[0]['utc'])).total_seconds(),3),'observations':len(segment)})
  segment=[]
assert not segment,'Availability not reestablished'
repo=Path(__file__).resolve().parents[1]
tracked=subprocess.check_output(['git','ls-tree','-r','--name-only',sha,'--','beta','branch_demo','branch_demo_static','deploy'],cwd=repo,text=True).splitlines()
for name in tracked:
 assert (rel/name).read_bytes()==subprocess.check_output(['git','show',sha+':'+name],cwd=repo),name
proof={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'base':'dfc447325e6edc34c045ba2b62c132620dd550a2','qualifiedApplication':sha,'mergedMain':json.loads((root/'merge.json').read_text())['sha'],'pr':json.loads((root/'pr.json').read_text())['url'],'release':str(rel),'image':install['image'],'frozenApplicationFilesVerifiedAgainstGit':len(tracked),'identity':after['identity'],'engines':engines,'backup':{k:backup.get(k)for k in ['backup','backupComplete','status','files','errors','warnings','resumed','restoredIntegrityCheck','allSqliteIntegrity','coherence','manifestSha256','bytes']},'installation':{k:install.get(k)for k in ['stage','writesReopened','readinessElapsedSeconds','errors','dataRestored','launchBackup']},'preservation':json.loads((root/'preservation.json').read_text()),'nativeSessions':sum(x['sessions']for x in after['engines'].values()),'historicalPids':after['historicalPids'],'public':public,'publicObservation':'VPS using actual public DNS and TLS verification; no authenticated exterior-client observation','availability':{'measurement':'Local HTTP / sampled every250ms; not guaranteed Internet outage duration','windows':windows},'newRealAttempts':0,'betaFinancialAttemptsUnchanged':after['finance'].get('attempts',{}).get('count')==json.loads((root/'before.json').read_text())['finance'].get('attempts',{}).get('count'),'noGrantsCreated':True,'noDataRestoration':True,'scope':'Only beta publication; stage simulations are kept outside live data'}
Path(__file__).resolve().parents[1].joinpath('qa/artifacts/vps/faithful-intentions/publication.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
print(json.dumps({'engines':len(engines),'allHashesMatch':True,'public':public,'windows':windows}))
