"""Isolated RPG recipe. Run: python qa/lot_d_recipe.py /tmp/talevyr-d-unique"""
import json, os, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RUN=Path(sys.argv[1]).resolve(); RUN.mkdir(parents=True,exist_ok=True)
if len(sys.argv)==2:
    assert not (RUN/'campaign.sqlite').exists(), 'Use a fresh recipe directory'
    for mode in ('create','interrupt','resume'):
        r=subprocess.run([sys.executable,__file__,str(RUN),mode],capture_output=True,text=True)
        (RUN/f'{mode}.log').write_text(r.stdout+r.stderr)
        assert r.returncode==(73 if mode=='interrupt' else 0), (mode,r.stdout,r.stderr)
    print((RUN/'result.json').read_text());sys.exit()
mode=sys.argv[2]
os.environ.update(DB_PATH=str(RUN/'campaign.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_SERVER_PROFILE='rpg')
sys.path.insert(0,str(ROOT))
from fastapi.testclient import TestClient
import main
from branch_demo import engine, providers, router, memory_cluster
for module in (main,engine,router,memory_cluster):
    assert Path(module.__file__).resolve().is_relative_to(ROOT)

def fake(**kw):
    prompt=kw['user_prompt']; key=next((x for x in ('enrich_or_replace_scenario_plan','refine_npc_and_cast','write_opening_frame') if x in prompt),'probe')
    with (RUN/'calls.jsonl').open('a') as f:f.write(json.dumps({'process':os.getpid(),'mode':mode,'step':key})+'\n')
    if key=='refine_npc_and_cast' and mode=='create':raise providers.ProviderCallError('D: distribution temporairement indisponible')
    if key=='write_opening_frame' and mode=='interrupt':os._exit(73)
    data={'title':'Le relais','summary':'Le relais ne répond plus; retrouver la cause.', 'tone':'tendu','openingPressure':'La nuit approche.', 'fronts':[{'name':'Relais','pressure':'silence'}], 'beats':[{'label':'Examiner','purpose':'comprendre'}], 'npcHooks':[], 'memorySeeds':['Le relais est silencieux.']}
    if key=='refine_npc_and_cast':data={'npcUpdates':[],'castNotes':['Distribution existante conservée.'],'memorySeeds':[]}
    if key=='write_opening_frame':data={'locationRef':json.loads(prompt).get('locationContract',{}).get('locationRef'), 'title':'Devant le relais','text':'Devant le relais, votre groupe observe la porte close. La nuit approche et le signal reste muet. Vous pouvez examiner la porte pour chercher comment entrer.', 'openingPressure':'La nuit approche.', 'firstChoices':['Examiner la porte','Observer les alentours'],'memorySeeds':[]}
    if key=='write_opening_frame':
        request=json.loads(prompt)
        if request.get('presenceContract'):
            data['initialPositions']=[{'actorId':a['id'],'locationRef':request['locationContract']['locationRef']} for a in request['presenceContract']['actors'] if not a.get('currentLocation')]
            data['initialPositions'] += [{'actorId':a['id'],'locationRef':next({'id':p['id'],'label':p['name']} for p in request['campaignFrame']['accepted']['locations'] if p['name']==a['currentLocation'])} for a in request['presenceContract']['actors'] if a.get('currentLocation')]
    return {'text':json.dumps(data,ensure_ascii=False) if key!='probe' else 'OK','provider':kw['provider'],'model':kw['model']}
engine.call_chat_provider=providers.call_chat_provider=fake
c=TestClient(main.app)
def post(path,body,token='',extra=None):
    r=c.post('/api/play/'+path,json=body,headers={'X-Table-Capability':token,**(extra or {})});assert r.status_code==200,r.text;return r.json()
if mode=='create':
    v=post('provider/validate',{'provider':'ollama','model':'synthetic','baseUrl':'http://127.0.0.1:11434'})
    a=post('bootstrap',{'campaignName':'D campagne neuve','humanPlayers':1,'aiPlayers':0,'stagedLaunch':True,'provider':'ollama','model':'synthetic','baseUrl':'http://127.0.0.1:11434','providerValidationToken':v['token'],'language':'fr','managerCode':'D-host','joinCode':'D-join','characterAuthorshipMode':'player_authored_only','playerBiographySubmissionMode':'full_biography','setupVoteCategories':[],'asyncPreparationSpeed':'test','embeddingPlan':{'enabled':False}})
    sid=a['sessionId'];host=a['operatorCapability']['token']
    j=post(f'sessions/{sid}/lobby/join',{'seatName':'Alice','password':'D-join'})
    ctx={'sid':sid,'host':host,'player':j['playerCapability']['token'],'seat':j['joinedSeatId'],'actor':j['joinedActorId'],'bio':'Je suis Alice, archiviste du relais. Je cherche ma sœur disparue.'}
    post(f'sessions/{sid}/lobby/bio',{'seatId':ctx['seat'],'bio':ctx['bio']},ctx['player'])
    (RUN/'context.json').write_text(json.dumps(ctx))
    for _ in range(100):
        time.sleep(.1);st=engine._load_session_state(sid)
        if st['asyncPreparation']['status']=='blocked_recoverable':break
    assert st['asyncPreparation']['tasks']['npc_and_cast']['status']=='failed'
    assert st['preparationArtifacts']['tasks']['scenario_plan']['effectApplied']
    (RUN/'before.json').write_text(json.dumps(st,ensure_ascii=False))
else:
    ctx=json.loads((RUN/'context.json').read_text());sid=ctx['sid'];host=ctx['host']
    if mode=='interrupt':
        post(f'sessions/{sid}/provider/recover',{'managerCode':'[redacted]','provider':'ollama','model':'synthetic','baseUrl':'http://127.0.0.1:11434'},host)
        time.sleep(20);raise AssertionError('Opening call did not interrupt')
    interrupted=engine._load_session_state(sid)
    assert interrupted['preparationArtifacts']['tasks']['scenario_plan']==json.loads((RUN/'before.json').read_text())['preparationArtifacts']['tasks']['scenario_plan'], 'Validated scenario checkpoint was replaced during provider recovery'
    assert interrupted['asyncPreparation']['tasks']['opening_frame']['executionStatus']=='outcome_uncertain_until_checkpoint'
    denied_before=engine._load_session_state(sid)
    denied=c.post(f'/api/play/sessions/{sid}/preparation/tick',json={'forceComplete':True},headers={'X-Table-Capability':'outside'})
    assert denied.status_code in (401,403)
    assert engine._load_session_state(sid)==denied_before
    post(f'sessions/{sid}/preparation/tick',{'forceComplete':True},host)
    st=engine._load_session_state(sid)
    assert st['asyncPreparation']['status']=='done',st['asyncPreparation']
    before=json.loads((RUN/'before.json').read_text())
    assert st['preparationArtifacts']['tasks']['scenario_plan']==before['preparationArtifacts']['tasks']['scenario_plan']
    assert st['config']['language']=='fr'
    assert st['config']['setupVoteCategories']==[]
    assert [[a['id'] for a in group] for group in st['actors'].values()]==[[a['id'] for a in group] for group in before['actors'].values()]
    assert engine._get_actor_by_id(st,ctx['actor'])['biography']==ctx['bio']
    post(f'sessions/{sid}/preparation/tick',{'forceComplete':True},host)
    post(f'sessions/{sid}/lobby/ready',{'seatId':ctx['seat'],'ready':True},ctx['player'])
    post(f'sessions/{sid}/lobby/advance',{'managerCode':'[redacted]','phase':'in_play'},host)
    from branch_demo.session_authority import authority_snapshot
    headers={'X-Command-Id':'D-first-action','X-Expected-Revision':str(authority_snapshot(sid)['revision'])}
    body={'actorId':ctx['actor'],'text':'Je me repose un moment pour reprendre mon souffle.'}
    post(f'sessions/{sid}/action',body,ctx['player'],headers)
    after=engine._load_session_state(sid)
    assert after['turn']>st['turn']
    assert any('reprendre mon souffle' in str(row) for row in after['history'])
    assert not engine._pending_roll_requests(after), 'Choose a supported automatic action'
    post(f'sessions/{sid}/action',body,ctx['player'],headers)
    assert engine._load_session_state(sid)==after
    denied=c.get(f'/api/play/sessions/{sid}/view',headers={'X-Table-Capability':'outside'})
    assert denied.status_code in (401,403)
    assert engine._load_session_state(sid)==after
    view=c.get(f'/api/play/sessions/{sid}/view?actorId={ctx["actor"]}',headers={'X-Table-Capability':ctx['player']});assert view.status_code==200
    assert 'reprendre mon souffle' in view.text
    saved=post(f'sessions/{sid}/save',{'slotName':'D-premiere-action'},host,{'X-Command-Id':'D-save-first-action','X-Expected-Revision':str(authority_snapshot(sid)['revision'])})
    loaded=post(f'sessions/{sid}/load-slot',{'slotName':'D-premiere-action','sessionId':saved['sessionId']},host)
    assert engine._get_actor_by_id(loaded['state'],ctx['actor'])['biography']==ctx['bio']
    assert loaded['state']['history']==after['history']
    (RUN/'after.json').write_text(json.dumps(after,ensure_ascii=False))
    calls=[json.loads(x) for x in (RUN/'calls.jsonl').read_text().splitlines()]
    assert sum(x['step']=='enrich_or_replace_scenario_plan' for x in calls)==1,calls
    (RUN/'result.json').write_text(json.dumps({'modules':{m.__name__:m.__file__ for m in (main,engine,router,memory_cluster)},'calls':calls,'status':'passed','firstAction':body,'process':os.getpid()},ensure_ascii=False,indent=2))
