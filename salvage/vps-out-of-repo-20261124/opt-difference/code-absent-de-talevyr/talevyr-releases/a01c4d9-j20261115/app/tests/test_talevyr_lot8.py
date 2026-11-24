"""Two human seats, explicit opposed rolls and conversation ownership."""
import json
import uuid
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game, join, post
from test_talevyr_lot7 import command, persist
from branch_demo import engine, table_round, social_opposition
from branch_demo.session_authority import authority_snapshot


def two_players(game):
    c,sid=game
    a,ta,da=join(game,'Alice');b,tb,db=join(game,'Bob')
    for seat,token in ((a,ta),(b,tb)):
        assert post(c,sid,'ready',{'seatId':seat,'ready':True},token).status_code==200
    assert post(c,sid,'advance',{'managerCode':'manager-5','phase':'in_play'}).status_code==200
    state=engine._load_session_state(sid);state['scene']['flowMode']='free'
    state['runtimeTurnState']['reactionWindow']={'open':False}
    for aid,name in ((da['joinedActorId'],'Alice'),(db['joinedActorId'],'Bob')):
        engine._get_actor_by_id(state,aid)['name']=name
    persist(sid,state)
    return c,sid,ta,da['joinedActorId'],tb,db['joinedActorId']


def start_opposition(game):
    c,sid,ta,a,tb,b=two_players(game)
    before=engine._load_session_state(sid)
    r=command(c,sid,ta,'action',{'actorId':a,'text':'Je convaincs Bob de nous donner le code secret.'})
    assert r.status_code==200,r.text
    state=engine._load_session_state(sid);request=engine._pending_roll_requests(state)[0]
    assert request['arbitrationDecision']['socialResolutionFrame']['defenseProfile']['actorId']==b
    r=command(c,sid,ta,'roll',{'actorId':a,'requestId':request['id']})
    assert r.status_code==200,r.text
    return c,sid,ta,a,tb,b,before


def test_two_explicit_clicks_single_resolution_and_independent_visible_rolls(game,monkeypatch):
    c,sid,ta,a,tb,b,before=start_opposition(game)
    middle=engine._load_session_state(sid)
    assert middle['turn']==before['turn']
    assert middle['scene']['progress']==before['scene']['progress']
    assert middle['scene']['threat']==before['scene']['threat']
    assert not middle['rollArbitration']['secretHistory']
    assert middle['lastResolution']['phase']=='awaiting_defense'
    assert engine._get_actor_by_id(middle,b)['resources']==engine._get_actor_by_id(before,b)['resources']
    request=engine._pending_roll_requests(middle)[0]
    assert request['actorId']==b and request['source']=='human_social_defense'
    assert len(middle['diceTray']['history'])==1
    assert not table_round.auto_may_run(sid)
    # A later unrelated request cannot replace the saved first roll.
    blocked=command(c,sid,ta,'action',{'actorId':a,'text':'Je frappe Bob.'})
    assert blocked.status_code==422
    assert 'opposition' in blocked.text
    view=engine.get_game_view(sid,actor_id=a)['view']
    assert view['socialOppositions'][0]['defenderActorId']==b
    assert view['tableResolutionTruth']['consequenceBearing'] is False
    monkeypatch.setattr(engine,'_produce_gm_response_with_ruling',lambda *a,**k:pytest.fail('No LLM may choose the human response'))
    hdr={'X-Table-Capability':tb,'X-Command-Id':uuid.uuid4().hex,'X-Expected-Revision':str(authority_snapshot(sid)['revision'])}
    body={'actorId':b,'requestId':request['id']}
    response=c.post(f'/api/play/sessions/{sid}/roll',json=body,headers=hdr)
    assert response.status_code==200,response.text
    replay=c.post(f'/api/play/sessions/{sid}/roll',json=body,headers=hdr)
    assert replay.status_code==200,replay.text
    final=engine._load_session_state(sid)
    assert final['turn']==before['turn']+1
    assert len(final['diceTray']['history'])==2
    assert not engine._pending_roll_requests(final) and not social_opposition.pending(final)
    assert not final['rollArbitration']['secretHistory']
    resolution=final['lastResolution']['socialResolution']
    assert resolution['defenseRoll']['visibility']=='public'
    assert resolution['offenseRoll']['rolls']==middle['diceTray']['history'][0]['rolls']
    assert resolution['narrativeTranslation']['complianceLevel']=='player_choice'
    assert resolution['narrativeTranslation']['informationYield']=='none'
    assert engine.get_game_view(sid,actor_id=b)['view']['lastOwnRoll']['actorId']==b
    assert engine.get_game_view(sid,actor_id=a)['view']['lastOwnRoll']['actorId']==a
    assert not any('cède nettement' in r.get('text','') for r in final['history'])


@pytest.mark.parametrize('which',['source','defender'])
def test_either_participant_can_suspend_even_when_not_active_in_strict_mode(game,which):
    c,sid,ta,a,tb,b,before=start_opposition(game)
    state=engine._load_session_state(sid);state['scene']['flowMode']='round_strict';persist(sid,state)
    request=engine._pending_roll_requests(state)[0]
    token,actor=(ta,a) if which=='source' else (tb,b)
    r=command(c,sid,token,'round/yield',{'actorId':actor})
    assert r.status_code==200,r.text
    final=engine._load_session_state(sid)
    assert final['lastResolution']['phase']=='opposition_cancelled'
    assert final['turn']==before['turn']
    assert len(final['diceTray']['history'])==1
    assert not engine._pending_roll_requests(final) and not social_opposition.pending(final)
    stale=command(c,sid,tb,'roll',{'actorId':b,'requestId':request['id']})
    assert stale.status_code==422


@pytest.mark.parametrize('spoof',['source_id','empty_id','defender_id','forced','secret'])
def test_player_cannot_resolve_another_seat_or_force_a_result(game,spoof):
    c,sid,ta,a,tb,b,_=start_opposition(game)
    state=engine._load_session_state(sid);request=engine._pending_roll_requests(state)[0]
    token,body=ta,{'actorId':a,'requestId':request['id']}
    if spoof=='empty_id':body.pop('actorId')
    if spoof=='defender_id':body['actorId']=b
    if spoof in ('forced','secret'):
        token=tb;body['actorId']=b
        body.update({'forcedRolls':[6,6]} if spoof=='forced' else {'visibility':'secret_gm'})
    r=command(c,sid,token,'roll',body)
    assert r.status_code==403,r.text
    final=engine._load_session_state(sid)
    assert len(final['diceTray']['history'])==1 and len(engine._pending_roll_requests(final))==1


def test_player_projection_contains_no_opponent_profile_or_continuation(game):
    c,sid,ta,a,tb,b,_=start_opposition(game)
    state=engine._load_session_state(sid)
    row=social_opposition.pending(state)[0]
    row['continuation']['arbitration_decision']['socialResolutionFrame']['targetSocialPosture']['privateMarker']='SENTINEL_HIDDEN_POSTURE'
    persist(sid,state)
    for actor,token in ((a,ta),(b,tb)):
        r=c.get(f'/api/play/sessions/{sid}/view?actorId={actor}',headers={'X-Table-Capability':token})
        assert r.status_code==200,r.text
        payload=r.text
        assert 'SENTINEL_HIDDEN_POSTURE' not in payload and 'continuation' not in payload
        assert 'defenseProfile' not in payload and 'socialResolutionFrame' not in payload


def test_npc_defense_remains_secret_and_does_not_wait_for_a_nonexistent_player(game):
    c,sid,ta,a,tb,b=two_players(game)
    npc=engine._load_session_state(sid)['actors']['npcs'][0]
    r=command(c,sid,ta,'action',{'actorId':a,'text':'Je tente de le convaincre de révéler le code secret.','targetActorId':npc['id']})
    assert r.status_code==200,r.text
    req=engine._pending_roll_requests(engine._load_session_state(sid))[0]
    r=command(c,sid,ta,'roll',{'actorId':a,'requestId':req['id']})
    assert r.status_code==200,r.text
    state=engine._load_session_state(sid)
    assert state['lastResolution']['socialResolution']['defenseRoll']['visibility']=='secret_gm'
    assert len(state['rollArbitration']['secretHistory'])==1
    assert not engine._pending_roll_requests(state) and not social_opposition.pending(state)


def test_ai_social_attempt_waits_for_human_defense(game,monkeypatch):
    c,sid,ta,a,tb,b=two_players(game)
    state=engine._load_session_state(sid);ai=state['actors']['aiPlayers'][0]
    table_round.focus_actor(state,ai['id']);persist(sid,state)
    monkeypatch.setattr(engine,'_auto_text_for_actor',lambda *a,**kw:'Je convaincs Bob de révéler le code secret.')
    result=engine.advance_ai_table(sid,steps=1)
    state=engine._load_session_state(sid)
    assert social_opposition.pending(state)
    assert engine._pending_roll_requests(state)[0]['actorId']==b
    assert len(state['diceTray']['history'])==1
    assert not state['rollArbitration']['secretHistory']


def test_human_addressed_by_name_is_allowed_to_answer_without_an_ai_substitute(game,monkeypatch):
    c,sid,ta,a,tb,b=two_players(game)
    monkeypatch.setattr(engine,'_role_text_if_available',lambda *a,**kw:pytest.fail('A human was addressed'))
    monkeypatch.setattr(engine,'_role_conversation_line_if_available',lambda *a,**kw:pytest.fail('A human was addressed'))
    before=engine._load_session_state(sid)
    r=command(c,sid,ta,'action',{'actorId':a,'text':'Bob, tu viens avec moi ?'})
    assert r.status_code==200,r.text
    after=engine._load_session_state(sid)
    assert after['turn']==before['turn']
    assert after['lastResolution']['conversationBeat']['status']=='awaiting_human'
    assert not any(row['type'] in ('gm','npc','ai') for row in after['history'][len(before['history']):])


def test_defense_primitive_never_automatically_rolls_for_a_human(game):
    _,sid,_,a,_,b=two_players(game);state=engine._load_session_state(sid)
    actor=engine._get_actor_by_id(state,a);target=engine._get_actor_by_id(state,b)
    frame=engine._build_social_resolution_frame(state,actor=actor,target_actor=target,text='Je le convaincs',social_attempt={})
    with pytest.raises(ValueError,match='clic'):
        engine._resolve_social_opposed_turn(state,actor=actor,target_actor_id=b,resolved_roll={'rolls':[3,4],'total':7},social_frame=frame)


def test_pacing_preference_and_wait_reason_survive_read_back(game,monkeypatch):
    c,sid,ta,a,_,_=two_players(game)
    r=command(c,sid,ta,'round/pacing',{'actorId':a,'readingSeconds':75})
    assert r.status_code==200,r.text
    state=engine._load_session_state(sid)
    monkeypatch.setattr(table_round.time,'time',lambda:1000)
    table_round._activity.clear();table_round.mark_reading_pause(state)
    assert state['tablePacing']['readUntil']==1075
    persist(sid,state)
    assert engine.get_game_view(sid,actor_id=a)['view']['tablePacing']['reason']=='reading'
    assert engine.get_game_view(sid,actor_id=a)['view']['tablePacing']['readingSeconds']==75
    assert command(c,sid,ta,'round/pacing',{'actorId':a,'readingSeconds':17}).status_code==422


def test_successful_commands_and_replays_never_return_canonical_secrets(game):
    c,sid,ta,a,tb,b=two_players(game)
    state=engine._load_session_state(sid)
    engine._get_actor_by_id(state,b)['privateObjective']='PRIVATE_BOB_SENTINEL'
    state['hiddenTruth']={'answer':'HIDDEN_WORLD_SENTINEL'}
    persist(sid,state)
    headers={'X-Table-Capability':ta,'X-Command-Id':uuid.uuid4().hex,'X-Expected-Revision':str(authority_snapshot(sid)['revision'])}
    body={'actorId':a,'text':'Je convaincs Bob de donner le code secret.'}
    for _ in range(2):
        r=c.post(f'/api/play/sessions/{sid}/action',json=body,headers=headers)
        assert r.status_code==200,r.text
        assert 'PRIVATE_BOB_SENTINEL' not in r.text and 'HIDDEN_WORLD_SENTINEL' not in r.text
        assert 'hiddenTruth' not in r.text and 'defenseProfile' not in r.text
    request=engine._pending_roll_requests(engine._load_session_state(sid))[0]
    r=command(c,sid,ta,'roll',{'actorId':a,'requestId':request['id']})
    assert r.status_code==200,r.text
    assert 'PRIVATE_BOB_SENTINEL' not in r.text and 'continuation' not in r.text
    assert 'rollArbitration' not in r.json()['state']


def test_long_repeated_dialogue_gets_only_the_existing_bounded_retry(monkeypatch):
    repeated='Je refuse de donner ce code tant que la sortie reste inaccessible.'
    fresh='Le passage de service est ouvert ; je vous y accompagne.'
    replies=iter([repeated,fresh]);calls=[]
    monkeypatch.setattr(engine,'_available_role_runtime_candidates',lambda *a:[{'provider':'qa','model':'qa'}])
    monkeypatch.setattr(engine,'max_provider_attempts_per_role',lambda *a:2)
    monkeypatch.setattr(engine,'_record_runtime_fault_event',lambda *a,**kw:None)
    def call(*args,**kwargs):
        calls.append(kwargs['user_prompt']);return {'text':next(replies)}
    monkeypatch.setattr(engine,'_call_provider_with_runtime_cfg',call)
    r=engine._role_conversation_line_if_available({},role='npc_director',system_prompt='Dialogue',user_prompt='Réponds',retry_prompt='Réponds sans copier',previous_lines=[repeated])
    assert r['ok'] and r['text']==fresh and len(calls)==2


def test_absent_character_does_not_answer_as_if_present(game):
    _,sid,_,a,_,_=two_players(game);state=engine._load_session_state(sid)
    npc=state['actors']['npcs'][0];npc['currentLocation']='Une autre pièce'
    assert engine._conversation_candidate_responder(state,actor_id=a,player_intent={'addressedToActorId':npc['id']}) is None


def test_handoff_grace_period_needs_no_competing_initialization_command(game):
    _,sid,_,_,_,_=two_players(game)
    state=engine._load_session_state(sid)
    assert state['tablePacing']['startedAt']>0
    revision=authority_snapshot(sid)['revision']
    assert not table_round.auto_may_run(sid)
    assert authority_snapshot(sid)['revision']==revision


def test_proposed_formula_cannot_bypass_the_human_opposition(game):
    c,sid,ta,a,tb,b=two_players(game)
    r=command(c,sid,ta,'action',{'actorId':a,'text':'Je convaincs Bob de donner le code secret.',
                              'roll':{'formula':'2d6+99'}})
    assert r.status_code==200,r.text
    request=engine._pending_roll_requests(engine._load_session_state(sid))[0]
    assert request['formula']!='2d6+99'
    assert request['arbitrationDecision']['socialResolutionFrame']['defenseProfile']['actorId']==b
    r=command(c,sid,ta,'roll',{'actorId':a,'requestId':request['id']})
    assert r.status_code==200,r.text
    assert engine._pending_roll_requests(engine._load_session_state(sid))[0]['actorId']==b
