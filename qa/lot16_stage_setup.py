"""Root-only isolated stage setup AFTER a frozen candidate is selected.
python qa/lot16_stage_setup.py SHA sha256:IMAGE
No live data, units, proxy, personal identity or external provider secret touched.
"""
import hashlib,json,os,re,secrets,shutil,subprocess,sys,time
from pathlib import Path
assert os.geteuid()==0
os.umask(0o077)
SHA=sys.argv[1];IMAGE=sys.argv[2];assert re.fullmatch('[0-9a-f]{40}',SHA) and re.fullmatch('sha256:[0-9a-f]{64}',IMAGE)
SOURCE=Path('/opt/talevyr-beta-releases')/SHA;assert (SOURCE/'.release-sha').read_text().strip()==SHA
BASE=Path('/var/lib/talevyr-lot16/stage');CONTROL=BASE/'control';assert not BASE.exists(),'Use an explicitly reviewed new stage; never overwrite an existing one'
assert subprocess.check_output(['docker','image','inspect',IMAGE,'--format','{{.Id}}'],text=True).strip()==IMAGE
for port in (18137,18437):
 r=subprocess.run(['ss','-ltn','sport','=',':'+str(port)],capture_output=True,text=True,check=True);assert len(r.stdout.strip().splitlines())<=1,'Recipe port occupied'
outer=BASE.parent;outer.mkdir(exist_ok=True);os.chown(outer,0,10001);outer.chmod(0o710);BASE.mkdir(mode=0o751);BASE.chmod(0o751)
for path,uid,gid,mode in [(CONTROL,10001,10001,0o700),(BASE/'spaces',0,10001,0o751),(CONTROL/'transport',10001,10001,0o750),(BASE/'units',0,0,0o700),(BASE/'caddy',0,0,0o700)]:path.mkdir(parents=True,exist_ok=True);os.chown(path,uid,gid);path.chmod(mode)
policy=BASE/'approved-image.json';policy.write_text(json.dumps({'sha':SHA,'image':IMAGE}));policy.chmod(0o600)
os.environ.update(TALEVYR_BETA_ROOT=str(CONTROL),TALEVYR_BETA_SPACES=str(BASE/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(CONTROL/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(policy),TALEVYR_APP_SHA=SHA,TALEVYR_BETA_URL='https://localhost:18437',DB_PATH=str(CONTROL/'unused.sqlite'),TALEVYR_REGIE_DB=str(CONTROL/'unused-regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(CONTROL/'unused-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
assert s.ROOT==CONTROL and s.SPACES_ROOT==BASE/'spaces'
s.init();pw=secrets.token_urlsafe(24);s.reserve_quentin(CONTROL/'synthetic-admin-activation')
# This is an isolated synthetic administrator, never the personal live account.
activation=(CONTROL/'synthetic-admin-activation').read_text()
with s.db() as c:
 c.execute('BEGIN IMMEDIATE');record=s.consume(c,activation,'activation');c.execute("UPDATE users SET pwh=?,status='active',synthetic=1 WHERE id=?",(s.password(pw),record['target']))
accounts=CONTROL/'qa-accounts.json';accounts.write_text(json.dumps({'admin':{'name':'quentin','password':pw}}));accounts.chmod(0o600)
for p in CONTROL.rglob('*'):
 if p.is_file():os.chown(p,10001,10001)
ops=Path('/opt/talevyr-operations/lot16-qa');ops.mkdir(parents=True,exist_ok=True);ops.chmod(0o755);wrapper=ops/'lot16_supplier.py';assert not wrapper.exists();shutil.copy2(Path(__file__).with_name('lot16_provider_fixture.py'),wrapper);wrapper.chmod(0o644)
environment='\n'.join('Environment='+k+'='+os.environ[k] for k in ('TALEVYR_APP_SHA','TALEVYR_BETA_ROOT','TALEVYR_BETA_SPACES','TALEVYR_BETA_TRANSPORT_ROOT','TALEVYR_BETA_IMAGE_POLICY','TALEVYR_BETA_URL'))+'\nEnvironment=TALEVYR_LOT16_SIMULATION=1'
common='[Unit]\nDescription=Isolated Talevyr Lot16 qualification\n[Service]\nUser=talevyr-beta\nGroup=talevyr-beta-runtime\nSupplementaryGroups=talevyr-beta\nWorkingDirectory='+str(SOURCE)+'\n'+environment+'\nUMask=0007\nNoNewPrivileges=yes\n'
commands={'provider':'/opt/talevyr-beta-env/bin/python -m uvicorn lot16_supplier:app --app-dir '+str(ops)+' --uds '+str(CONTROL/'transport/provider.sock')+' --workers 1 --no-access-log --no-proxy-headers','portal':'/opt/talevyr-beta-env/bin/python -m uvicorn beta.app:app --host 127.0.0.1 --port 18137 --workers 1 --no-access-log --no-proxy-headers','contributions':'/opt/talevyr-beta-env/bin/python -m beta.contribution_worker'}
units=[]
for role,command in commands.items():
 name='talevyr-lot16-'+role+'-test.service';path=Path('/etc/systemd/system')/name;assert not path.exists();text=common+'ExecStart='+command+'\n';path.write_text(text);(BASE/'units'/name).write_text(text);units.append(name)
cert=BASE/'caddy/cert.pem';key=BASE/'caddy/key.pem'
subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],check=True,capture_output=True)
key.chmod(0o600)
caddy=BASE/'caddy/Caddyfile';caddy.write_text('{\n admin off\n auto_https off\n}\nhttps://localhost:18437 {\n bind 127.0.0.1\n tls '+str(cert)+' '+str(key)+'\n reverse_proxy 127.0.0.1:18137\n}\n')
subprocess.run(['caddy','validate','--config',str(caddy),'--adapter','caddyfile'],check=True,capture_output=True,env={**os.environ,'XDG_DATA_HOME':str(BASE/'caddy/data'),'XDG_CONFIG_HOME':str(BASE/'caddy/config')})
name='talevyr-lot16-caddy-test.service';path=Path('/etc/systemd/system')/name;assert not path.exists();text='[Unit]\nDescription=Isolated Lot16 loopback HTTPS fixture\n[Service]\nWorkingDirectory='+str(BASE/'caddy')+'\nEnvironment=XDG_DATA_HOME='+str(BASE/'caddy/data')+'\nEnvironment=XDG_CONFIG_HOME='+str(BASE/'caddy/config')+'\nExecStart=/usr/bin/caddy run --config '+str(caddy)+' --adapter caddyfile\nNoNewPrivileges=yes\nUMask=0077\n';path.write_text(text);(BASE/'units'/name).write_text(text);units.append(name)
subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','start',*units],check=True)
proof={'sha':SHA,'image':IMAGE,'source':str(SOURCE),'stage':str(BASE),'units':units,'ports':{'backend':18137,'localHttps':18437},'supplierWrapperSha256':hashlib.sha256(wrapper.read_bytes()).hexdigest(),'realProviderAttempts':0,'syntheticAdminOnly':True,'liveModified':False}
(CONTROL/'setup-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
