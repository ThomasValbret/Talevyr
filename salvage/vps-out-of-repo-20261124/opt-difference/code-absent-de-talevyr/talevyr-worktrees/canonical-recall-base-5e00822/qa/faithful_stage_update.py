"""Root-only replacement of OWN isolated faithful stage; preserves all current data.
python qa/faithful_stage_update.py NEW_SHA sha256:IMAGE
"""
import datetime,hashlib,json,os,re,sqlite3,subprocess,sys,time,shutil
from contextlib import closing
from pathlib import Path
assert os.geteuid()==0;os.umask(0o077)
BASE=Path('/var/lib/talevyr-faithful-intentions/stage');ROOT=BASE/'control';new=sys.argv[1];image=sys.argv[2]
assert re.fullmatch('[a-f0-9]{40}',new) and re.fullmatch('sha256:[a-f0-9]{64}',image)
old=json.loads((BASE/'approved-image.json').read_text())['sha'];assert old!=new
source=Path('/opt/talevyr-beta-releases')/new;assert (source/'.release-sha').read_text().strip()==new
assert subprocess.check_output(['docker','image','inspect',image,'--format','{{.Id}}'],text=True).strip()==image
units=['talevyr-faithful-'+role+'-test.service' for role in ('contributions','portal','provider')]
consumer_status=subprocess.run(['systemctl','is-active','--quiet',units[0]],capture_output=True).returncode
assert consumer_status in (0,3),'Unknown consumer state: do not change the stage'
consumer_was_active=consumer_status==0
with sqlite3.connect('file:'+str(ROOT/'control.sqlite')+'?mode=ro',uri=True) as c:spaces=[x[0] for x in c.execute('SELECT id FROM spaces')]
backup=BASE/'snapshots'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');backup.mkdir(parents=True,mode=0o700)
(ROOT/'maintenance').write_text('Own isolated faithful stage code update; data preserved')
for unit in units:subprocess.run(['systemctl','stop',unit],check=True)
for ident in spaces:
 name='talevyr-beta-'+ident;info=json.loads(subprocess.check_output(['docker','inspect',name],text=True))[0]
 assert info['Config']['Labels']['talevyr.beta.space']==ident and any(m.get('Source','').startswith(str(BASE/'spaces')+'/') for m in info['Mounts'])
 subprocess.run(['docker','stop','--time','20',name],check=True,capture_output=True)
files=[ROOT/'control.sqlite',ROOT/'finance.sqlite']+[p for ident in spaces for p in (BASE/'spaces'/ident/'data').glob('*.sqlite')]
checks=[]
for p in files:
 if not p.exists():continue
 rel=p.relative_to(BASE);dest=backup/rel;dest.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
 with closing(sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(dest)) as dst:src.backup(dst);assert dst.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 checks.append({'relative':str(rel),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
for unit in units:
 p=Path('/etc/systemd/system')/unit;text=p.read_text();assert str(BASE) in text and old in text;(backup/unit).write_text(text);p.write_text(text.replace(old,new))
(BASE/'approved-image.json').write_text(json.dumps({'sha':new,'image':image}))
# Pin the independently identified supplier-only wrapper too. Application code
# still comes from the release named by policy and each service's real cwd.
wrapper=BASE/'tools/faithful_provider_fixture.py';shutil.copy2(wrapper,backup/'faithful_provider_fixture.py');shutil.copy2(BASE/'provider-wrapper.json',backup/'provider-wrapper.json')
wrapper_source=Path(__file__).resolve().with_name('faithful_provider_fixture.py');assert wrapper_source.is_file()and not wrapper_source.is_symlink();shutil.copyfile(wrapper_source,wrapper);wrapper.chmod(0o644)
(BASE/'provider-wrapper.json').write_text(json.dumps({'frozenPath':str(wrapper),'sha256':hashlib.sha256(wrapper.read_bytes()).hexdigest(),'sourceRepositoryFile':str(wrapper_source),'applicationSha':new,'scope':'Provider send_once double only'},indent=2))
subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','start','talevyr-faithful-provider-test.service'],check=True)
env={**os.environ,'TALEVYR_APP_SHA':new,'TALEVYR_BETA_ROOT':str(ROOT),'TALEVYR_BETA_SPACES':str(BASE/'spaces'),'TALEVYR_BETA_TRANSPORT_ROOT':str(ROOT/'transport'),'TALEVYR_BETA_IMAGE_POLICY':str(BASE/'approved-image.json')}
for ident in spaces:subprocess.run(['/opt/talevyr-beta-env/bin/python','-m','beta.controller',ident,'--replace'],cwd=source,env=env,check=True,capture_output=True)
subprocess.run(['systemctl','start','talevyr-faithful-portal-test.service']+(['talevyr-faithful-contributions-test.service'] if consumer_was_active else []),check=True)
# Publication barrier stays until both own portal and every actual engine
# identify the pinned image. No fallback or old database restoration is used.
import httpx
deadline=time.monotonic()+30
while True:
 try:
  h=httpx.get('https://localhost:18441/healthz',verify=False,trust_env=False,timeout=1)
  ready=h.status_code==200 and h.json().get('sha')==new
  for ident in spaces:
   info=json.loads(subprocess.check_output(['docker','inspect','talevyr-beta-'+ident],text=True))[0]
   ready=ready and info['Image']==image and info['State']['Running']
   token=(BASE/'spaces'/ident/'bridge').read_text().strip()
   with httpx.Client(transport=httpx.HTTPTransport(uds=str(BASE/'spaces'/ident/'run/engine.sock')),base_url='http://engine',timeout=1)as client:ready=ready and client.get('/healthz',headers={'X-Beta-Bridge':token}).status_code==200
  if ready:break
 except (httpx.HTTPError,OSError,ValueError):pass
 assert time.monotonic()<deadline,'Own stage readiness failed; maintenance retained, no restoration performed'
 time.sleep(.2)
(ROOT/'maintenance').unlink()
proof={'old':old,'new':new,'image':image,'spacesPreserved':spaces,'backup':str(backup),'sqliteIntegrity':'ok','files':checks,'consumerWasActive':consumer_was_active,'consumerPausePreserved':not consumer_was_active,'scope':'Own isolated faithful stage only, no data restoration'}
(backup/'result.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
