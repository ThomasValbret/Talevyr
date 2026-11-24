import os,sys,json
sys.path.insert(0,'/opt/Talevyr-lot-e');os.environ['DB_PATH']='/tmp/eprobe.sqlite';os.environ['TALEVYR_SERVER_PROFILE']='rpg';os.environ['TALEVYR_CREDENTIALS_FILE']='/tmp/eprobe-creds.json'
from fastapi.testclient import TestClient
import main
from branch_demo import engine
from branch_demo.session_authority import authority_snapshot
c=TestClient(main.app)
r=c.post('/api/play/bootstrap',json={'campaignName':'E','humanPlayers':1,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'rulesetId':'graphwrite_edge','language':'fr','managerCode':'Ehost','joinCode':'Ejoin','seed':779})
assert r.status_code==200,r.text
a=r.json();sid=a['sessionId'];host=a['operatorCapability']['token'];j=c.post(f'/api/play/sessions/{sid}/lobby/join',json={'seatName':'Alice','password':'Ejoin'}).json();print(j.keys());aid=j['joinedActorId'];token=j['playerCapability']['token'];st=engine._load_session_state(sid);print(st['scene']['status'],st['lobby']['phase']);print(st['actors']['humans'][0]['rulesSheet']['skills']);npc=st['actors']['npcs'][0];npc['currentLocation']=st['scene']['location'];st['scene']['flowMode']='free';st['scene']['clockTarget']=100;engine._sessions_api().update_session_workspace_state(sid,json.dumps(st))
r=c.post(f'/api/play/sessions/{sid}/action',json={'actorId':aid,'text':'Je frappe '+npc['name']+'.','targetActorId':npc['id']},headers={'X-Table-Capability':token,'X-Command-Id':'E-first-command','X-Expected-Revision':str(authority_snapshot(sid)['revision'])});print(r.status_code,r.text[:1200])
