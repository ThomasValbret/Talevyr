"""Root deployment preflight; no auth setup, secret output or game mutation."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
from beta import store as s
assert os.geteuid()==0
assert s.configured(),'Missing/invalid owner binding: DO NOT publish'
release=Path(__file__).resolve().parents[1]
assert str(release).startswith('/opt/talevyr-beta-releases/'),'Unfrozen source: DO NOT publish'
with s.db() as c:assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
identity=json.loads((s.ROOT/'identity.json').read_text())
pid=int(subprocess.check_output(['systemctl','show',os.environ.get('TALEVYR_BETA_UNIT','talevyr-beta.service'),'--property=MainPID','--value']))
assert identity['pid']==pid and Path('/proc/'+str(pid)+'/cwd').resolve()==release
assert identity['sha']==release.name
for file,digest in identity['modules'].items():
    assert Path(file).resolve().is_relative_to(release)
    assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==digest
policy=json.loads(Path(os.environ.get('TALEVYR_BETA_IMAGE_POLICY','/etc/talevyr-beta/approved-image.json')).read_text());assert policy['sha']==release.name
assert subprocess.check_output(['docker','image','inspect',policy['image'],'--format','{{.Id}}'],text=True).strip()==policy['image']
import urllib.request
with urllib.request.urlopen(os.environ.get('TALEVYR_BETA_PROBE_URL','http://127.0.0.1:18130')+'/healthz') as r:assert json.load(r)['sha']==release.name
# Identity belongs to the real private transport process, not a declared SHA alone.
transport_identity=json.loads((s.ROOT/'transport/identity.json').read_text())
transport_pid=int(subprocess.check_output(['systemctl','show',os.environ.get('TALEVYR_BETA_PROVIDER_UNIT','talevyr-beta-provider.service'),'--property=MainPID','--value']))
assert transport_identity['pid']==transport_pid and Path('/proc/'+str(transport_pid)+'/cwd').resolve()==release
assert transport_identity['sha']==release.name
transport_module=Path(transport_identity['module']).resolve()
assert transport_module==release/'beta/provider_transport.py'
assert hashlib.sha256(transport_module.read_bytes()).hexdigest()==transport_identity['moduleSha256']
for module,digest in transport_identity['modules'].items():
    assert Path(module).resolve().is_relative_to(release)
    assert hashlib.sha256(Path(module).read_bytes()).hexdigest()==digest
assert transport_identity['endpoint']=='openai-text-only' and transport_identity['retries']==0
assert (s.ROOT/'transport/provider.sock').is_socket()
worker_identity=json.loads((s.ROOT/'contribution-worker-identity.json').read_text())
worker_pid=int(subprocess.check_output(['systemctl','show',os.environ.get('TALEVYR_BETA_CONTRIBUTIONS_UNIT','talevyr-beta-contributions.service'),'--property=MainPID','--value']))
assert worker_identity['pid']==worker_pid and worker_identity['sha']==release.name
assert Path('/proc/'+str(worker_pid)+'/cwd').resolve()==release
for module,digest in worker_identity['modules'].items():
    assert Path(module).resolve().is_relative_to(release)
    assert hashlib.sha256(Path(module).read_bytes()).hexdigest()==digest
if (s.ROOT/'finance.sqlite').exists():
    import sqlite3
    with sqlite3.connect('file:'+str(s.ROOT/'finance.sqlite')+'?mode=ro',uri=True) as financial:
        assert financial.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
print(json.dumps({'ready':True,'sha':release.name,'portalPid':pid,'transportPid':transport_pid,'contributionWorkerPid':worker_pid,'image':policy['image'],'ownerBinding':True,'productionModified':False}))
