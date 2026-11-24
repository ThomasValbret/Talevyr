import importlib,json,os,secrets,concurrent.futures,time
import pytest
@pytest.fixture
def env(tmp_path,monkeypatch):
    monkeypatch.setenv('TALEVYR_BETA_ROOT',str(tmp_path));monkeypatch.setenv('TALEVYR_BETA_URL','https://testserver')
    from beta import store
    monkeypatch.setattr(store,'ROOT',tmp_path);store.init()
    from beta.app import app
    from fastapi.testclient import TestClient
    c=TestClient(app,base_url='https://testserver');pw='synthetic-password-for-test-only'
    u,_=store.reserve_quentin(tmp_path/'activation')
    r=c.post('/api/beta/activate',json={'code':(tmp_path/'activation').read_text(),'password':pw},headers={'Origin':'https://testserver'});assert r.status_code==200
    r=c.post('/api/beta/login',json={'name':'quentin','password':pw},headers={'Origin':'https://testserver'});assert r.status_code==200
    return c,store,{'Origin':'https://testserver','X-Beta-CSRF':r.json()['csrf']},pw

def test_pending_validation_revocation_and_no_legacy_routes(env):
    c,s,h,pw=env
    r=c.post('/api/beta/register',json={'name':'pending_user','password':pw},headers=h);assert r.status_code==200;ident=r.json()['id']
    from fastapi.testclient import TestClient
    from beta.app import app
    p=TestClient(app,base_url='https://testserver');r=p.post('/api/beta/login',json={'name':'pending_user','password':pw},headers=h);ph={'Origin':h['Origin'],'X-Beta-CSRF':r.json()['csrf']}
    assert p.post('/api/beta/spaces',json={'name':'unauthorized'},headers=ph).status_code==403
    assert c.patch('/api/beta/admin/users/'+ident,json={'status':'active','level':'manager'},headers=h).status_code==200
    a=p.post('/api/beta/spaces',json={'name':'durable'},headers=ph);assert a.status_code==200
    assert p.post('/api/beta/spaces',json={'name':'second click'},headers=ph).json()['id']==a.json()['id']
    assert p.get('/api/beta/admin').status_code==403
    for path in ['/api/play/bootstrap','/api/play/admin/configure','/api/play/admin/delegate','/api/play/authorize-manager','/api/sessions']:
        assert p.post(path,json={},headers=ph).status_code==404
    assert c.patch('/api/beta/admin/users/'+ident,json={'status':'suspended','level':'player'},headers=h).status_code==200
    assert p.get('/api/beta/me').status_code==401

def test_invitation_atomic_and_grant_cannot_be_selected_by_form(env):
    c,s,h,pw=env;r=c.post('/api/beta/admin/invitations',json={'level':'manager','hours':1},headers=h);assert r.status_code==200;code=r.json()['code']
    def attempt(n):
        from fastapi.testclient import TestClient
        from beta.app import app
        with TestClient(app,base_url='https://testserver') as client:
            r=client.post('/api/beta/register',json={'name':'simultaneous'+str(n),'password':pw,'invitation':code},headers={'Origin':'https://testserver'})
            assert r.status_code in [200,403]
            return r.json()['level'] if r.status_code==200 else 'denied'
    with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(attempt,[1,2]))
    assert sorted(results)==['denied','manager']
    r=c.post('/api/beta/register',json={'name':'escalate','password':pw,'level':'manager'},headers=h);assert r.status_code==422
    assert c.post('/api/beta/admin/invitations',json={'level':'super'},headers=h).status_code==422
    for state in ['revoked','expired']:
        r=c.post('/api/beta/admin/invitations',json={'level':'player'},headers=h);code=r.json()['code']
        with s.db() as db:db.execute('UPDATE codes SET '+('revoked=1' if state=='revoked' else 'expires=0')+' WHERE hash=?',(s.digest(code),))
        with pytest.raises(Exception):s.register('bad_'+state,pw,code)

def test_sessions_csrf_password_and_activation_cannot_be_replayed(env):
    c,s,h,pw=env
    assert c.post('/api/beta/logout',json={},headers={'Origin':'https://outside.invalid','X-Beta-CSRF':h['X-Beta-CSRF']}).status_code==403
    assert c.post('/api/beta/logout',json={},headers={'Origin':h['Origin']}).status_code==403
    cookie=c.cookies.get('__Host-talevyr');assert cookie
    assert c.post('/api/beta/password',json={'oldPassword':pw,'newPassword':'changed-synthetic-password'},headers=h).status_code==200
    assert c.get('/api/beta/me').status_code==401
    assert c.post('/api/beta/login',json={'name':'quentin','password':pw},headers=h).status_code==401
    r=c.post('/api/beta/login',json={'name':'quentin','password':'changed-synthetic-password'},headers=h);assert r.status_code==200
    assert 'Secure' in r.headers['set-cookie'] and 'HttpOnly' in r.headers['set-cookie'] and 'SameSite=lax' in r.headers['set-cookie']
    from pathlib import Path
    assert c.post('/api/beta/activate',json={'code':(s.ROOT/'activation').read_text(),'password':pw},headers=h).status_code==403

def test_legacy_admin_public_bootstrap_and_delegate_password(env,monkeypatch,tmp_path):
    c,s,h,pw=env
    monkeypatch.setenv('DB_PATH',str(tmp_path/'native.sqlite'));monkeypatch.setenv('TALEVYR_SERVER_PROFILE','rpg')
    from fastapi.testclient import TestClient
    from main import app
    from branch_demo import admin
    native=TestClient(app,base_url='https://public.example')
    assert native.post('/api/play/admin/configure',json={'password':pw}).status_code==403
    admin.configure_admin_password(pw);owner=admin.login_admin(pw)['token'];d=admin.create_delegate_code(owner);delegate=admin.redeem_delegate_code(d['code'])['token']
    with pytest.raises(PermissionError):admin.change_admin_password(delegate,'unauthorized-password')
    assert native.post('/api/play/admin/change-password',json={'token':delegate,'newPassword':'unauthorized-password'}).status_code==403
    assert native.post('/api/play/admin/delegate',json={'token':delegate}).status_code==403
    admin._config_path().write_text('invalid JSON')
    with pytest.raises(PermissionError):admin.configure_admin_password('another-password')
    assert native.post('/api/play/admin/configure',json={'password':pw}).status_code==403

def test_absent_or_invalid_owner_binding_fails_closed(env):
    c,s,h,pw=env
    p=s.ROOT/'owner-id';original=p.read_text();p.write_text('invalid-owner')
    assert c.get('/').status_code==503
    assert c.post('/api/beta/register',json={'name':'intruder','password':pw},headers=h).status_code==503
    assert c.post('/api/play/admin/configure',json={'password':pw},headers=h).status_code==503
    p.unlink()
    assert c.get('/api/beta/me').status_code==503
    p.write_text(original)
    assert c.get('/api/beta/me').status_code==200


def test_new_recovery_revokes_old_code_without_name_based_authority(env):
    c,s,h,pw=env
    u=s.register('ordinary_quentin_like_name',pw)
    assert not u['super'] and u['status']=='pending'
    first=c.post('/api/beta/admin/recovery/'+u['id'],json={},headers=h).json()['code']
    second=c.post('/api/beta/admin/recovery/'+u['id'],json={},headers=h).json()['code']
    assert c.post('/api/beta/activate',json={'kind':'recovery','code':first,'password':pw},headers=h).status_code==403
    assert c.post('/api/beta/activate',json={'kind':'recovery','code':second,'password':pw},headers=h).status_code==200
    with s.db() as db:row=db.execute('SELECT super,status FROM users WHERE id=?',(u['id'],)).fetchone();assert not row['super'] and row['status']=='pending'


def test_pending_party_invite_does_not_validate_and_unreadable_owner_is_closed(env,monkeypatch):
    c,s,h,pw=env
    from fastapi.testclient import TestClient
    from beta.app import app
    pending=s.register('pending_party_player',pw)
    with s.db() as db:
        owner=db.execute('SELECT id FROM users WHERE super=1').fetchone()[0]
        sp=s.uid();party=s.uid()
        db.execute("INSERT INTO spaces(id,owner,name,status) VALUES (?,?,?,'queued')",(sp,owner,'isolated'))
        db.execute("INSERT INTO parties VALUES (?,?,?,?,?,?,?,?,?)",(party,sp,'isolated','','','','preparation',owner,'test-key'))
        code=s.issue_code(db,'party',target=party,space=sp)
    p=TestClient(app,base_url='https://testserver');r=p.post('/api/beta/login',json={'name':pending['name'],'password':pw},headers=h);ph={'Origin':h['Origin'],'X-Beta-CSRF':r.json()['csrf']}
    assert p.post('/api/beta/redeem',json={'code':code},headers=ph).status_code==403
    with s.db() as db:assert db.execute('SELECT remaining FROM codes WHERE hash=?',(s.digest(code),)).fetchone()[0]==1
    assert c.patch('/api/beta/admin/users/'+pending['id'],json={'status':'active','level':'player'},headers=h).status_code==200
    assert p.post('/api/beta/redeem',json={'code':code},headers=ph).status_code==200
    assert p.post('/api/beta/redeem',json={'code':code},headers=ph).status_code==403
    from pathlib import Path
    read=Path.read_text
    def unreadable(self,*args,**kw):
        if self==s.ROOT/'owner-id':raise PermissionError('isolated unreadable config')
        return read(self,*args,**kw)
    monkeypatch.setattr(Path,'read_text',unreadable)
    assert p.get('/').status_code==503
    assert p.post('/api/play/admin/configure',json={'password':pw},headers=ph).status_code==503


def test_recovery_of_admin_prepared_account_can_finish_activation(env):
    c,s,h,pw=env
    prepared=c.post('/api/beta/admin/accounts',json={'name':'prepared_manager','level':'manager'},headers=h).json()
    issued=c.post('/api/beta/admin/recovery/'+prepared['user'],json={},headers=h).json()
    assert c.post('/api/beta/activate',json={'kind':'activation','code':prepared['code'],'password':pw},headers=h).status_code==403
    assert c.post('/api/beta/activate',json={'kind':'recovery','code':issued['code'],'password':pw},headers=h).status_code==200
    with s.db() as db:
        row=db.execute('SELECT status,level,super FROM users WHERE id=?',(prepared['user'],)).fetchone()
        assert row['status']=='active' and row['level']=='manager' and not row['super']
    assert c.post('/api/beta/login',json={'name':'prepared_manager','password':pw},headers=h).status_code==200
    assert c.post('/api/beta/activate',json={'kind':'recovery','code':issued['code'],'password':pw},headers=h).status_code==403
