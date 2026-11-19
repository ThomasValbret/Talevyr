"""Lot19: portal creation paths restore multi-companion and character provision options."""
import json,os,tempfile
from pathlib import Path

RUN=Path(tempfile.mkdtemp(prefix='talevyr-lot19-creation-'))
os.environ.update(
    TALEVYR_BETA_ROOT=str(RUN/'control'),
    TALEVYR_BETA_SPACES=str(RUN/'spaces'),
    DB_PATH=str(RUN/'game.sqlite'),
    TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),
    TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),
    TALEVYR_SERVER_PROFILE='rpg',
    TALEVYR_INFERENCE_PAUSED='1',
)
import httpx
from test_beta_accounts import env


def _space(s):
    with s.db() as c:
        owner=c.execute('SELECT id FROM users WHERE super=1').fetchone()[0]
        space=s.uid()
        c.execute("INSERT INTO spaces(id,owner,name,status) VALUES (?,?,?,'ready')",(space,owner,'Lot19'))
        c.execute("INSERT INTO memberships VALUES (?,?,'owner',1)",(space,owner))
    return space


def _capture_bootstrap(monkeypatch, api):
    received=[]
    def rpc(space_id,path,method='GET',body=None,headers=None,context=None):
        assert path=='/api/play/bootstrap'
        received.append(body)
        return httpx.Response(200,json={'sessionId':'native-lot19-'+str(len(received)),'operatorCapability':{'token':'op19'}})
    monkeypatch.setattr(api,'backend',rpc)
    return received


def test_creation_paths_preserve_companions_and_character_modes(env,monkeypatch):
    client,s,h,_=env
    from beta import app as api
    space=_space(s)
    received=_capture_bootstrap(monkeypatch,api)
    body={
        'name':'Table riche',
        'requestId':'lot19-rich',
        'humanPlayers':1,
        'aiPlayers':3,
        'gmMode':'ai_gm',
        'settingGenre':'cyberpunk',
        'era':'near_future',
        'openingStyle':'mystery',
        'scenarioMode':'generate',
        'creationPath':'avance',
        'characterProvisionMode':'rules_explicit',
        'prepNotes':'Trois compagnons distincts, fiches à règles.',
    }
    r=client.post('/api/beta/spaces/'+space+'/parties',json=body,headers=h)
    assert r.status_code==200,r.text
    cfg=received[0]
    assert cfg['aiPlayers']==3
    assert cfg['gmMode']=='ai_gm'
    assert cfg['settingGenre']=='cyberpunk'
    assert cfg['characterProvisionMode']=='player_selected'
    assert cfg['rulesSheetRequired'] is True
    assert cfg['imposedCharacters'] is False
    assert cfg['creationPath']=='avance'
    with s.db() as c:
        stored=json.loads(c.execute('SELECT payload FROM party_setup WHERE party=?',(r.json()['id'],)).fetchone()[0])
    assert stored['aiPlayers']==3 and stored['characterProvisionMode']=='rules_explicit'


def test_rapide_defaults_and_imposed_sheets(env,monkeypatch):
    client,s,h,_=env
    from beta import app as api
    space=_space(s)
    received=_capture_bootstrap(monkeypatch,api)
    rapide=client.post('/api/beta/spaces/'+space+'/parties',json={'name':'Rapide','requestId':'lot19-rapide','creationPath':'rapide'},headers=h)
    assert rapide.status_code==200,rapide.text
    assert received[0]['aiPlayers']==0
    assert received[0]['characterProvisionMode']=='player_selected'
    imposed=client.post('/api/beta/spaces/'+space+'/parties',json={
        'name':'Imposé','requestId':'lot19-imposed','aiPlayers':2,'creationPath':'guide',
        'characterProvisionMode':'pregenerated_imposed','gmMode':'human_gm',
    },headers=h)
    assert imposed.status_code==200,imposed.text
    assert received[1]['imposedCharacters'] is True
    assert received[1]['characterProvisionMode']=='pregenerated_imposed'
    assert received[1]['aiPlayers']==2


def test_rejects_unsupported_creation_payload(env):
    client,s,h,_=env
    space=_space(s)
    for bad in [
        {'aiPlayers':7},
        {'creationPath':'experimental'},
        {'characterProvisionMode':'unknown'},
        {'gmMode':'telepathy'},
        {'settingGenre':'noir-film'},
    ]:
        body={'name':'Bad','requestId':'bad-'+json.dumps(bad,sort_keys=True),**bad}
        assert client.post('/api/beta/spaces/'+space+'/parties',json=body,headers=h).status_code==422


def test_connection_deposit_is_not_authenticated(env,monkeypatch):
    client,s,h,_=env
    from beta import finance
    space=_space(s)
    # Deposit without probe must remain untested — never "authenticated".
    r=client.post('/api/beta/finance/connections',json={
        'space':space,'alias':'Recette locale','provider':'openai','secret':'sk-test-not-a-real-key-123456','ceilingUsd':'1'
    },headers=h)
    assert r.status_code==200,r.text
    body=r.json()
    assert body['verificationStatus']=='untested'
    assert 'non authentifiée' in body['authorizationTruth']
    overview=client.get('/api/beta/finance',headers=h).json()
    row=next(c for c in overview['connections'] if c['id']==body['id'])
    assert row['verificationStatus']=='untested'
    assert row['authorizationTruth'].startswith('Déposée')
    # Simulated auth refusal on probe — still no paid generation.
    class FakeResponse:
        status_code=401
        text='{"error":{"message":"Incorrect API key"}}'
        def json(self):return {'error':{'message':'Incorrect API key'}}
    class FakeClient:
        async def __aenter__(self):return self
        async def __aexit__(self,*a):return False
        async def get(self,url,headers=None):return FakeResponse()
    monkeypatch.setattr(finance.httpx if hasattr(finance,'httpx') else __import__('httpx'),'AsyncClient',lambda **k:FakeClient())
    # Patch where probe imports httpx locally by stubbing module used inside function via monkeypatch on httpx.AsyncClient
    import httpx as httpx_mod
    monkeypatch.setattr(httpx_mod,'AsyncClient',lambda **k:FakeClient())
    probed=client.post('/api/beta/finance/connections/'+body['id']+'/probe',json={},headers=h)
    assert probed.status_code==200,probed.text
    assert probed.json()['verificationStatus']=='auth_refused'
