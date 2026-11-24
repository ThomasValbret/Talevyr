"""Root-only, 0 USD diagnostic replay of the captured fifth contribution.

All stores are copied from the isolated lot17 stage into a unique private child;
no active-beta store, source credential or source data is modified. Only the
external provider sender is doubled. The new attempts are marked simulation.
The original failure is NOT reproduced by the successful replay; its cause
remains open. Existing snapshot IDs identify the historical evidence exactly.
"""
import os,json,sqlite3,sys,threading,time,uuid
from pathlib import Path
assert os.geteuid()==0,'Private isolated stores require root; never use a live identity.'
BASE=Path('/var/lib/talevyr-lot17/replay-repair-diagnostic');BASE.mkdir(parents=True,exist_ok=True,mode=0o700)
ROOT=BASE/('full-'+uuid.uuid4().hex);ROOT.mkdir(mode=0o700);CONTROL=ROOT/'control';CONTROL.mkdir(mode=0o700)
os.umask(0o077)
# Independent online backups for an isolated replay, not a global snapshot.
for name in ['control.sqlite','finance.sqlite']:
    src=sqlite3.connect('file:/var/lib/talevyr-lot17/stage/control/'+name+'?mode=ro',uri=True)
    dst=sqlite3.connect(CONTROL/name);src.backup(dst);dst.close();src.close()
os.environ.update(DB_PATH=str(ROOT/'game.sqlite'),TALEVYR_REGIE_DB=str(ROOT/'diagnostics.sqlite'),TALEVYR_BETA_ROOT=str(CONTROL),TALEVYR_BETA_SPACES=str(ROOT/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(ROOT/'transport'),TALEVYR_CREDENTIALS_FILE=str(ROOT/'credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1',TALEVYR_LOT14_SIMULATION='1',TALEVYR_PROVIDER_SOCKET=str(ROOT/'provider.sock'),TALEVYR_BRIDGE_FILE=str(ROOT/'bridge'),TALEVYR_REGIE_RUN='isolated-replay17-'+ROOT.name)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
source=sqlite3.connect('file:/var/lib/talevyr-lot17/stage/spaces/dce07b56-c6ca-44a2-b06e-0c212d4faef0/data/diagnostics.sqlite?mode=ro',uri=True);source.row_factory=sqlite3.Row
step=source.execute("SELECT * FROM steps WHERE id='1e16ca1b8e2d4768a7c49dfa31acf990'").fetchone();payload=json.loads(step['payload']);before=json.loads(source.execute('SELECT payload FROM snapshots WHERE id=?',(step['before_id'],)).fetchone()[0]);state=before['state'];context=payload['beta']
from fastapi.testclient import TestClient
import main
from branch_demo import engine,providers,regie
from branch_demo.session_authority import authority_snapshot
from db.sessions import update_session_workspace_state
from beta import store,finance,provider_transport
# Synthetic secret contents only; no historical source key is read or copied.
with finance.db() as c:
    for row in c.execute('SELECT id FROM credentials'):finance.write_secret(row[0],'SYNTHETIC17-EXTERNAL-ONLY-NO-REAL-CREDENTIAL')
bridge='SYNTHETIC17-'+uuid.uuid4().hex+uuid.uuid4().hex
(ROOT/'bridge').write_text(bridge);sp=store.SPACES_ROOT/context['space'];sp.mkdir(parents=True);(sp/'bridge').write_text(bridge)
class Context:
    async def __call__(self,scope,receive,send):
        scope.setdefault('state',{})['beta_context']=context
        await main.app(scope,receive,send)
c=TestClient(Context())
b=c.post('/api/play/bootstrap',json={'campaignName':'ISOLATED fulltransport17 captured replay','humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'joinCode':'SYNTHETIC17-join','managerCode':'SYNTHETIC17-manager','embeddingPlan':{'enabled':False},'seed':1717}).json();sid=b['sessionId']
j=c.post('/api/play/sessions/'+sid+'/lobby/join',json={'seatName':'Alice','password':'SYNTHETIC17-join'}).json()
state['sessionId']=sid;state['projectId']=b['projectId'];state['meta']['projectId']=b['projectId'];state['meta']['sessionId']=sid
fresh=engine._load_session_state(sid);state['tableSync']=fresh['tableSync'];update_session_workspace_state(sid,json.dumps(state))
with store.db() as cp:cp.execute('UPDATE parties SET native=? WHERE id=?',(sid,context['party']))
network=[];faults=[]
original=engine._record_runtime_fault_event
engine._record_runtime_fault_event=lambda *a,**kw:(faults.append(regie.clean(kw)),original(*a,**kw))[1]
def sender(wire,secret,timeout):
    assert secret=='SYNTHETIC17-EXTERNAL-ONLY-NO-REAL-CREDENTIAL'
    network.append({'bytes':len(json.dumps(wire).encode()),'model':wire['model'],'mode':wire.get('service_tier')})
    return {'model':wire['model'],'service_tier':wire['service_tier'],'choices':[{'message':{'content':'Vous reprenez l’appui en tenant compte des marques. Le banc reste fermé à l’eau et personne ne prétend encore que la réparation soit achevée. Aster observe votre travail et attend la vérification du joint.<state_changes>[]</state_changes>'},'finish_reason':'stop'}],'usage':{'prompt_tokens':1,'completion_tokens':1}}
provider_transport.send_once=sender
import uvicorn
server=uvicorn.Server(uvicorn.Config(provider_transport.app,uds=str(ROOT/'provider.sock'),log_level='critical',access_log=False))
thread=threading.Thread(target=server.run,daemon=True);thread.start()
for _ in range(100):
    if server.started:break
    time.sleep(.02)
assert server.started
rev=authority_snapshot(sid)['revision']
response=c.post('/api/play/sessions/'+sid+'/action',json=payload['request'],headers={'X-Table-Capability':j['playerCapability']['token'],'X-Command-Id':'full-transport-replay17','X-Expected-Revision':str(rev)})
s=engine._load_session_state(sid)
with finance.db() as db:
    attempts=[{'id':r['id'],'status':r['status'],'context':json.loads(r['context'])} for r in db.execute("SELECT a.id,a.status,f.context FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE f.command='full-transport-replay17'")]
result={'sourceStep':step['id'],'sourceBefore':step['before_id'],'sourceSha':payload['applicationSha'],'isolation':str(ROOT),'simulatedBoundary':'only provider_transport.send_once; normal transport HTTP route, instance authentication, reserve, engage and finish','http':response.status_code,'paidCalls':0,'externalSimulatedCalls':network,'faultsBeforeRollback':faults,'lastResolution':s.get('lastResolution'),'attempts':attempts,'diagnosticLast':s.get('runtimeFaultContainment',{}).get('lastEvent')}
(ROOT/'result.json').write_text(json.dumps(regie.clean(result),ensure_ascii=False,indent=2));print(json.dumps({'proof':str(ROOT/'result.json'),'http':response.status_code,'simulatedCalls':len(network),'paidCalls':0,'resolution':s.get('lastResolution',{}).get('phase')}));server.should_exit=True;thread.join(5)
