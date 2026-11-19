"""Deterministic transport-boundary checks. No inference or infrastructure secret."""
import json, sys, types
from pathlib import Path
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from beta import provider_transport as transport
from branch_demo import providers, regie


@pytest.fixture
def finance(monkeypatch):
    calls=[]
    authority=types.SimpleNamespace(__file__=str(Path(__file__).resolve().parents[1]/'beta/finance.py'))
    authority.reserve=lambda context,payload: calls.append(('reserve',context,payload.copy())) or {'id':'attempt-1','status':'reserved'}
    authority.engage=lambda ident: calls.append(('engage',ident)) or 'SYNTHETIC-SECRET-NEVER-REAL'
    def _finish(ident,response=None,error=None,definitive_failure=None):
        status='completed' if response else ('failed_capacity' if definitive_failure else 'uncertain')
        calls.append(('finish',ident,response,type(error).__name__ if error else None,definitive_failure))
        return {'applicationAllowed':True,'status':status,'definitiveFailure':bool(definitive_failure),'grantId':'grant-fixture'}
    authority.finish=_finish
    monkeypatch.setitem(sys.modules,'beta.finance',authority)
    import beta
    monkeypatch.setattr(beta,'finance',authority,raising=False)
    return authority,calls


def test_single_buffered_transport_after_engagement(finance):
    _,calls=finance
    def sender(payload,secret,timeout):
        assert calls[-1][0]=='engage'
        assert secret=='SYNTHETIC-SECRET-NEVER-REAL'
        assert payload['stream'] is False and 'stream_options' not in payload
        calls.append(('transport',))
        return {'id':'provider1','choices':[],'usage':{'prompt_tokens':2,'completion_tokens':1}}
    result=transport.execute({'phase':'scenario_plan'}, {'stream':True,'stream_options':{'include_usage':True}}, sender)
    assert [x[0] for x in calls]==['reserve','engage','transport','finish']
    assert result['attemptId']=='attempt-1' and result['applicationAllowed'] is True


def test_lost_upstream_keeps_uncertain_no_retry(finance):
    _,calls=finance
    def sender(*args):
        calls.append(('transport',))
        raise TimeoutError('synthetic timeout')
    with pytest.raises(HTTPException) as exc:
        transport.execute({}, {}, sender)
    assert exc.value.status_code==502
    assert sum(x[0]=='transport' for x in calls)==1
    assert calls[-1][:4]==('finish','attempt-1',None,'TimeoutError')
    assert calls[-1][4] is False


@pytest.mark.parametrize('status',['engaged','uncertain'])
def test_uncertain_attempt_never_resent(finance,status):
    authority,calls=finance
    authority.reserve=lambda *args:{'id':'attempt-1','status':status}
    with pytest.raises(HTTPException) as exc:
        transport.execute({}, {}, lambda *a:pytest.fail('must not resend'))
    assert exc.value.status_code==409 and not calls


def test_completed_receipt_rechecks_application_without_new_transport(finance):
    authority,calls=finance
    response={'choices':[{'message':{'content':'Réponse conservée'}}]}
    authority.reserve=lambda *args:{'id':'attempt-1','status':'completed','response':response}
    authority.recheck=lambda *a,**kw:calls.append(('recheck',)) or {'applicationAllowed':False,'status':'completed'}
    result=transport.execute({}, {}, lambda *a:pytest.fail('duplicate real transport'))
    assert result['applicationAllowed'] is False and calls==[('recheck',)]


def test_unauthenticated_instance_and_cross_space_refused(tmp_path,monkeypatch,finance):
    monkeypatch.setattr(transport.store,'SPACES_ROOT',tmp_path)
    monkeypatch.setattr(transport.store,'ROOT',tmp_path/'isolated-control')
    space='00000000-0000-4000-8000-000000000001'
    (tmp_path/space).mkdir();(tmp_path/space/'bridge').write_text('a'*64)
    body={'context':{k:'example' for k in transport.CONTEXT_FIELDS},'payload':{}}
    body['context']['space']=space
    with TestClient(transport.app) as client:
        assert client.post('/infer',json=body).status_code==403
        assert client.post('/infer',json=body,headers={'X-Beta-Bridge':'b'*64}).status_code==403
        body['context']['space']='00000000-0000-4000-8000-000000000002'
        assert client.post('/infer',json=body,headers={'X-Beta-Bridge':'a'*64}).status_code==403
        body['context']['space']=space;body['context']['url']='https://attacker.invalid'
        assert client.post('/infer',json=body,headers={'X-Beta-Bridge':'a'*64}).status_code==422
    assert finance[1]==[]


def test_controlled_engine_never_resolves_key_or_arbitrary_endpoint(monkeypatch):
    monkeypatch.setenv('TALEVYR_PROVIDER_SOCKET','/fixture/provider.sock')
    monkeypatch.setattr(providers,'resolve_key',lambda *a:pytest.fail('engine read key'))
    assert providers._key('openai')=='controlled-transport-no-credential'
    with pytest.raises(providers.ProviderCallError):providers._key('ollama_cloud')
    with pytest.raises(providers.ProviderCallError):providers._controlled_post_json('https://attacker.invalid',{},1)
    with pytest.raises(providers.ProviderCallError):providers._controlled_post_json(transport.OPENAI_URL,{},1)


def test_buffered_sse_preserves_existing_consumer_contract(monkeypatch):
    monkeypatch.setenv('TALEVYR_PROVIDER_SOCKET','/fixture/provider.sock')
    calls=[]
    monkeypatch.setattr(providers,'_controlled_post_json',lambda *a:calls.append(a) or {'choices':[{'message':{'content':'Bonjour'},'finish_reason':'stop'}]})
    chunks=list(providers._iter_openai_sse_chunks(providers._post_json_lines(transport.OPENAI_URL,{})))
    assert len(calls)==1
    assert chunks==[{'type':'token','text':'Bonjour'},{'type':'finish','finishReason':'stop'},{'type':'done'}]
