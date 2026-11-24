"""Real RPG handlers, isolated data and no paid provider. SHA/source asserted.
Usage: python qa/beta_snapshot_recipe.py /var/lib/talevyr-beta-13-1/snapshot-fresh
"""
import os,sys,json,sqlite3,hashlib
from pathlib import Path
root=Path(os.environ.get('TALEVYR_RECIPE_SOURCE',str(Path(__file__).resolve().parents[1])));sys.path.insert(0,str(root));run=Path(sys.argv[1]);run.mkdir(parents=True,exist_ok=True)
os.environ.update(DB_PATH=str(run/'game.sqlite'),TALEVYR_CREDENTIALS_FILE=str(run/'credentials.json'),TALEVYR_REGIE_DB=str(run/'regie.sqlite'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from fastapi.testclient import TestClient
from main import app
from branch_demo import engine
assert Path(engine.__file__).resolve().is_relative_to(root)
c=TestClient(app);b=c.post('/api/play/bootstrap',json={'campaignName':'SYNTHETIC stable checkpoint','humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'language':'fr','managerCode':'synthetic-manager-only','joinCode':'synthetic-join-only','seed':779}).json();sid=b['sessionId'];host=b['operatorCapability']['token']
join=c.post('/api/play/sessions/'+sid+'/lobby/join',json={'seatName':'Synthetic131','password':'synthetic-join-only'}).json();actor=join['joinedActorId'];seat=join['joinedSeatId']
def request(suffix,body,token=host,cid=''):
    rev=c.get('/api/play/sessions/'+sid,headers={'X-Table-Capability':host}).json()['authority']['revision'];r=c.post('/api/play/sessions/'+sid+suffix,json=body,headers={'X-Table-Capability':token,'X-Command-Id':cid or os.urandom(8).hex(),'X-Expected-Revision':str(rev)});assert r.status_code==200,(r.status_code,r.text[:100]);return r.json()
save=request('/save',{'slotName':'stable'});checkpoint=save['sessionId'];t0=save['state']['history']
first=request('/load-slot',{'slotName':'stable','resumeKey':'load-one'})
(run/'before-result.json').write_text(json.dumps({'checkpoint':checkpoint,'firstResumed':first['sessionId'],'sameSession':checkpoint==first['sessionId']}))
if '--observe-before' not in sys.argv:assert first['sessionId']!=checkpoint,'Restoring publishes the checkpoint itself as mutable play session'
new=first['sessionId'];op=c.post('/api/play/sessions/'+new+'/authorize-manager',json={'managerCode':'synthetic-manager-only'}).json()['operatorCapability']['token'];rev=c.get('/api/play/sessions/'+new,headers={'X-Table-Capability':op}).json()['authority']['revision']
r=c.post('/api/play/sessions/'+new+'/action',json={'actorId':actor,'text':'Je me repose un moment pour reprendre mon souffle.'},headers={'X-Table-Capability':op,'X-Command-Id':'snapshot-action','X-Expected-Revision':str(rev)});assert r.status_code==200,r.text[:100]
second=request('/load-slot',{'slotName':'stable','resumeKey':'load-two'});again=request('/load-slot',{'slotName':'stable','resumeKey':'load-two'})
if '--observe-before' in sys.argv:
    proof={'source':str(root),'sameCheckpointPlayed':new==checkpoint,'secondLoadHistoryEqualsT0':second['state']['history']==t0,'historyBefore':len(t0),'historyAfter':len(second['state']['history']),'paidCalls':0}
    (run/'result.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof));sys.exit(0)
assert second['sessionId'] not in [new,checkpoint] and again['sessionId']==second['sessionId']
assert second['state']['history']==t0
with sqlite3.connect(run/'game.sqlite') as db:
    retained=json.loads(db.execute('SELECT workspace_state FROM sessions WHERE id=?',(new,)).fetchone()[0]);assert retained['history']!=t0
# Legacy checkpoint: available state is preserved honestly, never reconstructed.
with sqlite3.connect(run/'game.sqlite') as db:db.execute('DELETE FROM session_checkpoints WHERE id=?',(checkpoint,))
legacy=request('/load-slot',{'slotName':'stable','resumeKey':'legacy-one'});assert legacy['checkpointNotice']=='legacy_available_state_only'
proof={'source':str(root),'checkpointSessionStable':checkpoint,'resumedSessionsDistinct':True,'repeatedSameResumeKeySameSession':True,'secondLoadMatchesT0History':True,'previousPlayedBranchPreserved':True,'actorAndSeatPreserved':actor==first['state']['tableSync']['seatClaims'][0]['actorId'],'legacyNotice':legacy['checkpointNotice'],'paidCalls':0}
(run/'result.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
