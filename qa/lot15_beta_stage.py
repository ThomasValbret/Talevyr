"""Isolated HTTPS portal + real Docker engines, supplier-only simulation.
Root prepares frozen release, approved image, units and synthetic admin first.
Run with qualified test Python: python qa/lot15_beta_stage.py init|resume
Never reads personal activation or published data. Private receipt stays on VPS.
"""
import os,sys,json,secrets,subprocess,re,sqlite3,hashlib,time
from pathlib import Path
BASE=Path('/var/lib/talevyr-lot15/stage');CONTROL=BASE/'control';SHA='c40bf450f7c3197f3b793f8fe943d5d097c8b9b0';SOURCE=Path('/opt/talevyr-beta-releases')/SHA
os.environ.update(TALEVYR_BETA_ROOT=str(CONTROL),TALEVYR_BETA_SPACES=str(BASE/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(CONTROL/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(BASE/'approved-image.json'),TALEVYR_APP_SHA=SHA)
sys.path.insert(0,str(SOURCE))
import httpx
from beta import store as s
assert s.ROOT==CONTROL and s.SPACES_ROOT==BASE/'spaces'
URL='https://localhost:18436';credentials=json.loads((CONTROL/'qa-accounts.json').read_text());clients={};csrf={}
def login(who):
 c=httpx.Client(verify=False,base_url=URL,timeout=180);r=c.post('/api/beta/login',json={k:credentials[who][k] for k in ('name','password')},headers={'Origin':URL});assert r.status_code==200,('login',who,r.status_code);clients[who]=c;csrf[who]=r.json()['csrf']
def call(who,path,method='GET',body=None,headers=None):
 r=clients[who].request(method,'/api/beta'+path,json=body,headers={'Origin':URL,'X-Beta-CSRF':csrf[who],**(headers or {})});assert r.status_code==200,(path,r.status_code,r.text[:250]);return r.json()
def provision(space):
 p=subprocess.run([sys.executable,'-m','beta.controller',space],cwd=SOURCE,env=os.environ,capture_output=True,text=True);assert p.returncode==0,p.stderr[-300:]
def context(who,space,party):
 r=clients[who].get('/play',params={'space':space,'party':party});assert r.status_code==200,(who,r.status_code,r.text[:150]);return json.loads(re.search(r'const ctx=(\{.*?\});',r.text).group(1))
def private_rpc(ctx,path,body=None,method='POST',headers=None):
 token=(s.SPACES_ROOT/ctx['space']/'bridge').read_text().strip()
 with httpx.Client(transport=httpx.HTTPTransport(uds=str(s.SPACES_ROOT/ctx['space']/'run/engine.sock')),base_url='http://engine',timeout=120) as c:r=c.request(method,path,json=body,headers={'X-Beta-Bridge':token,**(headers or {})})
 assert r.status_code==200,(path,r.status_code,r.text[:300]);return r.json()
def op(ctx,suffix,body,key,method='POST'):
 with s.db() as c:p=dict(c.execute('SELECT * FROM parties WHERE id=?',(ctx['party'],)).fetchone())
 with sqlite3.connect(s.SPACES_ROOT/ctx['space']/'data/game.sqlite') as c:revision=c.execute('SELECT revision FROM sessions WHERE id=?',(ctx['native'],)).fetchone()[0]
 return private_rpc(ctx,'/api/play/sessions/'+ctx['native']+suffix,body,method,{'X-Table-Capability':p['op'],'X-Command-Id':key,'X-Expected-Revision':str(revision)})
def native_state(ctx):
 with sqlite3.connect(s.SPACES_ROOT/ctx['space']/'data/game.sqlite') as c:return json.loads(c.execute('SELECT workspace_state FROM sessions WHERE id=?',(ctx['native'],)).fetchone()[0])
def ledger():
 with sqlite3.connect(CONTROL/'finance.sqlite') as c:return list(c.execute('SELECT id,status,cost,bound FROM attempts ORDER BY id'))
login('admin');assert clients['admin'].get('/healthz').json()['sha']==SHA
phase=sys.argv[1]
if phase=='init':assert not (CONTROL/'browser-context.json').exists(),'Initial recipe already established; never reseed a played branch'
if phase=='resume':assert not (CONTROL/'lot15-stage-resume.json').exists(),'Resume already established; preserved receipt must not be replayed as a new test'
if phase=='init':
 for who,level in [('alice','manager'),('bob','player')]:
  if who in credentials:login(who);continue
  code=call('admin','/admin/invitations','POST',{'level':level})['code'];pw=secrets.token_urlsafe(24)
  r=clients['admin'].post('/api/beta/register',json={'name':'qa15_'+who,'password':pw,'invitation':code},headers={'Origin':URL});assert r.status_code==200,r.text[:100]
  credentials[who]={'id':r.json()['id'],'name':'qa15_'+who,'password':pw}
  with s.db() as c:c.execute('UPDATE users SET synthetic=1 WHERE id=?',(r.json()['id'],))
  login(who)
 (CONTROL/'qa-accounts.json').write_text(json.dumps(credentials));(CONTROL/'qa-accounts.json').chmod(0o600)
 space=call('alice','/spaces','POST',{'name':'SIMULATION Lot15 connaissances'})['id'];provision(space)
 party=call('alice','/spaces/'+space+'/parties','POST',{'name':'SIMULATION Lot15 registre','requestId':'lot15-main-party','humanPlayers':2,'settingGenre':'fantasy','gmMode':'ai_gm'})['id'];pb='/spaces/'+space+'/parties/'+party
 a=context('alice',space,party)
 code=call('alice',pb+'/invitations','POST',{})['code'];call('bob','/redeem','POST',{'code':code});b=context('bob',space,party)
 funding=call('alice',pb+'/financing');existing=next((g for g in call('alice','/finance')['grants'] if g['party']==party and g['state']=='active'),None)
 if existing:grant=existing
 else:
  connection=call('alice','/finance/connections','POST',{'space':space,'provider':'openai','alias':'SIMULATION fournisseur Lot15','secret':'SYNTHETIC-LOT15-'+secrets.token_urlsafe(24),'ceilingUsd':'1'})
  grant=call('alice',pb+'/financing','POST',{'credentialId':connection['id'],'requestId':'lot15-explicit-simulation-consent','roles':funding['catalog']['roles'],'models':['gpt-6-luna'],'modes':['flex'],'ceilingUsd':'0.50'})
 for role in grant['roles']:call('alice',pb+'/financing','PATCH',{'role':role,'grantId':grant['id'],'model':'gpt-6-luna','mode':'flex'})
 if call('alice',pb)['status']!='playable':
  for who,ctx in [('alice',a),('bob',b)]:
   e=pb+'/engine/api/play/sessions/'+ctx['native'];call(who,e+'/lobby/bio','POST',{'seatId':ctx['seat'],'bio':who.title()+' — BIOGRAPHIE CONFIRMÉE SYNTHÉTIQUE LOT15.'});call(who,e+'/lobby/ready','POST',{'seatId':ctx['seat'],'ready':True})
  for n in range(5):
   prep=call('alice',pb+'/prepare','POST',{},headers={'X-Command-Id':'lot15-preparation-recovery-'+str(n)})
   if prep.get('status')=='done':break
  assert prep.get('status')=='done',prep
  call('alice',pb+'/launch','POST',{},headers={'X-Command-Id':'lot15-launch-main'})
 else:prep={'status':'already_playable','providerResult':'previous successful stages preserved'}
 # Authored synthetic initial situation before its first contribution. This is
 # data setup, not a substitute for a game handler, validator or persistence.
 st=native_state(a);st['scene'].update(flowMode='free',clockTarget=5,progress=4,threat=0,status='active',objective='Confirmer la provenance du registre acquis',completionRequiredClue={'consequenceId':'register','actorId':a['actor']});st['tablePacing']={'autoEnabled':False};st['runtimeTurnState']['reactionWindow']={'open':False}
 for who,ctx in [('Alice',a),('Bob',b)]:
  actor=next(x for rows in st['actors'].values() if isinstance(rows,list) for x in rows if x['id']==ctx['actor']);actor['name']=who;actor['currentLocation']=st['scene']['location']
 with sqlite3.connect(s.SPACES_ROOT/space/'data/game.sqlite') as c:c.execute('UPDATE sessions SET workspace_state=? WHERE id=?',(json.dumps(st),a['native']))
 op(a,'/generation-cost',{'canonicalization':{'mode':'same_call_bounded','maxProposalsPerGmCall':1,'autoCommitGroundedShared':True}},'lot15-canonical-policy','PATCH')
 prose='Alice lit dans le registre que la garde a quitté le dépôt à 02 h 14.';proposal={'family':'clue','consequenceId':'register','summary':'La ligne du registre est observée.','evidence':prose,'data':{'label':'Ligne du registre','text':'V1_PUBLIC: la garde quitte le dépôt à 02 h 14.','informationKind':'observation'}}
 response=CONTROL/'supplier-response.txt';response.write_text(prose+'\n<canonical_consequences>'+json.dumps([proposal],ensure_ascii=False)+'</canonical_consequences>');os.chown(response,10001,10001);response.chmod(0o600)
 e=pb+'/engine/api/play/sessions/'+a['native'];v=call('alice',e+'/view');headers={'X-Command-Id':'lot15-acquire-supplier','X-Expected-Revision':str(v['authority']['revision'])};body={'actorId':a['actor'],'text':'Je lis le registre ouvert et note sa ligne horaire.'};call('alice',e+'/action','POST',body,headers=headers);cost=ledger();call('alice',e+'/action','POST',body,headers=headers);assert ledger()==cost
 assert 'consequence.clue.register' in native_state(a)['canonicalConsequenceLedger']['records']
 op(a,'/canonical-consequences',{'family':'clue','consequenceId':'register','actorId':b['actor'],'summary':'Bob examine une annotation privée.','visibility':'actors','visibleActorIds':[b['actor']],'data':{'label':'Annotation réservée','text':'V2_PRIVATE: le paraphe du témoin est falsifié.','informationKind':'observation'}},'lot15-private-v2')
 cfg={'url':URL,'space':space,'party':party,'native':a['native'],'alice':a,'bob':b,'accounts':credentials,'knownMarker':'V1_PUBLIC','privateMarker':'V2_PRIVATE','grant':grant['id']}
 (CONTROL/'browser-context.json').write_text(json.dumps(cfg));(CONTROL/'browser-context.json').chmod(0o600)
 proof={'phase':'initial','sha':SHA,'space':space,'party':party,'native':a['native'],'preparation':prep,'supplierClueCommitted':True,'acquisitionReplayNoSecondAttempt':True,'privateV2OperatorCommitted':True,'realDockerEngine':True,'realProviderAttempts':0,'simulatedAttempts':len(ledger())}
elif phase=='resume':
 cfg=json.loads((CONTROL/'browser-context.json').read_text());space=cfg['space'];party=cfg['party'];pb='/spaces/'+space+'/parties/'+party
 login('alice');login('bob');a=context('alice',space,party);before=native_state(a);counts=ledger();saved=call('alice',pb+'/save','POST',{'commandId':'lot15-after-share-save'})
 name='talevyr-beta-'+space;old_inspect=json.loads(subprocess.check_output(['docker','inspect',name],text=True))[0];subprocess.run(['docker','restart',name],check=True,capture_output=True)
 for _ in range(100):
  try:private_rpc(a,'/healthz',method='GET');context('alice',space,party);break
  except (AssertionError,httpx.HTTPError):time.sleep(.2)
 else:raise AssertionError('Restarted recipe engine unavailable')
 call('alice',pb+'/restore','POST',{'saveId':saved['id'],'commandId':'lot15-after-restart-restore'})
 fresh=context('alice',space,party);context('bob',space,party);after=native_state(fresh);assert fresh['native']!=a['native'];assert after['actorBeliefRuntime']==before['actorBeliefRuntime'];assert after['canonicalConsequenceLedger']==before['canonicalConsequenceLedger'];assert ledger()==counts
 call('alice','/finance/grants/'+cfg['grant'],'DELETE',{});assert ledger()==counts
 cfg['native']=fresh['native'];cfg['historical']=a['native'];cfg['alice']=fresh;(CONTROL/'browser-context.json').write_text(json.dumps(cfg));(CONTROL/'browser-context.json').chmod(0o600)
 new_inspect=json.loads(subprocess.check_output(['docker','inspect',name],text=True))[0]
 assert new_inspect['State']['StartedAt']!=old_inspect['State']['StartedAt'];assert new_inspect['HostConfig']['NetworkMode']=='none';assert not any('API_KEY=' in value for value in new_inspect['Config']['Env'])
 proof={'phase':'resumed','sha':SHA,'space':space,'party':party,'oldNative':a['native'],'resumedNative':fresh['native'],'containerId':new_inspect['Id'],'oldStartedAt':old_inspect['State']['StartedAt'],'newStartedAt':new_inspect['State']['StartedAt'],'actualContainerRestart':True,'newPlayableBranch':True,'knownVersionsAndClueIdentityPreserved':True,'attemptsUnchanged':True,'network':'none','noKeys':True,'grantRevoked':True,'realProviderAttempts':0,'simulatedAttempts':len(counts)}
else:raise AssertionError('init or resume required')
(CONTROL/('lot15-stage-'+phase+'.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps(proof,ensure_ascii=False))
