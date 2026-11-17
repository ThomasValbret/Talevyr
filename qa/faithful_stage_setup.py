"""Create ONLY the new faithful-intentions stage, after a qualified frozen SHA.
Usage: python qa/faithful_stage_setup.py SHA sha256:IMAGE --start-after-qualified-freeze
Does not read a personal activation, historical key, live DB or live unit.
"""
import hashlib,json,os,re,secrets,socket,subprocess,sys,time,shutil
from pathlib import Path
assert os.geteuid()==0;os.umask(0o077)
assert len(sys.argv)==4 and sys.argv[3]=='--start-after-qualified-freeze'
SHA,IMAGE=sys.argv[1:3]
assert re.fullmatch('[0-9a-f]{40}',SHA)and re.fullmatch('sha256:[0-9a-f]{64}',IMAGE)
SOURCE=Path('/opt/talevyr-beta-releases')/SHA
assert (SOURCE/'.release-sha').read_text().strip()==SHA
WRAPPER_SOURCE=Path(__file__).resolve().with_name('faithful_provider_fixture.py')
assert WRAPPER_SOURCE.is_file() and not WRAPPER_SOURCE.is_symlink()
BASE=Path('/var/lib/talevyr-faithful-intentions/stage');CONTROL=BASE/'control'
assert not BASE.exists(),'Existing stage preserved; no overwrite, reseeding or implicit reset'
assert subprocess.check_output(['docker','image','inspect',IMAGE,'--format','{{.Id}}'],text=True).strip()==IMAGE
for port in (18141,18441):
    with socket.socket()as sock:sock.bind(('127.0.0.1',port))
for role in ('provider','portal','contributions','caddy'):
    assert not (Path('/etc/systemd/system')/('talevyr-faithful-'+role+'-test.service')).exists(),'Existing unit preserved'
outer=BASE.parent;outer.mkdir(exist_ok=True);os.chown(outer,0,10001);outer.chmod(0o710)
BASE.mkdir(mode=0o751);BASE.chmod(0o751)
for path,uid,gid,mode in [(CONTROL,10001,10001,0o700),(BASE/'spaces',0,10001,0o751),(CONTROL/'transport',10001,10001,0o750),(BASE/'units',0,0,0o700),(BASE/'caddy',0,0,0o700)]:
    path.mkdir(parents=True,exist_ok=True);os.chown(path,uid,gid);path.chmod(mode)
policy=BASE/'approved-image.json';policy.write_text(json.dumps({'sha':SHA,'image':IMAGE}));policy.chmod(0o600)
# The QA provider wrapper is an independently pinned artifact, including when
# serving an unchanged historical application that predates this harness.
tools=BASE/'tools';tools.mkdir(mode=0o755);tools.chmod(0o755);wrapper=tools/'faithful_provider_fixture.py';shutil.copyfile(WRAPPER_SOURCE,wrapper);wrapper.chmod(0o644)
wrapper_proof={'sourceRepositoryFile':str(WRAPPER_SOURCE),'frozenPath':str(wrapper),'sha256':hashlib.sha256(wrapper.read_bytes()).hexdigest(),'applicationSha':SHA,'scope':'Only provider_transport.send_once is doubled; beta application imports from the pinned release'}
(BASE/'provider-wrapper.json').write_text(json.dumps(wrapper_proof,indent=2))
env={'TALEVYR_BETA_ROOT':str(CONTROL),'TALEVYR_BETA_SPACES':str(BASE/'spaces'),'TALEVYR_BETA_TRANSPORT_ROOT':str(CONTROL/'transport'),'TALEVYR_BETA_IMAGE_POLICY':str(policy),'TALEVYR_APP_SHA':SHA,'TALEVYR_BETA_URL':'https://localhost:18441','DB_PATH':str(CONTROL/'unused.sqlite'),'TALEVYR_REGIE_DB':str(CONTROL/'unused-regie.sqlite'),'TALEVYR_CREDENTIALS_FILE':str(CONTROL/'no-real-credentials.json'),'TALEVYR_SERVER_PROFILE':'rpg','TALEVYR_INFERENCE_PAUSED':'1','PYTHONDONTWRITEBYTECODE':'1'}
os.environ.update(env)
for key in ('OPENAI_API_KEY','ANTHROPIC_API_KEY','TALEVYR_PROVIDER_SOCKET'):os.environ.pop(key,None)
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
assert s.ROOT==CONTROL and s.SPACES_ROOT==BASE/'spaces'
s.init();pw=secrets.token_urlsafe(24);s.reserve_quentin(CONTROL/'synthetic-admin-activation')
# A new isolated synthetic administrator. This is never the personal account.
activation=(CONTROL/'synthetic-admin-activation').read_text()
with s.db()as c:
    c.execute('BEGIN IMMEDIATE');record=s.consume(c,activation,'activation');c.execute("UPDATE users SET pwh=?,status='active',synthetic=1 WHERE id=?",(s.password(pw),record['target']))
accounts=CONTROL/'qa-accounts.json';accounts.write_text(json.dumps({'admin':{'id':record['target'],'name':'quentin','password':pw}}));accounts.chmod(0o600)
for p in CONTROL.rglob('*'):
    if p.is_file():os.chown(p,10001,10001)
lines='\n'.join('Environment='+key+'='+env[key]for key in env)
common='[Unit]\nDescription=Isolated Talevyr faithful-intentions qualification\n[Service]\nUser=talevyr-beta\nGroup=talevyr-beta-runtime\nSupplementaryGroups=talevyr-beta\nWorkingDirectory='+str(SOURCE)+'\n'+lines+'\nUMask=0007\nNoNewPrivileges=yes\n'
commands={'provider':'/opt/talevyr-beta-env/bin/python -m uvicorn faithful_provider_fixture:app --app-dir '+str(tools)+' --uds '+str(CONTROL/'transport/provider.sock')+' --workers 1 --no-access-log --no-proxy-headers','portal':'/opt/talevyr-beta-env/bin/python -m uvicorn beta.app:app --host 127.0.0.1 --port 18141 --workers 1 --no-access-log --no-proxy-headers','contributions':'/opt/talevyr-beta-env/bin/python -m beta.contribution_worker'}
units=[]
for role,command in commands.items():
    name='talevyr-faithful-'+role+'-test.service';text=common
    if role=='provider':text+='Environment=TALEVYR_FAITHFUL_SIMULATION=1\nRestrictAddressFamilies=AF_UNIX\nIPAddressDeny=any\n'
    text+='ExecStart='+command+'\n';(Path('/etc/systemd/system')/name).write_text(text);(BASE/'units'/name).write_text(text);units.append(name)
cert=BASE/'caddy/cert.pem';key=BASE/'caddy/key.pem'
subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],check=True,capture_output=True);key.chmod(0o600)
caddy=BASE/'caddy/Caddyfile';caddy.write_text('{\n admin off\n auto_https off\n}\nhttps://localhost:18441 {\n bind 127.0.0.1\n tls '+str(cert)+' '+str(key)+'\n reverse_proxy 127.0.0.1:18141\n}\n')
subprocess.run(['caddy','validate','--config',str(caddy),'--adapter','caddyfile'],check=True,capture_output=True,env={**os.environ,'XDG_DATA_HOME':str(BASE/'caddy/data'),'XDG_CONFIG_HOME':str(BASE/'caddy/config')})
name='talevyr-faithful-caddy-test.service';text='[Unit]\nDescription=Isolated faithful-intentions loopback HTTPS\n[Service]\nWorkingDirectory='+str(BASE/'caddy')+'\nEnvironment=XDG_DATA_HOME='+str(BASE/'caddy/data')+'\nEnvironment=XDG_CONFIG_HOME='+str(BASE/'caddy/config')+'\nExecStart=/usr/bin/caddy run --config '+str(caddy)+' --adapter caddyfile\nNoNewPrivileges=yes\nUMask=0077\n'
(Path('/etc/systemd/system')/name).write_text(text);(BASE/'units'/name).write_text(text);units.append(name)
subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','start',*units],check=True)
# A started unit is not yet an accepting ASGI server; wait on this own stage only.
import httpx
deadline=time.monotonic()+30
while True:
    try:
        response=httpx.get('https://localhost:18441/healthz',verify=False,trust_env=False,timeout=1)
        if response.status_code==200 and response.json().get('sha')==SHA and (CONTROL/'transport/provider.sock').exists():break
    except (httpx.HTTPError,ValueError):pass
    assert time.monotonic()<deadline,'Own isolated stage not ready; preserve launch files for diagnosis'
    time.sleep(.2)

proof={'sha':SHA,'image':IMAGE,'source':str(SOURCE),'stage':str(BASE),'units':units,'ports':{'backend':18141,'httpsLoopback':18441},'realProviderAttempts':0,'supplier':'Only explicit protected response replay; provider unit has AF_UNIX only','syntheticAdminOnly':True,'providerWrapper':wrapper_proof,'historicalOrBetaModified':False}
(CONTROL/'setup-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
