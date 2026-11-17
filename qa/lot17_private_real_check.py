"""One bounded post-fix REAL GM check; preparation replays labelled captures.

Root-only isolated Lot17 stage, normal portal/finance/native handlers. This is not
another played campaign. No key source is read, no old delegation is reactivated.
TALEVYR_LOT17_PRIVATE_REAL_GO=one-gm-under-existing-1usd python qa/lot17_private_real_check.py
Original provider unit and consumer state are restored in finally. Never reruns an
uncertain command: inspect the protected private-verification.json instead.
"""
import hashlib,json,os,re,sqlite3,subprocess,sys,time,uuid
from pathlib import Path
from datetime import datetime,timezone
def finish_prepared_check(q):
    """Resume only the proven prepared G after pre-transport harness assertions.

    No preparation or old uncertain operation is replayed here. Its exact
    receipts, both harness failures and revoked grants remain preserved.
    """
    root=q.ROOT;meta_path=root/'private-verification-final.json'
    assert not meta_path.exists(),'Retain the final real command; never blindly repeat it'
    old=json.loads((root/'private-verification-reconciled.json').read_text());original=json.loads((root/'private-verification.json').read_text())
    assert old.get('providerRestored') and old.get('consumerRestored') and 'receipt' in old['commands']['prepare'] and 'receipt' in old['commands']['launch']
    main=json.loads((root/'recipe.json').read_text());party=old['party'];space=old['space'];native=old['native'];actor=old['actor'];assert party!=main['party']
    counter=root/'private-verification-reconciled-real-count.json';assert json.loads(counter.read_text())['sends']==0
    with sqlite3.connect('file:'+str(root/'finance.sqlite')+'?mode=ro',uri=True) as c:
        rows=c.execute('SELECT a.id,a.payload,f.cost_nusd FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE f.party=?',(party,)).fetchall()
        assert len(rows)==4 and all(json.loads(r[1]).get('simulation') and r[2]==0 for r in rows),'No recovery after any potentially real admission'
        assert c.execute('SELECT state FROM grants WHERE id=?',(old['grant'],)).fetchone()[0]=='revoked'
        assert c.execute('SELECT ceiling FROM credentials WHERE id=?',(main['connection'],)).fetchone()[0]==10**9
    source=q.SOURCE;assert q.SHA=='611e40acf634036fe979f56b7df490ad859f94ff'
    db=q.BASE/'spaces'/space/'data/game.sqlite'
    with sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True) as c:s=json.loads(c.execute('SELECT workspace_state FROM sessions WHERE id=?',(native,)).fetchone()[0])
    assert s['lobby']['phase']=='in_play'
    person=next(a for a in s['actors']['humans'] if a['id']==actor);assert person['privateBriefing']['status']=='not_prepared'
    archived=next(e['archived'] for e in s['preparationArtifacts']['events'] if e.get('kind')=='bootstrap_private_frame_invalidated')
    old_values=[]
    for field in ('privateHandout','privateObjective','privateBriefing','biographyPayload'):
        v=archived.get(field)
        if isinstance(v,str) and len(v)>30:old_values.append(v)
        elif isinstance(v,dict):old_values.extend(v for v in v.values() if isinstance(v,str) and len(v)>45)
    def absent(values,text):return all(v not in text and json.dumps(v,ensure_ascii=False)[1:-1] not in text for v in values)
    assert absent(old_values,json.dumps(person,ensure_ascii=False))
    pb='/spaces/'+space+'/parties/'+party;ep=pb+'/engine/api/play/sessions/'+native
    q.login('alice')
    def call(path,method='GET',body=None,headers=None):return q.call('alice',path,method,body,headers=headers)
    grant=call(pb+'/financing','POST',{'credentialId':main['connection'],'requestId':'lot17-private-gm-final-consent','roles':['gm_presenter'],'models':['gpt-6-luna'],'modes':['default'],'ceilingUsd':'0.05'})
    call(pb+'/financing','PATCH',{'role':'gm_presenter','grantId':grant['id'],'model':'gpt-6-luna','mode':'default'})
    meta={'kind':'ONE REAL post-fix GM context check after labelled captured preparation, not another played campaign','sha':q.SHA,'party':party,'space':space,'native':native,'actor':actor,'sourceParty':main['party'],'grant':grant['id'],'connection':main['connection'],'globalConnectionCeilingUsd':'1','grantCeilingUsd':'0.05','startedUtc':q.now(),'priorProof':str(root/'private-verification-reconciled.json'),'sourcePreparation':old['sourcePreparation'],'sourceAttempts':old['preparedSourceAttempts'],'prepareReconciledWithSameCommand':old['commands']['prepare']['id']==original['commands']['prepare']['id'],'harnessFailuresRetained':['wrapper directory denied before transport; zero financial attempts','public mechanical summary was mistakenly included in private-content absence assertion; preparation completed with four simulated zero-cost attempts'],'privateProjectionMessage':person['privateHandout'],'biographyPreserved':hashlib.sha256(person['biography'].encode()).hexdigest()==old['before']['biographySha256'],'oldPrivateHashesChecked':list(dict.fromkeys(hashlib.sha256(v.encode()).hexdigest() for v in old_values)),'ledgerBefore':{k:v for k,v in q.ledger().items() if k!='rows'},'status':'prepared'}
    q.write(meta_path,meta)
    provider='talevyr-lot17-provider-test.service';consumer='talevyr-lot17-contributions-test.service';unit=Path('/etc/systemd/system')/provider;old_unit=unit.read_bytes();was_active=subprocess.run(['systemctl','is-active','--quiet',consumer]).returncode==0
    ops=Path('/opt/talevyr-operations/lot17-private-verification-611e40a-reconciled');assert ops.is_dir()
    subprocess.run(['runuser','-u','talevyr-beta','-g','talevyr-beta-runtime','--','/opt/talevyr-beta-env/bin/python','-c','import sys;sys.path.insert(0,'+repr(str(ops))+');import lot17_private_boundary'],cwd=source,env={**os.environ,'PYTHONPATH':str(source)},check=True,capture_output=True)
    meta['consumerWasActive']=was_active
    try:
        subprocess.run(['systemctl','stop',consumer],check=True)
        assert str(source).encode() in old_unit and b'uvicorn beta.provider_transport:app --uds' in old_unit
        unit.write_bytes(old_unit.replace(b'uvicorn beta.provider_transport:app --uds',('uvicorn lot17_private_boundary:app --app-dir '+str(ops)+' --uds').encode()))
        subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','restart',provider],check=True);time.sleep(.7)
        v=call(ep+'/view');assert absent(old_values,json.dumps(v,ensure_ascii=False));meta['projectionClean']=True
        command='lot17-private-real-final-'+uuid.uuid4().hex;body={'actorId':actor,'text':'Je salue les habitants et demande ce qui peut être discuté ensemble, sans prendre d’engagement ni décider pour quelqu’un.','expressionClass':'declared_intent'}
        meta['command']={'id':command,'revision':v['authority']['revision'],'path':ep+'/action','body':body};q.write(meta_path,meta)
        started=time.monotonic();result=call(ep+'/action','POST',body,{'X-Command-Id':command,'X-Expected-Revision':str(v['authority']['revision'])});meta['durationSeconds']=time.monotonic()-started;meta['receipt']=q.clean(result)
        after=call(ep+'/view');q.write(root/'private-verification-result-projection.json',q.clean(after))
        with sqlite3.connect('file:'+str(root/'finance.sqlite')+'?mode=ro',uri=True) as c:
            c.row_factory=sqlite3.Row;rows=[dict(r) for r in c.execute('SELECT a.*,f.cost_nusd,f.bound_nusd FROM attempts a JOIN financial_context f ON a.id=f.attempt WHERE f.party=?',(party,))]
        real=[r for r in rows if not json.loads(r['payload']).get('simulation')];assert len(real)==1 and real[0]['phase']=='gm_presenter'
        r=real[0];p=json.loads(r['payload']);wire=json.dumps(p['request'],ensure_ascii=False);assert absent(old_values,wire) and 'bootstrap_private_frame_invalidated' not in wire, 'Old provisional private material remains in actual GM request; preserve wire and diagnose before any new call'
        assert r['status']=='completed' and r['cost_nusd'] is not None and r['cost_nusd']<=50000000
        meta['realContext']={'attempt':r['id'],'status':r['status'],'phase':r['phase'],'model':p['request']['model'],'mode':p['request'].get('service_tier'),'requestSha256':hashlib.sha256(wire.encode()).hexdigest(),'oldPrivateValuesAbsent':True,'diagnosticArchiveAbsent':True,'usage':p.get('usage'),'costNusd':r['cost_nusd'],'boundNusd':r['bound_nusd'],'response':(p.get('response') or {}).get('choices')}
        meta['simulationAttempts']=[{'id':r['id'],'phase':r['phase'],'costNusd':r['cost_nusd']} for r in rows if json.loads(r['payload']).get('simulation')]
        assert len(meta['simulationAttempts'])==4 and all(r['costNusd']==0 for r in meta['simulationAttempts'])
        # The organizer/funder still cannot read narrative diagnostics. Do not
        # request a full accumulated audit export here: it is not needed.
        assert q.clients['alice'].get('/api/beta'+pb+'/audit').status_code==403
        meta['organizerFunderAuditStatus']=403;meta['status']='passed'
    except BaseException as exc:meta['status']='failed';meta['failure']=q.clean_technical_error(str(exc));raise
    finally:
        try:meta['revocation']=call('/finance/grants/'+grant['id'],'DELETE',{})
        except Exception as exc:meta['revocationError']=q.clean_technical_error(str(exc))
        unit.write_bytes(old_unit);subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','restart',provider],check=True)
        if was_active:subprocess.run(['systemctl','start',consumer],check=True)
        meta['providerRestored']=unit.read_bytes()==old_unit;meta['consumerRestored']=subprocess.run(['systemctl','is-active','--quiet',consumer]).returncode==0 if was_active else True
        assert json.loads((root/'recipe.json').read_text())['party']==main['party'];meta['mainPartyContextPreserved']=True;meta['endedUtc']=q.now();meta['ledgerAfter']={k:v for k,v in q.ledger().items() if k!='rows'}
        q.write(meta_path,meta)
        q.write(Path(__file__).resolve().parents[1]/'qa/artifacts/vps/lot17/private-real-context-check.json',q.clean(meta))
    print(json.dumps({'status':meta['status'],'realAttempt':meta['realContext']['attempt'],'costNusd':meta['realContext']['costNusd'],'providerRestored':meta['providerRestored'],'consumerRestored':meta['consumerRestored']}))

assert os.geteuid()==0 and os.environ.get('TALEVYR_LOT17_PRIVATE_REAL_GO')=='one-gm-under-existing-1usd'
BASE=Path('/var/lib/talevyr-lot17/stage');ROOT=BASE/'control'
RECOVERY='--reconcile-proven-unengaged-harness-failure' in sys.argv
META=ROOT/('private-verification-reconciled.json' if RECOVERY else 'private-verification.json')
assert BASE.is_dir()
os.umask(0o077)
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lot17_recipe as q
if '--finish-prepared-private-check' in sys.argv:
    finish_prepared_check(q);sys.exit(0)
assert not META.exists(),'An existing check is retained; do not issue a fresh inference to resume blindly'
assert q.ROOT==ROOT and q.SHA=='611e40acf634036fe979f56b7df490ad859f94ff'
SOURCE=q.SOURCE;cfg=json.loads((ROOT/'recipe.json').read_text());MAIN=cfg['party'];SPACE=cfg['space'];CONNECTION=cfg['connection']
PROVIDER='talevyr-lot17-provider-test.service';CONSUMER='talevyr-lot17-contributions-test.service'
UNIT=Path('/etc/systemd/system')/PROVIDER
BIO='VÉRIFICATION TECHNIQUE17 : je garde mes choix personnels et demande avant de m’engager; mon histoire ne change pas avec la préparation.'
meta={'kind':'Post-fix explicit verification, not a second played campaign','sha':q.SHA,'startedUtc':q.now(),'space':SPACE,'sourceParty':MAIN,'connection':CONNECTION,'realAttemptLimit':1,'newGrantCeilingUsd':'0.05','globalConnectionCeilingUsd':'1','commands':{},'preparedSourceAttempts':{'scenario_plan':'6d615f91e6414758a802cc82d478f063','npc_and_cast':'ae23739e913440619a0ce573d068a282','opening_frame':'ef14b81a210d48159c8ee9118b4aca77'},'sourcePreparation':'Captured REAL responses replayed as SIMULATION; opening place reference explicitly adapted to the new accepted frame.','checkState':'initializing'}
def persist():q.write(META,meta)
def call(path,method='GET',body=None,headers=None,status=200,who='alice'):return q.call(who,path,method,body,status,headers)
def command(label,path,body,revision=None):
    assert label not in meta['commands'],'Do not repeat an existing command after a lost response'
    h={'X-Command-Id':previous['commands']['prepare']['id'] if RECOVERY and label=='prepare' else 'lot17-private-check-'+uuid.uuid4().hex}
    if revision is not None:h['X-Expected-Revision']=str(revision)
    row={'reconcilesUnengagedHarnessFailure':bool(RECOVERY and label=='prepare'),'id':h['X-Command-Id'],'path':path,'body':body,'startedUtc':q.now(),'revision':revision};meta['commands'][label]=row;persist()
    result=call(path,'POST',body,headers=h);row.update(receipt=q.clean(result),endedUtc=q.now());persist();return result

def own_state(native):
    p=BASE/'spaces'/SPACE/'data/game.sqlite'
    with sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True) as c:
        r=c.execute('SELECT workspace_state,revision FROM sessions WHERE id=?',(native,)).fetchone()
    assert r is not None;return json.loads(r[0]),r[1]

def attempt_rows():
    with sqlite3.connect('file:'+str(ROOT/'finance.sqlite')+'?mode=ro',uri=True) as c:
        c.row_factory=sqlite3.Row
        return [dict(r) for r in c.execute('SELECT a.id,a.phase,a.status,a.payload,f.cost_nusd,f.bound_nusd,f.party FROM attempts a JOIN financial_context f ON f.attempt=a.id ORDER BY started')]

source_responses={}
if RECOVERY:
    previous=json.loads((ROOT/'private-verification.json').read_text())
    assert previous.get('providerRestored') and previous.get('consumerRestored')
    with sqlite3.connect('file:'+str(ROOT/'finance.sqlite')+'?mode=ro',uri=True) as check:
        assert check.execute('SELECT count(*) FROM financial_context WHERE party=?',(previous['party'],)).fetchone()[0]==0,'No retry after a possibly sent attempt'
        assert check.execute('SELECT state FROM grants WHERE id=?',(previous['grant'],)).fetchone()[0]=='revoked'
    assert json.loads((ROOT/'private-verification-real-count.json').read_text())['sends']==0
    assert previous['commands']['prepare']['body']=={} and not previous['commands']['prepare'].get('receipt')
    meta['originalPrepareCommandReused']=previous['commands']['prepare']['id']
    meta['priorUnengagedHarnessFailure']={'party':previous['party'],'source':str(ROOT/'private-verification.json'),'financialAttempts':0,'code':'wrapper_directory_not_group_traversable','oldOperationPreserved':'uncertain; no direct control-plane mutation'}
with sqlite3.connect('file:'+str(ROOT/'finance.sqlite')+'?mode=ro',uri=True) as c:
    cap=c.execute('SELECT ceiling FROM credentials WHERE id=?',(CONNECTION,)).fetchone();assert cap and cap[0]==10**9
    for phase,ident in meta['preparedSourceAttempts'].items():
        row=c.execute('SELECT a.payload,f.party FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE a.id=?',(ident,)).fetchone();assert row and row[1]==MAIN
        response=json.loads(row[0])['response'];source_responses[phase]=json.loads(response['choices'][0]['message']['content'])
meta['sourceResponseHashes']={k:hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest() for k,v in source_responses.items()}
meta['ledgerBefore']={k:v for k,v in q.ledger().items() if k!='rows'};persist()
q.login('alice');q.login('admin');health=q.clients['alice'].get('/healthz');assert health.status_code==200 and health.json()['sha']==q.SHA
r=call('/spaces/'+SPACE+'/parties','POST',{'name':'VÉRIFICATION17 — privé après préparation (rejeu puis un appel réel)','requestId':'lot17-private-verification-once','humanPlayers':1,'aiPlayers':0,'settingGenre':'fantasy','gmMode':'ai_gm','openingStyle':'social','prepNotes':q.BRIEF})
PARTY=r['id'];assert PARTY!=MAIN;assert not RECOVERY or PARTY==previous['party'];meta['party']=PARTY;persist();pb='/spaces/'+SPACE+'/parties/'+PARTY
r=q.clients['alice'].get('/play',params={'space':SPACE,'party':PARTY});assert r.status_code==200
ctx=json.loads(re.search(r'const ctx=(\{.*?\});',r.text).group(1));assert ctx['party']==PARTY and ctx['space']==SPACE
native=ctx['native'];ep=pb+'/engine/api/play/sessions/'+native;meta['native']=native;meta['actor']=ctx['actor'];persist()
if not RECOVERY:
    call(ep+'/lobby/bio','POST',{'seatId':ctx['seat'],'bio':BIO});call(ep+'/lobby/ready','POST',{'seatId':ctx['seat'],'ready':True})
pre,_=own_state(native);actor=next(a for a in pre['actors']['humans'] if a['id']==ctx['actor']);frame=pre['campaignFrame'];place=next(p for p in frame['locations'] if p['id']==frame['sceneLocationId'])
old_values=[]
for field in ('privateHandout','privateObjective','privateBriefing','biographyPayload'):
    value=actor.get(field)
    if isinstance(value,str) and len(value)>30:old_values.append(value)
    elif isinstance(value,dict):old_values.extend(v for v in value.values() if isinstance(v,str) and len(v)>45)
meta['before']={'biographySha256':hashlib.sha256(actor['biography'].encode()).hexdigest(),'oldPrivateFieldSha256':[hashlib.sha256(v.encode()).hexdigest() for v in old_values],'serverProvenancePresent':actor.get('bootstrapPrivateFrame',{}).get('source')=='bootstrap_player_frame_v1','privateFrameStatus':actor.get('bootstrapPrivateFrame',{}).get('status'),'position':actor.get('currentLocation'),'acceptedPlace':{'id':place['id'],'label':place['name']}}
assert meta['before']['serverProvenancePresent'] and old_values
catalog=call(pb+'/financing')['catalog'];grant=call(pb+'/financing','POST',{'credentialId':CONNECTION,'requestId':'lot17-private-verification-consent'+('-reconciled' if RECOVERY else ''),'roles':catalog['roles'],'models':['gpt-6-luna'],'modes':['default'],'ceilingUsd':'0.05'})
meta['grant']=grant['id'];persist()
for role in catalog['roles']:call(pb+'/financing','PATCH',{'role':role,'grantId':grant['id'],'model':'gpt-6-luna','mode':'default'})
# Only this fixture copy is adapted; the original real response remains intact.
source_responses['opening_frame']['locationRef']={'id':place['id'],'label':place['name']}
ops=Path('/opt/talevyr-operations')/('lot17-private-verification-611e40a'+('-reconciled' if RECOVERY else ''));assert not ops.exists();ops.mkdir(mode=0o750);ops.chmod(0o750);os.chown(ops,0,10001)
fixture=ops/'responses.json';fixture.write_text(json.dumps({'party':PARTY,'responses':source_responses},ensure_ascii=False));fixture.chmod(0o640);os.chown(fixture,0,10001)
count=ROOT/('private-verification-reconciled-real-count.json' if RECOVERY else 'private-verification-real-count.json');count.write_text(json.dumps({'sends':0}));count.chmod(0o600);os.chown(count,10001,10001)
wrapper=ops/'lot17_private_boundary.py'
wrapper.write_text('''import json,fcntl,os
from pathlib import Path
from beta import provider_transport as transport
from branch_demo.regie import utc
FIXTURE=Path('''+repr(str(fixture))+''')
COUNT=Path('''+repr(str(count))+''')
data=json.loads(FIXTURE.read_text());original_execute=transport.execute;original_send=transport.send_once

def one_send(payload,secret,timeout):
    with COUNT.open('r+') as f:
        fcntl.flock(f,fcntl.LOCK_EX);v=json.load(f)
        if v['sends']>=1:raise RuntimeError('Vérification terminée: un seul envoi réel autorisé; aucune relance.')
        v.update(sends=1,startedUtc=utc());f.seek(0);json.dump(v,f);f.truncate();f.flush();os.fsync(f.fileno())
    return original_send(payload,secret,timeout)

def execute(context,payload,sender=None):
    if context.get('party')!=data['party']:return original_execute(context,payload,sender)
    phase=context.get('phase')
    if phase in ('scenario_plan','npc_and_cast','opening_frame'):
        try:p=json.loads(payload['messages'][-1]['content'])
        except ValueError:p={}
        content='OK' if 'validation' in context.get('step','') or 'validation' in context.get('command','') else json.dumps(data['responses'][phase],ensure_ascii=False)
        def replay(request,secret,timeout):
            return {'id':'simulation17-capture-'+phase,'model':request['model'],'service_tier':request.get('service_tier','default'),'choices':[{'index':0,'message':{'role':'assistant','content':content},'finish_reason':'stop'}],'usage':{'prompt_tokens':0,'completion_tokens':0,'prompt_tokens_details':{'cached_tokens':0}},'_talevyr_simulation':True}
        return original_execute(context,payload,replay)
    if phase!='gm_presenter':raise RuntimeError('Cette vérification ne finance qu’un envoi réel MJ, sans fonction auxiliaire.')
    return original_execute(context,payload,one_send)
transport.execute=execute
app=transport.app
''');wrapper.chmod(0o640);os.chown(wrapper,0,10001)
subprocess.run(['runuser','-u','talevyr-beta','-g','talevyr-beta-runtime','--','/opt/talevyr-beta-env/bin/python','-c', 'import sys;sys.path.insert(0,'+repr(str(ops))+');import lot17_private_boundary'],cwd=SOURCE,env={**os.environ,'PYTHONPATH':str(SOURCE)},check=True,capture_output=True)
original=UNIT.read_bytes();assert str(SOURCE).encode() in original and b'uvicorn beta.provider_transport:app --uds' in original
backup=ROOT/('private-verification-reconciled-provider.service.before' if RECOVERY else 'private-verification-provider.service.before');backup.write_bytes(original);backup.chmod(0o600)
consumer_active=subprocess.run(['systemctl','is-active','--quiet',CONSUMER]).returncode==0
meta['consumerWasActive']=consumer_active;meta['providerUnitBackup']=str(backup);meta['wrapperSha256']=hashlib.sha256(wrapper.read_bytes()).hexdigest();persist()
try:
    subprocess.run(['systemctl','stop',CONSUMER],check=True)
    UNIT.write_bytes(original.replace(b'uvicorn beta.provider_transport:app --uds',('uvicorn lot17_private_boundary:app --app-dir '+str(ops)+' --uds').encode()))
    subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','restart',PROVIDER],check=True);time.sleep(.7)
    preparation=command('prepare',pb+'/prepare',{});assert preparation['status']=='done',preparation
    command('launch',pb+'/launch',{})
    after,_=own_state(native);a=next(a for a in after['actors']['humans'] if a['id']==ctx['actor'])
    assert a['biography']==BIO and a.get('privateBriefing',{}).get('status')=='not_prepared'
    assert a['privateHandout']=='Aucun élément privé validé pour ce scénario.'
    assert not any(v in json.dumps(a,ensure_ascii=False) for v in old_values)
    meta['afterPreparation']={'biographyPreserved':True,'privateStatus':a['privateBriefing']['status'],'playerMessage':a['privateHandout'],'oldPrivateValuesInActor':False,'archivedPrivateFrames':len([e for e in after.get('preparationArtifacts',{}).get('events',[]) if e.get('kind')=='bootstrap_private_frame_invalidated'])};persist()
    v=call(ep+'/view');assert not any(x in json.dumps(v,ensure_ascii=False) for x in old_values)
    meta['projectionClean']=True
    # Visible, non-mechanical question; the explicit class follows the native GM
    # action/arbitration path rather than asking a private-knowledge canned reply.
    text='Je salue les habitants et demande ce qui peut être discuté ensemble, sans prendre d’engagement ni décider pour quelqu’un.'
    started=time.monotonic();result=command('one-real-gm',ep+'/action',{'actorId':ctx['actor'],'text':text,'expressionClass':'declared_intent'},v['authority']['revision']);meta['gmDurationSeconds']=time.monotonic()-started
    after_view=call(ep+'/view');q.write(ROOT/'private-verification-result-projection.json',q.clean(after_view))
    rows=[x for x in attempt_rows() if x['party']==PARTY];sim=[r for r in rows if json.loads(r['payload']).get('simulation')];real=[r for r in rows if not json.loads(r['payload']).get('simulation')]
    assert len(real)==1 and real[0]['phase']=='gm_presenter',[(r['phase'],r['status']) for r in real]
    payload=json.loads(real[0]['payload']);wire=json.dumps(payload['request'],ensure_ascii=False)
    assert not any(value in wire for value in old_values), 'Old provisional private material remains in actual GM request'
    assert 'bootstrap_private_frame_invalidated' not in wire
    meta['realContext']={'attempt':real[0]['id'],'phase':real[0]['phase'],'status':real[0]['status'],'model':payload['request']['model'],'mode':payload['request'].get('service_tier'),'requestSha256':hashlib.sha256(wire.encode()).hexdigest(),'oldPrivateValuesAbsent':True,'diagnosticArchiveAbsent':True,'usage':payload.get('usage'),'knownCostNusd':real[0]['cost_nusd'],'boundNusd':real[0]['bound_nusd'],'visibleResponse':(payload.get('response') or {}).get('choices')}
    assert real[0]['status']=='completed' and real[0]['cost_nusd'] is not None and real[0]['cost_nusd']<=50000000
    meta['simulationAttempts']=[{'id':r['id'],'phase':r['phase'],'costNusd':r['cost_nusd']} for r in sim]
    assert all(r['cost_nusd']==0 for r in sim)
    # Narrative authority remains distinct from organization/funding.
    assert q.clients['alice'].get('/api/beta'+pb+'/audit').status_code==403
    assert q.clients['admin'].get('/api/beta'+pb+'/audit').status_code==200
    meta['regieAuthority']={'organizerFunder':403,'syntheticAdmin':200}
    meta['checkState']='passed'
except BaseException as exc:
    meta['checkState']='failed';meta['failure']=q.clean_technical_error(str(exc));persist();raise
finally:
    meta['endedUtc']=q.now()
    try:
        if meta.get('grant'):meta['revoke']=call('/finance/grants/'+meta['grant'],'DELETE',{})
    except Exception as exc:meta['revokeError']=q.clean_technical_error(str(exc))
    UNIT.write_bytes(original)
    subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','restart',PROVIDER],check=True)
    if consumer_active:subprocess.run(['systemctl','start',CONSUMER],check=True)
    meta['providerRestored']=UNIT.read_bytes()==original
    meta['consumerRestored']=subprocess.run(['systemctl','is-active','--quiet',CONSUMER]).returncode==0 if consumer_active else True
    meta['ledgerAfter']={k:v for k,v in q.ledger().items() if k!='rows'}
    assert json.loads((ROOT/'recipe.json').read_text())['party']==MAIN,'Main recipe context must remain unchanged'
    meta['mainPartyContextPreserved']=True;persist()
    q.write(Path(__file__).resolve().parents[1]/'qa/artifacts/vps/lot17/private-real-context-check.json',q.clean(meta))
q.write(Path(__file__).resolve().parents[1]/'qa/artifacts/vps/lot17/private-real-context-check.json',q.clean(meta))
print(json.dumps({'status':meta['checkState'],'sha':q.SHA,'party':PARTY,'realAttempt':meta.get('realContext',{}).get('attempt'),'knownCostNusd':meta.get('realContext',{}).get('knownCostNusd'),'providerRestored':meta['providerRestored'],'consumerRestored':meta['consumerRestored']}))
