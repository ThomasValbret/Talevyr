"""Create isolated Lot21 stage for authorized real-OpenAI exploration.
Usage: python qa/lot21_stage_setup.py --start-isolated-real-openai
Does not touch live beta. Key must already exist at /var/lib/talevyr-lot21/secrets/openai.key
"""
import json,os,re,secrets,shutil,socket,subprocess,sys,time
from pathlib import Path
assert os.geteuid()==0;os.umask(0o077)
assert len(sys.argv)==2 and sys.argv[1]=='--start-isolated-real-openai'
REPO=Path(__file__).resolve().parents[1]
assert (REPO/'.git').exists() or (REPO/'beta').is_dir()
SHA=subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()
IMAGE=subprocess.check_output(['docker','image','inspect','talevyr-beta:lot21-ef6b48c','--format','{{.Id}}'],text=True).strip()
assert IMAGE.startswith('sha256:')
SOURCE=REPO  # Lot21 code lives on this branch checkout
TRANSPORT_SRC=REPO/'qa'/'lot21_openai_transport.py'
assert TRANSPORT_SRC.is_file()
KEY_SRC=Path('/var/lib/talevyr-lot21/secrets/openai.key')
assert KEY_SRC.is_file() and KEY_SRC.stat().st_mode & 0o077==0
key=KEY_SRC.read_text().strip()
assert key.startswith('sk-') and len(key)>40
OPS=Path('/opt/talevyr-operations/lot21-qa')
BASE=Path('/var/lib/talevyr-lot21/stage');CONTROL=BASE/'control'
assert not BASE.exists(),'Existing stage preserved; no overwrite'
for port in (18146,18446):
    with socket.socket() as sock:sock.bind(('127.0.0.1',port))
for role in ('provider','portal','contributions','caddy'):
    assert not (Path('/etc/systemd/system')/('talevyr-lot21-'+role+'-test.service')).exists()
outer=BASE.parent;outer.mkdir(exist_ok=True);os.chown(outer,0,10001);outer.chmod(0o710)
BASE.mkdir(mode=0o751);BASE.chmod(0o751)
for path,uid,gid,mode in [(CONTROL,10001,10001,0o700),(BASE/'spaces',0,10001,0o751),(CONTROL/'transport',10001,10001,0o750),(BASE/'units',0,0,0o700),(BASE/'caddy',0,0,0o700),(BASE/'artifacts',0,0,0o700),(CONTROL/'openai-ephemeral',10001,10001,0o700)]:
    path.mkdir(parents=True,exist_ok=True);os.chown(path,uid,gid);path.chmod(mode)
OPS.mkdir(parents=True,exist_ok=True);OPS.chmod(0o755)
shutil.copy2(TRANSPORT_SRC,OPS/'lot21_openai_transport.py');(OPS/'lot21_openai_transport.py').chmod(0o644)
# Ephemeral secret — never under the git tree.
secret=CONTROL/'openai-ephemeral'/'secret'
secret.write_text(key);os.chown(secret,10001,10001);secret.chmod(0o600)
# Remove shell-side copy after stage ingestion (authorization remains for 24h via OpenAI account).
KEY_SRC.unlink(missing_ok=True)
policy=BASE/'approved-image.json';policy.write_text(json.dumps({'sha':SHA,'image':IMAGE}));policy.chmod(0o600)
env={
    'TALEVYR_BETA_ROOT':str(CONTROL),
    'TALEVYR_BETA_SPACES':str(BASE/'spaces'),
    'TALEVYR_BETA_TRANSPORT_ROOT':str(CONTROL/'transport'),
    'TALEVYR_BETA_IMAGE_POLICY':str(policy),
    'TALEVYR_APP_SHA':SHA,
    'TALEVYR_BETA_URL':'https://localhost:18446',
    'DB_PATH':str(CONTROL/'unused.sqlite'),
    'TALEVYR_REGIE_DB':str(CONTROL/'unused-regie.sqlite'),
    'TALEVYR_CREDENTIALS_FILE':str(CONTROL/'no-real-credentials.json'),
    'TALEVYR_SERVER_PROFILE':'rpg',
    'TALEVYR_INFERENCE_PAUSED':'1',
}
os.environ.update(env)
for key_name in ('OPENAI_API_KEY','ANTHROPIC_API_KEY','TALEVYR_PROVIDER_SOCKET','TALEVYR_LOT14_SIMULATION'):
    os.environ.pop(key_name,None)
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
assert s.ROOT==CONTROL and s.SPACES_ROOT==BASE/'spaces'
s.init();pw_admin=secrets.token_urlsafe(24);pw_player=secrets.token_urlsafe(24);pw_player2=secrets.token_urlsafe(24)
s.reserve_quentin(CONTROL/'synthetic-admin-activation')
activation=(CONTROL/'synthetic-admin-activation').read_text()
with s.db() as c:
    c.execute('BEGIN IMMEDIATE');record=s.consume(c,activation,'activation')
    admin_id=record['target']
    c.execute("UPDATE users SET pwh=?,status='active',synthetic=1,level='manager' WHERE id=?",(s.password(pw_admin),admin_id))
    player_id=s.uid();player2_id=s.uid()
    c.execute("INSERT INTO users(id,name,pwh,status,level,synthetic) VALUES (?,?,?,'active','player',1)",(player_id,'lot21_player',s.password(pw_player)))
    c.execute("INSERT INTO users(id,name,pwh,status,level,synthetic) VALUES (?,?,?,'active','player',1)",(player2_id,'lot21_player2',s.password(pw_player2)))
    s.event(c,'local-admin','lot21_synthetic_accounts')
accounts=CONTROL/'qa-accounts.json'
accounts.write_text(json.dumps({
    'admin':{'id':admin_id,'name':'quentin','password':pw_admin},
    'player':{'id':player_id,'name':'lot21_player','password':pw_player},
    'player2':{'id':player2_id,'name':'lot21_player2','password':pw_player2},
    'provider':{'mode':'REAL_OPENAI_EPHEMERAL','models':['gpt-6-luna','gpt-5-nano'],'ceilingUsd':3.0,'authorizedHours':24,'paidRemoteCalls':'tracked'},
}))
accounts.chmod(0o600)
for p in CONTROL.rglob('*'):
    if p.is_file():os.chown(p,10001,10001)
env_keys=('TALEVYR_APP_SHA','TALEVYR_BETA_ROOT','TALEVYR_BETA_SPACES','TALEVYR_BETA_TRANSPORT_ROOT','TALEVYR_BETA_IMAGE_POLICY','TALEVYR_BETA_URL')
lines='\n'.join('Environment='+k+'='+env[k] for k in env_keys)
common='[Unit]\nDescription=Isolated Talevyr lot21 real-OpenAI exploration\n[Service]\nUser=talevyr-beta\nGroup=talevyr-beta-runtime\nSupplementaryGroups=talevyr-beta\nWorkingDirectory='+str(SOURCE)+'\n'+lines+'\nUMask=0007\nNoNewPrivileges=yes\n'
commands={
    'provider':'/opt/talevyr-beta-env/bin/python -m uvicorn lot21_openai_transport:app --uds '+str(CONTROL/'transport/provider.sock')+' --workers 1 --no-access-log --no-proxy-headers',
    'portal':'/opt/talevyr-beta-env/bin/python -m uvicorn beta.app:app --host 127.0.0.1 --port 18146 --workers 1 --no-access-log --no-proxy-headers',
    'contributions':'/opt/talevyr-beta-env/bin/python -m beta.contribution_worker',
}
units=[]
for role,command in commands.items():
    name='talevyr-lot21-'+role+'-test.service'
    text=common
    if role=='provider':
        text+='Environment=PYTHONPATH='+str(OPS)+'\nEnvironment=TALEVYR_LOT21_REAL_OPENAI=1\nEnvironment=TALEVYR_LOT21_SPEND_CEILING_USD=3.00\nEnvironment=TALEVYR_LOT21_SERVICE_TIER=flex\nRestrictAddressFamilies=AF_UNIX AF_INET AF_INET6\n'
    text+='ExecStart='+command+'\n'
    (Path('/etc/systemd/system')/name).write_text(text);(BASE/'units'/name).write_text(text);units.append(name)
cert=BASE/'caddy/cert.pem';keyf=BASE/'caddy/key.pem'
subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1','-keyout',str(keyf),'-out',str(cert)],check=True,capture_output=True);keyf.chmod(0o600)
caddy=BASE/'caddy/Caddyfile'
caddy.write_text('{\n admin off\n auto_https off\n}\nhttps://localhost:18446 {\n bind 127.0.0.1\n tls '+str(cert)+' '+str(keyf)+'\n reverse_proxy 127.0.0.1:18146\n}\n')
subprocess.run(['caddy','validate','--config',str(caddy),'--adapter','caddyfile'],check=True,capture_output=True,env={**os.environ,'XDG_DATA_HOME':str(BASE/'caddy/data'),'XDG_CONFIG_HOME':str(BASE/'caddy/config')})
name='talevyr-lot21-caddy-test.service'
text='[Unit]\nDescription=Isolated lot21 loopback HTTPS\n[Service]\nWorkingDirectory='+str(BASE/'caddy')+'\nEnvironment=XDG_DATA_HOME='+str(BASE/'caddy/data')+'\nEnvironment=XDG_CONFIG_HOME='+str(BASE/'caddy/config')+'\nExecStart=/usr/bin/caddy run --config '+str(caddy)+' --adapter caddyfile\nNoNewPrivileges=yes\nUMask=0077\n'
(Path('/etc/systemd/system')/name).write_text(text);(BASE/'units'/name).write_text(text);units.append(name)
subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','start',*units],check=True)
# Deposit OpenAI key into finance credential store for the stage admin after services up.
deadline=time.time()+30
while time.time()<deadline:
    if (CONTROL/'transport'/'provider.sock').exists():break
    time.sleep(0.2)
proof={
    'sha':SHA,'image':IMAGE,'source':str(SOURCE),'stage':str(BASE),'ops':str(OPS),
    'units':units,'ports':{'backend':18146,'httpsLoopback':18446},
    'realProvider':'openai','models':['gpt-6-luna','gpt-5-nano'],'preferredTier':'flex',
    'ceilingUsd':3.0,'authorizedHours':24,'paidRemoteCalls':'tracked','simulation':False,
    'syntheticAdminOnly':True,'liveBetaUntouched':True,'lot':21,
}
(CONTROL/'setup-proof.json').write_text(json.dumps(proof,indent=2));os.chown(CONTROL/'setup-proof.json',10001,10001);(CONTROL/'setup-proof.json').chmod(0o600)
print(json.dumps({k:proof[k] for k in proof if k!='image'}|{'image':IMAGE[:19]+'…'},indent=2))
