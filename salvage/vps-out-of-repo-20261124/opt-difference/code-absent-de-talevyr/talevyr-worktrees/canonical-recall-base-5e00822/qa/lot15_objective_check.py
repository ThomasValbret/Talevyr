"""Public RPG objective witness; providers disabled, raw dice fixed, isolated before imports."""
import os,sys,json,hashlib
from pathlib import Path
RUN=Path(sys.argv[1]).resolve();assert str(RUN).startswith('/var/lib/talevyr-lot15/');RUN.mkdir(parents=True,exist_ok=True,mode=0o700)
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1',TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'transport'))
SOURCE=Path(os.environ.get('TALEVYR_RECIPE_SOURCE',str(Path(__file__).resolve().parents[1]))).resolve();sys.dont_write_bytecode=True;sys.path.insert(0,str(SOURCE))
from fastapi.testclient import TestClient
from main import app
from branch_demo import engine
from branch_demo.session_authority import authority_snapshot
from db.sessions import update_session_workspace_state
assert Path(engine.__file__).resolve().is_relative_to(SOURCE)
c=TestClient(app);r=c.post('/api/play/bootstrap',json={'campaignName':'SIMULATION Lot15 objective','humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'settingGenre':'fantasy','rulesetId':'graphwrite_adventure','language':'fr','managerCode':'SYNTHETIC-L15-manager','joinCode':'SYNTHETIC-L15-join','seed':1515,'embeddingPlan':{'enabled':False}});assert r.status_code==200,r.text[:200]
b=r.json();sid=b['sessionId'];host=b['operatorCapability']['token'];j=c.post('/api/play/sessions/'+sid+'/lobby/join',json={'seatName':'Alice','password':'SYNTHETIC-L15-join'}).json();aid=j['joinedActorId'];cap=j['playerCapability']['token']
s=engine._load_session_state(sid);s['scene'].update(objective='Établir la provenance du relevé acquis',progress=4,threat=0,clockTarget=5,status='active',completionRequiredClue={'consequenceId':'releve_horaire','actorId':aid});update_session_workspace_state(sid,json.dumps(s))
if '--known' in sys.argv:
 r=c.post('/api/play/sessions/'+sid+'/canonical-consequences',json={'family':'clue','consequenceId':'releve_horaire','actorId':aid,'visibility':'actors','visibleActorIds':[aid],'data':{'label':'Relevé consulté','text':'Le relevé décrit le créneau observé.','informationKind':'document'}},headers={'X-Table-Capability':host,'X-Command-Id':'L15-known-clue','X-Expected-Revision':str(authority_snapshot(sid)['revision'])});assert r.status_code==200,r.text[:200]
def post(path,body,key):
 rev=authority_snapshot(sid)['revision'];r=c.post('/api/play/sessions/'+sid+path,json=body,headers={'X-Table-Capability':cap,'X-Command-Id':key,'X-Expected-Revision':str(rev)});assert r.status_code==200,r.text[:200];return r.json()
post('/action',{'actorId':aid,'actionId':'search','expressionClass':'declared_intent','text':'J’examine le document pour établir sa provenance.'},'L15-examine')
s=engine._load_session_state(sid);pending=engine._pending_roll_requests(s);assert pending,pending
class Fixed:
 def randint(self,lo,hi):assert lo<=19<=hi;return 19
engine.random.SystemRandom=Fixed
before=engine._load_session_state(sid);a=engine._get_actor_by_id(before,aid)
post('/roll',{'actorId':aid,'requestId':pending[0]['id'],'formula':pending[0]['formula']},'L15-roll')
after=engine._load_session_state(sid);a2=engine._get_actor_by_id(after,aid)
proof={'source':engine.__file__,'clueAbsent':not bool((after.get('canonicalConsequenceLedger') or {}).get('records',{}).get('consequence.clue.releve-horaire')),'sceneStatus':after['scene']['status'],'progress':after['scene']['progress'],'target':after['scene']['clockTarget'],'blockingReason':after['scene'].get('completionBlockedBy'),'xpBefore':a.get('progression'),'xpAfter':a2.get('progression'),'lastResolution':after.get('lastResolution'),'realProviderCalls':0}
(RUN/'result.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps({k:proof[k] for k in ['clueAbsent','sceneStatus','progress','target','blockingReason','realProviderCalls']}))
if '--expect-fixed' in sys.argv:
 if '--known' in sys.argv:assert proof['sceneStatus']=='resolved' and proof['blockingReason'] is None
 else:assert proof['sceneStatus']=='active' and proof['blockingReason']=='canonical_clue_not_known'
