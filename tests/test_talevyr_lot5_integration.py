"""Run in its own process: the legacy application imports DB_PATH globally."""
import json
import os
import random
from copy import deepcopy
from pathlib import Path
import pytest
os.environ.setdefault('DB_PATH','/tmp/talevyr_lot5_integration.db')
from fastapi.testclient import TestClient
from db.database import init_db
from branch_demo import engine, character_rules as cr, character_service as service
from branch_demo.router import PlayBootstrapRequest
from branch_demo.biography_proposals import biography_prompt
from main import app
from test_talevyr_character_templates import actor_for


@pytest.fixture
def game(monkeypatch):
    Path(os.environ['DB_PATH']).unlink(missing_ok=True);init_db()
    monkeypatch.setattr(engine,'start_async_preparation_worker',lambda *_:None)
    monkeypatch.setattr(engine,'_tick_async_preparation_state',lambda *a,**k:False)
    monkeypatch.setattr(engine,'call_chat_provider',lambda **k:{'text':'Une porte s’ouvre.'})
    monkeypatch.delenv('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY',raising=False)
    created=engine.create_game_session(PlayBootstrapRequest(campaignName='Lot 5',humanPlayers=2,aiPlayers=1,
        language='fr',scenarioMode='generate',settingGenre='hard_science',gmMode='human_gm',
        stagedLaunch=True,waitForPlayers=True,managerCode='manager-5',joinCode='join-5',
        characterAuthorshipMode='ai_assisted_partial',playerBiographySubmissionMode='full_biography',seed=779).model_dump())
    sid=created['sessionId'];state=engine._load_session_state(sid);state['lobby']['phase']='character_build'
    for t in state['asyncPreparation']['tasks'].values():t.update(status='done',progress=1)
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    yield TestClient(app),sid
    Path(os.environ['DB_PATH']).unlink(missing_ok=True)


def post(client,sid,path,body,token=''):
    return client.post(f'/api/play/sessions/{sid}/lobby/{path}',json=body,headers={'X-Table-Capability':token})


def join(game,name='Alice'):
    c,sid=game;r=post(c,sid,'join',{'seatName':name,'password':'join-5'})
    assert r.status_code==200,r.text
    d=r.json();return d['joinedSeatId'],d['playerCapability']['token'],d


def body(own,seat,**kw):
    return {'seatId':seat,'roleId':own['build']['roleId'],'speciesId':own['build']['speciesId'],
        'expectedRevision':own['build']['revision'],**kw}


def test_create_all_actors_world_bios_prompts_and_private_projection(game):
    c,sid=game;seat,token,d=join(game);state=engine._load_session_state(sid)
    assert state['characterCatalog']['setting']=='science_fiction'
    for group in state['actors'].values():
        for actor in group:
            assert actor['rulesSheet']['version']==cr.VERSION
            assert actor['rulesSheet']['attributes'] and actor['rulesSheet']['skills']
            assert not any(p.get('kind')=='magic' for p in actor['rulesSheet']['powers'])
            assert state['characterCatalog']['worldTitle'] in actor['biography']
            service.validate_actor(state,actor)
    system,prompt=engine._scenario_provider_prompt_bundle(state);payload=json.loads(prompt)
    assert len(payload['partyContract']['mechanicalRoster'])==3
    actor=state['actors']['humans'][0];actor['privateObjective']='DO_NOT_LEAK'
    _,bio=biography_prompt(state,actor,'',2000)
    assert 'DO_NOT_LEAK' not in bio and 'mechanics' in bio and 'worldBrief' in bio
    _,npc=engine._npc_cast_provider_prompt_bundle(state)
    assert 'mechanics' in npc
    assert 'gameSnapshot' not in json.dumps(d) and 'privateHook' not in json.dumps(d)
    assert d['ownCharacter']['sheet']['family']=='2d6'


def test_preview_save_readiness_revision_and_ownership(game):
    c,sid=game;seat,token,d=join(game);seat2,t2,d2=join(game,'Bob');own=d['ownCharacter']
    post(c,sid,'ready',{'seatId':seat,'ready':True},token)
    original=engine._load_session_state(sid)['actors']['humans'][0]
    req=body(own,seat,randomize=True,rollSeed=712)
    preview=post(c,sid,'character/preview',req,token)
    assert preview.status_code==200,preview.text
    assert engine._load_session_state(sid)['actors']['humans'][0]==original
    allocation=preview.json()['character']['build']['allocation'];req['allocation']=allocation
    denied=post(c,sid,'character/save',req,t2);assert denied.status_code in (401,403)
    bad={**req,'allocation':{**allocation,next(iter(allocation)):True}}
    assert post(c,sid,'character/save',bad,token).status_code==422
    saved=post(c,sid,'character/save',req,token);assert saved.status_code==200,saved.text
    assert saved.json()['lobby']['readySeats']==0
    assert saved.json()['ownCharacter']['build']['revision']==own['build']['revision']+1
    assert post(c,sid,'character/save',req,token).status_code==422
    assert engine._load_session_state(sid)['actors']['humans'][0]['characterBuild']['allocation']==allocation
    # Read-back projection and compiler must not reset a saved distribution.
    assert engine.get_game_session(sid)['state']['actors']['humans'][0]['characterBuild']['allocation']==allocation


def open_game(game):
    c,sid=game;seat,token,d=join(game);seat2,t2,_=join(game,'Bob')
    for s,t in ((seat,token),(seat2,t2)):assert post(c,sid,'ready',{'seatId':s,'ready':True},t).status_code==200
    authorized=c.post(f'/api/play/sessions/{sid}/authorize-manager',json={'managerCode':'manager-5'})
    assert authorized.status_code==200,authorized.text
    manager_headers={'X-Table-Capability':authorized.json()['operatorCapability']['token']}
    response=c.post(f'/api/play/sessions/{sid}/lobby/advance',
                    json={'managerCode':'[redacted]','phase':'in_play'},headers=manager_headers)
    assert response.status_code==200,response.text
    return token,d['joinedActorId']


def test_ability_authorization_idempotency_spending_and_reload(game):
    c,sid=game;token,aid=open_game(game)
    state=engine._load_session_state(sid);actor=engine._get_actor_by_id(state,aid);power=actor['rulesSheet']['powers'][0]
    headers={'X-Table-Capability':token,'X-Command-Id':'lot5-power-command-1','X-Expected-Revision':str(engine.get_game_session(sid)['authority']['revision'])}
    path=f'/api/play/sessions/{sid}/character/ability';request={'actorId':aid,'abilityId':power['id']}
    denied=c.post(path,json={**request,'actorId':state['actors']['aiPlayers'][0]['id']},headers=headers)
    assert denied.status_code==403,denied.text
    result=c.post(path,json=request,headers=headers);assert result.status_code==200,result.text
    again=c.post(path,json=request,headers=headers);assert again.status_code==200,again.text
    actor=engine._get_actor_by_id(engine.get_game_session(sid)['state'],aid)
    reserve=next(r for r in actor['resources'] if r['id']=='character_effort')
    assert reserve['current']==reserve['max']-power['cost'] and actor['rulesSheet']['activeAbility']
    assert post(c,sid,'character/save',{'seatId':'x','expectedRevision':1},token).status_code in (403,422)


@pytest.mark.parametrize('family',list(cr.SCALES))
def test_engine_dice_and_social_opposition_use_native_sheet(family):
    actor,rules,ctx=actor_for(family,archetypes=['Diplomate']);state={'seed':13,'turn':0,'content':{'ruleset':{'id':rules.id}},'actors':{'humans':[actor]}}
    roll=engine._auto_roll_for_action(rules.id,'parley',random.Random(41),actor=actor)
    assert roll['ruleCheckProposal']['baseModifier']==cr.modifier(actor,'parley')['modifier']
    result=engine._resolve_turn(state,actor=actor,text='',requested_roll=None,resolved_roll=roll,action_kind_hint='parley')
    assert result.roll and result.outcome!='freeform'
    frame=engine._build_social_resolution_frame(state,actor=actor,target_actor=deepcopy(actor),text='Je négocie un passage.',social_attempt={'kind':'social_attempt'})
    assert frame['offenseProfile']['modifier']==cr.modifier(actor,'parley')['modifier']
    assert frame['offenseProfile']['formula']==roll['formula']
    if family=='d100':assert roll['target']==cr.modifier(actor,'parley')['modifier']
    if family=='d10_pool':assert len(roll['rolls'])==cr.modifier(actor,'parley')['modifier']


def test_gained_level_keeps_allocation_identity_and_spent_reserve(game):
    _,sid=game;state=engine._load_session_state(sid);actor=state['actors']['humans'][0]
    old=deepcopy(actor);actor['progression']['level']=2;actor['biography']='Histoire conservée'
    next(r for r in actor['resources'] if r['id']=='character_effort')['current']=0
    service.reconcile(state,engine._runtime_ruleset_pack_for_state(state))
    assert actor['level']==2 and actor['biography']=='Histoire conservée'
    assert all(actor['characterBuild']['allocation'][k]>=v for k,v in old['characterBuild']['allocation'].items())
    assert next(r for r in actor['resources'] if r['id']=='character_effort')['current']==0
    service.validate_actor(state,actor)


def test_imposed_sheets_locked_and_invalid_sheets_cannot_ready(game):
    c,sid=game;seat,token,d=join(game);state=engine._load_session_state(sid)
    state['config']['imposedCharacters']=True
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    r=post(c,sid,'character/save',body(d['ownCharacter'],seat),token);assert r.status_code==422
    assert post(c,sid,'bio',{'seatId':seat,'bio':'Remplacement'},token).status_code==422
    state=engine._load_session_state(sid);state['actors']['humans'][0]['rulesSheet']['skills'][0]['value']=999
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    r=post(c,sid,'ready',{'seatId':seat,'ready':True},token);assert r.status_code==422,r.text


def test_ai_ability_only_consumes_for_legal_matching_request(game):
    _,sid=game;state=engine._load_session_state(sid);actor=state['actors']['aiPlayers'][0]
    p=actor['rulesSheet']['powers'][0];action=next(a for a,s in cr.ACTIONS.items() if s==p['skillId'])
    proposal=engine.build_check_proposal(state['content']['ruleset']['id'],action_id=action,
        actor_modifier=cr.modifier(actor,action)['modifier'],game=actor['rulesSheet']['ruleGame'])
    proposal['label']=action;decision={'status':'requires_resolution','suggestedRoll':proposal}
    before=cr.modifier(actor,action)['modifier']
    assert not service.prepare_ai_ability(state,actor,'made-up-power',decision)
    assert service.prepare_ai_ability(state,actor,p['id'],decision)
    assert decision['suggestedRoll']['baseModifier']>before
    assert not service.prepare_ai_ability(state,actor,p['id'],decision)
    parsed=engine._parse_structured_ai_turn_choice(state,actor,'ABILITY: focused_expertise\nJe cherche une piste.')
    assert parsed['abilityId']=='focused_expertise' and 'ABILITY' not in parsed['text']


def test_slot_round_trip_preserves_sheet_reserve_and_custom_rule_snapshot(game):
    _,sid=game;state=engine._load_session_state(sid);actor=state['actors']['humans'][0]
    cr.activate(actor,actor['rulesSheet']['powers'][0]['id'])
    state['content']['ruleset']['id']='custom-survives-reload'
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    saved=engine.save_game_session(sid,slot_name='Lot5-mechanics')
    loaded=engine.load_game_slot(sid,slot_name='Lot5-mechanics')
    assert loaded['state']['actors']['humans'][0]['rulesSheet']==saved['state']['actors']['humans'][0]['rulesSheet']
    assert loaded['state']['actors']['humans'][0]['resources']==saved['state']['actors']['humans'][0]['resources']
    rules=engine._runtime_ruleset_pack_for_state(loaded['state'])
    assert rules.id=='custom-survives-reload' and rules.game


def test_complete_imposed_example_and_missing_specialist_rejection(game):
    payload=json.loads((Path(__file__).parents[1]/'examples/lot5_station_imposee.json').read_text())
    created=engine.create_game_session(PlayBootstrapRequest(**payload).model_dump());state=created['state']
    assert len(state['actors']['humans'])==2 and not state['actors']['aiPlayers']
    assert {a['archetype'] for a in state['actors']['humans']}=={'Ingénieur des systèmes','Médiatrice de bord'}
    assert all(a['level']==2 and a['characterBuild']['imposed'] for a in state['actors']['humans'])
    assert state['actors']['humans'][0]['name']=='Ariane'
    with pytest.raises(ValueError,match='imposés'):engine.create_game_session(PlayBootstrapRequest(**{**payload,'imposedCharacters':False}).model_dump())
    with pytest.raises(ValueError,match='plus de personnages'):engine.create_game_session(PlayBootstrapRequest(**{**payload,'humanPlayers':1}).model_dump())


def test_imported_native_distribution_is_preserved(game):
    _,sid=game;state=engine._load_session_state(sid);actor=state['actors']['humans'][0]
    ctx=state['characterCatalog'];rules=engine._runtime_ruleset_pack_for_state(state)
    source={'humans':[actor]};plan=cr.party_plan(ctx,1,0,False)
    imported=cr.cast(source,rules,ctx,plan,{'_importedActorIds':[actor['id']]},123)['humans'][0]
    assert imported['characterBuild']['allocation']==actor['characterBuild']['allocation']
    assert imported['biography']==actor['biography']
    changed=deepcopy(actor);changed['rulesSheet']['context']['worldId']='other-world'
    with pytest.raises(ValueError,match='incompatible'):cr.cast({'humans':[changed]},rules,ctx,plan,{'_importedActorIds':[actor['id']]},123)


@pytest.mark.parametrize('rules_id',['graphwrite_adventure','graphwrite_investigation','graphwrite_gothic','graphwrite_edge','rapid_d6'])
def test_requested_table_roll_preserves_native_target_and_consumes_ability(game,rules_id):
    created=engine.create_game_session(PlayBootstrapRequest(campaignName='Jet réel',humanPlayers=1,aiPlayers=0,
        npcEnabled=False,gmMode='human_gm',rulesetId=rules_id,scenarioMode='generate',settingGenre='hard_science',
        allowedCharacterRoles=['Ingénieur'],seed=915).model_dump())
    sid=created['sessionId'];state=created['state'];actor=state['actors']['humans'][0]
    power=actor['rulesSheet']['powers'][0];cr.activate(actor,power['id'])
    proposal=engine.build_check_proposal(rules_id,action_id='cast_power',actor_modifier=cr.modifier(actor,'cast_power')['modifier'],game=actor['rulesSheet']['ruleGame'])
    decision={'status':'requires_resolution','suggestedRoll':proposal}
    request=engine._queue_roll_request(state,actor_id=actor['id'],formula=proposal['formula'],label='cast_power',
        arbitration_decision=decision,pending_action={'actorId':actor['id'],'actionId':'cast_power','text':'Je répare le circuit avec mon outillage.'})
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    count=int(proposal['formula'].split('d')[0]);faces=int(proposal['formula'].split('d')[1].split('+')[0].split('-')[0])
    updated=engine.roll_dice_on_table(sid,actor_id=actor['id'],request_id=request['id'],forced_rolls=[faces]*count)['state']
    assert not engine._pending_roll_requests(updated)
    result=updated['lastResolution'];roll=result['roll']
    assert result['phase']=='action' and result['outcome']!='freeform'
    assert roll['rolls']==[faces]*count
    assert roll['ruleCheckProposal']['baseModifier']==proposal['baseModifier']
    assert not updated['actors']['humans'][0]['rulesSheet']['activeAbility']
    if actor['rulesSheet']['family']=='d100':assert roll['target']==proposal['targetNumber']
    if actor['rulesSheet']['family']=='d10_pool':assert roll['successThreshold']==6


def test_supplied_narrative_persona_is_compiled_but_legacy_stats_rejected(game):
    config=PlayBootstrapRequest(humanPlayers=0,aiPlayers=1,npcEnabled=False,gmMode='human_gm',
        aiCharacterRoster=[{'id':'a','name':'Bram','role':'gardien','biography':'Un ancien sauveteur.','privateObjective':'Rester ensemble.'}]).model_dump()
    state=engine.create_game_session(config)['state'];actor=state['actors']['aiPlayers'][0]
    assert actor['biography']=='Un ancien sauveteur.' and actor['rulesSheet']['version']==cr.VERSION
    assert actor['privateObjective']=='Rester ensemble.'
    config['aiCharacterRoster'][0]['stats']={'wits':999}
    with pytest.raises(ValueError,match='lot 5'):engine.create_game_session(config)


@pytest.mark.parametrize('asset_id',['sunfall_starter_party','black_lodge_investigators'])
def test_bundled_rosters_create_valid_full_party(game,asset_id):
    from branch_demo.character_assets import get_character_asset
    asset=get_character_asset(asset_id)
    state=engine.create_game_session(PlayBootstrapRequest(characterAssetId=asset_id,worldId=asset['worldId'],rulesetId=asset['rulesetId'],
        humanPlayers=len(asset['playerCharacters']),aiPlayers=len(asset['aiCharacters']),gmMode='human_gm',npcEnabled=False).model_dump())['state']
    service.validate_party(state)
    assert [a['name'] for a in state['actors']['humans']]==[a['name'] for a in asset['playerCharacters']]


def test_legacy_governance_cannot_silently_change_sheet_provision(game):
    _,sid=game
    with pytest.raises(ValueError,match='fixée'):
        engine.set_lobby_manager_character_controls(sid,manager_code='manager-5',selected={'characterProvisionMode':'pregenerated_imposed'})
    state=engine._load_session_state(sid);state['config']['imposedCharacters']=True
    state['lobby']['selected']['characterProvisionMode']='player_selected'
    engine._rebuild_governance_from_selected(state)
    assert state['lobby']['selected']['characterProvisionMode']=='pregenerated_imposed'
