"""Two actual SQLite instances in isolated fixture; only upstream is simulated."""
import json,concurrent.futures,pytest
from test_beta_13_1 import world,base
from test_beta_accounts import env
from fastapi import HTTPException

@pytest.fixture
def funded(world):
    c,s,h,users,spaces,parties,api,rpc=world
    from beta import finance as f
    with s.db() as cp:owner=cp.execute('SELECT id FROM users WHERE super=1').fetchone()[0]
    p=base(spaces['a'],parties['a'])
    key=c.post('/api/beta/finance/connections',json={'space':spaces['a'],'provider':'openai','alias':'Développement synthétique','secret':'synthetic-opaque-key-NOT-REAL','ceilingUsd':'1'},headers=h);assert key.status_code==200,key.text
    grant=c.post(p+'/financing',json={'credentialId':key.json()['id'],'roles':f.ROLES,'models':['gpt-6-luna'],'modes':['flex'],'ceilingUsd':'1','requestId':'consent-test-14'},headers=h);assert grant.status_code==200,grant.text
    for role in f.ROLES:assert c.patch(p+'/financing',json={'role':role,'grantId':grant.json()['id']},headers=h).status_code==200
    ctx={'space':spaces['a'],'party':parties['a'],'sid':'native-a','account':owner,'command':'command-14','phase':'gm_presenter','run':'run14','step':'step14'}
    payload={'model':'gpt-6-luna','service_tier':'flex','messages':[{'role':'user','content':'Même intention de test'}],'max_completion_tokens':1200}
    return world,f,key.json()['id'],grant.json()['id'],ctx,payload

def test_deposit_is_not_consent_and_scope(funded):
    w,f,key,g,ctx,payload=funded;c,s,h,*_=w
    with f.db() as db:db.execute('DELETE FROM selections')
    with pytest.raises(HTTPException):f.reserve(ctx,payload)
    with f.db() as db:assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==0

def test_substitutions(funded):
    w,f,key,g,ctx,payload=funded
    for k,v in [('space',w[4]['b']),('party',w[5]['b']),('sid','other-branch'),('account',w[3]['member131'][0]),('phase','not-a-role')]:
        with pytest.raises(HTTPException):f.reserve({**ctx,k:v},payload)
    for k,v in [('model','more-expensive-model'),('service_tier','default')]:
        with pytest.raises(HTTPException):f.reserve(ctx,{**payload,k:v})

def test_atomic_common_cap_and_replay(funded):
    w,f,key,g,ctx,payload=funded;amount=f.bound(payload)
    with f.db() as db:db.execute('UPDATE credentials SET ceiling=? WHERE id=?',(amount+1,key))
    def run(n):
        try:return f.reserve({**ctx,'command':'parallel-'+str(n)},payload)['id']
        except HTTPException as ex:return ex.status_code
    with concurrent.futures.ThreadPoolExecutor(2) as pool:r=list(pool.map(run,[1,2]))
    assert sum(isinstance(x,str) for x in r)==1 and 409 in r
    with f.db() as db:assert db.execute('SELECT sum(bound_nusd) FROM financial_context').fetchone()[0]==amount

def test_known_usage_replaces_reservation_and_lost_response(funded):
    w,f,key,g,ctx,payload=funded
    from beta.provider_transport import execute
    sends=[]
    def sender(p,key,t):sends.append(1);return {'model':'gpt-6-luna','service_tier':'flex','choices':[{'message':{'content':'fiction autorisée'}}],'usage':{'prompt_tokens':100,'completion_tokens':20,'prompt_tokens_details':{'cached_tokens':0}}}
    first=execute(ctx,payload,sender);again=execute(ctx,payload,sender)
    assert first['attemptId']==again['attemptId'] and len(sends)==1
    costs=f.spend(owner=ctx['account']);assert len(costs['rows'])==1 and costs['reservationsUsd']=='0' and costs['estimatedUsd']=='0.0000175'

def test_revoke_reserved_and_engaged(funded):
    w,f,key,g,ctx,payload=funded;c,s,h,*_=w
    reserved=f.reserve(ctx,payload)['id'];engaged=f.reserve({**ctx,'command':'engaged-second'},payload)['id'];f.engage(engaged)
    assert c.delete('/api/beta/finance/grants/'+g,headers={**h,'Content-Type':'application/json'}).status_code==200
    with pytest.raises(HTTPException):f.engage(reserved)
    result=f.finish(engaged,response={'usage':{'prompt_tokens':1,'completion_tokens':2},'service_tier':'flex'})
    assert not result['applicationAllowed']
    with pytest.raises(HTTPException):f.reserve({**ctx,'command':'after-revoke'},payload)
    assert f.get_attempt(reserved)['status']=='not_sent'

def test_unknown_crash_reserves_and_late_branch_not_applied(funded):
    w,f,key,g,ctx,payload=funded;c,s,h,*_=w
    ident=f.reserve(ctx,payload)['id'];f.engage(ident)
    # A crash can leave engaged forever, an error with unknown usage remains held.
    f.finish(ident,error=RuntimeError('Authorization: Bearer SYNTHETIC_PRIVATE api_key=opaque-private'))
    assert f.spend(owner=ctx['account'])['unknownAttempts']==1
    with f.db() as db:
        raw=db.execute('SELECT payload FROM attempts').fetchone()[0];assert 'SYNTHETIC_PRIVATE' not in raw and 'opaque-private' not in raw
    nextid=f.reserve({**ctx,'command':'new-attempt'},payload)['id'];f.engage(nextid)
    with s.db() as cp:cp.execute('UPDATE parties SET native=? WHERE id=?',('new-branch',ctx['party']))
    result=f.finish(nextid,response={'usage':{'prompt_tokens':1,'completion_tokens':2}});assert not result['applicationAllowed']

def test_financier_does_not_receive_narrative_or_other_financier(funded):
    w,f,key,g,ctx,payload=funded;c,s,h,users,*_=w
    f.reserve(ctx,payload)
    assert users['member131'][1].get('/api/beta/finance').json()['spend']['rows']==[]
    public=c.get('/api/beta/finance').text
    assert 'synthetic-opaque-key' not in public and 'Même intention' not in public
