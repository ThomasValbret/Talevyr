"""Read-only post-publication identity/resource checks; no app imports or login.
Run on the VPS: python qa/lot16_public_verify.py APPLICATION_SHA OUTPUT.json
Authenticated game/browser qualification is a separate isolated recipe.
"""
import hashlib,json,re,sqlite3,subprocess,sys,urllib.request,urllib.error
from datetime import datetime,timezone
from pathlib import Path
sha=sys.argv[1];assert re.fullmatch('[0-9a-f]{40}',sha)
out=Path(sys.argv[2]).resolve();assert out.is_relative_to(Path('/var/lib/talevyr-lot16'))
release=Path('/opt/talevyr-beta-releases')/sha;root=Path('/var/lib/talevyr-beta')
assert (release/'.release-sha').read_text().strip()==sha
policy=json.loads(Path('/etc/talevyr-beta/approved-image.json').read_text());assert policy['sha']==sha

def run(*cmd):return subprocess.check_output(cmd,text=True).strip()
def pid(unit):return int(run('systemctl','show',unit,'--property=MainPID','--value'))
def digest(file):return hashlib.sha256(Path(file).read_bytes()).hexdigest()
def get(path):
    # Use the ordinary curl client that is admitted by the public edge; Python's
    # default urllib client returns an edge403 here. No forced DNS/Host/TLS bypass.
    r=subprocess.run(['curl','--silent','--show-error','--max-time','20','--write-out','\n%{http_code}','https://talevyr.intelmusic.tech'+path],capture_output=True,check=True)
    body,status=r.stdout.rsplit(b'\n',1)
    return int(status),body

result={'utc':datetime.now(timezone.utc).isoformat(),'sha':sha,'observation':'From VPS through public DNS and HTTPS; no authenticated exterior observation','realProviderAttempts':0,'portal':{},'transport':{},'engines':[]}
for label,file,unit in [('portal',root/'identity.json','talevyr-beta.service'),('transport',root/'transport/identity.json','talevyr-beta-provider.service')]:
 identity=json.loads(file.read_text());actual=pid(unit);assert identity['pid']==actual and identity['sha']==sha
 assert Path('/proc/'+str(actual)+'/cwd').resolve()==release
 for file,expected in identity['modules'].items():assert Path(file).resolve().is_relative_to(release) and digest(file)==expected
 result[label]={'pid':actual,'cwd':str(release),'sha':sha,'startupModuleHashesMatch':True,'startedUtc':run('systemctl','show',unit,'--property=ActiveEnterTimestamp','--value')}
with sqlite3.connect('file:'+str(root/'control.sqlite')+'?mode=ro',uri=True) as c:spaces=list(c.execute('SELECT id,status FROM spaces'))
for space,status in spaces:
 name='talevyr-beta-'+space;info=json.loads(run('docker','inspect',name))[0]
 assert info['State']['Running'] and info['Image']==policy['image']
 assert info['HostConfig']['NetworkMode']=='none' and info['HostConfig']['ReadonlyRootfs']
 assert all(m['Destination']!='/app' for m in info['Mounts'])
 assert not any('API_KEY=' in entry for entry in info['Config']['Env'])
 assert run('docker','exec',name,'cat','/app/.release-sha')==sha
 identity=json.loads((Path('/var/lib/talevyr-beta-spaces')/space/'data/identity.json').read_text())
 assert identity['sha']==sha and identity['profile']=='rpg' and identity['controlledTransport']
 assert identity['engine']=='/app/branch_demo/engine.py' and identity['engineSha256']==digest(release/'branch_demo/engine.py')
 files=['branch_demo/engine.py','branch_demo/canonical_consequences.py','branch_demo/temporal_memory.py','branch_demo/state_changes.py','branch_demo/table_round.py']
 for f in files:assert run('docker','exec',name,'sha256sum','/app/'+f).split()[0]==digest(release/f)
 result['engines'].append({'space':space,'status':status,'image':info['Image'],'hostPid':info['State']['Pid'],'processPidInContainer':identity['pid'],'startedUtc':info['State']['StartedAt'],'profile':'rpg','controlledTransport':True,'keylessNetworkNone':True,'immutableModuleFilesMatch':files})
code,body=get('/healthz');assert code==200 and json.loads(body)['sha']==sha
code,body=get('/play-assets/table-round.js');assert code==200 and hashlib.sha256(body).hexdigest()==digest(release/'branch_demo_static/play-assets/table-round.js')
if '--legacy-15' not in sys.argv:
 identity=json.loads((root/'contribution-worker-identity.json').read_text());actual=pid('talevyr-beta-contributions.service')
 assert identity['pid']==actual and identity['sha']==sha
 assert Path('/proc/'+str(actual)+'/cwd').resolve()==release
 for file,expected in identity['modules'].items():assert Path(file).resolve().is_relative_to(release) and digest(file)==expected
 code,body=get('/play-assets/table-contributions.js');assert code==200 and hashlib.sha256(body).hexdigest()==digest(release/'branch_demo_static/play-assets/table-contributions.js')
 result['consumer']={'pid':actual,'sha':sha,'startupModuleHashesMatch':True,'cwd':str(release)}
result['publicHttpsHealthAndResourceMatch']=True
result['anonymousRefusals']={}
scope='?space=00000000-0000-0000-0000-000000000000&party=00000000-0000-0000-0000-000000000000'
for path in ['/regie'+scope,'/api/beta/me','/play'+scope,'/api/play/sessions']:
 code,_=get(path);assert code in (401,403,404), (path,code);result['anonymousRefusals'][path]=code
assert not (root/'maintenance').exists();result['maintenance']=False
out.write_text(json.dumps(result,ensure_ascii=False,indent=2));out.chmod(0o600)
print(json.dumps({'sha':sha,'portalPid':result['portal']['pid'],'transportPid':result['transport']['pid'],'engines':len(result['engines']),'publicHttpsHealthAndResourceMatch':True,'maintenance':False}))
