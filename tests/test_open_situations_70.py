from copy import deepcopy
import json
import pytest
from branch_demo.open_situations import add_request, validate, live_context, local_successor, apply_dossier
from branch_demo.causal_narrative import bind_thread_proposals

def _request():
    state={'config':{'launchIntent':{'gameTypes':['romance','investigation']}}}
    t={'id':'hook','facts':[{'id':'fact'}],'placeIds':['a']}
    req=add_request(state,{'world':{'places':[{'id':'a'}]},'causalThreads':[t],
                           'requiredJsonShape':{},'hardConstraints':[]})
    handles=[]
    for activity, channels in [('romance',['conversation','shared_activity']),('investigation',['document','testimony'])]:
        for channel in channels:
            handles.append({'id':channel,'activity':activity,'channel':channel,'threadId':'hook',
                            'factIds':['fact'],'placeId':'a','offer':channel+' opportunity','possibleChange':'Possible change '+channel})
    plan={'raw':{'causalThreadIds':['hook'],'openSituation':{'premise':'A shared local task','handles':handles,'ifIgnored':'Work continues'}}}
    bind_thread_proposals(plan,[t])
    return req,plan

def test_mixed_activity_non_linear_and_no_mandatory_mystery():
    req,plan=_request()
    before=deepcopy(plan)
    result=validate(plan,req)
    assert plan==before
    assert result['status']=='structured_proposal'
    assert all(h['optional'] and not h['outcomesCommitted'] for h in result['handles'])
    doc={'scenarioId':'s','causalSituation':{},'playablePlaces':[{'placeId':'a'},{'placeId':'b'}],
         'concretePuzzle':{},'antagonistCharacterId':'x','mysteryFacts':['secret']}
    apply_dossier(doc,result)
    assert len(doc['openApproaches'])==4 and 'concretePuzzle' not in doc and 'antagonistCharacterId' not in doc
    assert len(doc['playablePlaces'][0]['opportunities'])==4
    assert len(doc['playablePlaces'][1]['opportunities'])==1
    assert json.loads(json.dumps(doc))==doc

@pytest.mark.parametrize('mutation', ['fact','place','channel','duplicate','bottleneck','required'])
def test_invalid_proposals_fail_closed(mutation):
    req,plan=_request()
    handles=plan['raw']['openSituation']['handles']
    if mutation=='fact': handles[0]['factIds']=['invented']
    if mutation=='place': handles[0]['placeId']='unknown'
    if mutation=='channel': handles[0]['channel']='combat'
    if mutation=='duplicate': handles[0]['offer']=handles[1]['offer']
    if mutation=='bottleneck': handles.pop(0)
    if mutation=='required': handles[0]['required']=True
    with pytest.raises(ValueError): validate(plan,req)

def test_legacy_is_not_qualified_and_local_successor_does_not_invent_effects(monkeypatch):
    req,plan=_request()
    assert validate({},req)['status']=='legacy_unqualified'
    from branch_demo import causal_narrative
    monkeypatch.setattr(causal_narrative,'causal_thread_context',lambda *a,**kw: [
        {'id':'current','anchorFactId':'new-fact','anchorPlaceIds':['a'],'facts':[{'id':'new-fact'}]}])
    state={'config':{'launchIntent':{'gameTypes':['romance']}},'scene':{'locationId':'a'}}
    before=deepcopy(state)
    new=local_successor(state,{'places':[{'id':'a'}]})
    assert state==before
    assert new['status']=='local_current_world'
    assert all(h['factIds']==['new-fact'] for h in new['handles'])
    assert not new['outcomesCommitted']


def test_actual_historical_materialization_and_successor():
    from pathlib import Path
    from branch_demo.world_prep_contract import materialize_world_artifacts_for_session, materialize_scenario_artifact_for_session
    from branch_demo.world_campaign_layers import open_next_campaign_scenario, reusable_world_document, world_content_fingerprint
    from branch_demo.engine import _scenario_provider_prompt_bundle, _npc_cast_provider_prompt_bundle
    from branch_demo.causal_narrative import handoff_for_state
    dossier=json.loads((Path(__file__).parent/'fixtures'/'historical_london_1851.json').read_text())
    state={'seed':70,'config':{'language':'fr','scenarioMode':'generate','campaignMode':'campaign','campaignName':'history',
                               'launchIntent':{'gameTypes':['romance','investigation']}},
           'content':{'world':{'id':'test','title':'London','gameSnapshot':{'historicalMode':'documented','historicalDossier':dossier}}},
           'scene':{'location':'Hyde Park','locationId':'hyde-park'},'actors':{'humans':[],'npcs':[],'aiPlayers':[]},
           'preparedScenario':{}}
    assert materialize_world_artifacts_for_session(state,seed=70)['worldReady']
    fp=world_content_fingerprint(reusable_world_document(state))
    _, raw=_scenario_provider_prompt_bundle(state)
    req=json.loads(raw)
    assert req['activityContract']['activities']==['romance','investigation']
    assert req['historicalContext']
    thread=next(t for t in req['causalThreads'] if t['placeIds'])
    place=thread['placeIds'][0]
    handles=[]
    for activity, channels in [('romance',['conversation','shared_activity']),('investigation',['document','testimony'])]:
        for channel in channels:
            handles.append({'id':channel,'activity':activity,'channel':channel,'threadId':thread['id'],
                            'factIds':[thread['anchorFactId']],'placeId':place,'offer':channel+' opportunity',
                            'possibleChange':'Possible change '+channel})
    plan={'raw':{'causalThreadIds':[thread['id']],'openSituation':{'premise':'A fictional encounter','handles':handles,'ifIgnored':'Life continues'}},
          'summary':'A fictional encounter','title':'First'}
    bind_thread_proposals(plan,req['causalThreads'])
    plan['openSituation']=validate(plan,req)
    state['preparedScenario']['providerScenarioPlan']=plan
    result=materialize_scenario_artifact_for_session(state,seed=70)
    assert result['scenarioReady'],result['readiness']
    assert result['scenario']['openSituation']['status']=='structured_proposal'
    assert handoff_for_state(state)['openSituation']['premise']=='A fictional encounter'
    _, raw=_npc_cast_provider_prompt_bundle(state)
    assert json.loads(raw)['causalHandoff']['openSituation']['status']=='structured_proposal'
    state=json.loads(json.dumps(state))
    next_result=open_next_campaign_scenario(state, title='Second')
    assert next_result['scenarioReady'] and not next_result['eventsFired']
    assert state['worldPrep']['acceptedScenario']['openSituation']['status']=='local_current_world'
    assert state['campaignContinuity']['scenarioSituationArchive'][0]['situation']['premise']=='A fictional encounter'
    assert world_content_fingerprint(reusable_world_document(state))==fp


def test_successor_refreshes_only_server_owned_prompts():
    from branch_demo.narrative_focus import refresh_accepted_scenario_prompts
    from branch_demo.characters import private_frame_hash
    old='Old plot'
    state={'turn':9,'config':{'scenarioMode':'generate'},'preparedScenario':{'summary':old},
           'promptDossier':{'scenarioFrame':old,'campaignFoundryText':old,'gmMasterPrompt':'Manual author instruction',
                            'bootstrapScenarioPromptBinding':{'source':'bootstrap_prompt_dossier_v1',
                            'summaryHash':private_frame_hash(old),'segments':{'scenarioFrame':private_frame_hash(old),
                            'campaignFoundryText':private_frame_hash(old)},'composites':{}}},
           'history':[{'text':'Played event'}]}
    plan={'title':'Next','summary':'New','openSituation':{'status':'local_current_world','premise':'New situation'}}
    refresh_accepted_scenario_prompts(state,plan,successor=True)
    assert 'Old plot' not in state['promptDossier']['scenarioFrame']
    assert 'New situation' in state['promptDossier']['campaignFoundryText']
    assert state['promptDossier']['gmMasterPrompt']=='Manual author instruction'
    assert state['history']==[{'text':'Played event'}]


def test_public_backend_activity_selection_preserves_non_adventure_choices():
    from branch_demo.launch_game_generation import normalize_launch_intent, _scenario_skeleton
    for activity,skeleton in [('romance','court_intrigue'),('social','court_intrigue'),
                              ('combat','warband'),('survival','survival'),('exploration','frontier_expedition')]:
        intent=normalize_launch_intent({'gameTypes':[activity],'settingGenre':'realistic','era':'industrial'})
        assert intent['gameTypes']==[activity]
        assert _scenario_skeleton(intent)==skeleton
    mixed=normalize_launch_intent({'gameTypes':['romance','combat','investigation']})
    assert mixed['gameTypes']==['romance','combat','investigation']
