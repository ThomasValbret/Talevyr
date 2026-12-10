import json
import uuid
import httpx
import pytest
from copy import deepcopy
from qa.live_long_plan import validate_long_scenes, verify_step, FAMILIES
from talevyr_beta_console import BetaConsole, BetaError

def test_long_plan_and_evidence():
    rows=[]
    for i,family in enumerate(sorted(FAMILIES)):
        row={'name':f's{i}','family':family,'who':'owner' if i%2 else 'player',
            'kind':'scene','expression':'roleplay_utterance','text':'Question concrète','expectedFacts':['Fait attesté'],
            'expect':'provider','expectRole':'gm_presenter'}
        if family=='human_dialogue':row.update(expect='local',targetActorId='p2');row.pop('expectRole')
        if family=='private_other':
            row.update(kind='private_question',expect='local',text='Que sais-je (QA_MARKER_1234) ?',privateMarker='QA_MARKER_1234');row.pop('expectRole')
        rows.append(row)
    tail=next(r for r in rows if r['family']=='resume_recall');rows.remove(tail)
    for i in range(10):
        rows.append({**rows[0],'name':f'extra{i}'})
    rows[0]['restoreBefore']=True;tail['restoreBefore']=True;rows.append(tail)
    assert validate_long_scenes(rows)==rows
    bad=deepcopy(rows);bad[0]['name']='../escape'
    with pytest.raises(RuntimeError):validate_long_scenes(bad)
    before={'worldPrep':{'worldContentFingerprint':'a'},'history':[]}
    after={**before,'history':[{'type':'gm','source':'conversation_provider:openai','text':'Réponse'}]}
    provider=next(r for r in rows if r['expect']=='provider')
    assert verify_step(provider,[{'phase':'gm_presenter'}],before,after,{})['attempts']==1
    with pytest.raises(RuntimeError):verify_step(provider,[],before,after,{})
    after['history'][0]['source']='conversation_fallback'
    with pytest.raises(RuntimeError):verify_step(provider,[{'phase':'gm_presenter'}],before,after,{})
    local=next(r for r in rows if r['expect']=='local')
    with pytest.raises(RuntimeError):verify_step(local,[{'phase':'gm_presenter'}],before,before,{})

def test_console_uses_beta_queue_and_read_only_receipt():
    space,party=str(uuid.uuid4()),str(uuid.uuid4())
    ctx={'space':space,'party':party,'native':'s1','seat':'seat1','actor':'p1'}
    paths=[]; emitted=[]
    def handler(req):
        paths.append((req.method,req.url.path))
        if req.url.path.endswith('/login'):
            return httpx.Response(200,json={'csrf':'csrf','user':{}},headers={'Set-Cookie':'beta=opaque; Secure; Path=/'})
        if req.url.path=='/play':
            return httpx.Response(200,text='const ctx='+json.dumps(ctx)+';')
        if req.url.path.endswith('/view'):
            return httpx.Response(200,json={'authority':{'revision':7},'view':{}})
        if req.url.path.endswith('/contributions') and req.method=='POST':
            data=json.loads(req.content)
            assert req.headers['X-Beta-CSRF']=='csrf'
            assert 'X-Table-Capability' not in req.headers
            assert data['native']=='s1' and data['actorId']=='p1' and data['revision']==7
            assert data['payload']=={'expressionMode':'roleplay_utterance','addressedToActorId':'npc1'}
            assert data['id'] in emitted[-1]
            return httpx.Response(201,json={'id':data['id'],'status':'received'})
        if '/contributions/' in req.url.path:
            return httpx.Response(200,json={'status':'done','id':req.url.path.rsplit('/',1)[1]})
        raise AssertionError(req.url.path)
    c=BetaConsole('https://localhost',space,party,transport=httpx.MockTransport(handler),emit=emitted.append)
    try:
        c.login('a','password')
        result=c.execute('/pnj npc1 Bonjour.')
        assert result['status']=='done'
        assert sum(method=='POST' and path.endswith('/contributions') for method,path in paths)==1
        assert not any(path.endswith('/action') for _,path in paths)
    finally:c.close()

def test_console_lost_post_never_retries():
    space,party=str(uuid.uuid4()),str(uuid.uuid4());writes=[];emitted=[]
    def handler(req):
        if req.method=='POST':
            writes.append(req.url.path);raise httpx.ReadTimeout('lost',request=req)
        return httpx.Response(200,json={'authority':{'revision':7}})
    c=BetaConsole('https://localhost',space,party,transport=httpx.MockTransport(handler),emit=emitted.append)
    c.ctx={'native':'s1'};c.actor='p1'
    try:
        with pytest.raises(BetaError):c.submit('Bonjour')
        assert len(writes)==1 and len(emitted)==1
    finally:c.close()
