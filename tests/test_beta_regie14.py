"""Captured-only party regie, current narrative authority, lineage and pure reads.

The world fixture uses real portal sessions, memberships and SQLite. Only the
engine RPC is a labelled capture fixture; Docker integration is a separate recipe.
"""
import concurrent.futures
import threading
import httpx
import pytest
from test_beta_13_1 import world, base, env
from test_beta_13_1_transitions import member_setup

@pytest.fixture
def captures(world, monkeypatch):
    client, s, h, users, spaces, parties, api, rpc = world
    from beta.regie_portal import install
    install(api)
    with s.db() as c:
        c.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)', (parties['a'], 'native-older'))
    calls=[]
    def captured(space,path,method='GET',body=None,headers=None,context=None):
        calls.append((space,path,method))
        if path.startswith('/__beta/audit/'):
            sid=path.split('/')[3]
            if path.endswith('/annotations'):
                return httpx.Response(200,json={'id':'diagnostic-1','step':body['step'],'branch':sid})
            return httpx.Response(200,json={'available':True,'budget':{'unrelated':'forbidden'},
                'steps':[{'id':'step1','run':'run1','sid':sid,'kind':'POST','started':'2026-11-16T10:00:00Z','before_id':'b','after_id':'a','payload':{'request':{'text':'Narrative <script> secret'},'applicationSha':'captured-sha'}},
                         {'id':'step2','run':'run2','sid':sid,'kind':'GET','started':'2026-11-16T11:00:00Z','before_id':'a','after_id':'c','payload':{}}],
                'attempts':[{'id':'attempt1','step':'step1','run':'run1','sid':sid,'payload':{'request':{'authorization':'Bearer TECHNICAL_SECRET'},'response':{'text':'fiction retained'}}}],
                'snapshots':{'b':{'revision':1,'state':{'scene':{'location':'historical-before'}}},'a':{'revision':2,'state':{'scene':{'location':'historical-after'}}},'c':{'revision':3,'state':{'scene':{'location':'later'}}}},
                'annotations':[{'id':'annotation1','step':'step1','payload':{'observation':'captured'}}]})
        return rpc(space,path,method,body,headers,context)
    monkeypatch.setattr(api,'backend',captured)
    return world,calls,captured

def test_current_and_historical_captures_no_live_fiction_or_mutation(captures):
    world,calls,rpc=captures;c,s,h,users,spaces,parties,api,_=world
    pb=base(spaces['a'],parties['a'])+'/regie'
    with s.db() as db:events=db.execute('SELECT count(*) FROM events').fetchone()[0]
    r=c.get(pb,params={'branch':'native-older','run':'run1','step':'step1'})
    assert r.status_code==200
    data=r.json();assert data['context']['historical'] is True
    assert data['context']['branch']=='native-older'
    assert len(data['steps'])==len(data['attempts'])==1
    assert set(data['snapshots'])=={'b','a'}
    assert data['snapshots']['a']['state']['scene']['location']=='historical-after'
    assert 'budget' not in data and 'TECHNICAL_SECRET' not in r.text
    assert 'fiction retained' in r.text
    assert all(path.startswith('/__beta/audit/') and method=='GET' for _,path,method in calls)
    with s.db() as db:assert db.execute('SELECT count(*) FROM events').fetchone()[0]==events
    assert c.get(pb,params={'branch':'native-b'}).status_code==403
    assert c.get(pb,params={'run':'nonexistent','step':'step1'}).status_code==404

@pytest.mark.parametrize('suffix',['','/export.json','/export.html'])
def test_player_organizer_cannot_read_regie_or_exports(captures,suffix):
    world,_,_=captures
    c,s,h,users,spaces,parties,api,rpc=world
    uid,p,ph,sp,party,pb=member_setup(world,gm=False)
    denied=p.get(pb+'/regie'+suffix)
    assert denied.status_code==403 and 'historical-before' not in denied.text
    assert p.get('/regie',params={'space':sp,'party':party}).status_code==403
    assert p.post(pb+'/regie/annotations',json={'branch':'native-a','step':'step1','observation':'no'},headers=ph).status_code==403
    assert p.get(base(spaces['b'],parties['b'])+'/regie'+suffix).status_code==403

def test_authorized_page_and_safe_standalone_export(captures):
    world,calls,_=captures;c,s,h,users,spaces,parties,api,rpc=world
    uid,p,ph,sp,party,pb=member_setup(world,gm=True)
    assert p.get('/regie',params={'space':sp,'party':party}).status_code==200
    r=p.get(pb+'/regie/export.html',params={'branch':'native-older','step':'step1'})
    assert r.status_code==200
    assert 'id="captured"' in r.text
    assert 'Narrative \\u003cscript\\u003e secret' in r.text
    assert 'TECHNICAL_SECRET' not in r.text
    assert 'historical-after' in r.text
    assert 'Mot de passe propriétaire' not in r.text
    a=p.post(pb+'/regie/annotations',json={'branch':'native-older','step':'step1','observation':'Diagnostic distinct'},headers=ph)
    assert a.status_code==200 and a.json()['branch']=='native-older'
    assert calls[-1][1]=='/__beta/audit/native-older/annotations'

def test_revoked_gm_during_rpc_does_not_receive_capture(captures,monkeypatch):
    world,calls,rpc=captures;c,s,h,users,spaces,parties,api,_=world
    uid,p,ph,sp,party,pb=member_setup(world,gm=True)
    entered,release=threading.Event(),threading.Event()
    def delayed(*args,**kwargs):
        if args[1].startswith('/__beta/audit/'):
            entered.set();assert release.wait(4)
        return rpc(*args,**kwargs)
    monkeypatch.setattr(api,'backend',delayed)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        future=pool.submit(p.get,pb+'/regie/export.json')
        assert entered.wait(2)
        try:assert c.put('/api/beta/admin/parties/'+party+'/gm',json={'user':uid,'active':False},headers=h).status_code==200
        finally:release.set()
        r=future.result(timeout=3)
    assert r.status_code==403 and 'historical-before' not in r.text

def test_implicit_current_branch_change_refused_explicit_history_allowed(captures,monkeypatch):
    world,calls,rpc=captures;c,s,h,users,spaces,parties,api,_=world
    def changed(*args,**kwargs):
        result=rpc(*args,**kwargs)
        with s.db() as db:
            db.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)',(parties['a'],'native-a'))
            db.execute('UPDATE parties SET native=? WHERE id=?',('native-older',parties['a']))
        return result
    monkeypatch.setattr(api,'backend',changed)
    pb=base(spaces['a'],parties['a'])+'/regie'
    assert c.get(pb).status_code==409
    assert c.get(pb,params={'branch':'native-a'}).status_code==200

def test_private_annotation_rejects_other_source_and_preserves_fiction(tmp_path,monkeypatch):
    monkeypatch.setenv('TALEVYR_REGIE_DB',str(tmp_path/'diagnostics.sqlite'))
    from branch_demo import regie
    from beta.regie_portal import Annotation,record_annotation
    from fastapi import HTTPException
    with regie.db() as c:
        c.execute('INSERT INTO steps(id,sid) VALUES (?,?)',('captured-step','native-a'))
    body=Annotation(branch='native-a',step='captured-step',observation='Secret fictionnel : le roi ment. sk-proj-SYNTHETICSECRET12345 X-Beta-Bridge: OPAQUE-BRIDGE-TEST', evidence='Cookie: OPAQUE-COOKIE-TEST', hypothesis='Authorization: Basic OPAQUE-BASIC-TEST')
    with pytest.raises(HTTPException) as error:record_annotation('native-b',body)
    assert error.value.status_code==404
    with regie.db() as c:assert c.execute('SELECT count(*) FROM annotations').fetchone()[0]==0
    result=record_annotation('native-a',body)
    with regie.db() as c:
        raw=c.execute('SELECT payload FROM annotations WHERE id=?',(result['id'],)).fetchone()[0]
    assert 'le roi ment' in raw
    assert all(marker not in raw for marker in ['SYNTHETICSECRET12345','OPAQUE-BRIDGE-TEST','OPAQUE-COOKIE-TEST','OPAQUE-BASIC-TEST'])

def test_central_attempts_join_same_ledger_scoped_and_exported_without_write(captures):
    world,calls,_=captures;c,s,h,users,spaces,parties,api,rpc=world
    import sqlite3,json
    from branch_demo import regie
    path=s.ROOT/'finance.sqlite'
    with regie.db(path) as db:
        db.execute('CREATE TABLE financial_context(attempt TEXT,space TEXT,party TEXT,native TEXT)')
        for ident,party,source,step in [('central',parties['a'],'native-a','step1'),('probe',parties['a'],'native-a','probe-step'),('other-party',parties['b'],'native-a','step1'),('other-branch',parties['a'],'native-older','step1')]:
            db.execute('INSERT INTO attempts(id,run,step,sid,phase,status,bound,cost,started,payload) VALUES (?,?,?,?,?,?,?,?,?,?)',(ident,'run1',step,source,'scenario_plan','completed',.02,.001,'2026-11-16T10:00:00Z',json.dumps({'request':{'messages':[{'content':'actual captured '+ident}],'authorization':'Bearer SECRET-MARKER'},'response':{'text':'real response '+ident},'applicationSha':'capture-sha'})))
            db.execute('INSERT INTO financial_context VALUES (?,?,?,?)',(ident,spaces['a'],party,source))
    before=path.stat().st_mtime_ns
    pb=base(spaces['a'],parties['a'])+'/regie'
    data=c.get(pb,params={'branch':'native-a','step':'step1'}).json()
    assert {x['id'] for x in data['attempts']}=={'attempt1','central'}
    assert next(x for x in data['attempts'] if x['id']=='central')['cost']==.001
    assert 'other-party' not in str(data) and 'other-branch' not in str(data)
    probe=c.get(pb,params={'branch':'native-a','step':'probe-step'}).json()
    assert probe['steps'][0]['before_id'] is None and probe['snapshots']=={}
    assert probe['attempts'][0]['id']=='probe'
    exported=c.get(pb+'/export.json',params={'branch':'native-a'});assert exported.status_code==200
    assert 'SECRET-MARKER' not in exported.text
    assert path.stat().st_mtime_ns==before
    with sqlite3.connect(path) as db:assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==4

def test_transport_capture_links_central_attempt_with_different_step_identifier():
    from beta.regie_portal import select_bundle,merge_captures
    data={'steps':[{'id':'transport-snapshot','run':'r','sid':'s','started':'2026-11-16T10:00:00Z','before_id':'before','after_id':'after','payload':{'attemptId':'central-attempt'}}], 'snapshots':{'before':{'revision':1},'after':{'revision':1}},'annotations':[]}
    attempt={'id':'central-attempt','run':'r','sid':'s','step':'http-command-step','started':'2026-11-16T10:00:00Z','payload':{}}
    result=select_bundle(merge_captures(data,[attempt]),step='transport-snapshot')
    assert [x['id'] for x in result['attempts']]==['central-attempt']
    assert list(result['snapshots'])==['before','after']

def test_historical_annotation_export_scrubs_technical_cookie_without_fiction_loss():
    from beta.regie_portal import select_bundle
    data={'steps':[{'id':'s','run':'r'}], 'snapshots':{},'annotations':[{'id':'legacy','step':'s','payload':{'observation':'Le roi ment. Cookie: OPAQUE-LEGACY-TEST','hypothesis':'La porte du palais reste fermée.'}}]}
    result=select_bundle(data)
    assert 'OPAQUE-LEGACY-TEST' not in str(result)
    assert 'Le roi ment' in str(result) and 'La porte du palais' in str(result)
    assert 'OPAQUE-LEGACY-TEST' in str(data), 'Read expurgation must not silently rewrite historical stored records.'
