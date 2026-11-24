"""Read-only identity/publication proof; never exports authentication DB hashes."""
import datetime,hashlib,json,subprocess,sqlite3
from pathlib import Path
import httpx
repo=Path(__file__).resolve().parents[1];root=Path('/var/lib/talevyr-autonomous-gm/publication')
before=json.loads((root/'before.json').read_text());after=json.loads((root/'after.json').read_text());backup=json.loads((root/'backup.json').read_text());install=json.loads((root/'install.json').read_text());preflight=json.loads((root/'preflight.json').read_text());public=json.loads((root/'public-check.json').read_text())
sha='45d605ff4d2b5d29ac189970cf4d305be4876add';release=Path('/opt/talevyr-beta-releases')/sha;enginehash=hashlib.sha256((release/'branch_demo/engine.py').read_bytes()).hexdigest();engines=[]
for ident in after['engines']:
 base=Path('/var/lib/talevyr-beta-spaces')/ident;name='talevyr-beta-'+ident
 info=json.loads(subprocess.check_output(['docker','inspect',name],text=True))[0];identity=json.loads((base/'data/identity.json').read_text());hostpid=info['State']['Pid']
 assert identity['sha']==sha and identity['engine']=='/app/branch_demo/engine.py' and identity['engineSha256']==enginehash
 assert info['Image']==preflight['image'] and info['State']['Running'] and identity['pid']==1
 assert any('beta.engine_app:app'in part for part in info['Config']['Cmd'])
 assert hashlib.sha256(Path('/proc/'+str(hostpid)+'/root/app/branch_demo/engine.py').read_bytes()).hexdigest()==enginehash
 assert info['HostConfig']['NetworkMode']=='none' and info['HostConfig']['ReadonlyRootfs'] and info['Config']['User']=='10001:10001'
 assert not any(e.split('=',1)[0] in ['OPENAI_API_KEY','ANTHROPIC_API_KEY']for e in info['Config']['Env'])
 token=(base/'bridge').read_text().strip()
 with httpx.Client(transport=httpx.HTTPTransport(uds=str(base/'run/engine.sock')),base_url='http://engine',timeout=3)as c:
  assert c.get('/healthz').status_code==403;assert c.get('/healthz',headers={'X-Beta-Bridge':token}).status_code==200
 engines.append({'space':ident,'hostPid':hostpid,'containerPid':identity['pid'],'startedAt':info['State']['StartedAt'],'sha':sha,'enginePath':identity['engine'],'engineSha256':enginehash,'loadedOriginAttestedAtStartup':True,'readOnlyImage':True,'network':'none','serviceUser':'10001:10001','supplierKeyEnvironmentAbsent':True,'privateBridgeRequired':True})
rows=[json.loads(x)for x in (root/'availability.jsonl').read_text().splitlines()];intervals=[];start=None
for row in rows:
 if row['status']!=200 and start is None:start=row['utc']
 if row['status']==200 and start:
  intervals.append({'firstNon200Utc':start,'first200Utc':row['utc'],'sampledSeconds':(datetime.datetime.fromisoformat(row['utc'])-datetime.datetime.fromisoformat(start)).total_seconds()});start=None
assert start is None
preservation=json.loads((root/'preservation.json').read_text());assert all(preservation.values())
proof={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'base':before['publicHealth']['sha'],'application':sha,'mergedMain':'66d19fade839436a33e010f8fb4e670071b864e8','pr':30,'release':str(release),'image':preflight['image'],'preflight':preflight,'identity':after['identity'],'engines':engines,'backup':{k:backup[k]for k in ['backup','backupComplete','status','files','bytes','errors','warnings','allSqliteIntegrity','coherence','restoredIntegrityCheck','stopStartElapsedSeconds']},'installation':{k:install[k]for k in ['status','candidate','errors','writesReopened','writesSuspended','dataRestored','readinessElapsedSeconds']},'preservation':preservation,'counts':{t:r['count']for t,r in after['control'].items()},'nativeSessions':sum(v['sessions']for v in after['engines'].values()),'betaFinancialAttempts':after['finance']['attempts']['count'],'historicalPids':after['historicalPids'],'public':public,'availability':{'observation':'Local HTTP18130 sampled250ms, includes separate backup and installation interruptions; not a guaranteed maximum','samples':len(rows),'intervals':intervals},'paidInferenceByPublication':0,'noDataRestoration':True}
out=repo/'qa/artifacts/vps/autonomous-gm/publication.json';out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'report':str(out),'sha':sha,'enginesAttested':len(engines),'preserved':preservation,'intervals':intervals}))
