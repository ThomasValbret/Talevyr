import os,sys,json,time
from pathlib import Path
root=Path('/opt/Talevyr-lot-d');sys.path.insert(0,str(root))
os.environ['DB_PATH']='/tmp/lot-d-probe.sqlite';os.environ['TALEVYR_CREDENTIALS_FILE']='/tmp/lot-d-creds.json'
from fastapi.testclient import TestClient
import main
from branch_demo import engine,providers
# Reuse only deterministic external provider responses from historical fixture.
import importlib.util
p=root/'tests/test_v254_provider_recovery_first_scenario_plan.py'
s=p.read_text(); chunk=s[s.index('    def fake_call_chat_provider'):s.index("    monkeypatch.setattr(providers")]
ns={'json':json,'ProviderCallError':providers.ProviderCallError};exec('if True:\n'+chunk,ns)
original=ns['fake_call_chat_provider']
def fake(**kw):
 if 'refine_npc_and_cast' in kw['user_prompt']: raise providers.ProviderCallError('D panne synthétique distribution')
 return original(**kw)
engine.call_chat_provider=providers.call_chat_provider=fake
c=TestClient(main.app)
def req(path,body,token=''):
 r=c.post('/api/play/'+path,json=body,headers={'X-Table-Capability':token}); assert r.status_code==200,r.text;return r.json()
v=req('provider/validate',{'provider':'ollama','model':'good-scenario-model','baseUrl':'http://127.0.0.1:11434'})
a=req('bootstrap',{'campaignName':'D neuve','humanPlayers':1,'aiPlayers':0,'npcEnabled':True,'stagedLaunch':True,'provider':'ollama','model':'good-scenario-model','baseUrl':'http://127.0.0.1:11434','providerValidationToken':v['token'],'language':'fr','managerCode':'D-host','joinCode':'D-join','setupVoteCategories':[],'asyncPreparationSpeed':'test','embeddingPlan':{'enabled':False}})
sid=a['sessionId'];token=a['operatorCapability']['token'];print(sid,flush=True)
time.sleep(3)
print(json.dumps(engine._load_session_state(sid)['asyncPreparation'],ensure_ascii=False,indent=2))
Path('/tmp/d-context.json').write_text(json.dumps({'sid':sid,'token':token}))
