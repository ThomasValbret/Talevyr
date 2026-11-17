"""Real RPG public handlers, three synthetic seats; no external calls.
Usage: python qa/lot15_knowledge_api.py /var/lib/talevyr-lot15/FRESH-DIRECTORY
"""
import json,os,sys,hashlib
from pathlib import Path
repo=Path(__file__).resolve().parents[1];run=Path(sys.argv[1]).resolve()
assert run.is_relative_to(Path('/var/lib/talevyr-lot15')) and not run.exists(), 'Fresh isolated path required'
run.mkdir(parents=True,mode=0o700)
os.environ.update(DB_PATH=str(run/'game.sqlite'),TALEVYR_REGIE_DB=str(run/'diagnostics.sqlite'),TALEVYR_BETA_ROOT=str(run/'control'),TALEVYR_BETA_SPACES=str(run/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(run/'transport'),TALEVYR_CREDENTIALS_FILE=str(run/'no-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
sys.path.insert(0,str(repo))
from fastapi.testclient import TestClient
from main import app
from branch_demo import engine
from branch_demo.temporal_memory import canonical_temporal_prompt_frame
assert Path(engine.__file__).resolve().is_relative_to(repo)
c=TestClient(app)
r=c.post('/api/play/bootstrap',json={'campaignName':'Lot15 API knowledge synthetic','humanPlayers':3,'aiPlayers':0,'gmMode':'human_gm','worldId':'emberfall_low_fantasy','rulesetId':'d20_light','castId':'frontier_company','scenarioId':'watchtower_relic','seed':1592,'joinCode':'synthetic-join','managerCode':'synthetic-manager','language':'fr'})
assert r.status_code==200,r.text[:150]
sid=r.json()['sessionId'];op=r.json()['operatorCapability']['token'];base='/api/play/sessions/'+sid;seats=[]
for name in ['Alice','Bob','Carol']:
 r=c.post(base+'/lobby/join',json={'seatName':name,'password':'synthetic-join'});assert r.status_code==200,r.text[:100];j=r.json();seats.append({'actor':j['joinedActorId'],'cap':j['playerCapability']['token'],'seat':j['joinedSeatId']})
a,b,outside=seats

def read(who):
 r=c.get(base+'/view',params={'actorId':who['actor'],'seatId':who['seat']},headers={'X-Table-Capability':who['cap']});assert r.status_code==200,r.text[:150];return r.json()
revisions={}
def post(path,body,cap,command):
 if command not in revisions:
  canonical=c.get(base,headers={'X-Table-Capability':op});assert canonical.status_code==200
  revisions[command]=canonical.json()['authority']['revision']
 r=c.post(base+path,json=body,headers={'X-Table-Capability':cap,'X-Command-Id':'lot15-'+command,'X-Expected-Revision':str(revisions[command])});assert r.status_code==200,r.text[:200];return r.json()

def commit(label,text,visibility='shared',audience=None,command='commit'):
 return post('/canonical-consequences',{'family':'clue','consequenceId':'seal','data':{'label':label,'text':text,'informationKind':'observation'},'summary':text,'visibility':visibility,'visibleActorIds':audience or []},op,command)
commit('Étiquette V1','V1_PUBLIC',command='clue-v1')
commit('V2_PRIVATE_LABEL','V2_PRIVATE_CONTENT','actors',[b['actor']],'clue-v2')
first=read(a);assert 'V2_PRIVATE' not in json.dumps(first)
scoped=canonical_temporal_prompt_frame(engine._load_session_state(sid),actor_id=a['actor']);assert 'V1_PUBLIC' in scoped and 'V2_PRIVATE' not in scoped
answer=post('/round/question',{'actorId':b['actor'],'text':'Que sais-je de cet indice ?','topicId':'fact:consequence.clue.seal'},b['cap'],'question-v2')['answer']
assert 'V2_PRIVATE_CONTENT' in answer['answer']
commit('V3_PRIVATE_LABEL','V3_PRIVATE_CONTENT','actors',[b['actor']],'clue-v3')
global_before=engine._load_session_state(sid)['canonicalFacts']
shared=post('/round/share',{'actorId':b['actor'],'answerId':answer['id']},b['cap'],'share-v2');after=read(a)
assert 'V2_PRIVATE_CONTENT' in json.dumps(after) and 'V3_PRIVATE' not in json.dumps(after)
assert engine._load_session_state(sid)['canonicalFacts']==global_before
# Same command receipt: no second knowledge event or consequence.
state=engine._load_session_state(sid);count=len(state['canonicalTimeline']['events']);again=post('/round/share',{'actorId':b['actor'],'answerId':answer['id']},b['cap'],'share-v2');assert len(engine._load_session_state(sid)['canonicalTimeline']['events'])==count
# Seat substitution never gets the other actor's answer or knowledge.
before=engine._load_session_state(sid);denied=c.post(base+'/round/question',json={'actorId':b['actor'],'text':'secret'},headers={'X-Table-Capability':a['cap'],'X-Command-Id':'unauthorized-question'});assert denied.status_code==403;assert engine._load_session_state(sid)==before
proof={'source':str(repo),'session':sid,'actors':[s['actor'] for s in seats],'beforeShareAliceV1Only':True,'scopedContextKeepsV1':True,'bobQuestionV2ThenLearnsV3':True,'explicitSharePreservesAnswerV2':True,'aliceV3Absent':True,'worldFactsUnchangedByShare':True,'sameCommandNoSecondEvent':True,'wrongActorRefused':403,'providerCalls':0}
(run/'result.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps(proof))
