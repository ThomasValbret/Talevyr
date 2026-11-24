"""Baseline authenticated control-plane reproduction. Engine RPC is a barrier fixture.
No engine behavior is qualified here: Bob is rejected before that RPC is reached.
python qa/lot16_baseline.py /var/lib/talevyr-lot16/BASELINE-FRESH
"""
import os,sys,json,time,threading,concurrent.futures,hashlib
from pathlib import Path
RUN=Path(sys.argv[1]).resolve();SAFE=Path('/var/lib/talevyr-lot16');assert RUN.is_relative_to(SAFE) and RUN!=SAFE and not RUN.exists();RUN.mkdir(mode=0o700,parents=True)
SOURCE=SAFE/'baseline-source';assert (SOURCE/'beta/operations.py').exists()
os.environ.update(TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'transport'),TALEVYR_BETA_URL='https://testserver',TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_REGIE_DB=str(RUN/'regie.sqlite'),DB_PATH=str(RUN/'game.sqlite'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1',TALEVYR_APP_SHA='8d5dcb7f92f28285fbb6e1fa33e6791dc1722a62')
sys.dont_write_bytecode=True;sys.path.insert(0,str(SOURCE))
from beta import store as s
from beta import app as api
from fastapi.testclient import TestClient
import httpx
assert s.ROOT==RUN/'control' and s.SPACES_ROOT==RUN/'spaces'
assert Path(api.__file__).resolve().is_relative_to(SOURCE)
URL='https://testserver';H={'Origin':URL};PW='Synthetic-only-passphrase16!';admin=TestClient(api.app,base_url=URL)
s.reserve_quentin(RUN/'synthetic-owner-activation')
assert admin.post('/api/beta/activate',json={'code':(RUN/'synthetic-owner-activation').read_text(),'password':PW},headers=H).status_code==200
r=admin.post('/api/beta/login',json={'name':'quentin','password':PW},headers=H);assert r.status_code==200;AH={**H,'X-Beta-CSRF':r.json()['csrf']}
users={}
for name in ('Alice16','Bob16'):
 u=s.register(name,PW);assert admin.patch('/api/beta/admin/users/'+u['id'],json={'status':'active','level':'manager'},headers=AH).status_code==200
 c=TestClient(api.app,base_url=URL);r=c.post('/api/beta/login',json={'name':name,'password':PW},headers=H);assert r.status_code==200
 users[name]={'id':u['id'],'client':c,'headers':{**H,'X-Beta-CSRF':r.json()['csrf']}}
a,b=users['Alice16'],users['Bob16'];space,party,space_b,party_b=[s.uid() for _ in range(4)]
with s.db() as c:
 for sp,pa,owner,native in [(space,party,a['id'],'native-a'),(space_b,party_b,b['id'],'native-b')]:
  c.execute("INSERT INTO spaces(id,owner,name,status,synthetic) VALUES (?,?,?,'ready',1)",(sp,owner,'SIMULATION16'))
  c.execute("INSERT INTO memberships VALUES (?,?,'owner',1)",(sp,owner))
  c.execute('INSERT INTO parties VALUES (?,?,?,?,?,?,?,?,?)',(pa,sp,'SIMULATION16',native,'synthetic-op','synthetic-join','playable',owner,'fixture-'+pa))
 c.execute("INSERT INTO memberships VALUES (?,?,'player',1)",(space,b['id']))
 for pa,uid,actor in [(party,a['id'],'alice'),(party,b['id'],'bob'),(party_b,b['id'],'bob-b')]:c.execute('INSERT INTO participants(party,user,seat,actor,cap) VALUES (?,?,?,?,?)',(pa,uid,'seat-'+actor,actor,'synthetic-cap-'+actor))
entered=threading.Event();release=threading.Event();calls=[];canonical={'a':[],'b':[]}
def rpc(sp,path,method='GET',body=None,headers=None,context=None):
 if path.endswith('/action'):
  calls.append({'space':sp,'actor':body.get('actorId'),'command':(headers or {}).get('X-Command-Id')})
  if body['actorId']=='alice':entered.set();assert release.wait(10),'barrier not released'
  canonical['a' if sp==space else 'b'].append(body['text'])
 return httpx.Response(200,json={'authority':{'revision':1},'state':{'lobby':{'phase':'in_play'},'history':[]},'view':{}})
api.backend=rpc
def command(who,sp,pa,native,actor,text,key):return who['client'].post('/api/beta/spaces/'+sp+'/parties/'+pa+'/engine/api/play/sessions/'+native+'/action',json={'actorId':actor,'text':text},headers={**who['headers'],'X-Command-Id':key,'X-Expected-Revision':'1'})
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 f=pool.submit(command,a,space,party,'native-a','alice','ALICE16 traitement suspendu','baseline-alice16')
 assert entered.wait(4)
 start=time.monotonic();bob=command(b,space,party,'native-a','bob','BOB16 texte reçu attendu','baseline-bob16');bob_seconds=time.monotonic()-start
 with s.db() as c:
  operations=[dict(x) for x in c.execute('SELECT command,kind,user,native,status,payload FROM party_operations')]
  bob_persisted=bool(c.execute('SELECT 1 FROM party_operations WHERE command=?',('baseline-bob16',)).fetchone())
 start=time.monotonic();nav=b['client'].get('/api/beta/me');nav_seconds=time.monotonic()-start
 start=time.monotonic();other=command(b,space_b,party_b,'native-b','bob-b','B16 indépendante','baseline-other16');other_seconds=time.monotonic()-start
 during=json.loads(json.dumps(canonical));release.set();alice=f.result(timeout=5)
assert bob.status_code==409 and not bob_persisted and 'BOB16 texte reçu attendu' not in json.dumps(canonical)
assert nav.status_code==200 and other.status_code==200 and alice.status_code==200
proof={'base':'8d5dcb7f92f28285fbb6e1fa33e6791dc1722a62','moduleOrigins':{'beta.app':api.__file__,'beta.store':s.__file__},'moduleHashes':{str(p.relative_to(SOURCE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [SOURCE/'beta/app.py',SOURCE/'beta/operations.py']},'qualification':'Real portal accounts/sessions/authority/SQLite; explicitly simulated engine RPC barrier. Rejection precedes engine dispatch; no native engine or provider behavior claimed.','scenario':'Alice blocked inside RPC; Bob posts before release.','aliceStatus':alice.status_code,'bobStatus':bob.status_code,'bobDetail':bob.json(),'bobText':'BOB16 texte reçu attendu','bobOperationPersisted':bob_persisted,'operationRowsDuringBarrier':operations,'engineCalls':calls,'canonicalFixtureDuringBarrier':during,'canonicalFixtureAfter':canonical,'bobAckSeconds':round(bob_seconds,6),'navigationStatus':nav.status_code,'navigationSeconds':round(nav_seconds,6),'otherPartyStatus':other.status_code,'otherPartySeconds':round(other_seconds,6),'realProviderAttempts':0}
(RUN/'result.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps({k:proof[k] for k in ('base','bobStatus','bobOperationPersisted','bobAckSeconds','navigationStatus','otherPartyStatus','realProviderAttempts')}))
