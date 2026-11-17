"""Lot16 real portal+Docker recipe; only supplier transport is simulated.
All identities/data are OWN isolated stage, set before any application imports.
python qa/lot16_stage_recipe.py SHA init|concurrency|restart|privacy
"""
import atexit,concurrent.futures,hashlib,json,os,re,secrets,sqlite3,subprocess,sys,time,uuid
from pathlib import Path
SHA=sys.argv[1];assert re.fullmatch('[0-9a-f]{40}',SHA);PHASE=sys.argv[2]
BASE=Path('/var/lib/talevyr-lot16/stage');CONTROL=BASE/'control';SOURCE=Path('/opt/talevyr-beta-releases')/SHA
assert (SOURCE/'.release-sha').read_text().strip()==SHA and BASE.is_relative_to(Path('/var/lib/talevyr-lot16'))
os.environ.update(TALEVYR_BETA_ROOT=str(CONTROL),TALEVYR_BETA_SPACES=str(BASE/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(CONTROL/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(BASE/'approved-image.json'),TALEVYR_APP_SHA=SHA,TALEVYR_BETA_URL='https://localhost:18437',DB_PATH=str(CONTROL/'unused.sqlite'),TALEVYR_CREDENTIALS_FILE=str(CONTROL/'unused-credentials.json'),TALEVYR_REGIE_DB=str(CONTROL/'unused-diagnostics.sqlite'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
import httpx
assert s.ROOT==CONTROL and s.SPACES_ROOT==BASE/'spaces'
URL='https://localhost:18437';accounts=json.loads((CONTROL/'qa-accounts.json').read_text());clients={};csrf={}
def login(who):
 c=httpx.Client(verify=False,base_url=URL,timeout=120);r=c.post('/api/beta/login',json={k:accounts[who][k] for k in ('name','password')},headers={'Origin':URL});assert r.status_code==200,('login',who,r.status_code);clients[who]=c;csrf[who]=r.json()['csrf']
def call(who,path,method='GET',body=None,status=200,headers=None):
 r=clients[who].request(method,'/api/beta'+path,json=body,headers={'Origin':URL,'X-Beta-CSRF':csrf[who],**(headers or {})});assert r.status_code==status,(path,r.status_code,r.text[:300]);return r.json()
def context(who,space,party):
 r=clients[who].get('/play',params={'space':space,'party':party});assert r.status_code==200,(who,r.status_code,r.text[:200]);return json.loads(re.search(r'const ctx=(\{.*?\});',r.text).group(1))
def private_rpc(ctx,path,body=None,method='POST',headers=None):
 token=(s.SPACES_ROOT/ctx['space']/'bridge').read_text().strip()
 with httpx.Client(transport=httpx.HTTPTransport(uds=str(s.SPACES_ROOT/ctx['space']/'run/engine.sock')),base_url='http://engine',timeout=120) as c:r=c.request(method,path,json=body,headers={'X-Beta-Bridge':token,**(headers or {})})
 assert r.status_code==200,(path,r.status_code,r.text[:300]);return r.json()
def native_state(ctx):
 with sqlite3.connect('file:'+str(s.SPACES_ROOT/ctx['space']/'data/game.sqlite')+'?mode=ro',uri=True) as c:return json.loads(c.execute('SELECT workspace_state FROM sessions WHERE id=?',(ctx['native'],)).fetchone()[0])
def op(ctx,suffix,body,key,method='POST'):
 with s.db() as c:p=dict(c.execute('SELECT * FROM parties WHERE id=?',(ctx['party'],)).fetchone())
 with sqlite3.connect('file:'+str(s.SPACES_ROOT/ctx['space']/'data/game.sqlite')+'?mode=ro',uri=True) as c:revision=c.execute('SELECT revision FROM sessions WHERE id=?',(ctx['native'],)).fetchone()[0]
 return private_rpc(ctx,'/api/play/sessions/'+ctx['native']+suffix,body,method,{'X-Table-Capability':p['op'],'X-Command-Id':key,'X-Expected-Revision':str(revision)})
def view(who,ctx):return call(who,'/spaces/'+ctx['space']+'/parties/'+ctx['party']+'/engine/api/play/sessions/'+ctx['native']+'/view')
def pb(ctx):return '/spaces/'+ctx['space']+'/parties/'+ctx['party']
def admit(who,ctx,ident,text,kind='scene',payload=None,revision=None):
 if revision is None:revision=view(who,ctx)['authority']['revision']
 return call(who,pb(ctx)+'/contributions','POST',{'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':kind,'text':text,'revision':revision,'payload':payload or {},'audience':'table' if kind=='scene' else 'private_self'},201)
def contribution(who,ctx,ident):return call(who,pb(ctx)+'/contributions/'+ident)
def wait_for(who,ctx,ident,statuses=('done',),seconds=20):
 start=time.monotonic()
 while time.monotonic()-start<seconds:
  row=contribution(who,ctx,ident)
  if row['status'] in statuses:return row
  time.sleep(.1)
 raise AssertionError((ident,row['status'],row['reason']))
def ledger():
 with sqlite3.connect('file:'+str(CONTROL/'finance.sqlite')+'?mode=ro',uri=True) as c:return list(c.execute('SELECT id,status,bound,cost FROM attempts ORDER BY id'))
def write_file(path,text):path.write_text(text);os.chown(path,10001,10001);path.chmod(0o600)
def arm_barrier(label):
 write_file(CONTROL/'supplier-barrier.arm',label)
 def release_on_exit():
  p=CONTROL/('supplier-barrier-'+label+'.release')
  if not p.exists():write_file(p,'released by harness finally')
 atexit.register(release_on_exit)
def write_private(cfg):
 p=CONTROL/'browser-context.json';p.write_text(json.dumps(cfg));p.chmod(0o600)
def proof(name,data):
 p=CONTROL/('lot16-'+name+'.json');p.write_text(json.dumps({'sha':SHA,'realProviderAttempts':0,**data},ensure_ascii=False,indent=2));p.chmod(0o600);print(json.dumps({'phase':name,'sha':SHA,'status':'passed','realProviderAttempts':0}))
login('admin');assert clients['admin'].get('/healthz').json()['sha']==SHA
if PHASE=='init':
 assert not (CONTROL/'browser-context.json').exists(),'Never reseed an existing played recipe'
 for who,level in [('alice','manager'),('bob','player')]:
  if who in accounts:
   login(who);continue
  code=call('admin','/admin/invitations','POST',{'level':level})['code'];password=secrets.token_urlsafe(24)
  r=clients['admin'].post('/api/beta/register',json={'name':'qa16_'+who,'password':password,'invitation':code},headers={'Origin':URL});assert r.status_code==200,r.text[:150]
  accounts[who]={'id':r.json()['id'],'name':'qa16_'+who,'password':password}
  with s.db() as c:c.execute('UPDATE users SET synthetic=1 WHERE id=?',(r.json()['id'],))
  login(who)
 (CONTROL/'qa-accounts.json').write_text(json.dumps(accounts));(CONTROL/'qa-accounts.json').chmod(0o600)
 space=call('alice','/spaces','POST',{'name':'SIMULATION16 réception durable'})['id']
 p=subprocess.run([sys.executable,'-m','beta.controller',space],cwd=SOURCE,env=os.environ,capture_output=True,text=True);assert p.returncode==0,p.stderr[-300:]
 party=call('alice','/spaces/'+space+'/parties','POST',{'name':'SIMULATION16 Alice et Bob','requestId':'lot16-main-party','humanPlayers':2,'settingGenre':'fantasy','gmMode':'ai_gm'})['id'];a=context('alice',space,party)
 code=call('alice',pb(a)+'/invitations','POST',{})['code'];call('bob','/redeem','POST',{'code':code});b=context('bob',space,party)
 funding=call('alice',pb(a)+'/financing')
 existing=next((g for g in call('alice','/finance')['grants'] if g['party']==party and g['state']=='active'),None)
 if existing:grant=existing;connection={'id':existing['credential']}
 else:
  connection=call('alice','/finance/connections','POST',{'space':space,'provider':'openai','alias':'SIMULATION16 fournisseur','secret':'SYNTHETIC-LOT16-'+secrets.token_urlsafe(24),'ceilingUsd':'1'})
  grant=call('alice',pb(a)+'/financing','POST',{'credentialId':connection['id'],'requestId':'lot16-explicit-synthetic-consent','roles':funding['catalog']['roles'],'models':['gpt-6-luna'],'modes':['flex'],'ceilingUsd':'0.50'})
 for role in grant['roles']:call('alice',pb(a)+'/financing','PATCH',{'role':role,'grantId':grant['id'],'model':'gpt-6-luna','mode':'flex'})
 for who,ctx in [('alice',a),('bob',b)]:
  if next(x for x in native_state(ctx)['actors']['humans'] if x['id']==ctx['actor']).get('biography')==who.title()+' — BIOGRAPHIE CONFIRMÉE SYNTHÉTIQUE LOT16.':continue
  call(who,pb(ctx)+'/engine/api/play/sessions/'+ctx['native']+'/lobby/bio','POST',{'seatId':ctx['seat'],'bio':who.title()+' — BIOGRAPHIE CONFIRMÉE SYNTHÉTIQUE LOT16.'});call(who,pb(ctx)+'/engine/api/play/sessions/'+ctx['native']+'/lobby/ready','POST',{'seatId':ctx['seat'],'ready':True})
 prepared=call('alice',pb(a)+'/prepare','POST',{},headers={'X-Command-Id':'lot16-prepare-main'});assert prepared['status']=='done',prepared
 call('alice',pb(a)+'/launch','POST',{},headers={'X-Command-Id':'lot16-launch-main'})
 other=call('alice','/spaces/'+space+'/parties','POST',{'name':'SIMULATION16 partie témoin','requestId':'lot16-other-party','humanPlayers':1,'settingGenre':'fantasy','gmMode':'human_gm'})['id'];otherctx=context('alice',space,other)
 call('alice',pb(otherctx)+'/engine/api/play/sessions/'+otherctx['native']+'/lobby/bio','POST',{'seatId':otherctx['seat'],'bio':'Alice — BIOGRAPHIE TÉMOIN SYNTHÉTIQUE16.'});call('alice',pb(otherctx)+'/engine/api/play/sessions/'+otherctx['native']+'/lobby/ready','POST',{'seatId':otherctx['seat'],'ready':True})
 call('alice',pb(otherctx)+'/prepare','POST',{},headers={'X-Command-Id':'lot16-prepare-other'});call('alice',pb(otherctx)+'/launch','POST',{},headers={'X-Command-Id':'lot16-launch-other'})
 for ctx in (a,otherctx):
  st=native_state(ctx);st['scene'].update(flowMode='free',progress=0,clockTarget=50,threat=0,status='active');st['tablePacing']={'autoEnabled':False};st['runtimeTurnState']['reactionWindow']={'open':False}
  for who,x in [('Alice',a),('Bob',b)]:
   actor=next((row for rows in st['actors'].values() if isinstance(rows,list) for row in rows if row['id']==x['actor']),None)
   if actor:actor['name']=who;actor['currentLocation']=st['scene']['location']
  with sqlite3.connect(s.SPACES_ROOT/space/'data/game.sqlite') as c:c.execute('UPDATE sessions SET workspace_state=? WHERE id=?',(json.dumps(st),ctx['native']))
 op(a,'/canonical-consequences',{'family':'clue','consequenceId':'register16','summary':'Un registre est consulté.','visibility':'shared','data':{'label':'Registre16','text':'V1_SHARED16 : le signal est interrompu.','informationKind':'observation'}},'lot16-clue-v1')
 op(a,'/canonical-consequences',{'family':'clue','consequenceId':'register16','summary':'Bob examine une annotation privée.','actorId':b['actor'],'visibility':'actors','visibleActorIds':[b['actor']],'data':{'label':'Annotation privée16','text':'V2_PRIVATE16 : la note porte un paraphe différent.','informationKind':'observation'}},'lot16-clue-v2')
 write_file(CONTROL/'supplier-response.txt','La contribution est prise en compte. Aucun déplacement ni transfert n’est annoncé.')
 cfg={'url':URL,'space':space,'party':party,'native':a['native'],'alice':a,'bob':b,'other':otherctx,'accounts':accounts,'grant':grant['id'],'connection':connection['id'],'privateMarker':'V2_PRIVATE16','publicMarker':'V1_SHARED16'};write_private(cfg)
 for who,ctx in [('alice',a),('bob',b)]:view(who,ctx)
 proof('init',{'space':space,'party':party,'native':a['native'],'otherParty':other,'otherNative':otherctx['native'],'grant':grant['id'],'preparation':prepared,'source':str(SOURCE),'simulation':'Only supplier send_once; actual portal, finance, authority, Docker, rules, persistence and projection.'})
else:
 cfg=json.loads((CONTROL/'browser-context.json').read_text());login('alice');login('bob');a=cfg['alice'];b=cfg['bob'];other=cfg['other']
 if PHASE=='concurrency':
  assert not (CONTROL/'lot16-concurrency.json').exists(),'Use existing proof, no repeated scenario'
  before=ledger();va=view('alice',a);vb=view('bob',b);other_view=view('alice',other)
  label='api_concurrency';arm_barrier(label)
  start=time.monotonic();ar=admit('alice',a,'api-alice16','« Je propose de comparer nos observations, sans déplacer personne. »',payload={'expressionClass':'conversation'},revision=va['authority']['revision']);alice_ack=time.monotonic()-start
  entered=CONTROL/('supplier-barrier-'+label+'.entered')
  for _ in range(200):
   if entered.exists():break
   time.sleep(.05)
  else:raise AssertionError('Alice did not reach actual simulated supplier barrier')
  start=time.monotonic();br=admit('bob',b,'api-bob16','« Je souhaite répondre au groupe après cette observation. »',payload={'expressionClass':'conversation'},revision=vb['authority']['revision']);bob_ack=time.monotonic()-start
  during=contribution('bob',b,'api-bob16');assert during['status']=='received'
  start=time.monotonic();assert call('bob','/me')['user']['id']==accounts['bob']['id'];nav_seconds=time.monotonic()-start
  otherrow=admit('alice',other,'api-other16','Je prends le temps de reprendre mon souffle.',payload={'expressionClass':'declared_intent'},revision=other_view['authority']['revision']);other_done=wait_for('alice',other,'api-other16',seconds=10)
  assert not (CONTROL/('supplier-barrier-'+label+'.release')).exists()
  # Reconcile a deliberately discarded acknowledgement using the same exact body.
  duplicate=admit('bob',b,'api-bob16','« Je souhaite répondre au groupe après cette observation. »',payload={'expressionClass':'conversation'},revision=vb['authority']['revision']);assert duplicate['seq']==br['seq'] and duplicate['nativeCommandId']==br['nativeCommandId']
  conflict=clients['bob'].post('/api/beta'+pb(b)+'/contributions',json={'id':'api-bob16','native':b['native'],'actorId':b['actor'],'type':'scene','text':'AUTRE TEXTE16','revision':vb['authority']['revision'],'payload':{},'audience':'table'},headers={'Origin':URL,'X-Beta-CSRF':csrf['bob']});assert conflict.status_code==409
  write_file(CONTROL/('supplier-barrier-'+label+'.release'),'released')
  adone=wait_for('alice',a,'api-alice16');bdone=wait_for('bob',b,'api-bob16')
  assert adone['status']==bdone['status']=='done'
  with s.db() as c:envelopes={row['id']:json.loads(row['envelope']) for row in c.execute("SELECT id,envelope FROM contributions WHERE id IN ('api-alice16','api-bob16')")}
  assert int(envelopes['api-bob16']['headers']['X-Expected-Revision'])>vb['authority']['revision']
  proof('concurrency',{'aliceReceipt':ar,'bobReceiptBeforeAliceRelease':br,'bobStatusDuringBarrier':during['status'],'aliceAckSeconds':alice_ack,'bobAckSeconds':bob_ack,'navigationSeconds':nav_seconds,'otherPartyDoneBeforeAliceRelease':other_done['status']=='done','aliceFinal':adone,'bobFinal':bdone,'nativeEnvelopes':{k:{'native':v['native'],'path':v['path'],'headers':{h:x for h,x in v['headers'].items() if h!='X-Table-Capability'}} for k,v in envelopes.items()},'lostAckSameReceipt':True,'differentContentConflict':409,'financialBefore':len(before),'financialAfter':len(ledger())})
 elif PHASE=='restart':
  assert not (CONTROL/'lot16-restart.json').exists()
  unit='talevyr-lot16-contributions-test.service';subprocess.run(['systemctl','stop',unit],check=True)
  rev=view('bob',b)['authority']['revision'];received=admit('bob',b,'restart-received16','Que sais-je de cette annotation ?',kind='private_question',payload={'topicId':'fact:consequence.clue.register16'},revision=rev);assert received['status']=='received';oldpid=int(subprocess.check_output(['systemctl','show','talevyr-lot16-portal-test.service','--property=MainPID','--value'],text=True));count=ledger()
  subprocess.run(['systemctl','restart','talevyr-lot16-portal-test.service'],check=True)
  for _ in range(100):
   try:
    if clients['bob'].get('/healthz').status_code==200:break
   except httpx.HTTPError:pass
   time.sleep(.1)
  after=contribution('bob',b,'restart-received16');assert after['seq']==received['seq'] and after['text']==received['text']
  subprocess.run(['systemctl','start',unit],check=True);done=wait_for('bob',b,'restart-received16');assert done['status']=='done' and cfg['privateMarker'] in json.dumps(done)
  newpid=int(subprocess.check_output(['systemctl','show','talevyr-lot16-portal-test.service','--property=MainPID','--value'],text=True));assert oldpid!=newpid and ledger()==count
  proof('restart',{'receivedBeforeRestart':received,'receiptAfterPortalRestart':after,'resultAfterWorkerRestart':done,'portalOldPid':oldpid,'portalNewPid':newpid,'providerAttemptsUnchanged':True,'actualComponentsRestarted':['portal','contributions-worker']})
 elif PHASE=='crash':
  assert not (CONTROL/'lot16-crash.json').exists()
  revision=view('alice',a)['authority']['revision'];label='crash_after_native';arm_barrier(label)
  before=ledger();received=admit('alice',a,'crash-native16','« Je reprends les informations déjà partagées avec le groupe. »',payload={'expressionClass':'conversation'},revision=revision)
  entered=CONTROL/('supplier-barrier-'+label+'.entered')
  for _ in range(200):
   if entered.exists():break
   time.sleep(.05)
  else:raise AssertionError('Actual supplier barrier not entered')
  unit='talevyr-lot16-contributions-test.service';workerpid=int(subprocess.check_output(['systemctl','show',unit,'--property=MainPID','--value'],text=True));os.kill(workerpid,19)
  try:
   write_file(CONTROL/('supplier-barrier-'+label+'.release'),'released while consumer paused')
   dbpath=s.SPACES_ROOT/a['space']/'data/game.sqlite'
   for _ in range(200):
    with sqlite3.connect('file:'+str(dbpath)+'?mode=ro',uri=True) as c:row=c.execute('SELECT status FROM session_commands WHERE session_id=? AND command_id=?',(a['native'],received['nativeCommandId'])).fetchone()
    if row and row[0]=='completed':break
    time.sleep(.05)
   else:raise AssertionError('Native command did not finish while consumer paused')
   count=ledger()
   with s.db() as c:assert c.execute('SELECT status FROM contributions WHERE id=?',('crash-native16',)).fetchone()[0]=='dispatching'
  finally:
   os.kill(workerpid,9)
   subprocess.run(['systemctl','start',unit],check=True)
  # Unit Restart policy may already have started a fresh consumer; explicit start
  # is idempotent and does not send the frozen command again.
  subprocess.run(['systemctl','start',unit],check=True)
  done=wait_for('alice',a,'crash-native16',seconds=25);assert done['status']=='done' and ledger()==count
  newpid=int(subprocess.check_output(['systemctl','show',unit,'--property=MainPID','--value'],text=True));assert newpid!=workerpid
  proof('crash',{'received':received,'workerBeforePid':workerpid,'workerAfterPid':newpid,'nativeCompletedWhileConsumerStopped':True,'afterCrash':done,'attemptsBefore':len(before),'attemptsAtNativeCompletion':len(count),'attemptsAfterReconciliation':len(ledger()),'noSecondDispatch':True,'actualConsumerKilledAfterNativeCompletion':True})
 elif PHASE=='finish':
  count_before=ledger();branch=cfg.get('historicalNative') or cfg['native'];route=pb(a)+'/regie?branch='+branch
  data=call('admin',route);rows=data['contributions'];assert rows and any(x['id']=='api-bob16' for x in rows) and any(x['id']=='old-branch-alice16' for x in rows)
  assert all('envelope' not in row and 'capability' not in row for row in rows)
  assert any(x['received'] and x['dispatch_started'] and x['finished'] for x in rows if x['status']=='done')
  export=call('admin',pb(a)+'/regie/export.json?branch='+branch);assert export['contributions']==rows
  html=clients['admin'].get('/api/beta'+pb(a)+'/regie/export.html?branch='+branch);assert html.status_code==200 and 'Réception durable' in html.text
  denied=clients['alice'].get('/api/beta'+route);denied_export=clients['alice'].get('/api/beta'+pb(a)+'/regie/export.json?branch='+branch);assert denied.status_code==denied_export.status_code==403
  with s.db() as c:
   secretrows=c.execute('SELECT op,join_code FROM parties WHERE id=?',(a['party'],)).fetchone();states=[dict(x) for x in c.execute('SELECT id,seq,type,user,actor,native,received,dispatch_started,finished,status,reason,native_command FROM contributions ORDER BY seq')]
   assert not c.execute("SELECT 1 FROM party_operations WHERE status IN ('running','uncertain')").fetchone()
  encoded=json.dumps(data,ensure_ascii=False)+json.dumps(export,ensure_ascii=False)+html.text
  for secret in secretrows:
   if secret and len(secret)>8:assert secret not in encoded,'Technical capability not scrubbed'
  assert ledger()==count_before
  call('alice','/finance/grants/'+cfg['grant'],'DELETE',{})
  with sqlite3.connect('file:'+str(CONTROL/'finance.sqlite')+'?mode=ro',uri=True) as c:
   assert not c.execute("SELECT 1 FROM grants WHERE state='active'").fetchone()
   attempts=[dict(zip(('id','status','bound','cost','payload'),row)) for row in c.execute('SELECT id,status,bound,cost,payload FROM attempts ORDER BY id')]
  assert all(json.loads(x['payload']).get('simulation') for x in attempts)
  subprocess.run(['systemctl','stop','talevyr-lot16-provider-test.service'],check=True)
  proof('finish',{'contributionTimeline':states,'authorizedRegieCurrentLifecycleRows':len(rows),'regieBranch':branch,'regieExactLifecycleTimesPresent':True,'organizerRegieAndExport':403,'adminJsonHtmlExport':200,'regieNoMutationOrAttempt':True,'capabilitiesAbsentFromExports':True,'allSyntheticGrantsRevoked':True,'supplierStopped':True,'simulatedAttempts':len(attempts),'unknownSimulatedAttempts':sum(x['cost'] is None for x in attempts),'noPendingOperations':True,'browserApiAndEngineCallsAreSimulatedOnlyAtSupplier':True})
 elif PHASE=='transitions':
  assert not (CONTROL/'lot16-transitions.json').exists()
  unit='talevyr-lot16-contributions-test.service';subprocess.run(['systemctl','stop',unit],check=True)
  try:
   with s.db() as c:prior=c.execute('SELECT id FROM contributions WHERE party=? AND id=?',(a['party'],'target-change16')).fetchone()
   if prior:
    target=contribution('alice',a,'target-change16')
    with sqlite3.connect('file:'+str(s.SPACES_ROOT/a['space']/'data/game.sqlite')+'?mode=ro',uri=True) as c:row=c.execute('SELECT before_workspace_state FROM session_commands WHERE session_id=? AND command_id=?',(a['native'],'lot16-bob-legitimate-move')).fetchone()
    assert row and row[0],'Original canonical before-state must be captured; never reconstruct from current state'
    before=json.loads(row[0]);alice_location=next(x for x in before['actors']['humans'] if x['id']==a['actor'])['currentLocation'];bob_location=next(x for x in before['actors']['humans'] if x['id']==b['actor'])['currentLocation'];moved=native_state(a);after_locations={x['id']:x.get('currentLocation') for x in moved['actors']['humans']};assert after_locations[b['actor']]=='Cour' and after_locations[a['actor']]==alice_location and bob_location!='Cour'
   else:
    av=view('alice',a);before=native_state(a);alice_location=next(x for x in before['actors']['humans'] if x['id']==a['actor'])['currentLocation'];bob_location=next(x for x in before['actors']['humans'] if x['id']==b['actor'])['currentLocation']
    target=admit('alice',a,'target-change16','Je dis à Bob : « Comparons nos observations ici. »',payload={'expressionClass':'roleplay_utterance','addressedToActorId':b['actor']},revision=av['authority']['revision'])
    prose='Bob arrive à la Cour.';write_file(CONTROL/'supplier-response.txt',prose+'\n<state_changes>'+json.dumps([{'op':'move','actorId':b['actor'],'location':'Cour','evidence':prose}],ensure_ascii=False)+'</state_changes>')
    bv=view('bob',b);call('bob',pb(b)+'/engine/api/play/sessions/'+b['native']+'/action','POST',{'actorId':b['actor'],'text':'Je rejoins la Cour.','expressionClass':'declared_intent'},headers={'X-Command-Id':'lot16-bob-legitimate-move','X-Expected-Revision':str(bv['authority']['revision'])})
    moved=native_state(a);after_locations={x['id']:x.get('currentLocation') for x in moved['actors']['humans']};assert after_locations[b['actor']]=='Cour' and after_locations[a['actor']]==alice_location and bob_location!='Cour'
  finally:
   write_file(CONTROL/'supplier-response.txt','La contribution est prise en compte. Aucun déplacement ni transfert n’est annoncé.')
   subprocess.run(['systemctl','start',unit],check=True)
  target_result=wait_for('alice',a,'target-change16',('needs_confirmation',));assert target_result['status']=='needs_confirmation'
  # New contexts now reflect separate characters. A knowledge question still
  # belongs only to its actor; no technical delivery is a distant fiction share.
  av=view('alice',a);bv=view('bob',b);assert av['view']['locations']['playerLocation']!=bv['view']['locations']['playerLocation']
  subprocess.run(['systemctl','stop',unit],check=True)
  try:
   saved=call('alice',pb(a)+'/save','POST',{'commandId':'lot16-before-branch-restore'})
   old_alice=admit('alice',a,'old-branch-alice16','Je dis : « Je voulais agir dans cette branche précise. »',payload={'expressionClass':'roleplay_utterance'},revision=view('alice',a)['authority']['revision'])
   old_bob=admit('bob',b,'revoked-bob16','Que sais-je de cette annotation ?',kind='private_question',payload={'topicId':'fact:consequence.clue.register16'},revision=view('bob',b)['authority']['revision'])
   call('alice',pb(a)+'/participants','PUT',{'user':accounts['bob']['id'],'active':False})
   count_before=ledger();restored=call('alice',pb(a)+'/restore','POST',{'saveId':saved['id'],'commandId':'lot16-change-native-branch'})
   fresh=context('alice',a['space'],a['party']);assert fresh['native']!=a['native']
   refused=clients['bob'].get('/api/beta'+pb(b)+'/contributions/revoked-bob16');assert refused.status_code==403
   with s.db() as c:assert c.execute('SELECT active FROM participants WHERE party=? AND user=?',(a['party'],accounts['bob']['id'])).fetchone()[0]==0
  finally:subprocess.run(['systemctl','start',unit],check=True)
  old_result=wait_for('alice',fresh,'old-branch-alice16',('needs_confirmation',));assert old_result['historicalBranch']
  for _ in range(100):
   with s.db() as c:r=dict(c.execute('SELECT status,native,envelope FROM contributions WHERE id=?',('revoked-bob16',)).fetchone())
   if r['status']=='needs_confirmation':break
   time.sleep(.1)
  assert r['status']=='needs_confirmation' and r['envelope'] is None and ledger()==count_before
  # The exact old request reconciles its receipt, never a fresh native branch.
  replay=admit('alice',a,'old-branch-alice16',old_alice['text'],payload={'expressionClass':'roleplay_utterance'},revision=old_alice['revision']);assert replay['nativeCommandId']==old_alice['nativeCommandId'] and replay['historicalBranch']
  cfg['historicalNative']=cfg['native'];cfg['native']=fresh['native'];cfg['alice']=fresh;write_private(cfg)
  proof('transitions',{'targetBefore':target,'targetAfterLegitimateOtherPlayerMove':target_result,'beforeLocations':{a['actor']:alice_location,b['actor']:bob_location},'afterLocations':after_locations,'otherPlayerNotMoved':True,'separatedPlayerProjectionLocationsDistinct':True,'oldBranchReceipt':old_result,'newNative':fresh['native'],'oldNative':a['native'],'revokedAuthorReceiptStatus':403,'revokedStillInactiveAfterFictionRestore':True,'revokedRowUnsent':r['envelope'] is None,'attemptsUnchangedByQueuedRefusalAndRestore':True,'oldRequestSameReceiptNotRetargeted':True})
 elif PHASE=='initiative':
  assert not (CONTROL/'lot16-initiative.json').exists()
  unit='talevyr-lot16-contributions-test.service';subprocess.run(['systemctl','stop',unit],check=True)
  # Explicit authored combat fixture before this case: existing round_strict
  # rules/order, not a simulated resolution or a fabricated human die.
  st=native_state(a);st['scene'].update(flowMode='round_strict',tags=['combat'],turnCursor=0,status='active',turnOrder=[{'actorId':a['actor'],'name':'Alice','kind':'human','score':20},{'actorId':b['actor'],'name':'Bob','kind':'human','score':10}]);st['runtimeTurnState']=None
  with sqlite3.connect(s.SPACES_ROOT/a['space']/'data/game.sqlite') as c:c.execute('UPDATE sessions SET workspace_state=? WHERE id=?',(json.dumps(st),a['native']))
  av=view('alice',a);bv=view('bob',b);assert av['view']['turnLoop']['activeActorId']==a['actor'] and not bv['view']['turnLoop']['viewerCanAct']
  row=admit('bob',b,'initiative-bob16','« Je prendrai la parole lorsque mon initiative me le permettra. »',payload={'expressionClass':'roleplay_utterance'},revision=bv['authority']['revision'])
  subprocess.run(['systemctl','start',unit],check=True);waiting=wait_for('bob',b,'initiative-bob16',('waiting',));assert 'initiative' in waiting['reason']
  before=native_state(a);assert before['turn']==st['turn']
  e=pb(a)+'/engine/api/play/sessions/'+a['native'];revision=view('alice',a)['authority']['revision']
  action=call('alice',e+'/action','POST',{'actorId':a['actor'],'actionId':'search','expressionClass':'declared_intent','text':'J’examine le registre pour repérer une annotation dissimulée.'},headers={'X-Command-Id':'lot16-combat-search','X-Expected-Revision':str(revision)})
  av=view('alice',a);pending=av['view']['pendingRollRequests'];assert pending and pending[0]['actorId']==a['actor']
  for _ in range(30):
   waiting=contribution('bob',b,'initiative-bob16')
   if 'jet' in waiting['reason']:break
   time.sleep(.1)
  assert waiting['status']=='waiting' and 'jet' in waiting['reason']
  start=time.monotonic();rolled=call('alice',e+'/roll','POST',{'actorId':a['actor'],'formula':pending[0]['formula'],'requestId':pending[0]['id']},headers={'X-Command-Id':'lot16-combat-human-roll','X-Expected-Revision':str(av['authority']['revision'])});roll_seconds=time.monotonic()-start
  controls=[]
  for _ in range(4):
   if contribution('bob',b,'initiative-bob16')['status']=='done':break
   v=view('alice',a);loop=v['view']['turnLoop']
   if loop.get('reactionOpen'):
    for who,ctx in [('alice',a),('bob',b)]:
     vv=view(who,ctx)
     if vv['view']['turnLoop'].get('canSkipViewerReaction'):
      call(who,pb(ctx)+'/engine/api/play/sessions/'+ctx['native']+'/reaction','POST',{'actorId':ctx['actor'],'skip':True},headers={'X-Command-Id':'lot16-explicit-skip-reaction-'+who,'X-Expected-Revision':str(vv['authority']['revision'])});controls.append('reaction-pass-'+who)
   elif loop.get('activeActorId')==a['actor'] and loop.get('canSkipViewerTurn'):
    call('alice',e+'/turn/skip','POST',{'actorId':a['actor'],'reason':'Je termine explicitement mon intervention.'},headers={'X-Command-Id':'lot16-explicit-end-turn','X-Expected-Revision':str(v['authority']['revision'])});controls.append('alice-end-turn')
   time.sleep(.3)
  done=wait_for('bob',b,'initiative-bob16',seconds=15);assert done['status']=='done'
  proof('initiative',{'authoredInitialCombatFixture':True,'bobReceivedBeforeEligibility':row,'bobWaitingForHumanRoll':waiting,'pendingHumanRequest':{k:pending[0].get(k) for k in ('id','actorId','formula')},'humanRollSeconds':roll_seconds,'rollResult':rolled.get('roll') or rolled.get('entry') or rolled.get('view',{}).get('lastOwnRoll'),'controlsExplicitlyInvoked':controls,'bobFinal':done,'noAutomaticDie':True,'waitingDidNotAdvanceFiction':True})
  # Return the same synthetic scene to the free policy it had before this case.
  st=native_state(a);st['scene']['flowMode']='free';st['scene']['tags']=[]
  with sqlite3.connect(s.SPACES_ROOT/a['space']/'data/game.sqlite') as c:c.execute('UPDATE sessions SET workspace_state=? WHERE id=?',(json.dumps(st),a['native']))
 elif PHASE=='privacy':
  marker=cfg['privateMarker'];own=contribution('bob',b,'restart-received16');assert marker in json.dumps(own)
  denied=clients['alice'].get('/api/beta'+pb(a)+'/contributions/restart-received16');assert denied.status_code==404
  list_a=call('alice',pb(a)+'/contributions');assert marker not in json.dumps(list_a)
  av=view('alice',a);bv=view('bob',b);assert marker not in json.dumps(av) and marker in json.dumps(bv)
  before_stream=native_state(a);cost_before_stream=ledger()
  stream=clients['alice'].get('/api/beta'+pb(a)+'/engine/api/play/sessions/'+a['native']+'/turn/stream',params={'limit':10},timeout=15);assert stream.status_code==200 and marker not in stream.text and 'BOB_CONFIDENTIEL_LOT16' not in stream.text
  after_stream=native_state(a);assert {k:before_stream.get(k) for k in ('turn','scene','actors','canonicalFacts','canonicalTimeline')}=={k:after_stream.get(k) for k in ('turn','scene','actors','canonicalFacts','canonicalTimeline')} and ledger()==cost_before_stream
  # Same durable identifier retrieves the native question result after process restart.
  again=admit('bob',b,'restart-received16','Que sais-je de cette annotation ?',kind='private_question',payload={'topicId':'fact:consequence.clue.register16'},revision=own['revision']);assert again['seq']==own['seq'] and again['nativeCommandId']==own['nativeCommandId']
  answer=own['result']['answer'];op(a,'/canonical-consequences',{'family':'clue','consequenceId':'register16','summary':'Bob apprend une mise à jour ultérieure.','actorId':b['actor'],'visibility':'actors','visibleActorIds':[b['actor']],'data':{'label':'Annotation suivante16','text':'V3_PRIVATE16 : la note est contredite.','informationKind':'document'}},'lot16-clue-v3')
  revision=view('bob',b)['authority']['revision'];call('bob',pb(b)+'/engine/api/play/sessions/'+b['native']+'/round/share','POST',{'actorId':b['actor'],'answerId':answer['id']},headers={'X-Command-Id':'lot16-explicit-share-v2','X-Expected-Revision':str(revision)})
  after=view('alice',a);assert marker in json.dumps(after) and 'V3_PRIVATE16' not in json.dumps(after)
  proof('privacy',{'authorReceiptPrivate':True,'otherReceiptStatus':404,'otherListPrivateAbsent':True,'aliceProjectionV1BeforeShare':True,'bobProjectionV2':True,'questionReplaySameReceipt':True,'shareAnswerV2AfterV3Preserved':True,'aliceV3Absent':True,'otherPlayerSsePrivateAbsent':True,'sseNoCanonicalMutationOrAttempt':True})
 else:raise AssertionError('Unknown phase')
