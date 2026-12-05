"""Lot 72: actual portal request -> native bootstrap -> provider request builders."""
import json
from copy import deepcopy
from pathlib import Path
import pytest
from test_beta_accounts import env

def test_portal_to_native_generation_handoff(env,tmp_path,monkeypatch):
    from beta.app import PartyCreate,_bootstrap_from_setup
    from test_v132_runtime_rules_kernel import _fresh_client
    from pydantic import ValidationError
    req=PartyCreate(name='Generation72',requestId='72',creationPath='avance',
        worldId='black_lodge_mythos',rulesetId='edge_2d6',
        selectionModes={'world':'manager_choice','ruleset':'manager_choice'},
        gameTypes=['romance','social','combat','survival','exploration'],
        startingLevel=2,characterAllocationMode='random',
        campaignMode='campaign',sessionDurationMinutes=90,seed=72,
        ruleCustomization={'characterOptions':{'classless':True,
            'skills':[{'id':'records','name':'Records','stat':'wits'}],
            'actionSkills':{'search':'records'}},
            'modularResolution':{'strong':11,'mixed':8}})
    cfg=_bootstrap_from_setup(req.model_dump(),'join72')
    assert cfg['gameTypes']==req.gameTypes and cfg['ruleCustomization']==req.ruleCustomization
    with pytest.raises(ValidationError):
        PartyCreate(**{**req.model_dump(),'selectionModes':{'ruleset':'player_vote'}})
    native=_fresh_client(tmp_path)
    from branch_demo import engine
    monkeypatch.setattr(engine,'start_async_preparation_worker',lambda *_:None)
    res=native.post('/api/play/bootstrap',json=cfg)
    assert res.status_code==200,res.text
    state=engine._load_session_state(res.json()['sessionId'])
    actor=state['actors']['humans'][0]
    assert actor['level']==2 and state['config']['characterAllocationMode']=='random'
    assert actor['rulesSheet']['actionSkills']['search']=='records'
    assert state['content']['ruleset']['gameSnapshot']['modularResolution']=={'strong':11,'mixed':8}
    assert state['content']['ruleset']['id']=='edge_2d6'
    from branch_demo.content import get_pack
    assert 'modularResolution' not in get_pack('rulesets','edge_2d6').game
    for builder in (engine._world_foundry_prompt_bundle,engine._scenario_provider_prompt_bundle,
                    engine._npc_cast_provider_prompt_bundle,engine._opening_frame_provider_prompt_bundle):
        _,raw=builder(state)
        request=json.loads(raw)
        context=request['generationContext']
        assert context['activities']==req.gameTypes
        assert context['durationMinutes']==90 and context['campaignMode']=='campaign'
        assert context['characterCreation']['startingLevel']==2
        assert context['rules']['modularResolution']=={'strong':11,'mixed':8}
        assert context['rules']['actionSkills']['search']=='records'
        assert 'records' in {s['id'] for s in context['rules']['skills']}
        assert 'privateObjective' not in json.dumps(context)
    _,raw=engine._scenario_provider_prompt_bundle(state)
    request=json.loads(raw)
    assert request['activityContract']['activities']==req.gameTypes
    roster=request['partyContract']['mechanicalRoster']
    assert roster[0]['actionSkills']['search']=='records' and roster[0]['attributes']
    state=json.loads(json.dumps(state))
    actor=state['actors']['humans'][0]
    result=engine._resolve_turn(state,actor=actor,text='search',requested_roll=None,
                                resolved_roll={'total':7,'rolls':[3,4],'label':'search'})
    assert result.outcome=='failure'
    from branch_demo.character_service import actor_prompt
    assert 'records' in actor_prompt(actor) and 'modularResolution' in actor_prompt(actor)
    from branch_demo.table_round import normalize_knowledge_catalog
    from branch_demo.creation_handoff import allowed_skill_ids
    rows=[{'id':k,'text':'test','visibility':'skill','requires':{'skillId':k,'minimum':0}}
          for k in ('records','invented')]
    assert [r['id'] for r in normalize_knowledge_catalog(rows,allowed_skills=allowed_skill_ids(state))]==['records']

def test_historical_preview_is_preserved_and_used(tmp_path,monkeypatch):
    from branch_demo import content
    from branch_demo.world_library import generate_preview,publish_preview
    from branch_demo.world_prep_contract import materialize_world_artifacts_for_session
    from branch_demo.engine import _scenario_provider_prompt_bundle
    monkeypatch.setattr(content,'USER_LIBRARY_ROOT',tmp_path)
    content.load_content_bank.cache_clear()
    try:
        dossier=json.loads((Path(__file__).parent/'fixtures'/'historical_london_1851.json').read_text())
        result=generate_preview({'historicalDossier':dossier,'title':'London72'},owner='author')
        assert result['generationKind']=='documented_dossier'
        with pytest.raises(PermissionError):publish_preview(result['previewId'],owner='other')
        saved=publish_preview(result['previewId'],owner='author')
        pack=content.get_pack('worlds',saved['saved']['record']['id'])
        assert pack.game['historicalMode']=='documented'
        state={'seed':72,'config':{'language':'fr','scenarioMode':'generate','launchIntent':{'gameTypes':['social','romance']}},
               'content':{'world':{'id':pack.id,'title':pack.title,'gameSnapshot':pack.game}},
               'scene':{'location':'Hyde Park','locationId':'hyde-park'},'actors':{'humans':[],'aiPlayers':[],'npcs':[]},'preparedScenario':{}}
        assert materialize_world_artifacts_for_session(state,seed=72)['worldReady']
        _,raw=_scenario_provider_prompt_bundle(state)
        request=json.loads(raw)
        assert request['historicalContext'] and request['activityContract']['activities']==['social','romance']
    finally:
        content.load_content_bank.cache_clear()
