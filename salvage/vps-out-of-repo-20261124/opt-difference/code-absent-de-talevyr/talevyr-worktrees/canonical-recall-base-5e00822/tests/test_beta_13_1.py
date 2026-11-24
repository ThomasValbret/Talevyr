"""Isolated control-plane HTTP contracts. Engine RPC delays are explicit transport fixtures."""
import json,time,threading,concurrent.futures
import httpx,pytest
from test_beta_accounts import env

@pytest.fixture
def world(env,monkeypatch):
    client,s,h,pw=env
    from beta import app as api
    from fastapi.testclient import TestClient
    with s.db() as c:
        owner=c.execute('SELECT id FROM users WHERE super=1').fetchone()[0]
    users={}
    for name in ['member131','ownerb131']:
        u=s.register(name,pw)
        client.patch('/api/beta/admin/users/'+u['id'],json={'status':'active','level':'manager'},headers=h)
        p=TestClient(api.app,base_url='https://testserver');r=p.post('/api/beta/login',json={'name':name,'password':pw},headers=h)
        users[name]=(u['id'],p,{'Origin':h['Origin'],'X-Beta-CSRF':r.json()['csrf']})
    spaces={};parties={}
    for label,user in [('a',owner),('b',users['ownerb131'][0])]:
        sp=s.uid();party=s.uid();spaces[label]=sp;parties[label]=party
        with s.db() as c:
            c.execute("INSERT INTO spaces(id,owner,name,status) VALUES (?,?,?,'ready')",(sp,user,label));c.execute("INSERT INTO memberships VALUES (?,?,'owner',1)",(sp,user))
            c.execute('INSERT INTO parties VALUES (?,?,?,?,?,?,?,?,?)',(party,sp,label,'native-'+label,'private-operator','private-join','playable',user,'fixture-'+label))
            c.execute('INSERT INTO participants(party,user,seat,actor,cap) VALUES (?,?,?,?,?)',(party,user,'seat-'+label,'actor-'+label,'private-player'))
    def rpc(space,path,method='GET',body=None,headers=None,context=None):
        if path.endswith('/view'):return httpx.Response(200,json={'authority':{'revision':1},'state':{'history':[]},'view':{'actorId':'actor-'+('a' if space==spaces['a'] else 'b')}})
        if path.endswith('/save'):return httpx.Response(200,json={'sessionId':'checkpoint-'+space})
        if path.endswith('/load-slot'):return httpx.Response(200,json={'sessionId':'resumed-'+s.uid()})
        if path=='/__beta/operator':return httpx.Response(200,json={'token':'new-private-operator'})
        if path=='/__beta/capability':return httpx.Response(200,json={'token':'new-private-player'})
        if path.endswith('/lobby/join'):return httpx.Response(200,json={'joinedSeatId':'new-seat','joinedActorId':'new-actor','playerCapability':{'token':'new-cap'}})
        return httpx.Response(200,json={'authority':{'revision':1},'state':{'lobby':{'phase':'in_play'}},'steps':[]})
    monkeypatch.setattr(api,'backend',rpc)
    return client,s,h,users,spaces,parties,api,rpc

def base(sp,p):return '/api/beta/spaces/'+sp+'/parties/'+p

def test_revoked_organizer_and_mj_readmitted_only_as_invited_player(world):
    c,s,h,users,spaces,parties,api,rpc=world;uid,p,ph=users['member131'];sp=spaces['a'];pb=base(sp,parties['a'])
    assert c.put('/api/beta/spaces/'+sp+'/members',json={'user':uid,'role':'organizer','active':True},headers=h).status_code==200
    assert c.put('/api/beta/admin/parties/'+parties['a']+'/gm',json={'user':uid,'active':True},headers=h).status_code==200
    assert p.get(pb+'/audit').status_code==200
    assert c.put('/api/beta/spaces/'+sp+'/members',json={'user':uid,'role':'organizer','active':False},headers=h).status_code==200
    code=c.post(pb+'/invitations',json={},headers=h).json()['code'];assert p.post('/api/beta/redeem',json={'code':code},headers=ph).status_code==200
    assert p.post(pb+'/invitations',json={},headers=ph).status_code==403
    assert p.get(pb+'/audit').status_code==403

def test_account_patch_preserves_unset_and_unchanged(world):
    c,s,h,users,*_=world;uid=users['member131'][0]
    r=c.patch('/api/beta/admin/users/'+uid,json={'status':'suspended'},headers=h);assert r.status_code==200
    with s.db() as db:assert db.execute('SELECT level FROM users WHERE id=?',(uid,)).fetchone()[0]=='manager'
    c.patch('/api/beta/admin/users/'+uid,json={'status':'pending'},headers=h)
    assert c.patch('/api/beta/admin/users/'+uid,json={'level':'player'},headers=h).status_code==200
    with s.db() as db:
        row=tuple(db.execute('SELECT status,level FROM users WHERE id=?',(uid,)).fetchone());events=db.execute('SELECT count(*) FROM events').fetchone()[0]
    assert row==('pending','player')
    assert c.patch('/api/beta/admin/users/'+uid,json={},headers=h).status_code==200
    with s.db() as db:assert db.execute('SELECT count(*) FROM events').fetchone()[0]==events

def test_slow_save_in_a_does_not_lock_b_or_account(world,monkeypatch):
    c,s,h,users,spaces,parties,api,rpc=world;entered=threading.Event();release=threading.Event()
    def delayed(space,path,*args,**kwargs):
        if space==spaces['a'] and path.endswith('/save'):entered.set();assert release.wait(5)
        return rpc(space,path,*args,**kwargs)
    monkeypatch.setattr(api,'backend',delayed)
    uid,b,bh=users['ownerb131'];pba=base(spaces['a'],parties['a']);pbb=base(spaces['b'],parties['b'])
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        slow=pool.submit(c.post,pba+'/save',json={'commandId':'slow-save-131'},headers=h);assert entered.wait(2)
        future=pool.submit(b.post,pbb+'/engine/api/play/sessions/native-b/action',json={'actorId':'actor-b','text':'Je patiente.'},headers={**bh,'X-Command-Id':'action-b-131','X-Expected-Revision':'1'})
        account=pool.submit(b.patch,'/api/beta/preferences',json={'language':'fr'},headers=bh)
        try:
            assert future.result(timeout=.8).status_code==200
            assert account.result(timeout=.8).status_code==200
        finally:release.set()
        assert slow.result(timeout=3).status_code==200

def test_late_participant_waits_after_restore_and_repeated_restore_is_receipt(world):
    c,s,h,users,spaces,parties,api,rpc=world;sp=spaces['a'];party=parties['a'];pb=base(sp,party);uid,p,ph=users['member131']
    saved=c.post(pb+'/save',json={'commandId':'checkpoint-before-join'},headers=h).json()
    c.put('/api/beta/spaces/'+sp+'/members',json={'user':uid,'role':'player','active':True},headers=h)
    c.put(pb+'/participants',json={'user':uid,'active':True},headers=h)
    restored=c.post(pb+'/restore',json={'saveId':saved['id'],'commandId':'restore-at-t0-131'},headers=h);assert restored.status_code==200
    assert c.post(pb+'/restore',json={'saveId':saved['id'],'commandId':'restore-at-t0-131'},headers=h).json()==restored.json()
    r=p.get('/play',params={'space':sp,'party':party});assert r.status_code==409 and 'Réassociation' in r.text
    with s.db() as db:
        row=db.execute('SELECT seat,actor FROM participants WHERE party=? AND user=?',(party,uid)).fetchone();assert tuple(row)==('','')
        assert db.execute('SELECT count(*) FROM party_sources WHERE party=?',(party,)).fetchone()[0]==2


def test_lost_save_response_reconciles_same_native_command_and_short_transactions(world,monkeypatch):
    c,s,h,users,spaces,parties,api,rpc=world;sp=spaces['a'];pb=base(sp,parties['a']);sent=[]
    def transport(space,path,*args,**kwargs):
        if path.endswith('/save'):
            headers=kwargs.get('headers') or (args[2] if len(args)>2 else {});sent.append(headers.get('X-Command-Id'))
            if len(sent)==1:raise httpx.ReadTimeout('response lost after native commit')
        return rpc(space,path,*args,**kwargs)
    monkeypatch.setattr(api,'backend',transport)
    assert c.post(pb+'/save',json={'commandId':'lost-save-131'},headers=h).status_code==503
    assert c.post(pb+'/save',json={'commandId':'new-save-while-uncertain'},headers=h).status_code==409
    result=c.post(pb+'/save',json={'commandId':'lost-save-131'},headers=h);assert result.status_code==200
    assert sent==['lost-save-131','lost-save-131']
    assert c.post(pb+'/save',json={'commandId':'lost-save-131'},headers=h).json()==result.json()
    with s.db() as db:
        assert db.execute('SELECT count(*) FROM saves WHERE party=?',(parties['a'],)).fetchone()[0]==1
        assert db.execute('SELECT status FROM party_operations WHERE command=?',('lost-save-131',)).fetchone()[0]=='done'
