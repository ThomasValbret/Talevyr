"""Run independently: the legacy application binds SQLite at import."""
import json
import os
from pathlib import Path

import pytest

os.environ['DB_PATH']='/tmp/talevyr_connections_integration.db'
from fastapi.testclient import TestClient
from db.database import init_db
from branch_demo import engine, providers, provider_credentials as vault
from main import app


@pytest.fixture
def connected(tmp_path, monkeypatch):
    Path(os.environ['DB_PATH']).unlink(missing_ok=True);init_db()
    monkeypatch.setenv('TALEVYR_CREDENTIALS_FILE',str(tmp_path/'keys.json'))
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    monkeypatch.setattr(engine,'start_async_preparation_worker',lambda *_:None)
    monkeypatch.setattr(engine,'_tick_async_preparation_state',lambda *a,**k:False)
    calls=[]
    def transport(url,payload,headers=None,timeout=12):
        calls.append((url,payload,headers))
        if url.endswith('/embeddings'):
            return {'data':[{'index':i,'embedding':[1.0,0.5]} for i in range(len(payload['input']))]}
        return {'choices':[{'message':{'content':'Une bibliothèque abandonnée attend les aventuriers. Une cloche sonne.'}}]}
    monkeypatch.setattr(providers,'_post_json',transport)
    client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',1234))
    client.headers.update({'X-Talevyr-Settings':'1','Origin':'http://localhost'})
    key=client.post('/api/play/settings/credentials',json={'provider':'openai','label':'Hôte','secret':'integration-fake-secret'}).json()['id']
    config={'provider':'openai','model':'gpt-test','baseUrl':'https://api.openai.com/v1','apiKeyEnv':key}
    probe=client.post('/api/play/provider/validate',json=config)
    assert probe.status_code==200,probe.text
    yield client,key,config,probe.json()['token'],calls
    Path(os.environ['DB_PATH']).unlink(missing_ok=True)


def payload(config,token):
    return {**config,'providerValidationToken':token,'campaignName':'Connexions lot 3','language':'fr','humanPlayers':1,'aiPlayers':0,
        'stagedLaunch':True,'launchPreparationMode':'complete','waitForPlayers':False,
        'worldId':'black_lodge_mythos','rulesetId':'investigator_d100','castId':'noir_crew','scenarioId':'debt_ledger',
        'embeddingPlan':{'enabled':True,'provider':config['provider'],'baseUrl':config['baseUrl'],'apiKeyEnv':config['apiKeyEnv'],
                         'model':'text-embedding-test','instantiation':'provider_vectors_v1'}}


def test_saved_key_runs_validation_campaign_and_vector_memory(connected):
    client,key,config,token,calls=connected
    response=client.post('/api/play/bootstrap',json=payload(config,token))
    assert response.status_code==200,response.text
    session=response.json();sid=session['sessionId']
    assert 'integration-fake-secret' not in response.text
    state=engine._load_session_state(sid)
    assert state['embeddingPlan']['apiKeyEnv']==key and state['memoryRuntime']['vectorEnabled']
    # Test a real memory ingest/retrieval using the connection persisted in game state.
    engine.ingest_session_memory(sid,collection_key='world_lore',title='Tour',text='Une tour isolée veille sur la mer.')
    result=engine.search_session_memory(sid,query='mer',collection_keys=['world_lore'])
    assert result['search']['retrieval']['backend']=='provider_vectors_hybrid_v1'
    assert any(url.endswith('/chat/completions') for url,_,_ in calls)
    assert any(url.endswith('/embeddings') for url,_,_ in calls)
    assert all(headers.get('Authorization')=='Bearer integration-fake-secret' for _,_,headers in calls)
    assert 'integration-fake-secret' not in json.dumps(engine._load_session_state(sid))


def test_deleted_key_cannot_start_a_new_campaign_with_an_old_validation(connected):
    client,key,config,token,_=connected
    vault.delete_credential(key)
    response=client.post('/api/play/bootstrap',json=payload(config,token))
    assert response.status_code==422 and 'plus disponible' in response.text


def test_remote_client_cannot_use_saved_key_for_probes_or_bootstrap(connected):
    _,key,config,token,_=connected
    remote=TestClient(app,base_url='http://localhost',client=('192.0.2.4',1234))
    remote.headers['X-Talevyr-Settings']='1'
    assert remote.post('/api/play/provider/validate',json=config).status_code==403
    assert remote.post('/api/play/bootstrap',json=payload(config,token)).status_code==403
