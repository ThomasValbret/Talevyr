"""Supplier-only simulations, real parser/ruling/consequence selection and handlers."""
import os,tempfile,json
from pathlib import Path
R=Path(tempfile.mkdtemp(prefix='talevyr-world-engine-'))
os.environ.update(DB_PATH=str(R/'game.sqlite'),TALEVYR_BETA_ROOT=str(R/'control'),TALEVYR_BETA_SPACES=str(R/'spaces'),TALEVYR_REGIE_DB=str(R/'regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(R/'no-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game
from test_talevyr_lot7 import target_scene,persist,command
from branch_demo import engine,providers,canonical_consequences as cc,temporal_memory as tm


def setup(game,monkeypatch,response):
    c,sid,cap,actor,npc=target_scene(game)
    state=engine._load_session_state(sid);state['config'].update(gmMode='ai_gm',language='fr')
    state['provider']={'provider':'openai','model':'gpt-6-luna'}
    state.setdefault('generationCostPolicy',{})
    # Configure through the same existing policy normalizer; initial data only.
    from branch_demo.generation_cost import normalize_generation_cost_policy
    policy=normalize_generation_cost_policy(state.get('config',{}).get('generationCostPolicy'))
    policy['canonicalization']={'mode':'same_call_bounded','maxProposalsPerGmCall':1,'autoCommitGroundedShared':True}
    state['config']['generationCostPolicy']=policy
    state['generationCostPolicy']=policy
    state['scene'].update(status='active',threat=0,progress=0)
    # Technical fixture: establish this acting character's local presence, not
    # a scene fallback for every actor. Normal opening proof is separate.
    engine._get_actor_by_id(state,actor)['currentLocation']=state['scene']['location']
    def supplier(**kw):return {'text':response,'provider':kw['provider'],'model':kw['model']}
    monkeypatch.setattr(providers,'call_chat_provider',supplier)
    monkeypatch.setattr(engine,'call_chat_provider',lambda **kw:engine.durable_call_chat_provider(providers.call_chat_provider,**kw))
    return c,sid,cap,actor,state


def material_response(location):
    public='Le dispositif est remis en état et son écoulement fonctionne de nouveau. Les supports restent en place et aucune autre installation n’est modifiée.'
    return public+'<gm_ruling>{"mode":"accept","outcome":"final"}</gm_ruling><state_changes>[]</state_changes><canonical_consequences>'+json.dumps([{'family':'location_state','consequenceId':'sluice','evidence':public,'data':{'locationId':location,'label':'Écluse','condition':'repaired','accessible':True,'transformations':['Écoulement rétabli']}}],ensure_ascii=False)+'</canonical_consequences>'


def test_rejected_material_proposal_never_publishes_its_success(game,monkeypatch):
    c,sid,cap,actor,state=setup(game,monkeypatch,'OK')
    response=material_response(state['scene']['location']);setup_supplier=lambda **kw:{'text':response,'provider':kw['provider'],'model':kw['model']}
    monkeypatch.setattr(providers,'call_chat_provider',setup_supplier)
    before=deepcopy(state)
    resolution=engine.TurnResolution('use_technique',{'total':1},0,1,'failure','Échec constaté par les règles.')
    text,source,_=engine._produce_gm_response_with_ruling(state,actor=engine._get_actor_by_id(state,actor),actor_name='Alice',action_text='Je répare le dispositif.',resolution=resolution)
    assert source=='fault_containment_minimum_continuity'
    assert 'n’a pas été confirmé' in text and 'fonctionne de nouveau' not in text
    assert cc.canonical_consequence_key('location_state','sluice')not in (state.get('canonicalConsequenceLedger')or{}).get('records',{})
    assert state.get('canonicalFacts')==before.get('canonicalFacts')


def test_accepted_material_result_is_committed_through_normal_proposal_pipeline(game,monkeypatch):
    c,sid,cap,actor,state=setup(game,monkeypatch,'OK');response=material_response(state['scene']['location'])
    monkeypatch.setattr(providers,'call_chat_provider',lambda **kw:{'text':response,'provider':kw['provider'],'model':kw['model']})
    result=engine._produce_gm_response_with_ruling(state,actor=engine._get_actor_by_id(state,actor),actor_name='Alice',action_text='Je remets ce dispositif en état.',resolution=engine.TurnResolution('use_technique',None,0,0,'freeform','Aucun jet exigé.'))
    assert result[1].startswith('director_stack:')
    row=state['canonicalConsequenceLedger']['records']['consequence.location_state.sluice']
    assert row['value']['condition']=='repaired' and row['value']['accessible']is True
    assert cc.canonical_requirement_met(state,{'family':'location_state','consequenceId':'sluice','field':'condition','equals':'repaired'})


def test_known_durable_facts_selected_outside_recent_log_without_private_latest_value(game,monkeypatch):
    _,_,_,actor,state=setup(game,monkeypatch,'OK');bob=next(a['id']for a in state['actors']['humans']if a['id']!=actor)
    first=cc.apply_canonical_consequence(state,family='location_state',consequence_id='old-pump',visibility='actors',visible_actor_ids=[actor],data={'locationId':state['scene']['location'],'label':'Pompe ancienne','condition':'repaired','accessible':True},summary='La pompe ancienne est réparée.')
    cc.apply_canonical_consequence(state,family='location_state',consequence_id='old-pump',visibility='actors',visible_actor_ids=[bob],data={'locationId':state['scene']['location'],'label':'SECRET_POMPE_V2','condition':'broken'},summary='SECRET_POMPE_V2')
    for i in range(12):
        # Explicit synthetic pressure, not a long campaign or critic memory.
        event=tm.append_canonical_event(state,kind='synthetic_context_pressure',summary=f'Échange de pression synthétique {i}.',visibility='shared',facts=[{'key':f'pressure.{i}','value':i,'label':f'Note {i}'}])
        state['history'].append({'type':'gm','speaker':'MJ','text':f'Échange neutre synthétique {i}.'})
    text=engine._llm_user_prompt(state,actor=engine._get_actor_by_id(state,actor),actor_name='Alice',action_text='Je vérifie la pompe ancienne.',resolution=engine.TurnResolution('freeform',None,0,0,'freeform','Pas de jet.'))
    recent=text.split('Recent log:\n',1)[1]
    assert 'Pompe ancienne'not in recent and 'pompe ancienne est réparée'not in recent
    frame=engine._durable_world_prompt_frame(state,actor,'Je vérifie la pompe ancienne.')
    assert 'old-pump'in frame and 'repaired'in frame and first['event']['id']in frame
    assert 'SECRET_POMPE_V2'not in frame and 'SECRET_POMPE_V2'not in text


def test_personal_offer_in_ordinary_speech_reaches_canonical_pipeline(game,monkeypatch):
    c,sid,cap,actor,state=setup(game,monkeypatch,'OK');npc=state['actors']['npcs'][0]
    offer='Je peux aider aujourd’hui, sans prendre en charge un entretien régulier.'
    public=npc['name']+' accepte cette aide limitée à aujourd’hui, sans entretien régulier.'
    row={'family':'commitment','consequenceId':'limited-help','evidence':public,'data':{'promisorActorId':actor,'beneficiaryActorIds':[npc['id']],'text':'Aide ponctuelle','status':'active','limits':['aujourd’hui','sans entretien régulier'],'acceptedByActorIds':[actor,npc['id']],'acceptanceEvidenceByActorId':{actor:offer,npc['id']:public}}}
    response=public+'<canonical_consequences>'+json.dumps([row],ensure_ascii=False)+'</canonical_consequences>';prompts=[]
    def supplier(**kw):
        prompts.append(kw['user_prompt']);return {'text':response,'provider':kw['provider'],'model':kw['model']}
    monkeypatch.setattr(providers,'call_chat_provider',supplier);persist(sid,state)
    budgets=deepcopy(state['runtimeTurnState']['actors'][actor]['currentBudgets'])
    r=command(c,sid,cap,'action',{'actorId':actor,'text':offer,'expressionClass':'roleplay_utterance','addressedToActorId':npc['id']})
    assert r.status_code==200,r.text
    after=engine._load_session_state(sid)
    fact=after['canonicalConsequenceLedger']['records']['consequence.commitment.limited-help']['value']
    assert fact['status']=='active' and fact['offerText']==offer and fact['limits']==row['data']['limits']
    assert after['runtimeTurnState']['actors'][actor]['currentBudgets']==budgets
    assert any('CONVERSATION ONLY' in p and '<canonical_consequences>'in p for p in prompts)
    view=c.get('/api/play/sessions/'+sid+'/view',params={'actorId':actor},headers={'X-Table-Capability':cap})
    assert view.status_code==200 and 'limited-help' in view.text
    starting_count=len(prompts)
    # The native command receipt is authoritative, not an implicit new request.
    replay=c.post('/api/play/sessions/'+sid+'/action',json={'actorId':actor,'text':offer,'expressionClass':'roleplay_utterance','addressedToActorId':npc['id']},headers={'X-Table-Capability':cap,'X-Command-Id':r.json()['authority']['commandId'],'X-Expected-Revision':str(r.json()['authority']['revision']-1)})
    assert replay.status_code==200 and replay.json()['authority']['duplicate'] is True
    assert len(prompts)==starting_count


def test_retained_fact_event_provenance_outlives_recent_event_index():
    s={'actorBeliefRuntime':{'actors':{'alice':{'eventIds':['recent'], 'facts':{'k':{'sourceEventId':'older-known'}}},'bob':{'eventIds':['private-bob'],'facts':{}}}}}
    assert engine._known_consequence_event_ids(s,'alice')==['recent','older-known']
    assert 'private-bob'not in engine._known_consequence_event_ids(s,'alice')


@pytest.mark.parametrize('family',['location_state','commitment'])
@pytest.mark.parametrize('material',['partial','repaired'])
def test_later_public_examination_consumes_material_condition_with_same_raw_dice(game,monkeypatch,material,family):
    from branch_demo.session_authority import issue_capability,authority_snapshot
    c,sid,cap,actor,state=setup(game,monkeypatch,'OK')
    state['config']['gmMode']='human_facilitated'
    state['scene'].update(objective='Vérifier que le dispositif est fonctionnel.',progress=4,clockTarget=5,status='active',threat=0,
        completionRequirements=[{'family':family,'consequenceId':'sluice' if family=='location_state' else 'repair-agreement','field':'condition' if family=='location_state' else 'status','equals':'repaired' if family=='location_state' else 'fulfilled'}])
    persist(sid,state);op=issue_capability(sid,role='operator')['token']
    payload={'family':family,'consequenceId':'sluice' if family=='location_state' else 'repair-agreement','actorId':actor,'summary':'État initial contrôlé pour une interaction ultérieure.',
             'data':({'locationId':state['scene']['location'],'label':'Écluse','condition':material,'accessible':material=='repaired'} if family=='location_state' else
                     {'promisorActorId':actor,'beneficiaryActorIds':[state['actors']['npcs'][0]['id']],'text':'Achever une aide limitée','limits':['ce jour uniquement'],'status':'active' if material=='partial' else 'fulfilled'})}
    r=c.post('/api/play/sessions/'+sid+'/canonical-consequences',json=payload,headers={'X-Table-Capability':op,'X-Command-Id':'world-authored-material-'+material,'X-Expected-Revision':str(authority_snapshot(sid)['revision'])})
    assert r.status_code==200,r.text
    r=command(c,sid,cap,'action',{'actorId':actor,'text':'Je cherche à vérifier le fonctionnement du dispositif.'})
    assert r.status_code==200,r.text
    pending=engine._pending_roll_requests(engine._load_session_state(sid));assert len(pending)==1
    consumed=[]
    class FixedRaw:
        def randint(self,low,high):consumed.append((low,high,high));return high
    monkeypatch.setattr(engine.random,'SystemRandom',FixedRaw)
    old=authority_snapshot(sid)['revision'];body={'actorId':actor,'requestId':pending[0]['id']};key='world-human-dice-'+material
    r=c.post('/api/play/sessions/'+sid+'/roll',json=body,headers={'X-Table-Capability':cap,'X-Command-Id':key,'X-Expected-Revision':str(old)})
    assert r.status_code==200,r.text;after=engine._load_session_state(sid)
    assert consumed and after['scene']['progress']>=5
    if material=='partial':
        assert after['scene']['status']=='active' and after['scene']['completionBlockedBy']=='canonical_condition_not_established'
        assert 'l’objectif reste ouvert' in json.dumps(after['history'],ensure_ascii=False).lower()
    else:
        assert after['scene']['status']=='resolved' and not after['scene'].get('completionBlockedBy')
    before_history=deepcopy(after['history'])
    replay=c.post('/api/play/sessions/'+sid+'/roll',json=body,headers={'X-Table-Capability':cap,'X-Command-Id':key,'X-Expected-Revision':str(old)})
    assert replay.status_code==200 and replay.json()['authority']['duplicate']
    assert engine._load_session_state(sid)['history']==before_history
    target=engine._get_actor_by_id(after,actor)
    proof={'family':family,'material':material,'rawDraws':consumed,'ruleRoll':after['lastResolution'].get('roll'),'progress':after['scene']['progress'],'status':after['scene']['status'],'progression':target.get('progression'),'replayNoSecondEffect':True,'provider':'No provider needed for the human-facilitated mechanical comparison'}
    out=Path(os.environ.get('WORLD_MECHANICAL_PROOF',str(R/'mechanics')));out.mkdir(parents=True,exist_ok=True);(out/(family+'-'+material+'.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2))


def test_completion_conditions_authored_by_operator_api_not_player_or_fixture_only(game,monkeypatch):
    from branch_demo.session_authority import issue_capability,authority_snapshot
    c,sid,cap,actor,state=setup(game,monkeypatch,'OK');persist(sid,state)
    op=issue_capability(sid,role='operator')['token']
    requirements=[{'family':'commitment','consequenceId':'future-limited-agreement','field':'status','equals':'fulfilled','knownByActorId':'$actor'}]
    path='/api/play/sessions/'+sid+'/scene/reframe';before=deepcopy(engine._load_session_state(sid))
    denied=c.post(path,json={'completionRequirements':requirements},headers={'X-Table-Capability':cap})
    assert denied.status_code==403,denied.text
    assert engine._load_session_state(sid)==before
    r=c.post(path,json={'completionRequirements':requirements},headers={'X-Table-Capability':op})
    assert r.status_code==200,r.text
    configured=engine._load_session_state(sid);assert configured['scene']['completionRequirements']==requirements
    assert configured['scene']['progress']==before['scene']['progress'] and configured['turn']==before['turn']
    for malformed in [[{'family':'possession','consequenceId':'not-this-contract','field':'holder','equals':actor}],[{'family':'location_state','consequenceId':'x','field':'accessible','equals':'yes'}],requirements*9]:
        bad=c.post(path,json={'completionRequirements':malformed},headers={'X-Table-Capability':op});assert bad.status_code==422,bad.text
        assert engine._load_session_state(sid)==configured
    r=c.post(path,json={'reason':'Consultation de cadre sans changement de condition'},headers={'X-Table-Capability':op});assert r.status_code==200
    assert engine._load_session_state(sid)['scene']['completionRequirements']==requirements
    r=c.post(path,json={'completionRequirements':[]},headers={'X-Table-Capability':op});assert r.status_code==200
    assert engine._load_session_state(sid)['scene']['completionRequirements']==[]


def test_ambiguous_landmark_gets_actionable_clarification_not_an_invented_move(game,monkeypatch):
    _,_,_,actor,state=setup(game,monkeypatch,'OK')
    public='Vous revenez à l’atelier et prenez le temps de saluer les personnes présentes. Elles vous laissent libre de décider de la suite, sans parler pour vos compagnons.'
    response=public+'<gm_ruling>{"mode":"accept"}</gm_ruling><state_changes>'+json.dumps([{'op':'move','actorId':actor,'location':'Station Sud','evidence':public}],ensure_ascii=False)+'</state_changes>'
    monkeypatch.setattr(providers,'call_chat_provider',lambda **kw:{'text':response,'provider':kw['provider'],'model':kw['model']})
    engine._get_actor_by_id(state,actor)['currentLocation']=state['scene']['location']
    old=engine._get_actor_by_id(state,actor)['currentLocation']
    text,source,_=engine._produce_gm_response_with_ruling(state,actor=engine._get_actor_by_id(state,actor),actor_name='Alice',action_text='Je retourne à l’atelier.',resolution=engine.TurnResolution('move',None,0,0,'freeform','Déplacement proposé.'))
    assert source=='fault_containment_minimum_continuity'
    assert 'Précisez le lieu' in text and 'reste à sa position actuelle' in text
    assert engine._get_actor_by_id(state,actor)['currentLocation']==old
