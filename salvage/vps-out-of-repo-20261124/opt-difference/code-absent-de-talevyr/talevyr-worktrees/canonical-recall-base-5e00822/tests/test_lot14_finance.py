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


def admit_participant(w, name='member131'):
    c,s,h,users,spaces,parties,api,rpc=w
    uid,client,headers=users[name]
    assert c.put('/api/beta/spaces/'+spaces['a']+'/members',json={'user':uid,'role':'player','active':True},headers=h).status_code==200
    assert c.put(base(spaces['a'],parties['a'])+'/participants',json={'user':uid,'active':True},headers=h).status_code==200
    return uid,client,headers


def test_completed_receipt_cannot_be_reassigned_to_another_active_participant(funded):
    w,f,key,g,ctx,payload=funded
    uid,client,headers=admit_participant(w)
    from beta.provider_transport import execute
    sends=[]
    def sender(*args):
        sends.append(1)
        return {'choices':[{'message':{'content':'Résultat du premier acteur'}}],'usage':{'prompt_tokens':2,'completion_tokens':1},'service_tier':'flex'}
    first=execute(ctx,payload,sender)
    with pytest.raises(HTTPException) as exc:
        execute({**ctx,'account':uid},payload,sender)
    assert exc.value.status_code in (403,409)
    assert len(sends)==1
    with f.db() as db:
        rows=list(db.execute('SELECT attempt,account FROM financial_context'))
    assert len(rows)==1 and rows[0]['attempt']==first['attemptId'] and rows[0]['account']==ctx['account']


def test_lower_ceiling_preserves_engagement_and_blocks_new_admission(funded):
    w,f,key,g,ctx,payload=funded;c,s,h,*_=w
    ident=f.reserve(ctx,payload)['id'];f.engage(ident)
    original=f.spend(owner=ctx['account'])['reservationsUsd']
    changed=c.patch('/api/beta/finance/grants/'+g,json={'ceilingUsd':'0.000000001'},headers=h)
    assert changed.status_code==200 and changed.json()['engagementsPreserved'] is True
    assert f.spend(owner=ctx['account'])['reservationsUsd']==original
    with pytest.raises(HTTPException) as exc:f.reserve({**ctx,'command':'after-lowered-cap'},payload)
    assert exc.value.status_code==409
    f.finish(ident,response={'usage':{'prompt_tokens':2,'completion_tokens':1},'service_tier':'flex'})
    after=f.spend(owner=ctx['account'])
    assert __import__('decimal').Decimal(after['estimatedUsd'])==__import__('decimal').Decimal('0.0000005') and after['reservationsUsd']=='0'
    assert len(after['rows'])==1
    with pytest.raises(HTTPException):f.reserve({**ctx,'command':'after-known-cost'},payload)


@pytest.mark.parametrize('withdrawal',['account','membership','participation'])
def test_revocation_before_engagement_blocks_transport(funded,withdrawal):
    w,f,key,g,ctx,payload=funded;c,s,h,*_=w
    uid,client,headers=admit_participant(w)
    ident=f.reserve({**ctx,'account':uid},payload)['id']
    if withdrawal=='account':
        result=c.patch('/api/beta/admin/users/'+uid,json={'status':'suspended'},headers=h)
    elif withdrawal=='membership':
        result=c.put('/api/beta/spaces/'+ctx['space']+'/members',json={'user':uid,'role':'player','active':False},headers=h)
    else:
        result=c.put(base(ctx['space'],ctx['party'])+'/participants',json={'user':uid,'active':False},headers=h)
    assert result.status_code==200
    with pytest.raises(HTTPException) as exc:f.engage(ident)
    assert exc.value.status_code in (401,403)
    assert f.get_attempt(ident)['status']=='reserved'
    with f.db() as db:assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==1


def test_copy_does_not_duplicate_history_or_delegations(funded):
    w,f,key,g,ctx,payload=funded;c,s,h,*_=w
    ident=f.reserve(ctx,payload)['id'];f.engage(ident);f.finish(ident,response={'usage':{'prompt_tokens':2,'completion_tokens':1},'service_tier':'flex'})
    before=f.spend(owner=ctx['account']);copy=s.uid()
    with s.db() as cp:
        cp.execute('INSERT INTO parties SELECT ?,space,?, ?,op,join_code,status,created_by,? FROM parties WHERE id=?',(copy,'Copie synthétique','copied-native','copy-request-14',ctx['party']))
        cp.execute('INSERT INTO participants(party,user,active) VALUES (?,?,1)',(copy,ctx['account']))
        cp.execute('INSERT INTO party_sources VALUES (?,?)',(copy,'copied-native'))
    assert f.spend(party=copy)['rows']==[]
    with pytest.raises(HTTPException) as exc:f.reserve({**ctx,'party':copy,'sid':'copied-native'},payload)
    assert exc.value.status_code==409
    assert f.spend(owner=ctx['account'])==before
    with f.db() as db:
        assert db.execute('SELECT count(*) FROM grants WHERE party=?',(copy,)).fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==1


def test_same_funder_two_instances_have_distinct_credentials_and_scopes(funded):
    w,f,key_a,g_a,ctx,payload=funded;c,s,h,users,spaces,parties,*_=w
    owner_b,client_b,headers_b=users['ownerb131']
    assert client_b.put('/api/beta/spaces/'+spaces['b']+'/members',json={'user':ctx['account'],'role':'player','active':True},headers=headers_b).status_code==200
    bp=base(spaces['b'],parties['b'])
    assert client_b.put(bp+'/participants',json={'user':ctx['account'],'active':True},headers=headers_b).status_code==200
    # Redeposition of the same synthetic secret is an independent act/identity.
    key_b=c.post('/api/beta/finance/connections',json={'space':spaces['b'],'provider':'openai','alias':'Autre instance synthétique','secret':'synthetic-opaque-key-NOT-REAL','ceilingUsd':'1'},headers=h)
    assert key_b.status_code==200 and key_b.json()['id']!=key_a
    body={'credentialId':key_b.json()['id'],'roles':['gm_presenter'],'models':['gpt-6-luna'],'modes':['flex'],'ceilingUsd':'1','requestId':'independent-consent-b'}
    grant_b=c.post(bp+'/financing',json=body,headers=h);assert grant_b.status_code==200
    assert c.post(bp+'/financing',json={**body,'credentialId':key_a,'requestId':'cross-scope-consent'},headers=h).status_code==403
    assert client_b.patch(bp+'/financing',json={'role':'gm_presenter','grantId':g_a},headers=headers_b).status_code==403
    assert client_b.patch(bp+'/financing',json={'role':'gm_presenter','grantId':grant_b.json()['id']},headers=headers_b).status_code==200
    one=f.reserve(ctx,payload)
    two=f.reserve({**ctx,'space':spaces['b'],'party':parties['b'],'sid':'native-b'},payload)
    assert one['id']!=two['id']
    with f.db() as db:
        refs={r['space']:r['credential'] for r in db.execute('SELECT space,credential FROM financial_context')}
    assert refs=={spaces['a']:key_a,spaces['b']:key_b.json()['id']}
    assert len(f.spend(owner=ctx['account'])['rows'])==2


def test_no_sqlite_transaction_spans_provider_network(funded):
    import sqlite3,time
    w,f,key,g,ctx,payload=funded;c,s,h,users,spaces,parties,*_=w
    from beta.provider_transport import execute
    observed={}
    def sender(*args):
        started=time.monotonic()
        # Independent connections would fail promptly if admission retained a
        # writer transaction while this simulated upstream is executing.
        for path in [s.ROOT/'control.sqlite',f.path()]:
            with sqlite3.connect(path,timeout=.25) as db:
                db.execute('BEGIN IMMEDIATE')
                if path.name=='control.sqlite':db.execute('UPDATE users SET preferences=? WHERE id=?',(json.dumps({'language':'en'}),ctx['account']))
        other=users['ownerb131'][1].get(base(spaces['b'],parties['b']))
        assert other.status_code==200
        observed['seconds']=time.monotonic()-started
        return {'usage':{'prompt_tokens':2,'completion_tokens':1},'service_tier':'flex'}
    result=execute(ctx,payload,sender)
    assert result['applicationAllowed'] is True and observed['seconds']<.5
    with s.db() as cp:assert json.loads(cp.execute('SELECT preferences FROM users WHERE id=?',(ctx['account'],)).fetchone()[0])=={'language':'en'}

def test_simulated_unknown_usage_keeps_pre_send_provenance(funded,monkeypatch):
    w,f,key,g,ctx,payload=funded
    monkeypatch.setenv('TALEVYR_LOT14_SIMULATION','1')
    ident=f.reserve(ctx,payload)['id'];f.engage(ident);f.finish(ident,error=TimeoutError('simulated interruption'))
    row=f.spend(owner=ctx['account'])['rows'][0]
    assert row['simulation'] is True and row['costUsd'] is None and row['reservationUsd'] is not None
