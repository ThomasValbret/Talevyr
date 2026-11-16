"""Explicit simulated accounting events; never share the real recipe ledger."""
import json,os,uuid
from pathlib import Path
import pytest

@pytest.fixture
def world(tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'game.sqlite'));monkeypatch.setenv('TALEVYR_REGIE_DB',str(tmp_path/'regie.sqlite'));monkeypatch.setenv('TALEVYR_SERVER_PROFILE','rpg')
    from fastapi.testclient import TestClient
    from main import app
    from branch_demo import regie
    c=TestClient(app)
    def create():
        r=c.post('/api/play/bootstrap',json={'campaignName':'SIMULATED COST FIXTURE','humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'joinCode':'fixture-join','managerCode':'fixture-host'},headers={'X-Talevyr-Settings':'1'});assert r.status_code==200,r.text
        b=r.json();sid=b['sessionId'];host=b['operatorCapability']['token'];join=c.post(f'/api/play/sessions/{sid}/lobby/join',json={'seatName':'Fixture','password':'fixture-join'}).json()
        return sid,host,join['playerCapability']['token']
    a=create();b=create()
    def event(sid,cost,bound=.02,phase='gm_presenter',status='completed',ident=None):
        ident=ident or uuid.uuid4().hex
        payload={'request':{'model':'gpt-6-luna'},'response':{'model':'gpt-6-luna','service_tier':'flex'},'usage':{'prompt_tokens':100,'completion_tokens':10},'pricingDate':'2026-11-16','context':{},'privatePrompt':'NEVER SEND TO COST VIEW','secret':'sk-infrastructure-secret-never'}
        with regie.db() as db:db.execute('INSERT OR IGNORE INTO attempts(id,run,step,sid,phase,status,bound,cost,started,ended,payload) VALUES (?,?,?,?,?,?,?,?,?,?,?)',(ident,'simulation-run','sim-step',sid,phase,status,bound,cost,'2026-11-16T10:00:00+00:00','2026-11-16T10:00:02+00:00',json.dumps(payload)))
        return ident
    yield c,regie,a,b,event

def read(c,sid,token,view='overview',query=''):
    return c.get(f'/api/play/sessions/{sid}/ai-costs/{view}'+query,headers={'X-Table-Capability':token})

def toggle(c,sid,host,value):
    revision=c.get(f'/api/play/sessions/{sid}',headers={'X-Table-Capability':host}).json()['authority']['revision']
    return c.patch(f'/api/play/sessions/{sid}/ai-cost-sharing',json={'enabled':value},headers={'X-Table-Capability':host,'X-Command-Id':uuid.uuid4().hex,'X-Expected-Revision':str(revision)})

def test_totals_filters_unknown_settlement_and_dedicated_attach(world):
    c,r,(sid,host,player),other,event=world
    first=event(sid,.001);event(sid,None,status='uncertain');event(sid,.002,phase='scenario_plan');event(sid,.001,ident=first)
    anonymous=event('',.003,phase='opening_frame');r_before=r.budget()['attempts']
    from branch_demo.ai_costs import attach_dedicated
    attach_dedicated('simulation-run',sid);attach_dedicated('simulation-run',other[0])
    d=read(c,sid,host).json();assert d['summary']['estimated_subtotal']==pytest.approx(.006)
    assert d['summary']['unknown_attempts']==1 and d['summary']['reservations']==.02 and d['summary']['attempts']==4
    assert sum(g['estimated_subtotal'] for g in d['groups']['phase'])==pytest.approx(.006)
    assert d['cumulative'][-1]['estimated_subtotal']==pytest.approx(.006)
    assert read(c,other[0],other[1]).json()['summary']['attempts']==0
    for view in ['overview','roles','models','journal','export.json']:
        f=read(c,sid,host,view,'?phase=préparation').json();assert f['summary']['estimated_subtotal']==pytest.approx(.005);assert len(f['rows'])==2
        assert 'NEVER SEND' not in json.dumps(f) and 'sk-infrastructure' not in json.dumps(f)
    with r.db() as db:db.execute("UPDATE attempts SET cost=.004,status='completed' WHERE cost IS NULL")
    d=read(c,sid,host).json();assert d['summary']['estimated_subtotal']==pytest.approx(.010);assert d['summary']['reservations']==0
    assert r.budget()['attempts']==r_before

def test_share_revoke_details_exports_and_pure_reads(world):
    c,r,(sid,host,player),other,event=world;ident=event(sid,.001)
    urls=['overview','roles','models','journal','export.json','page','attempts/'+ident]
    for view in urls:
        assert read(c,sid,host,view).status_code==200
        assert read(c,sid,player,view).status_code==403
        assert read(c,sid,other[2],view).status_code==401
    assert toggle(c,sid,host,True).status_code==200
    for view in urls:assert read(c,sid,player,view).status_code==200
    attempts=r.budget()['attempts']
    from branch_demo.ai_costs import raw_state
    before=raw_state(sid)
    for view in urls:read(c,sid,player,view)
    assert raw_state(sid)==before and r.budget()['attempts']==attempts
    assert toggle(c,sid,host,False).status_code==200
    for view in urls:assert read(c,sid,player,view).status_code==403
    assert read(c,other[0],other[1],'attempts/'+ident).status_code==404

def test_native_saved_copy_does_not_copy_expenses(world):
    c,r,(sid,host,player),other,event=world;event(sid,.003,phase='scenario_plan')
    before=r.budget()['attempts'];revision=c.get(f'/api/play/sessions/{sid}',headers={'X-Table-Capability':host}).json()['authority']['revision']
    saved=c.post(f'/api/play/sessions/{sid}/save',json={'slotName':'cost-copy-fixture'},headers={'X-Table-Capability':host,'X-Command-Id':uuid.uuid4().hex,'X-Expected-Revision':str(revision)})
    assert saved.status_code==200,saved.text
    copy_sid=saved.json()['sessionId'];copy_host=c.post(f'/api/play/sessions/{copy_sid}/authorize-manager',json={'managerCode':'fixture-host'}).json()['operatorCapability']['token']
    costs=read(c,copy_sid,copy_host).json();assert costs['summary']['attempts']==0 and costs['summary']['estimated_subtotal']==0
    assert costs['coverage']['provenance']['historical_costs_reallocated'] is False
    assert r.budget()['attempts']==before

def test_only_manager_changes_setting_and_utc_interval_is_shared(world):
    c,r,(sid,host,player),other,event=world;event(sid,.0001)
    revision=c.get(f'/api/play/sessions/{sid}',headers={'X-Table-Capability':host}).json()['authority']['revision']
    denied=c.patch(f'/api/play/sessions/{sid}/ai-cost-sharing',json={'enabled':True},headers={'X-Table-Capability':player,'X-Command-Id':uuid.uuid4().hex,'X-Expected-Revision':str(revision)})
    assert denied.status_code==403
    assert read(c,sid,host).json()['sharingEnabled'] is False
    for v in ['overview','roles','models','journal']:
        assert read(c,sid,host,v,'?start=2026-11-16T10:00:00Z&end=2026-11-16T10:00:01Z').json()['summary']['attempts']==1
        assert read(c,sid,host,v,'?end=2026-11-16T10:00:00Z').json()['summary']['attempts']==0

def test_local_api_zero_does_not_invent_hosting_price(world):
    c,r,(sid,host,player),other,event=world;ident=event(sid,0)
    with r.db() as db:
        row=db.execute('SELECT payload FROM attempts WHERE id=?',(ident,)).fetchone();p=json.loads(row[0]);p['provider']='ollama';p['simulation']=True;p['request']['model']=p['response']['model']='local-simulated';db.execute('UPDATE attempts SET payload=? WHERE id=?',(json.dumps(p),ident))
    row=read(c,sid,host).json()['rows'][0]
    assert row['estimated_cost']==0 and row['compute_cost']=='non évalué' and row['simulation'] is True


def test_explicit_control_plane_lineage_reuses_attempts_without_reallocation(world):
    c,r,(sid,host,player),(other,other_host,_),event=world
    event(sid,.001);event(other,.003)
    from branch_demo.ai_costs import projection
    # Only the protected beta RPC supplies a verified stable-party lineage.
    combined=projection(other,source_ids=[sid,other,sid])
    assert combined['summary']['estimated_subtotal']==pytest.approx(.004)
    assert combined['summary']['attempts']==2
    assert read(c,other,other_host,query='?source_ids='+sid).json()['summary']['estimated_subtotal']==pytest.approx(.003)
    assert read(c,sid,host).json()['summary']['estimated_subtotal']==pytest.approx(.001)
