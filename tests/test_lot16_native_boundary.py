"""Real native handlers; private probes never replay commands or write state."""
import os,json,sqlite3,copy
from pathlib import Path
import pytest
RUN=Path('/var/lib/talevyr-lot16/native-tests')/str(os.getpid());RUN.mkdir(parents=True,exist_ok=True,mode=0o700)
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'transport'),TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from fastapi.testclient import TestClient
import main
from branch_demo import engine
from branch_demo.session_authority import authority_snapshot,AuthorityForbidden
from beta.native_status import contribution_context_snapshot,contribution_receipt_snapshot
from beta.contribution_context import observations_from_projection,dependencies_from_projection
from db.sessions import update_session_workspace_state

@pytest.fixture
def game():
 c=TestClient(main.app)
 b=c.post('/api/play/bootstrap',json={'campaignName':'SIMULATION16 native','humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'joinCode':'SYNTHETIC16-join','managerCode':'SYNTHETIC16-host','embeddingPlan':{'enabled':False},'seed':1616}).json();sid=b['sessionId'];people=[]
 for name in ('Alice','Bob'):
  j=c.post('/api/play/sessions/'+sid+'/lobby/join',json={'seatName':name,'password':'SYNTHETIC16-join'}).json();people.append({'actor':j['joinedActorId'],'cap':j['playerCapability']['token'],'seat':j['joinedSeatId']})
 return c,sid,b['operatorCapability']['token'],people

def dump_db():
 with sqlite3.connect(RUN/'game.sqlite') as c:return list(c.iterdump())

def test_native_context_matches_real_player_projection_and_is_read_only(game):
 c,sid,host,people=game;a=people[0]
 v=c.get('/api/play/sessions/'+sid+'/view',params={'actorId':a['actor'],'seatId':a['seat']},headers={'X-Table-Capability':a['cap']}).json()
 before=dump_db();p=contribution_context_snapshot(sid,a['actor'],'scene',{})
 assert p['revision']==v['authority']['revision']
 assert p['dependencies']==dependencies_from_projection(v,a['actor'],{},'scene')
 assert dump_db()==before
 # Mere action progression/revision is not a semantic dependency.
 v2=copy.deepcopy(v);v2['state']['scene']['progress']=99;v2['authority']['revision']+=4
 assert dependencies_from_projection(v,a['actor'],{},'scene')==dependencies_from_projection(v2,a['actor'],{},'scene')


def test_waiting_roll_and_initiative_do_not_execute_or_progress(game):
 c,sid,host,people=game;a,b=people
 s=engine._load_session_state(sid);s['scene'].update(status='active',flowMode='round_strict',activeActorId=a['actor']);s['runtimeTurnState'].update(activeActorId=a['actor'],phase='awaiting_action');s['runtimeTurnState']['reactionWindow']={'open':False}
 update_session_workspace_state(sid,json.dumps(s));before=dump_db()
 probe=contribution_context_snapshot(sid,b['actor'],'scene',{})
 assert not probe['eligible'] and probe['code']=='initiative';assert dump_db()==before
 assert contribution_context_snapshot(sid,b['actor'],'private_question',{})['eligible']
 s['rollArbitration']={'pendingRequests':[{'id':'synthetic-request','actorId':a['actor'],'status':'pending','formula':'1d20','visibility':'public'}]};update_session_workspace_state(sid,json.dumps(s));before=dump_db()
 probe=contribution_context_snapshot(sid,b['actor'],'scene',{})
 assert not probe['eligible'] and probe['code']=='human_roll';assert dump_db()==before


def test_completed_private_receipt_is_own_frozen_answer_not_current_state(game):
 c,sid,host,people=game;a,b=people
 base='/api/play/sessions/'+sid
 def cmd(suffix,body,cap,key):
  r=c.post(base+suffix,json=body,headers={'X-Table-Capability':cap,'X-Command-Id':key,'X-Expected-Revision':str(authority_snapshot(sid)['revision'])});assert r.status_code==200,r.text;return r.json()
 def clue(text):return cmd('/canonical-consequences',{'family':'clue','consequenceId':'frozen-answer','visibility':'actors','visibleActorIds':[a['actor']],'data':{'label':'Registre','text':text}},host,'clue-'+text)
 clue('V1_PRIVATE16');answer=cmd('/round/question',{'actorId':a['actor'],'text':'Que sais-je du registre ?','topicId':'fact:consequence.clue.frozen-answer'},a['cap'],'native-question16')
 clue('V2_PRIVATE16');before=dump_db();receipt=contribution_receipt_snapshot(sid,'native-question16',a['actor'],a['cap'])
 assert receipt['commandStatus']=='completed'
 assert receipt['result']['answer']==answer['answer']
 assert 'V1_PRIVATE16' in json.dumps(receipt) and 'V2_PRIVATE16' not in json.dumps(receipt)
 assert 'state' not in receipt['result'] and dump_db()==before
 with pytest.raises(AuthorityForbidden):contribution_receipt_snapshot(sid,'native-question16',b['actor'],b['cap'])
 assert dump_db()==before


def test_unknown_receipt_never_creates_command_or_recovers_lease(game):
 c,sid,host,people=game;a=people[0];before=dump_db()
 assert contribution_receipt_snapshot(sid,'never-sent16',a['actor'],a['cap'])['commandStatus']=='not_recorded'
 assert dump_db()==before
