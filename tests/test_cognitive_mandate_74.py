"""Real finance transactions + supplier-only deterministic double. Zero paid calls."""
import concurrent.futures
from datetime import datetime,timezone,timedelta
import json,uuid
import pytest
from fastapi import HTTPException
from test_lot14_finance import funded
from test_beta_13_1 import world
from test_beta_accounts import env

@pytest.fixture
def mandated(funded,tmp_path,monkeypatch):
    w,f,key,g,ctx,payload=funded
    sha='a'*40
    monkeypatch.setenv('TALEVYR_APP_SHA',sha)
    monkeypatch.delenv('TALEVYR_LOT14_SIMULATION',raising=False)
    m={'version':1,'authorizationRef':'offline-test-only','applicationSha':sha,
       'space':ctx['space'],'parties':{ctx['party']:g,str(uuid.uuid4()):str(uuid.uuid4())},
       'model':'gpt-6-luna','serviceTier':'flex',
       'expiresAt':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
       'ceilingUsd':'0.02','maxAttempts':2,'maxWireBytes':64000,
       'maxOutputTokens':2000,'roles':list(f.ROLES)}
    p=tmp_path/'mandate.json'
    def write():
        p.write_text(json.dumps(m));p.chmod(0o600)
    write();monkeypatch.setenv('TALEVYR_COGNITIVE_MANDATE',str(p))
    return f,ctx,payload,m,write,p

def answer(payload,key,timeout):
    return {'model':'gpt-6-luna','service_tier':'flex','choices':[{'message':{'content':'Réponse synthétique'}}],
            'usage':{'prompt_tokens':100,'completion_tokens':20}}

def test_real_ledger_cap_and_idempotent_replay(mandated):
    f,ctx,payload,m,write,p=mandated
    from beta.provider_transport import execute
    calls=[]
    def sender(*a):calls.append(1);return answer(*a)
    first=execute(ctx,payload,sender)
    assert execute(ctx,payload,sender)['attemptId']==first['attemptId']
    execute({**ctx,'command':'second-command'},payload,sender)
    with pytest.raises(HTTPException,match='nombre maximal'):
        execute({**ctx,'command':'third-command'},payload,sender)
    assert len(calls)==2 and len(f.spend(party=ctx['party'])['rows'])==2

def test_global_money_bound_before_send(mandated):
    f,ctx,payload,m,write,p=mandated
    m['ceilingUsd']='0.000000001';write()
    with pytest.raises(HTTPException,match='plafond agrégé'):f.reserve(ctx,payload)
    assert not f.spend(party=ctx['party'])['rows']

def test_stop_after_uncertain_even_with_new_command(mandated):
    f,ctx,payload,m,write,p=mandated
    from beta.provider_transport import execute
    calls=[]
    def lost(*a):calls.append(1);raise TimeoutError('no usage')
    with pytest.raises(HTTPException):execute(ctx,payload,lost)
    with pytest.raises(HTTPException,match='non résolue'):execute({**ctx,'command':'other'},payload,lambda *a:pytest.fail('new send'))
    assert calls==[1] and f.spend(party=ctx['party'])['unknownAttempts']==1

def test_expiry_between_reserve_and_engage(mandated):
    f,ctx,payload,m,write,p=mandated
    ident=f.reserve(ctx,payload)['id']
    m['expiresAt']='2000-01-01T00:00:00Z';write()
    with pytest.raises(HTTPException,match='expiré'):f.engage(ident)
    assert f.get_attempt(ident)['status']=='reserved'

def test_no_mandate_no_send_if_configured_file_missing(mandated):
    f,ctx,payload,m,write,p=mandated;p.unlink()
    with pytest.raises(HTTPException,match='indisponible'):f.reserve(ctx,payload)

@pytest.mark.parametrize('kind',['output','bytes','model','tier','wrong_grant'])
def test_scope_and_wire_limits(mandated,kind):
    f,ctx,payload,m,write,p=mandated
    if kind=='output':m['maxOutputTokens']=100
    elif kind=='bytes':m['maxWireBytes']=1024;payload={**payload,'messages':[{'role':'user','content':'x'*1500}]}
    elif kind=='model':m['model']='gpt-5-nano'
    elif kind=='tier':m['serviceTier']='default'
    else:m['parties'][ctx['party']]=str(uuid.uuid4())
    write()
    with pytest.raises(HTTPException):f.reserve(ctx,payload)
    assert not f.spend(party=ctx['party'])['rows']

def test_aggregate_limit_across_two_distinct_real_party_grants(mandated,funded):
    f,ctx,payload,m,write,p=mandated
    w,_,key,g,_,_=funded
    c,s,h,*_=w
    party=str(uuid.uuid4())
    with s.db() as db:
        db.execute('INSERT INTO parties VALUES (?,?,?,?,?,?,?,?,?)',(party,ctx['space'],'second','native-second','op','join','playable',ctx['account'],'fixture-second'))
        db.execute('INSERT INTO participants(party,user,seat,actor,cap) VALUES (?,?,?,?,?)',(party,ctx['account'],'seat2','actor2','cap2'))
    base='/api/beta/spaces/'+ctx['space']+'/parties/'+party
    r=c.post(base+'/financing',json={'credentialId':key,'roles':list(f.ROLES),'models':[m['model']],'modes':[m['serviceTier']],'ceilingUsd':'1','requestId':'lot74-second-grant'},headers=h)
    assert r.status_code==200,r.text
    second=r.json()['id']
    assert c.patch(base+'/financing',json={'role':'gm_presenter','grantId':second,'model':m['model'],'mode':m['serviceTier']},headers=h).status_code==200
    m['parties']={ctx['party']:g,party:second};m['maxAttempts']=1;write()
    second_ctx={**ctx,'party':party,'sid':'native-second','command':'second-party-command'}
    def reserve(x):
        try:return f.reserve(x,payload)['id']
        except HTTPException as error:return error.status_code
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results=list(pool.map(reserve,[ctx,second_ctx]))
    assert sum(isinstance(x,str) for x in results)==1 and 409 in results
    with f.db() as db:assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==1

def test_invalid_mandate_still_rejected_in_optimized_python(tmp_path):
    import os,subprocess,sys
    from pathlib import Path
    p=subprocess.run([sys.executable,'-O','-c',"from beta.qualification_mandate import parse; parse(b'{}',sha='a'*40)"],cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True,timeout=30)
    assert p.returncode!=0 and 'mandat absent' in p.stderr

def test_operator_runner_compiles_without_inference():
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/'qa'/'lot74_cognitive_recipe.py'
    compile(path.read_text(),str(path),'exec')
