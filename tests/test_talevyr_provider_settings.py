"""Offline contracts for credentials, discovery, transports and persistent retrieval."""
import io
import json
import os
import stat
import urllib.error
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from branch_demo import provider_credentials as vault, providers, provider_settings, memory_vectors, memory_cluster
from branch_demo.ai_launch_plan import normalize_embedding_plan


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv('TALEVYR_CREDENTIALS_FILE', str(tmp_path/'private'/'credentials.json'))
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    return tmp_path


def client(peer='127.0.0.1', base='http://localhost'):
    app=FastAPI(); app.include_router(provider_settings.router)
    return TestClient(app, base_url=base, client=(peer,54321))


def save():
    return vault.save_credential('openai','','Compte test','test-only-never-a-real-key')


def test_key_is_private_persistent_and_reference_only(isolated):
    row=save()
    assert 'secret' not in row and row['id'].startswith(vault.PREFIX)
    assert stat.S_IMODE(vault.credential_path().stat().st_mode)==0o600
    assert vault.resolve_key('openai','',row['id'])=='test-only-never-a-real-key'
    assert 'test-only-never-a-real-key' not in json.dumps(vault.list_credentials())
    assert save()['id']==row['id']
    assert os.environ.get(row['id']) is None
    second=vault.save_credential('openai','','Autre contribution','test-only-second-key')
    assert second['id']!=row['id'] and len(vault.list_credentials())==2


def test_key_scope_and_removal(isolated):
    row=save()
    with pytest.raises(ValueError,match='autre fournisseur'):
        vault.resolve_key('openai_compat','https://example.invalid/v1',row['id'])
    vault.delete_credential(row['id'])
    assert not vault.key_available('openai','',row['id'])
    assert vault.endpoint('openai','https://example.invalid/v1')=='https://api.openai.com/v1'


@pytest.mark.parametrize('peer,base,origin,header',[
    ('192.0.2.4','http://localhost',None,True),
    ('127.0.0.1','http://evil.invalid',None,True),
    ('127.0.0.1','http://localhost','https://evil.invalid',True),
    ('127.0.0.1','http://localhost',None,False),
])
def test_settings_reject_remote_and_cross_origin(isolated,peer,base,origin,header):
    headers={'X-Talevyr-Settings':'1'} if header else {}
    if origin:headers['Origin']=origin
    assert client(peer,base).get('/api/play/settings/credentials',headers=headers).status_code==403


def test_save_list_delete_api_never_echoes_secret(isolated):
    c=client();headers={'X-Talevyr-Settings':'1','Origin':'http://localhost'}
    response=c.post('/api/play/settings/credentials',headers=headers,json={'provider':'openai','secret':'test-only-never-a-real-key'})
    assert response.status_code==200
    assert 'test-only-never-a-real-key' not in response.text
    assert response.headers['cache-control']=='no-store'
    listed=c.get('/api/play/settings/credentials',headers=headers)
    assert listed.json()['credentials'][0]['id']==response.json()['id']
    assert 'test-only-never-a-real-key' not in listed.text
    assert c.delete('/api/play/settings/credentials/'+response.json()['id'],headers=headers).status_code==200


class JsonResponse(io.BytesIO):
    def __init__(self,payload):super().__init__(json.dumps(payload).encode())


def test_real_model_list_contract_and_authorization(isolated,monkeypatch):
    row=save();calls=[]
    def send(request,**kwargs):
        calls.append(request)
        return JsonResponse({'data':[{'id':'gpt-example'},{'id':'text-embedding-example'},{'id':'gpt-example'},{'id':'unknown-private'}]})
    monkeypatch.setattr(providers,'_urlopen',send)
    models=providers.list_provider_models(provider='openai',api_key_env=row['id'])
    assert len(models)==3
    assert next(m for m in models if m['id']=='text-embedding-example')['kind']=='embedding'
    assert calls[0].full_url=='https://api.openai.com/v1/models'
    assert calls[0].get_header('Authorization')=='Bearer test-only-never-a-real-key'


def test_chat_and_embeddings_share_one_saved_key(isolated,monkeypatch):
    row=save();calls=[]
    def send(url,payload,headers=None,timeout=12):
        calls.append((url,payload,headers))
        if url.endswith('/embeddings'):return {'data':[{'index':0,'embedding':[1.,0.]}]}
        return {'choices':[{'message':{'content':'La porte s’ouvre.'}}], 'usage':{'prompt_tokens':11,'completion_tokens':7,'total_tokens':18}, 'service_tier':'default'}
    monkeypatch.setattr(providers,'_post_json',send)
    response=providers.call_chat_provider(provider='openai',model='gpt-6-test',system_prompt='test',user_prompt='test',api_key_env=row['id'],max_tokens=1234)
    vectors=providers.call_embedding_provider(provider='openai',model='text-embedding-test',texts=['test'],api_key_env=row['id'])
    assert response['text'] and vectors==[[1.,0.]]
    assert response['usage']=={'prompt_tokens':11,'completion_tokens':7,'total_tokens':18}
    assert response['serviceTier']=='default'
    assert calls[0][2]==calls[1][2]
    assert calls[0][1]['max_completion_tokens']==1234 and 'temperature' not in calls[0][1]
    assert 'apiKeyEnv' not in calls[0][1]


def test_stream_uses_same_key_and_safe_parameters(isolated,monkeypatch):
    row=save();calls=[]
    def send(url,payload,headers=None,timeout=12):
        calls.append((url,payload,headers));yield 'data: {"choices":[{"delta":{"content":"Bonjour"}}]}';yield 'data: {"choices":[],"usage":{"prompt_tokens":11,"completion_tokens":7,"total_tokens":18},"service_tier":"default"}'
    monkeypatch.setattr(providers,'_post_json_lines',send)
    result=list(providers.call_chat_provider_stream(provider='openai',model='gpt-6-test',system_prompt='test',user_prompt='test',api_key_env=row['id'],max_tokens=512))
    assert any(r.get('text')=='Bonjour' for r in result)
    assert calls[0][1]['max_completion_tokens']==512
    assert calls[0][1]['service_tier']=='default'
    assert calls[0][1]['stream_options']=={'include_usage':True}
    assert any(r.get('type')=='usage' and r.get('usage',{}).get('total_tokens')==18 and r.get('serviceTier')=='default' for r in result)


def test_attempt_scope_observes_effective_usage_and_separate_content(isolated,monkeypatch):
    row=save()
    calls=[]
    def send(url,payload,headers=None,timeout=12):
        calls.append((url,payload,headers))
        return {'id':'req-observed','model':'gpt-6-luna-2026-11','service_tier':'default',
                'usage':{'prompt_tokens':21,'completion_tokens':8,'prompt_tokens_details':{'cached_tokens':4}},
                'choices':[{'message':{'content':'private answer must not be sent to telemetry'}}]}
    monkeypatch.setattr(providers,'_post_json',send)
    observed=[]
    with providers.provider_attempt_scope({'attempt_id':'attempt-1','role':'gm_presenter','system_prompt':'system text','user_prompt':'user text'},observed.append):
        result=providers.call_chat_provider(provider='openai',model='gpt-6-luna',system_prompt='system text',user_prompt='user text',api_key_env=row['id'])
    assert result['text']
    assert observed==[{'attempt_id':'attempt-1','role':'gm_presenter','system_prompt':'system text','user_prompt':'user text','provider':'openai',
        'model':'gpt-6-luna-2026-11','mode':'default','status':'completed',
        'provider_request_id':'req-observed','custom_id':None,'usage':{'prompt_tokens':21,'completion_tokens':8,'prompt_tokens_details':{'cached_tokens':4}},
        'content':{'system_prompt':'system text','user_prompt':'user text','response':'private answer must not be sent to telemetry'}}]
    assert 'stream_options' not in calls[0][1]
    assert calls[0][2]['Authorization']=='Bearer test-only-never-a-real-key'


def test_stream_attempt_scope_captures_response_separately(isolated,monkeypatch):
    row=save()
    def send(url,payload,headers=None,timeout=12):
        yield 'data: {"choices":[{"delta":{"content":"Réponse "}}]}'
        yield 'data: {"choices":[{"delta":{"content":"finale."}}]}'
        yield 'data: {"choices":[],"usage":{"prompt_tokens":9,"completion_tokens":4},"service_tier":"default"}'
    monkeypatch.setattr(providers,'_post_json_lines',send)
    observed=[]
    with providers.provider_attempt_scope({'attempt_id':'stream-1','role':'gm_presenter','system_prompt':'system','user_prompt':'user'},observed.append):
        list(providers.call_chat_provider_stream(provider='openai',model='gpt-6-luna',system_prompt='system',user_prompt='user',api_key_env=row['id']))
    assert observed[0]['content']=={'system_prompt':'system','user_prompt':'user','response':'Réponse finale.'}
    assert observed[0]['usage']['prompt_tokens']==9


def test_local_ollama_optional_key_reaches_chat_and_discovery(isolated,monkeypatch):
    row=vault.save_credential('ollama','http://127.0.0.1:11434','Proxy local','test-local-key')
    assert providers._ollama_headers('ollama',row['id'],'http://127.0.0.1:11434')=={'Authorization':'Bearer test-local-key'}
    assert providers._ollama_headers('ollama')=={}


def test_cloud_ollama_cannot_redirect_a_saved_key(isolated,monkeypatch):
    row=vault.save_credential('ollama_cloud','','Cloud','test-cloud-key')
    seen=[]
    def send(url,payload,headers=None,timeout=12):
        seen.append(url);return {'message':{'content':'Bonjour'}}
    monkeypatch.setattr(providers,'_post_json',send)
    providers.call_chat_provider(provider='ollama_cloud',model='test',system_prompt='test',user_prompt='test',base_url='https://example.invalid/api',api_key_env=row['id'])
    assert seen==['https://ollama.com/api/chat']


def test_http_errors_do_not_leak_provider_body(isolated,monkeypatch):
    def fail(*args,**kwargs):raise urllib.error.HTTPError('https://api.openai.com/v1/models',401,'Unauthorized',{},io.BytesIO(b'Bearer sensitive-key-in-reflected-body'))
    monkeypatch.setattr(providers,'_urlopen',fail)
    with pytest.raises(providers.ProviderCallError) as error:providers._post_json('https://example.invalid',{})
    assert 'sensitive-key' not in str(error.value) and '401' in str(error.value)


@pytest.mark.parametrize('vectors',[[[float('nan')]],[[0,0]],[[1],[1,2]],[]])
def test_embedding_invalid_vectors_rejected(isolated,monkeypatch,vectors):
    monkeypatch.setattr(providers,'_post_json',lambda *a,**k:{'embeddings':vectors})
    with pytest.raises(providers.ProviderCallError):providers.call_embedding_provider(provider='ollama',model='test',texts=['test'])


def test_disabled_plan_does_not_enable_embeddings_from_retained_fields():
    plan=normalize_embedding_plan({'enabled':False,'provider':'openai','model':'text-embedding-test','instantiation':'provider_vectors_v1'})
    assert plan['enabled'] is False
    assert memory_cluster.normalize_memory_runtime(plan)['vectorEnabled'] is False


def test_vectors_persist_and_retrieve_semantics_with_fallback(isolated,monkeypatch):
    import db.database as database
    monkeypatch.setattr(database,'DB_PATH', isolated/'memory.db');database.init_db()
    runtime=memory_cluster.normalize_memory_runtime({'enabled':True,'provider':'ollama','model':'test','instantiation':'provider_vectors_v1'})
    calls=[]
    def embed(**kwargs):
        calls.append(kwargs['texts'])
        return [[1.,0.] if text in {'Une forteresse ancienne','un château'} else [0.,1.] for text in kwargs['texts']]
    monkeypatch.setattr(memory_vectors,'call_embedding_provider',embed)
    memory_cluster.ingest_memory_text(project_id='project-a',collection_key='world_lore',title='A',text='Une forteresse ancienne',memory_runtime=runtime)
    memory_cluster.ingest_memory_text(project_id='project-a',collection_key='world_lore',title='B',text='Un navire en mer',memory_runtime=runtime)
    memory_cluster.ingest_memory_text(project_id='project-b',collection_key='world_lore',title='SECRET',text='Un document privé')
    # The metadata survives a new DB connection; subsequent searches only embed the query.
    result=memory_cluster.search_memory(project_id='project-a',query='un château',memory_runtime=runtime)
    assert result['items'][0]['title']=='A' and result['retrieval']['backend']=='provider_vectors_hybrid_v1'
    assert len(calls)==3 and calls[-1]==['un château']
    assert 'talevyrVector' not in result['items'][0]['metadata']
    assert all('Un document privé' not in batch for batch in calls)
    def unavailable(**kwargs):raise providers.ProviderCallError('offline')
    monkeypatch.setattr(memory_vectors,'call_embedding_provider',unavailable)
    fallback=memory_cluster.search_memory(project_id='project-a',query='forteresse',memory_runtime=runtime)
    assert fallback['items'][0]['title']=='A'
    assert fallback['retrieval']['adapterStatus']=='provider_failed_using_lexical_fallback'


def test_cache_invalidates_when_text_or_model_changes():
    runtime={'provider':'openai','baseUrl':'https://api.openai.com/v1','model':'a'}
    fingerprint=memory_vectors.identity(runtime,'text')
    assert fingerprint!=memory_vectors.identity(runtime,'changed')
    assert fingerprint!=memory_vectors.identity({**runtime,'model':'b'},'text')
