"""Captured-instant reads, with a >100MB archive but bounded decoded detail."""
import os,tempfile
from pathlib import Path
RUN=Path(tempfile.mkdtemp(prefix='talevyr-lot17-regie-lazy-'))
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'no-credentials.json'),TALEVYR_INFERENCE_PAUSED='1')
import json,sqlite3,tracemalloc
import pytest,httpx
from test_beta_13_1 import world,base,env
from test_beta_13_1_transitions import member_setup
from branch_demo import regie


def test_large_archive_decodes_only_selected_snapshot_once(tmp_path,monkeypatch):
    path=tmp_path/'large.sqlite';monkeypatch.setenv('TALEVYR_REGIE_DB',str(path))
    with regie.db() as c:
        for index in range(110):
            ident='snapshot-'+str(index)
            payload=json.dumps({'revision':index,'state':{'scene':{'location':'historical-'+str(index)},'padding':'x'*1_000_000}})
            c.execute('INSERT INTO snapshots VALUES (?,?)',(ident,payload))
            c.execute('INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?)',('step-'+str(index),'run-a' if index<109 else 'run-b','branch-a','GET',str(index).zfill(5),str(index).zfill(5),ident,ident,json.dumps({'path':'/captured/view','response':{'text':'PRIVATE-DETAIL-'+str(index)+'y'*200_000}})))
        c.execute('INSERT INTO annotations VALUES (?,?,?,?)',('note','step-3','now','{"observation":"only selected annotation"}'))
    assert path.stat().st_size>100_000_000
    original=regie.json.loads;large=[];decoded_payloads=[]
    def decode(value,*args,**kwargs):
        if len(value)>500_000:large.append(len(value))
        if len(value)>50_000:decoded_payloads.append(len(value))
        return original(value,*args,**kwargs)
    monkeypatch.setattr(regie.json,'loads',decode)
    tracemalloc.start()
    selected=regie.bundle('branch-a',compact=True,step='step-3')
    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    assert len(large)==1,'identical before/after snapshot must be decoded once'
    assert len(decoded_payloads)==2,'only one step payload and its single deduplicated state may be decoded'
    assert peak<20_000_000
    assert len(selected['steps'])==110 and selected['selectedStep']=='step-3'
    assert set(selected['snapshots'])=={'snapshot-3'}
    assert selected['snapshots']['snapshot-3']['state']['scene']['location']=='historical-3'
    assert [s['id'] for s in selected['steps'] if s['captureLoaded']]==['step-3']
    assert 'PRIVATE-DETAIL-4' not in json.dumps(selected)
    assert selected['annotations'][0]['id']=='note'
    if os.environ.get('TALEVYR_LOT17_LAZY_PROOF'):
        Path(os.environ['TALEVYR_LOT17_LAZY_PROOF']).write_text(json.dumps({'kind':'synthetic archive, Python heap instrumentation; not container RSS','source':regie.__file__,'databaseBytes':path.stat().st_size,'storedSnapshots':110,'storedSteps':110,'loadedSnapshots':1,'largeSnapshotDecodes':len(large),'largePayloadDecodes':len(decoded_payloads),'peakPythonBytes':peak,'maximumPythonBytesAsserted':20_000_000,'paidCalls':0},indent=2)+'\n')
    large.clear()
    wrong_run=regie.bundle('branch-a','run-b',compact=True,step='step-3')
    assert len(wrong_run['steps'])==1 and not wrong_run['snapshots'] and not large
    assert selected['runs']==['run-a','run-b']


def test_legacy_bundle_contract_remains_available(tmp_path,monkeypatch):
    monkeypatch.setenv('TALEVYR_REGIE_DB',str(tmp_path/'legacy.sqlite'))
    with regie.db() as c:
        c.execute('INSERT INTO snapshots VALUES (?,?)',('snap','{"state":{"scene":{"location":"legacy"}}}'))
        for n in range(2):c.execute('INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?)',('step'+str(n),'run','sid','GET',str(n),str(n),'snap','snap','{}'))
    result=regie.bundle('sid')
    assert len(result['steps'])==2 and result['snapshots']['snap']['state']['scene']['location']=='legacy'
    assert 'captureMode' not in result


@pytest.fixture
def lazy(world,monkeypatch):
    c,s,h,users,spaces,parties,api,original=world;calls=[]
    def captured(space,path,method='GET',body=None,headers=None,context=None):
        from urllib.parse import urlsplit,parse_qs
        url=urlsplit(path)
        if url.path.startswith('/__beta/audit/'):
            query=parse_qs(url.query);calls.append((space,path,method));assert query['compact']==['true']
            branch=url.path.rsplit('/',1)[-1];chosen=query.get('step',['second'])[0]
            rows=[{'id':ident,'sid':branch,'run':'run','kind':'GET','started':'2026-11-17T10:0'+str(i)+':00Z','before_id':'s'+ident,'after_id':'s'+ident,'captureLoaded':ident==chosen,'payload':{'path':'/view',**({'request':{'text':'detail '+ident}} if ident==chosen else {})}} for i,ident in enumerate(('first','second'))]
            selected=next((r for r in rows if r['id']==chosen),None)
            return httpx.Response(200,json={'available':True,'captureMode':'selected_instant_v1','selectedStep':chosen if selected else '', 'steps':rows,'snapshots':{'s'+chosen:{'revision':1,'state':{'scene':{'location':'captured '+chosen}}}} if selected else {},'annotations':[],'attempts':[],'runs':['run']})
        return original(space,path,method,body,headers,context)
    monkeypatch.setattr(api,'backend',captured)
    return world,calls


def test_portal_returns_targeted_instant_and_index_after_authorized_lazy_rpc(lazy):
    world,calls=lazy;c,s,h,users,spaces,parties,api,_=world
    path=base(spaces['a'],parties['a'])+'/regie'
    r=c.get(path,params={'step':'first','run':'run'});assert r.status_code==200,r.text
    data=r.json();assert len(data['steps'])==1 and data['steps'][0]['id']=='first'
    assert len(data['timeline'])==2 and set(data['snapshots'])=={'sfirst'}
    assert 'detail second' not in r.text and data['context']['step']=='first'
    assert 'Un instant' in data['exportScope']
    from urllib.parse import urlsplit,parse_qs
    query=parse_qs(urlsplit(calls[-1][1]).query);assert query['step']==['first'] and query['run']==['run']
    assert c.get(path,params={'step':'unknown'}).status_code==404
    exported=c.get(path+'/export.json',params={'step':'first'})
    assert exported.status_code==200 and len(exported.json()['timeline'])==2
    assert len(exported.json()['steps'])==1


def test_financial_only_instant_is_selected_before_decoding_other_attempts(lazy,monkeypatch):
    world,_=lazy;c,s,h,users,spaces,parties,api,_=world
    path=s.ROOT/'finance.sqlite'
    with regie.db(path) as db:
        db.execute('CREATE TABLE financial_context(attempt TEXT,space TEXT,party TEXT,native TEXT)')
        for ident,step in [('probe17','financial-only'),('other17','other-financial')]:
            db.execute('INSERT INTO attempts(id,run,step,sid,phase,status,started,payload) VALUES (?,?,?,?,?,?,?,?)',(ident,'run',step,'native-a','scenario_plan','completed','2026-11-17T10:00:00Z',json.dumps({'request':{'messages':[{'content':ident+'x'*100_000}]},'applicationSha':'fixture'})))
            db.execute('INSERT INTO financial_context VALUES (?,?,?,?)',(ident,spaces['a'],parties['a'],'native-a'))
    original=json.loads;decoded=[]
    def decode(value,*args,**kwargs):
        if isinstance(value,str) and len(value)>50_000:decoded.append(value[:60])
        return original(value,*args,**kwargs)
    monkeypatch.setattr(json,'loads',decode)
    result=c.get(base(spaces['a'],parties['a'])+'/regie',params={'step':'financial-only'})
    assert result.status_code==200,result.text
    data=result.json();assert data['selectedStep']=='financial-only' and data['snapshots']=={}
    assert data['steps'][0]['before_id'] is None
    assert [a['id'] for a in data['attempts']]==['probe17']
    assert len(data['timeline'])==4 and 'other17' not in str(data['attempts'])
    assert not any('other17' in text for text in decoded)


def test_lazy_regie_does_not_grant_organizer_or_player_narrative_access(lazy):
    world,calls=lazy;c,s,h,users,spaces,parties,api,_=world
    uid,player,ph,sp,party,pb=member_setup(world,gm=False)
    n=len(calls)
    for suffix in ['', '/export.json','/export.html']:
        assert player.get(pb+'/regie'+suffix,params={'step':'first'}).status_code==403
    assert len(calls)==n
