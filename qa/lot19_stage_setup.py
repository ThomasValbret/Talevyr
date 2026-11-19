"""Create ONLY the new lot19 isolated stage after a frozen release SHA.
Usage: python qa/lot19_stage_setup.py SHA sha256:IMAGE --start-after-qualified-freeze
Does not touch live beta spaces, historical campaigns or personal activations.
"""
import json,os,re,secrets,socket,subprocess,sys,time
from pathlib import Path
assert os.geteuid()==0;os.umask(0o077)
assert len(sys.argv)==4 and sys.argv[3]=='--start-after-qualified-freeze'
SHA,IMAGE=sys.argv[1:3]
assert re.fullmatch('[0-9a-f]{40}',SHA) and re.fullmatch('sha256:[0-9a-f]{64}',IMAGE)
SOURCE=Path('/opt/talevyr-beta-releases')/SHA
assert (SOURCE/'.release-sha').read_text().strip()==SHA
assert (SOURCE/'qa/lot19_provider_fixture.py').is_file()
BASE=Path('/var/lib/talevyr-lot19/stage');CONTROL=BASE/'control'
assert not BASE.exists(),'Existing stage preserved; no overwrite'
assert subprocess.check_output(['docker','image','inspect',IMAGE,'--format','{{.Id}}'],text=True).strip()==IMAGE
for port in (18143,18443):
    with socket.socket() as sock:sock.bind(('127.0.0.1',port))
for role in ('provider','portal','contributions','caddy'):
    assert not (Path('/etc/systemd/system')/('talevyr-lot19-'+role+'-test.service')).exists()
outer=BASE.parent;outer.mkdir(exist_ok=True);os.chown(outer,0,10001);outer.chmod(0o710)
BASE.mkdir(mode=0o751);BASE.chmod(0o751)
for path,uid,gid,mode in [(CONTROL,10001,10001,0o700),(BASE/'spaces',0,10001,0o751),(CONTROL/'transport',10001,10001,0o750),(BASE/'units',0,0,0o700),(BASE/'caddy',0,0,0o700),(BASE/'artifacts',0,0,0o700)]:
    path.mkdir(parents=True,exist_ok=True);os.chown(path,uid,gid);path.chmod(mode)
policy=BASE/'approved-image.json';policy.write_text(json.dumps({'sha':SHA,'image':IMAGE}));policy.chmod(0o600)
env={'TALEVYR_BETA_ROOT':str(CONTROL),'TALEVYR_BETA_SPACES':str(BASE/'spaces'),'TALEVYR_BETA_TRANSPORT_ROOT':str(CONTROL/'transport'),'TALEVYR_BETA_IMAGE_POLICY':str(policy),'TALEVYR_APP_SHA':SHA,'TALEVYR_BETA_URL':'https://localhost:18443','DB_PATH':str(CONTROL/'unused.sqlite'),'TALEVYR_REGIE_DB':str(CONTROL/'unused-regie.sqlite'),'TALEVYR_CREDENTIALS_FILE':str(CONTROL/'no-real-credentials.json'),'TALEVYR_SERVER_PROFILE':'rpg','TALEVYR_INFERENCE_PAUSED':'1','TALEVYR_LOT14_SIMULATION':'1'}
os.environ.update(env)
for key in ('OPENAI_API_KEY','ANTHROPIC_API_KEY','TALEVYR_PROVIDER_SOCKET'):os.environ.pop(key,None)
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
assert s.ROOT==CONTROL and s.SPACES_ROOT==BASE/'spaces'
s.init();pw_admin=secrets.token_urlsafe(24);pw_player=secrets.token_urlsafe(24)
s.reserve_quentin(CONTROL/'synthetic-admin-activation')
activation=(CONTROL/'synthetic-admin-activation').read_text()
with s.db() as c:
    c.execute('BEGIN IMMEDIATE');record=s.consume(c,activation,'activation')
    admin_id=record['target']
    c.execute("UPDATE users SET pwh=?,status='active',synthetic=1,level='manager' WHERE id=?",(s.password(pw_admin),admin_id))
    player_id=s.uid()
    c.execute("INSERT INTO users(id,name,pwh,status,level,synthetic) VALUES (?,?,?,'active','player',1)",(player_id,'lot19_player',s.password(pw_player)))
    s.event(c,'local-admin','lot19_synthetic_accounts')
accounts=CONTROL/'qa-accounts.json'
accounts.write_text(json.dumps({'admin':{'id':admin_id,'name':'quentin','password':pw_admin},'player':{'id':player_id,'name':'lot19_player','password':pw_player}}))
accounts.chmod(0o600)
for p in CONTROL.rglob('*'):
    if p.is_file():os.chown(p,10001,10001)
lines='\n'.join('Environment='+key+'='+env[key] for key in ('TALEVYR_APP_SHA','TALEVYR_BETA_ROOT','TALEVYR_BETA_SPACES','TALEVYR_BETA_TRANSPORT_ROOT','TALEVYR_BETA_IMAGE_POLICY','TALEVYR_BETA_URL','TALEVYR_LOT14_SIMULATION'))
common='[Unit]\nDescription=Isolated Talevyr lot19 qualification\n[Service]\nUser=talevyr-beta\nGroup=talevyr-beta-runtime\nSupplementaryGroups=talevyr-beta\nWorkingDirectory='+str(SOURCE)+'\n'+lines+'\nUMask=0007\nNoNewPrivileges=yes\n'
commands={
    'provider':'/opt/talevyr-beta-env/bin/python -m uvicorn qa.lot19_provider_fixture:app --uds '+str(CONTROL/'transport/provider.sock')+' --workers 1 --no-access-log --no-proxy-headers',
    'portal':'/opt/talevyr-beta-env/bin/python -m uvicorn beta.app:app --host 127.0.0.1 --port 18143 --workers 1 --no-access-log --no-proxy-headers',
    'contributions':'/opt/talevyr-beta-env/bin/python -m beta.contribution_worker',
}
units=[]
for role,command in commands.items():
    name='talevyr-lot19-'+role+'-test.service';text=common
    if role=='provider':text+='Environment=TALEVYR_LOT19_SIMULATION=1\nRestrictAddressFamilies=AF_UNIX\nIPAddressDeny=any\n'
    text+='ExecStart='+command+'\n'
    (Path('/etc/systemd/system')/name).write_text(text);(BASE/'units'/name).write_text(text);units.append(name)
cert=BASE/'caddy/cert.pem';key=BASE/'caddy/key.pem'
subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],check=True,capture_output=True);key.chmod(0o600)
caddy=BASE/'caddy/Caddyfile'
caddy.write_text('{\n admin off\n auto_https off\n}\nhttps://localhost:18443 {\n bind 127.0.0.1\n tls '+str(cert)+' '+str(key)+'\n reverse_proxy 127.0.0.1:18143\n}\n')
subprocess.run(['caddy','validate','--config',str(caddy),'--adapter','caddyfile'],check=True,capture_output=True,env={**os.environ,'XDG_DATA_HOME':str(BASE/'caddy/data'),'XDG_CONFIG_HOME':str(BASE/'caddy/config')})
name='talevyr-lot19-caddy-test.service'
text='[Unit]\nDescription=Isolated lot19 loopback HTTPS\n[Service]\nWorkingDirectory='+str(BASE/'caddy')+'\nEnvironment=XDG_DATA_HOME='+str(BASE/'caddy/data')+'\nEnvironment=XDG_CONFIG_HOME='+str(BASE/'caddy/config')+'\nExecStart=/usr/bin/caddy run --config '+str(caddy)+' --adapter caddyfile\nNoNewPrivileges=yes\nUMask=0077\n'
(Path('/etc/systemd/system')/name).write_text(text);(BASE/'units'/name).write_text(text);units.append(name)
subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','start',*units],check=True)
import httpx
deadline=time.monotonic()+40
while True:
    try:
        response=httpx.get('https://localhost:18443/healthz',verify=False,trust_env=False,timeout=1)
        if response.status_code==200 and response.json().get('sha')==SHA and (CONTROL/'transport/provider.sock').exists():break
    except (httpx.HTTPError,ValueError):pass
    assert time.monotonic()<deadline,'Lot19 isolated stage not ready'
    time.sleep(.2)
proof={'sha':SHA,'image':IMAGE,'source':str(SOURCE),'stage':str(BASE),'units':units,'ports':{'backend':18143,'httpsLoopback':18443},'realProviderAttempts':0,'supplier':'simulated AF_UNIX only','syntheticAdminOnly':True,'liveBetaUntouched':True}
(CONTROL/'setup-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
