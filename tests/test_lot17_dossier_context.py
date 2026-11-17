"""Whole actual GM request assembly after captured preparation, no provider sends."""
import copy,json,os,tempfile
from pathlib import Path
import pytest
RUN=Path(tempfile.mkdtemp(prefix='talevyr-lot17-dossier-tests-'))
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from branch_demo import narrative_focus as n,characters
from test_prompt12_campaign_frame import game as native_game
ROOT=Path(__file__).resolve().parents[1]


def test_real_captured_plan_then_native_game_request_has_no_abandoned_private_pressure_or_leads(native_game,monkeypatch):
    c,e,create,state,tick,calls,_=native_game
    from branch_demo import providers
    captured=json.loads((ROOT/'qa/artifacts/vps/lot17/private-frame-before.json').read_text());base_supplier=e.call_chat_provider;record=[];game_phase={'active':False}
    def provider(**kw):
        try:p=json.loads(kw['user_prompt'])
        except ValueError:p={}
        if 'enrich_or_replace' in p.get('task',''):
            return {'text':captured['rawPlanResponse'],'provider':kw['provider'],'model':kw['model']}
        if game_phase['active']:
            record.append({'system':kw['system_prompt'],'user':kw['user_prompt']})
            return {'text':'Les habitants vous saluent. Ils vous proposent d’écouter leurs besoins avant de choisir librement si vous souhaitez participer, sans engagement imposé.','provider':kw['provider'],'model':kw['model']}
        return base_supplier(**kw)
    monkeypatch.setattr(e,'call_chat_provider',provider);monkeypatch.setattr(providers,'call_chat_provider',provider)
    ctx=create(scenarioMode='generate',gmMode='ai_gm',openingStyle='social');before=state(ctx);a=before['actors']['humans'][0]
    old_values=[v for v in a['biographyPayload'].values() if isinstance(v,str) and len(v)>45]
    old_values.extend(v for v in a['privateBriefing'].values() if isinstance(v,str) and len(v)>45)
    old_leads=[r['id'] for r in before['preparedScenario']['leadWeb']]
    bio='Une histoire personnelle confirmée, avec un engagement libre et aucun passé choisi à la place du joueur.'
    assert c.post('/api/play/sessions/'+ctx['sid']+'/lobby/bio',json={'seatId':ctx['seat'],'bio':bio},headers={'X-Table-Capability':ctx['player']}).status_code==200
    after=tick(ctx)
    assert after['actors']['humans'][0]['biography']==bio
    assert after['promptDossier']['rulesPrompt']==before['promptDossier']['rulesPrompt']
    assert after['promptDossier']['worldFoundryText']==before['promptDossier']['worldFoundryText']
    assert after['content']['world']==before['content']['world'] and after['content']['ruleset']==before['content']['ruleset']
    assert after['preparedScenario']['summary']!=before['preparedScenario']['summary']
    assert after['promptDossier']['scenarioFrame']!=before['promptDossier']['scenarioFrame']
    assert c.post('/api/play/sessions/'+ctx['sid']+'/lobby/ready',json={'seatId':ctx['seat'],'ready':True},headers={'X-Table-Capability':ctx['player']}).status_code==200
    r=c.post('/api/play/sessions/'+ctx['sid']+'/lobby/advance',json={'phase':'in_play','managerCode':'p12-fixture-manager'},headers={'X-Table-Capability':ctx['host']});assert r.status_code==200,r.text
    v=c.get('/api/play/sessions/'+ctx['sid']+'/view',params={'actorId':ctx['actor'],'seatId':ctx['seat']},headers={'X-Table-Capability':ctx['player']}).json();game_phase['active']=True
    r=c.post('/api/play/sessions/'+ctx['sid']+'/action',json={'actorId':ctx['actor'],'text':'Je salue les habitants et demande ce qui peut être discuté ensemble, sans prendre d’engagement.','expressionClass':'declared_intent'},headers={'X-Table-Capability':ctx['player'],'X-Command-Id':'wire-context17','X-Expected-Revision':str(v['authority']['revision'])});assert r.status_code==200,r.text
    assert record,'The test must exercise the actual GM provider call, not a canned private answer'
    wire=json.dumps(record,ensure_ascii=False)
    for value in old_values:
        assert value not in wire and json.dumps(value,ensure_ascii=False)[1:-1] not in wire,value
    for lead in old_leads:assert lead not in wire,lead
    assert 'bootstrap_scenario_prompts_refreshed' not in wire
    # Historic diagnostic copies remain retained, but never sent as actor memory.
    saved=state(ctx);archives=[x for x in saved['preparationArtifacts']['events'] if x.get('kind')=='bootstrap_scenario_prompts_refreshed'];assert archives
    assert before['promptDossier']['gmMasterPrompt']==archives[0]['archived']['gmMasterPrompt']


def bound_case(custom=None):
    old={'campaignFrameText':'OLD_FRAME17','campaignFoundryText':'OLD_FOUNDRY17','scenarioFrame':'OLD_PRIVATE_STAY17','scenarioGenerationPlanText':'OLD_LEADS17','beatSeedKitText':'OLD_BEATS17'}
    dossier={**old,**{k:'RULE_KEEP17\n'+ '\n'.join(old.values()) for k in n._SCENARIO_PROMPT_COMPOSITES},'rulesPrompt':'RULE_KEEP17','worldFoundryText':'WORLD_KEEP17'}
    prepared={'summary':'OLD_SUMMARY17','leadWeb':[{'id':'new-lead17','playerView':'Une piste actuelle.'}],'fronts':[{'name':'Un accord nouveau'}]}
    n.bind_bootstrap_scenario_prompts(dossier,prepared,custom or {})
    return {'config':{'scenarioMode':'generate','openingStyle':'social'},'promptDossier':dossier,'preparedScenario':prepared,'scene':{'location':'Lieu accepté','objective':'Choix libre'},'lobby':{'phase':'character_build'},'turn':0}, {'title':'Autre situation17','summary':'Une solution reste à choisir.','raw':{'hiddenTruth':'Des besoins différents mais sincères.'}}


def test_other_case_rebuilds_segments_but_preserves_later_authored_edits():
    s,p=bound_case();s['promptDossier']['gmMasterPrompt']='AUTHORED_EDIT17 : conserver cette instruction particulière.';before=copy.deepcopy(s)
    changed=n.refresh_accepted_scenario_prompts(s,p)
    assert changed and s['preparedScenario']['summary']!='OLD_SUMMARY17'
    assert s['promptDossier']['gmMasterPrompt']==before['promptDossier']['gmMasterPrompt']
    assert 'OLD_PRIVATE_STAY17' not in s['promptDossier']['perceptionPrompt']
    assert s['promptDossier']['rulesPrompt']=='RULE_KEEP17' and s['promptDossier']['worldFoundryText']=='WORLD_KEEP17'


def test_explicit_custom_prompt_at_build_is_not_mistaken_for_an_unchanged_generated_prompt():
    s,p=bound_case({'gmDirectives':'CUSTOM_GM_AUTHOR17 : conserver les consignes de cet auteur.'});before=copy.deepcopy(s['promptDossier'])
    assert all(x['authored'] for x in before['bootstrapScenarioPromptBinding']['composites'].values())
    n.refresh_accepted_scenario_prompts(s,p)
    for key in n._SCENARIO_PROMPT_COMPOSITES:assert s['promptDossier'][key]==before[key]
    assert s['promptDossier']['rulesPrompt']==before['rulesPrompt']


@pytest.mark.parametrize('condition',['played','advanced','legacy','unmarked'])
def test_no_automatic_rewrite_of_played_or_unattested_dossiers(condition):
    s,p=bound_case()
    if condition=='played':s['lobby']['phase']='in_play'
    if condition=='advanced':s['turn']=1
    if condition=='legacy':s['config']['scenarioMode']='library'
    if condition=='unmarked':s['promptDossier'].pop('bootstrapScenarioPromptBinding')
    before=copy.deepcopy(s);assert n.refresh_accepted_scenario_prompts(s,p)==[];assert s==before


def test_native_builder_marks_explicit_custom_gm_directive_as_authored_at_creation(native_game):
    c,e,create,state,tick,calls,_=native_game
    instruction='CONSIGNE_AUTEUR17 : conserver cette instruction explicite de présentation.'
    ctx=create(gmMode='human_gm',customPromptBundle={'gmDirectives':instruction})
    dossier=state(ctx)['promptDossier']
    assert instruction in dossier['gmMasterPrompt']
    assert dossier['bootstrapScenarioPromptBinding']['composites']['gmMasterPrompt']['authored'] is True
