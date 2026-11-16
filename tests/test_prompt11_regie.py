import json, os, sqlite3, uuid
from pathlib import Path
import pytest
from branch_demo import regie

@pytest.fixture
def capture(tmp_path,monkeypatch):
    monkeypatch.setenv('TALEVYR_REGIE_DB',str(tmp_path/'diagnostic.db'))
    monkeypatch.setenv('TALEVYR_ATTEMPT_LIMIT','80');monkeypatch.setenv('TALEVYR_BUDGET_USD','1')
    return tmp_path

def payload():return {'model':'gpt-6-luna','messages':[{'role':'user','content':'Bonjour'}],'max_completion_tokens':200}
def response():return {'model':'gpt-6-luna','service_tier':'flex','usage':{'prompt_tokens':100,'completion_tokens':20,'prompt_tokens_details':{'cached_tokens':10},'completion_tokens_details':{'reasoning_tokens':5}},'choices':[{'finish_reason':'stop','message':{'content':'Bonjour'}}]}

def test_budget_persists_and_unknown_holds_reservation(capture,monkeypatch):
    monkeypatch.setenv('TALEVYR_ATTEMPT_LIMIT','2')
    a,_=regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    regie.finish_attempt(a,error=TimeoutError('interruption'))
    assert regie.budget()['outstandingReservationsUSD']>0
    b,_=regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    regie.finish_attempt(b,response())
    assert regie.budget()['attempts']==2
    with pytest.raises(RuntimeError):regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    assert regie.budget()['estimatedUpperUSD']==pytest.approx((90*.125+10*.005+20*.25)/1e6)

def test_dollar_guard_before_send(capture,monkeypatch):
    monkeypatch.setenv('TALEVYR_BUDGET_USD','0.000001')
    with pytest.raises(RuntimeError):regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    assert regie.budget()['attempts']==0

def test_cancel_late_response_retained_not_applied(capture):
    a,_=regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    with regie.db() as c:c.execute('UPDATE attempts SET cancelled=1 WHERE id=?',(a,))
    with pytest.raises(RuntimeError,match='annulation'):regie.finish_attempt(a,response())
    with regie.db() as c:
        row=c.execute('SELECT * FROM attempts WHERE id=?',(a,)).fetchone()
        assert row['status']=='not_applied' and json.loads(row['payload'])['response']==response()

@pytest.mark.parametrize('hours',[5,53])
def test_long_wait_product_distinct_from_timeout(capture,monkeypatch,hours):
    p=regie.policy('scenario_plan');p.update(acceptedWaitSeconds=hours*3600,requestTimeoutSeconds=17)
    assert regie.wait_state(0,p,hours*3600-1)=='attente acceptée'
    assert 'dépassée' in regie.wait_state(0,p,hours*3600+1)
    token=regie.CURRENT.set({'policy':p})
    try:
        a,timeout=regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
        assert timeout==17
        with regie.db() as c:c.execute("UPDATE attempts SET started='2026-11-01T00:00:00+00:00' WHERE id=?",(a,))
        monkeypatch.setattr(regie,'utc',lambda:'2026-11-05T00:00:00+00:00')
        with pytest.raises(RuntimeError,match='échéance'):regie.finish_attempt(a,response())
    finally:regie.CURRENT.reset(token)

def test_relevance_not_technical_revision(capture):
    a={'revision':1,'state':{'lobby':{'selected':{'world':'a'}},'turn':1}}
    b={'revision':2,'state':{'lobby':{'selected':{'world':'a'}},'turn':1,'tablePacing':{'seconds':80}}}
    assert regie.signature(a)==regie.signature(b)
    b['state']['lobby']['selected']['world']='b'
    assert regie.signature(a)!=regie.signature(b)

def test_scrub_and_final_parameters(capture):
    assert regie.clean({'managerCode':'secret','maxTokens':50})=={'managerCode':'[expurgé]','maxTokens':50}
    assert regie.clean({'partyCode':{'managerCopyLine':'HOST PRIVATE JOIN PRIVATE'}})['partyCode']['managerCopyLine']=='[expurgé]'
    assert set(regie.clean({'tableUrlWithCode':'/table?joinCode=PRIVATE','playerUrlWithCode':'/player?code=PRIVATE','copyLine':'PRIVATE'}).values())=={'[expurgé]'}
    p=payload();a,t=regie.begin_attempt(p,'https://api.openai.com/v1/chat/completions',2)
    assert p['service_tier']=='flex' and p['reasoning_effort']=='none' and t==90
    assert regie.budget()['attempts']==1

def test_operator_routes_and_export_are_pure(capture,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(capture/'game.sqlite'));monkeypatch.setenv('TALEVYR_SERVER_PROFILE','rpg')
    from fastapi.testclient import TestClient
    import main
    from branch_demo.admin import configure_admin_password,login_admin
    configure_admin_password('isolated-test-owner')
    token=login_admin('isolated-test-owner')['token']
    client=TestClient(main.app)
    with regie.db() as c:
        snap=regie.put_snapshot(c,{'state':{'hiddenTruth':'<script>alert(1)</script>','managerCode':'never-export'}})
        c.execute('INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?)',('step','test','campaign','POST',regie.utc(),regie.utc(),snap,snap,'{}'))
    for path in ['/api/play/regie','/api/play/regie/export.html','/api/play/regie/export.json']:
        assert client.get(path).status_code==403
        assert client.get(path,headers={'X-Table-Capability':'ordinary-player'}).status_code==403
    headers={'X-Admin-Token':token}
    before=Path(os.environ['DB_PATH']).read_bytes()
    view=client.get('/api/play/regie',headers=headers);assert view.status_code==200
    out=client.get('/api/play/regie/export.html',headers=headers).text
    assert 'never-export' not in out and '<script>alert(1)</script>' not in out
    assert '\\u003cscript' in out
    assert client.post('/api/play/regie/steps/step/annotations',json={'observation':'Vérifier le contexte'},headers=headers).status_code==200
    assert Path(os.environ['DB_PATH']).read_bytes()==before
    assert regie.budget()['attempts']==0

def test_movement_still_requires_grounded_evidence(capture):
    from branch_demo.state_changes import apply_changes, instruction
    state={'actors':{'humans':[{'id':'p','name':'Voyageur','type':'human','currentLocation':'Entrée','inventory':[]}],'aiPlayers':[],'npcs':[]},'scene':{'location':'Entrée'}}
    prompt=instruction(state,'p','Je vais aux archives.')
    assert 'Evidence is REQUIRED for EVERY row, including move.' in prompt
    with pytest.raises(ValueError,match='preuve'):
        apply_changes(state,[{'op':'move','actorId':'p','location':'Archives'}],actor_id='p',action_text='Je vais aux archives.',public_text='Le voyageur rejoint les archives.')
    assert state['actors']['humans'][0]['currentLocation']=='Entrée'
    apply_changes(state,[{'op':'move','actorId':'p','location':'Archives','evidence':'Le voyageur rejoint les archives.'}],actor_id='p',action_text='Je vais aux archives.',public_text='Le voyageur rejoint les archives.')
    assert state['actors']['humans'][0]['currentLocation']=='Archives'

def test_restart_keeps_guard_and_new_attempt_has_new_id(capture,monkeypatch):
    import subprocess,sys
    a,_=regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    env=dict(os.environ);env['TALEVYR_ATTEMPT_LIMIT']='1'
    program="from branch_demo.regie import begin_attempt,budget; assert budget()['attempts']==1; begin_attempt({'model':'gpt-6-luna','messages':[]},'https://api.openai.com/v1/chat/completions',1)"
    r=subprocess.run([sys.executable,'-c',program],env=env,capture_output=True,text=True)
    assert r.returncode!=0 and 'Budget global' in r.stderr
    b,_=regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    assert a!=b and regie.budget()['outstandingReservationsUSD']>0

def test_relevant_context_change_stops_late_application(capture,monkeypatch):
    before={'state':{'scene':{'location':'Entrée'}}}
    token=regie.CURRENT.set({'sid':'s','dependencies':regie.signature(before)})
    try:
        a,_=regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
        monkeypatch.setattr(regie,'state',lambda sid:{'state':{'scene':{'location':'Ailleurs'}}})
        with pytest.raises(RuntimeError,match='contexte pertinent'):regie.finish_attempt(a,response())
    finally:regie.CURRENT.reset(token)

def test_transport_capture_without_engine_scope(capture,monkeypatch):
    from branch_demo import providers
    seen=[]
    def boundary(url,payload,headers,timeout):
        seen.append((payload.copy(),timeout));return response()
    monkeypatch.setattr(providers,'_raw_post_json',boundary)
    providers._post_json('https://api.openai.com/v1/chat/completions',payload())
    assert len(seen)==1 and seen[0][0]['service_tier']=='flex'
    assert regie.budget()['attempts']==1
    with regie.db() as c:
        row=c.execute('SELECT payload FROM attempts').fetchone()
        recorded=json.loads(row['payload']);assert recorded['response']==response()
        assert 'Authorization' not in recorded['request']

def test_paused_review_never_reserves_or_sends(capture,monkeypatch):
    monkeypatch.setenv('TALEVYR_INFERENCE_PAUSED','1')
    from branch_demo.providers import ProviderCallError
    with pytest.raises(ProviderCallError,match='suspendues'):
        regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    assert regie.budget()['attempts']==0

def test_cancel_route_uses_owner_authority(capture,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(capture/'cancel.sqlite'));monkeypatch.setenv('TALEVYR_SERVER_PROFILE','rpg')
    from fastapi.testclient import TestClient
    from main import app
    from branch_demo.admin import configure_admin_password,login_admin
    configure_admin_password('cancel-owner-fixture');owner=login_admin('cancel-owner-fixture')['token'];c=TestClient(app)
    a,_=regie.begin_attempt(payload(),'https://api.openai.com/v1/chat/completions',2)
    path='/api/play/regie/attempts/'+a+'/cancel'
    assert c.post(path,headers={'X-Table-Capability':'ordinary-player'}).status_code==403
    assert c.post(path,headers={'X-Admin-Token':owner}).status_code==200
    with pytest.raises(RuntimeError,match='annulation'):regie.finish_attempt(a,response())
    assert regie.budget()['attempts']==1
