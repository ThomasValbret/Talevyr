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
print(json.dumps({'ready':True,'sha':release.name,'portalPid':pid,'image':policy['image'],'ownerBinding':True,'productionModified':False}))
