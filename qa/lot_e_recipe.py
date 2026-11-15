"""Six paired RPG executions plus an audience witness, each resumed in a fresh process.
Run with an unused directory: python qa/lot_e_recipe.py /tmp/talevyr-e-run
"""
import os,sys,json,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; RUN=Path(sys.argv[1]).resolve();RUN.mkdir(parents=True,exist_ok=True)
if len(sys.argv)==2:
    assert not list(RUN.glob('*.sqlite')), 'Use a fresh directory'
    for case in ('sheet-low','sheet-high','past-fulfilled','past-broken','choice-loan','choice-gift','past-unseen'):
        for phase in ('act','resume'):
            r=subprocess.run([sys.executable,__file__,str(RUN),case,phase],capture_output=True,text=True,timeout=90)
            (RUN/f'{case}-{phase}.log').write_text(r.stdout+r.stderr)
            assert r.returncode==0,(case,phase,r.stdout,r.stderr)
    rows={case:json.loads((RUN/f'{case}-resume.json').read_text()) for case in ('sheet-low','sheet-high','past-fulfilled','past-broken','choice-loan','choice-gift','past-unseen')}
    assert rows['sheet-low']['first']['roll']['total']==6
    assert rows['sheet-high']['first']['roll']['total']==9
    assert rows['sheet-low']['first']['totalProgressDelta']<rows['sheet-high']['first']['totalProgressDelta']
    for stage in ('first','followup'):
        assert rows['past-fulfilled'][stage]['socialResolution']['defenseProfile']['modifier']==-1
        assert rows['past-broken'][stage]['socialResolution']['defenseProfile']['modifier']==1
        assert rows['past-fulfilled'][stage]['totalProgressDelta']==1
        assert rows['past-broken'][stage]['totalProgressDelta']==0
    assert rows['past-unseen']['first']['socialResolution']['defenseProfile']['modifier']==0
    assert 'commitment_fulfilled' not in json.dumps(rows['past-unseen']['first']['socialResolution'])
    assert rows['sheet-low']['followup']['roll']['total']==6
    assert rows['sheet-high']['followup']['roll']['total']==9
    assert rows['choice-loan']['returned'] and not rows['choice-gift']['returned']
    (RUN/'results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));print('PASS: six executions + unseen witness, each in two processes');sys.exit()
case,phase=sys.argv[2:];os.environ.update(DB_PATH=str(RUN/f'{case}.sqlite'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_CREDENTIALS_FILE=str(RUN/f'{case}-credentials.json'))
sys.path.insert(0,str(ROOT))
from fastapi.testclient import TestClient
import main
from branch_demo import engine,providers,router,canonical_consequences,character_rules
from branch_demo.session_authority import authority_snapshot
for module in (main,engine,router,canonical_consequences,character_rules):assert Path(module.__file__).resolve().is_relative_to(ROOT)
c=TestClient(main.app);draws=[]
class Dice:
    def randint(self,low,high):
        assert low<=3<=high;draws.append([low,high,3]);return 3
engine.random.SystemRandom=Dice
ctx={};reply='Le résultat mécanique est appliqué; la situation reste ouverte.'
def fake(**kw):
    with (RUN/f'{case}-provider.jsonl').open('a') as f:f.write(json.dumps({'phase':phase,'prompt':kw.get('user_prompt',''),'response':reply},ensure_ascii=False)+'\n')
    return {'text':reply,'provider':'ollama','model':'synthetic'}
def stream(**kw):
    yield {'type':'token','text':fake(**kw)['text']}
    yield {'type':'finish'}
engine.call_chat_provider=providers.call_chat_provider=fake
engine.call_chat_provider_stream=providers.call_chat_provider_stream=stream

def post(path,body,token='',cmd=None):
    headers={'X-Table-Capability':token}
    if cmd:headers.update({'X-Command-Id':cmd,'X-Expected-Revision':str(authority_snapshot(ctx['sid'])['revision'])})
    r=c.post('/api/play/'+path,json=body,headers=headers);assert r.status_code==200,(path,r.text);return r.json()
def state():return engine._load_session_state(ctx['sid'])
def persist(st):engine._sessions_api().update_session_workspace_state(ctx['sid'],json.dumps(st))
def command(text,cmd):
    body={'actorId':ctx['actor'],'text':text,'targetActorId':ctx['npc']}
    if case.startswith('choice-'):body.pop('targetActorId')
    revision=authority_snapshot(ctx['sid'])['revision']
    r=post(f"sessions/{ctx['sid']}/action",body,ctx['player'],cmd)
    pending=engine._pending_roll_requests(state())
    if pending:
        assert len(pending)==1
        post(f"sessions/{ctx['sid']}/roll",{'actorId':ctx['actor'],'requestId':pending[0]['id']},ctx['player'],cmd+'-roll')
    after=state()
    # The initial command receipt must remain idempotent even after its roll.
    r=c.post(f"/api/play/sessions/{ctx['sid']}/action",json=body,headers={'X-Table-Capability':ctx['player'],'X-Command-Id':cmd,'X-Expected-Revision':str(revision)})
    assert r.status_code==200,r.text
    assert state()==after
    return after
if phase=='act':
    a=post('bootstrap',{'campaignName':'E controlled','humanPlayers':1,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'rulesetId':'graphwrite_edge','language':'fr','managerCode':'Ehost','joinCode':'Ejoin','seed':779,'setupVoteCategories':[]})
    ctx={'sid':a['sessionId'],'host':a['operatorCapability']['token']}
    j=post(f"sessions/{ctx['sid']}/lobby/join",{'seatName':'Alice','password':'Ejoin'})
    ctx.update(player=j['playerCapability']['token'],actor=j['joinedActorId'])
    st=state();actor=engine._get_actor_by_id(st,ctx['actor']);actor['name']='Alice';npc=st['actors']['npcs'][0];npc['name']='Aster';ctx['npc']=npc['id']
    actor['currentLocation']=npc['currentLocation']=st['scene']['location'];st['scene'].update(flowMode='free',clockTarget=100,progress=0,threat=0,status='active');st['runtimeTurnState']['reactionWindow']={'open':False}
    for who in (actor,npc):
        for skill in who['rulesSheet']['skills']:
            if skill['id'] in ('combat','social','resistance'):skill.update(value=0,training=0,attributeContribution=0,perkBonus=0)
    if case=='sheet-high':next(s for s in actor['rulesSheet']['skills'] if s['id']=='combat').update(training=3,value=3)
    npc['socialPosture']={'attitude':'neutral','pressureState':'calm','dominantLever':'duty','commitmentStrength':'medium','stakesLevel':'low'}
    actor['inventory']=['Clef cuivre'];actor['equipment']={'bag':['Clef cuivre'],'equipped':[]};npc['inventory']=[];npc['equipment']={'bag':[],'equipped':[]}
    persist(st)
    if case.startswith('past-'):
        payload={'family':'commitment','consequenceId':'pledge-relay','actorId':ctx['actor'],'targetActorIds':[ctx['npc']],'summary':'Alice doit protéger le relais.','visibility':'actors','visibleActorIds':[ctx['actor']] if case=='past-unseen' else [ctx['actor'],ctx['npc']], 'data':{'promisorActorId':ctx['actor'],'beneficiaryActorIds':[ctx['npc']],'text':'Protéger le relais au prix de son équipement de secours','costLevel':'high','status':'active'}}
        post(f"sessions/{ctx['sid']}/canonical-consequences",payload,ctx['host'],'E-past-active')
        payload['data']['status']='broken' if case=='past-broken' else 'fulfilled'
        post(f"sessions/{ctx['sid']}/canonical-consequences",payload,ctx['host'],'E-past-transition')
        st=state()
        known=(st['actorBeliefRuntime']['actors'].get(ctx['npc']) or {}).get('facts') or {}
        assert ('consequence.commitment.pledge-relay' in known)==(case!='past-unseen')
        assert st['canonicalTimeline']['events'][-1]['source']
        ctx['prelude']={'timeline':st['canonicalTimeline'],'ledger':st['canonicalConsequenceLedger']}
    if case.startswith('choice-'):
        # Real provider routing; only transport functions above are doubled.
        post(f"sessions/{ctx['sid']}/provider/recover",{'managerCode':'[redacted]','provider':'ollama','model':'synthetic','baseUrl':'http://127.0.0.1:11434'},ctx['host'])
        st=state();st['config']['gmMode']='ai_gm';persist(st)
        reply='Alice remet la Clef cuivre à Aster. Aster accepte la clef et la prend.\n<state_changes>'+json.dumps([{'op':'transfer','actorId':ctx['actor'],'targetActorId':ctx['npc'],'item':'Clef cuivre','evidence':'Alice remet la Clef cuivre à Aster. Aster accepte la clef et la prend.'}])+'</state_changes>'
        text='Je prête la Clef cuivre à Aster.' if case=='choice-loan' else 'Je donne définitivement la Clef cuivre à Aster.'
    elif case.startswith('sheet-'):text='Je frappe Aster.'
    else:text='Je persuade Aster de me donner le code du relais.'
    ctx['initial']=state();after=command(text,'E-first-command');ctx['first']=after['lastResolution'];ctx['draws']=draws[:]
    assert any(e.get('kind') in ('action_resolved','consequence_possession') for e in after['canonicalTimeline']['events'])
    ctx['firstScene']=after['scene']
    ctx['postFirstLedger']=after['canonicalConsequenceLedger']
    assert after['lastResolution'].get('phase')!='technical_failure',after['lastResolution']
    assert after['canonicalTimeline']['events']
    saved=post(f"sessions/{ctx['sid']}/save",{'slotName':'E-controlled'},ctx['host'],'E-save-command');ctx['saved']=saved['sessionId']
    (RUN/f'{case}-context.json').write_text(json.dumps(ctx,ensure_ascii=False))
else:
    ctx=json.loads((RUN/f'{case}-context.json').read_text())
    loaded=post(f"sessions/{ctx['sid']}/load-slot",{'slotName':'E-controlled','sessionId':ctx['saved']},ctx['host'])
    st=state();assert st['lastResolution']==ctx['first']
    assert st['canonicalConsequenceLedger']==ctx['postFirstLedger']
    if case.startswith('choice-'):
        reply='Aster vous rend la Clef cuivre.\n<state_changes>'+json.dumps([{'op':'transfer','actorId':ctx['npc'],'targetActorId':ctx['actor'],'item':'Clef cuivre','evidence':'Aster vous rend la Clef cuivre.'}])+'</state_changes>'
        after=command('Je demande à Aster de me rendre la Clef cuivre.','E-return-command')
        returned='Clef cuivre' in engine._get_actor_by_id(after,ctx['actor'])['inventory']
        assert returned==(case=='choice-loan'),after['lastResolution']
    else:
        after=command('Je frappe Aster.' if case.startswith('sheet-') else 'Je persuade Aster de me donner le code du relais.','E-followup-command');returned=None
    view=c.get(f"/api/play/sessions/{ctx['sid']}/view?actorId={ctx['actor']}",headers={'X-Table-Capability':ctx['player']});assert view.status_code==200
    denied=c.get(f"/api/play/sessions/{ctx['sid']}/view",headers={'X-Table-Capability':'outsider'});assert denied.status_code in (401,403)
    assert state()==after
    result={'case':case,'modules':{m.__name__:m.__file__ for m in (main,engine,router)},'firstScene':ctx['firstScene'],'afterScene':after['scene'],'canonicalActions':[e for e in after['canonicalTimeline']['events'] if e.get('kind') in ('action_resolved','consequence_possession')],'initialSkill':engine._get_actor_by_id(ctx['initial'],ctx['actor'])['rulesSheet']['skills'],'first':ctx['first'],'followup':after['lastResolution'],'draws':ctx['draws'],'followupDraws':draws,'postFirstLedger':ctx['postFirstLedger'],'ledger':after['canonicalConsequenceLedger'],'returned':returned,'projection':view.json().get('view',{}),'prelude':ctx.get('prelude'),'npcKnownPrelude':list(((ctx['initial'].get('actorBeliefRuntime') or {}).get('actors',{}).get(ctx['npc']) or {}).get('facts',{}))}
    (RUN/f'{case}-resume.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
