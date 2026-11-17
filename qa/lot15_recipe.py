"""Lot15 public RPG supplier-boundary simulation, continued in a fresh process.
python qa/lot15_recipe.py /var/lib/talevyr-lot15/FRESH-NAME
Private contexts/capabilities remain in the isolated runtime; result.json is expurgated.
"""
import json,os,sys,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];RUN=Path(sys.argv[1]).resolve()
assert RUN.is_relative_to(Path('/var/lib/talevyr-lot15')) and RUN!=Path('/var/lib/talevyr-lot15')
if len(sys.argv)==2:
 assert not RUN.exists(),'Use a fresh isolated path'
 RUN.mkdir(parents=True,mode=0o700)
 for phase in ('act','resume'):
  p=subprocess.run([sys.executable,__file__,str(RUN),phase],capture_output=True,text=True,timeout=150)
  (RUN/(phase+'.log')).write_text(p.stdout+p.stderr)
  assert p.returncode==0,(phase,p.stdout[-1500:],p.stderr[-2500:])
 a=json.loads((RUN/'act.json').read_text());b=json.loads((RUN/'resume.json').read_text());assert a['pid']!=b['pid']
 result={'simulation':True,'realProviderAttempts':0,'act':a,'resume':b,'freshProcess':True}
 (RUN/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False));sys.exit()
phase=sys.argv[2]
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_REGIE_RUN='lot15-simulation',TALEVYR_CREDENTIALS_FILE=str(RUN/'no-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1',TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'transport'))
sys.path.insert(0,str(ROOT))
from fastapi.testclient import TestClient
import main
from branch_demo import engine,providers,regie
from branch_demo.session_authority import authority_snapshot,issue_capability
from db.sessions import update_session_workspace_state
for module in (main,engine,providers,regie):assert Path(module.__file__).resolve().is_relative_to(ROOT)
c=TestClient(main.app);ctx={};calls=[];draws=[];reply='La consultation est prise en compte sans autre changement.'
def fake(**kw):
 row={'simulation':True,'phase':phase,'system_prompt':kw.get('system_prompt',''),'user_prompt':kw.get('user_prompt',''),'response':reply}
 calls.append(row)
 with (RUN/'supplier.jsonl').open('a') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
 return {'text':reply,'provider':'ollama','model':'synthetic'}
def stream(**kw):
 yield {'type':'token','text':fake(**kw)['text']};yield {'type':'finish'}
engine.call_chat_provider=providers.call_chat_provider=fake
engine.call_chat_provider_stream=providers.call_chat_provider_stream=stream
# Backstop: no network to an external provider is authorized in this recipe.
def no_network(*a,**kw):raise AssertionError('Unexpected external transport')
providers._raw_post_json=no_network

def state():return engine._load_session_state(ctx['sid'])
def post(path,body,cap='',key=None,revision=None):
 headers={'X-Table-Capability':cap}
 if key:headers.update({'X-Command-Id':key,'X-Expected-Revision':str(authority_snapshot(ctx['sid'])['revision'] if revision is None else revision)})
 r=c.post('/api/play/'+path,json=body,headers=headers);assert r.status_code==200,(path,r.status_code,r.text[:500]);return r.json()
def cmd(path,body,who,key):return post('sessions/'+ctx['sid']+path,body,who['cap'] if isinstance(who,dict) else who,key)
def view(who):
 r=c.get('/api/play/sessions/'+ctx['sid']+'/view',params={'actorId':who['actor'],'seatId':who['seat']},headers={'X-Table-Capability':who['cap']});assert r.status_code==200,r.text[:200];return r.json()
def commit_v2():
 return cmd('/canonical-consequences',{'family':'clue','consequenceId':'register','summary':'Bob examine une annotation privée.','actorId':ctx['bob']['actor'],'visibility':'actors','visibleActorIds':[ctx['bob']['actor']],'data':{'label':'Annotation réservée','text':'V2_PRIVATE: le paraphe du témoin est falsifié.','informationKind':'observation'}},ctx['host'],'L15-private-v2')
def save_private():
 p=RUN/'private-context.json';p.write_text(json.dumps(ctx,ensure_ascii=False));p.chmod(0o600)
def summary(extra):
 return {'pid':os.getpid(),'moduleOrigins':{m.__name__:str(Path(m.__file__).resolve()) for m in (main,engine,providers,regie)},'contentHashes':{str(Path(m.__file__).resolve().relative_to(ROOT)):hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in (main,engine,providers,regie)},'sessionId':ctx['sid'],'supplierBoundaryCalls':len(calls),'realProviderAttempts':0,**extra}
if phase=='act':
 b=post('bootstrap',{'campaignName':'SIMULATION Lot15 registre','humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'rulesetId':'graphwrite_adventure','language':'fr','managerCode':'SYNTHETIC-L15-manager','joinCode':'SYNTHETIC-L15-join','seed':1515,'setupVoteCategories':[],'embeddingPlan':{'enabled':False}})
 ctx={'sid':b['sessionId'],'host':b['operatorCapability']['token']}
 for name in ('alice','bob'):
  j=post('sessions/'+ctx['sid']+'/lobby/join',{'seatName':name.title(),'password':'SYNTHETIC-L15-join'})
  ctx[name]={'actor':j['joinedActorId'],'seat':j['joinedSeatId'],'cap':j['playerCapability']['token']}
 # Authored synthetic situation, established before commands; actual engine persistence.
 s=state();s['scene'].update(objective='Confirmer la provenance du registre acquis',progress=4,clockTarget=5,threat=0,status='active',flowMode='free',completionRequiredClue={'consequenceId':'register','actorId':ctx['alice']['actor']})
 s['runtimeTurnState']['reactionWindow']={'open':False}
 for name in ('alice','bob'):
  a=engine._get_actor_by_id(s,ctx[name]['actor']);a['name']=name.title();a['currentLocation']=s['scene']['location']
 s['config']['gmMode']='ai_gm';update_session_workspace_state(ctx['sid'],json.dumps(s))
 post('sessions/'+ctx['sid']+'/provider/recover',{'managerCode':'SYNTHETIC-L15-manager','provider':'ollama','model':'synthetic','baseUrl':'http://127.0.0.1:11434'},ctx['host'])
 r=c.patch('/api/play/sessions/'+ctx['sid']+'/generation-cost',json={'canonicalization':{'mode':'same_call_bounded','maxProposalsPerGmCall':1,'autoCommitGroundedShared':True}},headers={'X-Table-Capability':ctx['host'],'X-Command-Id':'L15-policy','X-Expected-Revision':str(authority_snapshot(ctx['sid'])['revision'])});assert r.status_code==200,r.text
 prose='Alice lit dans le registre que la garde a quitté le dépôt à 02 h 14.'
 proposal={'family':'clue','consequenceId':'register','summary':'La ligne horaire du registre est observée.','evidence':prose,'data':{'label':'Ligne du registre','text':'V1_PUBLIC: la garde quitte le dépôt à 02 h 14.','informationKind':'observation'}}
 reply=prose+'\n<canonical_consequences>'+json.dumps([proposal],ensure_ascii=False)+'</canonical_consequences>'
 body={'actorId':ctx['alice']['actor'],'text':'Je lis le registre ouvert et note sa ligne horaire.'}
 rev=authority_snapshot(ctx['sid'])['revision'];cmd('/action',body,ctx['alice'],'L15-acquire')
 s=state();records=s['canonicalConsequenceLedger']['records'];assert 'consequence.clue.register' in records,s.get('consequenceProposalLedger')
 after=json.dumps(s,sort_keys=True);n=len(calls)
 post('sessions/'+ctx['sid']+'/action',body,ctx['alice']['cap'],'L15-acquire',rev)
 assert json.dumps(state(),sort_keys=True)==after and len(calls)==n
 commit_v2();before=view(ctx['alice']);assert 'V1_PUBLIC' in json.dumps(before) and 'V2_PRIVATE' not in json.dumps(before)
 origin=engine._get_actor_by_id(state(),ctx['alice']['actor'])['currentLocation'];departure='Alice part en direction du Gué des Saules.';reply=departure+'\n<state_changes>'+json.dumps([{'op':'move','actorId':ctx['alice']['actor'],'location':'Gué des Saules','evidence':departure}],ensure_ascii=False)+'</state_changes>'
 cmd('/action',{'actorId':ctx['alice']['actor'],'text':'Je me rends au Gué des Saules.','expressionClass':'declared_intent'},ctx['alice'],'L15-rejected-move')
 assert engine._get_actor_by_id(state(),ctx['alice']['actor'])['currentLocation']==origin
 rejected_steps=[x for x in regie.bundle(sid=ctx['sid'])['steps'] if x['payload'].get('command')=='L15-rejected-move'];assert any(v.get('kind')=='state_changes_preview' and v.get('decision')=='rejected' for step in rejected_steps for v in step['payload'].get('validations',[])),rejected_steps
 # A regular free-form conversation assembles its real actor-scoped temporal context.
 reply='Alice reformule les informations du registre qu’elle connaît.';start=len(calls)
 cmd('/action',{'actorId':ctx['alice']['actor'],'text':'Que puis-je confirmer de ce registre ?','expressionClass':'conversation'},ctx['alice'],'L15-context')
 actual=calls[start:];assert actual,'No actual supplier-boundary call captured'
 assert all('V2_PRIVATE' not in row['user_prompt']+row['system_prompt'] for row in actual)
 assert any(prose in row['user_prompt']+row['system_prompt'] for row in actual)
 answer=cmd('/round/question',{'actorId':ctx['bob']['actor'],'text':'Que sais-je de cet indice ?','topicId':'fact:consequence.clue.register'},ctx['bob'],'L15-question')['answer']
 assert 'V2_PRIVATE' in answer['answer']
 cmd('/round/share',{'actorId':ctx['bob']['actor'],'answerId':answer['id']},ctx['bob'],'L15-share')
 s=state();assert 'V2_PRIVATE' in json.dumps(view(ctx['alice']))
 count=len(s['canonicalTimeline']['events']);cmd('/round/share',{'actorId':ctx['bob']['actor'],'answerId':answer['id']},ctx['bob'],'L15-share');assert len(state()['canonicalTimeline']['events'])==count
 before=state();bad=c.post('/api/play/sessions/'+ctx['sid']+'/round/question',json={'actorId':ctx['bob']['actor'],'text':'secret'},headers={'X-Table-Capability':ctx['alice']['cap']});assert bad.status_code==403 and state()==before
 forbidden=c.post('/api/play/sessions/'+ctx['sid']+'/canonical-consequences',json={'family':'clue','consequenceId':'forbidden','data':{'label':'Forbidden'},'visibility':'actors','visibleActorIds':[ctx['alice']['actor']]},headers={'X-Table-Capability':ctx['alice']['cap'],'X-Command-Id':'L15-forbidden','X-Expected-Revision':str(authority_snapshot(ctx['sid'])['revision'])});assert forbidden.status_code==403 and state()==before
 captures=regie.bundle(sid=ctx['sid']); acquisition=next(x for x in captures['steps'] if x['payload'].get('command')=='L15-acquire'); private=next(x for x in captures['steps'] if x['payload'].get('command')=='L15-private-v2'); historical=captures['snapshots'][acquisition['after_id']]['state']; later=captures['snapshots'][private['after_id']]['state']; assert 'V2_PRIVATE' not in json.dumps(historical); assert 'V2_PRIVATE' in json.dumps(later); assert historical['canonicalConsequenceLedger']['records']['consequence.clue.register']['value']['text'].startswith('V1_PUBLIC')
 snap=cmd('/save',{'slotName':'L15-clue-checkpoint'},ctx['host'],'L15-save');ctx['checkpoint']=snap['sessionId'];ctx['savedState']=state();ctx['actPid']=os.getpid();save_private()
 result=summary({'clueCommittedFromSameSupplierResponse':True,'acquisitionReplayNoEffectOrInference':True,'aliceV1BeforeShare':True,'realAssembledContextV1Only':True,'departureOnlyMoveRefusedAndCaptured':True,'explicitShareV2':True,'shareReplayNoSecondEvent':True,'wrongActorRefused':403,'playerCannotCommitPrivateCanonical':403,'regieCapturedInstants':[acquisition['id'],private['id']],'historicalSnapshotV1NotReconstructedFromV2':True,'checkpoint':ctx['checkpoint']})
else:
 ctx=json.loads((RUN/'private-context.json').read_text());old=ctx['sid'];loaded=post('sessions/'+old+'/load-slot',{'slotName':'L15-clue-checkpoint','resumeKey':'L15-resume'},ctx['host']);ctx['sid']=loaded['sessionId'];assert ctx['sid'] not in (old,ctx['checkpoint'])
 # A new playable branch deliberately needs fresh capability bindings. Verify saved
 # seat/actor claims before using the same provisioning primitive as the Beta RPC.
 s=state()
 for name in ('alice','bob'):
  who=ctx[name];claim=next(x for x in s['tableSync']['seatClaims'] if x['seatId']==who['seat']);assert claim['actorId']==who['actor']
  who['cap']=issue_capability(ctx['sid'],role='player',seat_id=who['seat'],actor_id=who['actor'])['token']
 ctx['host']=post('sessions/'+ctx['sid']+'/authorize-manager',{'managerCode':'SYNTHETIC-L15-manager'})['operatorCapability']['token']
 assert s['canonicalConsequenceLedger']==ctx['savedState']['canonicalConsequenceLedger']
 assert s['actorBeliefRuntime']==ctx['savedState']['actorBeliefRuntime']
 assert 'V2_PRIVATE' in json.dumps(view(ctx['alice']))
 class Fixed:
  def randint(self,lo,hi):assert lo<=19<=hi;draws.append({'low':lo,'high':hi,'raw':19});return 19
 engine.random.SystemRandom=Fixed
 # The same typed requirement used by the absence witness now has a known clue.
 cmd('/action',{'actorId':ctx['alice']['actor'],'actionId':'search','expressionClass':'declared_intent','text':'J’examine le document pour établir sa provenance.'},ctx['alice'],'L15-use-action')
 pending=engine._pending_roll_requests(state());assert len(pending)==1,pending
 body={'actorId':ctx['alice']['actor'],'requestId':pending[0]['id'],'formula':pending[0]['formula']}
 rev=authority_snapshot(ctx['sid'])['revision'];cmd('/roll',body,ctx['alice'],'L15-use-roll');end=state()
 assert end['scene']['status']=='resolved',end['scene']
 n=len(calls);post('sessions/'+ctx['sid']+'/roll',body,ctx['alice']['cap'],'L15-use-roll',rev);assert state()==end and len(calls)==n
 denied=c.get('/api/play/sessions/'+ctx['sid']+'/view',headers={'X-Table-Capability':'outside'});assert denied.status_code in (401,403)
 # Consultation and diagnostic export are reads; no provider invocation or fiction change.
 before=state();reads=len(calls);view(ctx['alice']);view(ctx['bob']);assert state()==before and len(calls)==reads
 result=summary({'originalSession':old,'checkpoint':ctx['checkpoint'],'freshSession':ctx['sid'],'savedClueIdentityAndBeliefsPreserved':True,'sourceBranchPreserved':engine._load_session_state(old)==ctx['savedState'],'canonicalClueKnownRequirementSatisfied':True,'scene':{k:end['scene'].get(k) for k in ('objective','location','progress','clockTarget','status','completionRequiredClue')},'actorIdentityBiographyPreserved':all(engine._get_actor_by_id(s,ctx[name]['actor']).get('biography')==engine._get_actor_by_id(ctx['savedState'],ctx[name]['actor']).get('biography') for name in ('alice','bob')),'drawsConsumed':draws,'authoritativeRoll':end.get('lastResolution',{}).get('roll'),'progressionAfterUse':engine._get_actor_by_id(end,ctx['alice']['actor']).get('progression'),'rollReplayNoEffectOrInference':True,'outsideRefused':denied.status_code,'readOnlyProjection':True,'pidDifferent':os.getpid()!=ctx['actPid']})
(RUN/(phase+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False))
