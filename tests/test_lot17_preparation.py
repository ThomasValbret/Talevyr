"""Isolated portal brief contract; supplier decisions are not synthesized here."""
import json,os,tempfile
from pathlib import Path

# Establish every native/identity path before importing the app or engine.
RUN=Path(tempfile.mkdtemp(prefix='talevyr-lot17-preparation-tests-'))
os.environ.update(TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
import httpx
from test_beta_accounts import env


def test_public_creation_retains_bounded_brief_and_opening_style(env,monkeypatch):
    client,s,h,_=env
    from beta import app as api
    with s.db() as c:
        owner=c.execute('SELECT id FROM users WHERE super=1').fetchone()[0]
        space=s.uid();c.execute("INSERT INTO spaces(id,owner,name,status) VALUES (?,?,?,'ready')",(space,owner,'Brief17'))
        c.execute("INSERT INTO memberships VALUES (?,?,'owner',1)",(space,owner))
    received=[]
    def rpc(space,path,method='GET',body=None,headers=None,context=None):
        assert path=='/api/play/bootstrap'
        received.append((body,context))
        return httpx.Response(200,json={'sessionId':'native-brief17-'+str(len(received)),'operatorCapability':{'token':'synthetic-native-op17'}})
    monkeypatch.setattr(api,'backend',rpc)
    brief='Une communauté prépare une fête. Les habitants ont des priorités différentes; laissez les PJ choisir leur approche.'
    body={'name':'Brief17','requestId':'brief17-create','humanPlayers':2,'gmMode':'ai_gm','prepNotes':brief,'openingStyle':'social'}
    r=client.post('/api/beta/spaces/'+space+'/parties',json=body,headers=h)
    assert r.status_code==200,r.text
    ident=r.json()['id'];cfg,context=received[0]
    assert context['party']==ident and cfg['prepNotes']==brief and cfg['openingStyle']=='social'
    assert cfg['scenarioMode']=='generate' and cfg['stagedLaunch'] is True
    with s.db() as c:
        stored=json.loads(c.execute('SELECT payload FROM party_setup WHERE party=?',(ident,)).fetchone()[0])
    assert stored['prepNotes']==brief and stored['openingStyle']=='social'
    # Existing creation idempotence does not launch a second bootstrap.
    assert client.post('/api/beta/spaces/'+space+'/parties',json=body,headers=h).json()['id']==ident
    assert len(received)==1
    legacy=client.post('/api/beta/spaces/'+space+'/parties',json={'name':'Default17','requestId':'default17'},headers=h)
    assert legacy.status_code==200
    assert received[-1][0]['prepNotes']=='' and received[-1][0]['openingStyle']=='standard'
    for bad in [{'prepNotes':'x'*1501},{'openingStyle':'arbitrary-method'},{'model':'more-expensive-model'}]:
        assert client.post('/api/beta/spaces/'+space+'/parties',json={**body,'requestId':'bad17',**bad},headers=h).status_code==422
    assert len(received)==2


def test_brief_reaches_all_three_actual_preparation_prompts():
    from branch_demo import engine
    brief='Un conflit de priorités autour d’une ressource commune, sans solution imposée.'
    state={'config':{'language':'fr','prepNotes':brief,'openingStyle':'social'}}
    for builder in [engine._scenario_provider_prompt_bundle,engine._npc_cast_provider_prompt_bundle,engine._opening_frame_provider_prompt_bundle]:
        _,user=builder(state)
        assert json.loads(user)['tableBrief']==brief
    assert json.loads(engine._scenario_provider_prompt_bundle({'config':{}})[1])['tableBrief']==''


def test_funding_phases_do_not_disable_fresh_preparation_or_override_explicit_economy():
    from branch_demo import engine,regie
    from branch_demo.generation_cost import normalize_generation_cost_policy
    phases={phase:regie.policy(phase) for phase in regie.PHASES}
    def state(policy,validated=True):
        return {'config':{'gmMode':'ai_gm','generationCostPolicy':normalize_generation_cost_policy(policy)},'provider':{'model':'gpt-6-luna','validationOk':validated},'actors':{'npcs':[{'id':'existing-npc'}]}}
    assert engine._scenario_plan_provider_required(state({'phases':phases}))
    assert engine._npc_cast_provider_required(state({'phases':phases}))
    assert not engine._scenario_plan_provider_required(state({'phases':phases},False))
    assert not engine._scenario_plan_provider_required(state({'profile':'economy','phases':phases}))


def test_brief_checkpoint_dependency_and_legacy_empty_fingerprint():
    import copy,hashlib
    from branch_demo import campaign_frame
    state={'content':{'world':{'id':'world17'},'ruleset':{'id':'rules17'},'scenario':{'id':'scenario17'},'cast':{'id':'cast17'}},'campaignFrame':{'choices':{'settingGenre':'fantasy'}},'config':{'prepNotes':'Premier brief'}}
    baseline={t:campaign_frame.fingerprint(state,t) for t in ['world_context','rules_context','scenario_plan','npc_and_cast','opening_frame']}
    state['config']['prepNotes']='Brief modifié'
    for task in ['world_context','rules_context']:assert campaign_frame.fingerprint(state,task)==baseline[task]
    for task in ['scenario_plan','npc_and_cast','opening_frame']:assert campaign_frame.fingerprint(state,task)!=baseline[task]
    state['config']['prepNotes']=''
    old={'world':state['content']['world'],'rules':state['content']['ruleset'],'scenario':state['content']['scenario'],'choices':state['campaignFrame']['choices']}
    legacy=hashlib.sha256(json.dumps(old,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    assert campaign_frame.fingerprint(state,'scenario_plan')==legacy


from test_prompt12_campaign_frame import game as native_game


def test_native_bootstrap_persists_brief_and_real_preparation_handlers_forward_it(native_game):
    c,engine,create,state,tick,calls,_=native_game
    brief='La fête approche et les habitants doivent choisir comment entretenir une ressource commune.'
    ctx=create(prepNotes=brief,openingStyle='social',gmMode='ai_gm')
    before=state(ctx)
    assert before['config']['prepNotes']==brief and before['meta']['prepNotes']==brief
    assert before['config']['openingStyle']=='social'
    after=tick(ctx)
    preparation=[p for p in calls if p.get('task') in ['enrich_or_replace_scenario_plan_for_launch_preparation','refine_npc_and_cast_for_launch_preparation','write_opening_frame_for_launch_preparation']]
    assert len(preparation)==3 and all(p['tableBrief']==brief for p in preparation)
    assert after['preparedScenario']['providerScenarioPlan']['version']=='provider_scenario_plan_v1'
    assert after['preparedScenario']['providerNpcCast']['version']=='provider_npc_cast_v1'
    assert after['config']['prepNotes']==brief
