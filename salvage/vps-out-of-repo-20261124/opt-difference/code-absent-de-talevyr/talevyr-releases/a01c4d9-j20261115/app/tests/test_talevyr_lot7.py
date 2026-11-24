"""Regression scenarios from the November play report. Run in its own process."""
import json
import uuid
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game, join, open_game
from branch_demo import engine, table_round
from branch_demo.router import PlayBootstrapRequest
from branch_demo.session_authority import authority_snapshot, issue_capability


def persist(sid, state):
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))


def command(client, sid, token, path, body):
    return client.post(f'/api/play/sessions/{sid}/{path}', json=body, headers={
        'X-Table-Capability': token, 'X-Command-Id': uuid.uuid4().hex,
        'X-Expected-Revision': str(authority_snapshot(sid)['revision'])})


def target_scene(game):
    client, sid = game
    token, actor = open_game(game)
    state = engine._load_session_state(sid)
    state['scene']['flowMode'] = 'free'
    target = state['actors']['npcs'][0]
    target['name'] = 'Echo Mar'
    target['currentLocation'] = state['scene']['location']
    state['runtimeTurnState']['reactionWindow'] = {'open': False}
    persist(sid, state)
    return client, sid, token, actor, target['id']


@pytest.mark.parametrize('text', [
    "Je tente de m'approcher discrètement d'echo mars par derrière. Une fois près de lui, je lui brise la nuque.",
    "J'observe de façon à me préparer puis je me jette sur Echo Mar pour lui arracher la sauvegarde des mains.",
    "Je frappe Echo Mar.",
])
def test_reported_free_text_requires_a_new_human_click(game, text):
    c, sid, token, actor, target = target_scene(game)
    before = engine._load_session_state(sid)
    response = command(c, sid, token, 'action', {'actorId':actor, 'text':text})
    assert response.status_code == 200, response.text
    after = engine._load_session_state(sid)
    requests = engine._pending_roll_requests(after)
    assert len(requests) == 1
    assert requests[0]['actorId'] == actor
    assert requests[0]['pendingAction']['targetActorId'] == target
    assert requests[0]['playerIntent']['resolvedActionId'] == 'attack'
    assert requests[0]['arbitrationDecision']['suggestedRoll']['label'] == 'attack'
    assert before['turn'] == after['turn']
    assert not any(r['type'] == 'roll' for r in after['history'][len(before['history']):])
    # A second API action cannot roll implicitly; the explicit dice command does.
    result = command(c, sid, token, 'roll', {'actorId':actor, 'requestId':requests[0]['id']})
    assert result.status_code == 200, result.text
    final = engine._load_session_state(sid)
    assert not engine._pending_roll_requests(final)
    assert sum(r['type'] == 'roll' for r in final['history'][len(before['history']):]) == 1
    assert final['turn'] == before['turn'] + 1
    assert final['tablePacing']['readUntil'] > table_round.time.time() + 40


def test_selected_target_ends_the_clarification_loop(game, monkeypatch):
    c, sid, token, actor, target = target_scene(game)
    state = engine._load_session_state(sid)
    state['clarificationRuntime']['pending'] = {'sourceActorId':actor, 'attemptCount':1, 'originalText':'Lui donner un coup'}
    persist(sid, state)
    monkeypatch.setattr(engine, '_clarification_prompt_chain', lambda *a, **kw: pytest.fail('A target was explicitly supplied'))
    response = command(c, sid, token, 'action', {'actorId':actor, 'text':'Lui donner un coup', 'targetActorId':target})
    assert response.status_code == 200, response.text
    assert not engine._load_session_state(sid)['clarificationRuntime']['pending']
    assert len(engine._pending_roll_requests(engine._load_session_state(sid))) == 1


def test_yield_cancels_own_clarification_and_roll_without_consequence(game):
    c, sid, token, actor, target = target_scene(game)
    command(c, sid, token, 'action', {'actorId':actor, 'text':'Je frappe Echo Mar'})
    state = engine._load_session_state(sid); turn = state['turn']
    state['clarificationRuntime']['pending'] = {'sourceActorId':actor, 'attemptCount':1}
    persist(sid, state)
    response = command(c, sid, token, 'round/yield', {'actorId':actor})
    assert response.status_code == 200, response.text
    after = engine._load_session_state(sid)
    assert after['turn'] == turn
    assert not after['clarificationRuntime']['pending']
    assert not engine._pending_roll_requests(after)


def test_operator_capability_survives_redacted_manager_code_and_repeated_steps(game):
    c, sid = game
    auth = c.post(f'/api/play/sessions/{sid}/authorize-manager', json={'managerCode':'manager-5'}).json()
    headers = {'X-Table-Capability':auth['operatorCapability']['token']}
    for phase in ['ready_check', 'character_build', 'ready_check']:
        r = c.post(f'/api/play/sessions/{sid}/lobby/advance', json={'managerCode':'[redacted]', 'phase':phase}, headers=headers)
        assert r.status_code == 200, r.text
    _, token, _ = join(game)
    r = c.post(f'/api/play/sessions/{sid}/lobby/advance', json={'managerCode':'[redacted]', 'phase':'character_build'}, headers={'X-Table-Capability':token})
    assert r.status_code == 403


def test_no_vote_means_no_vote_and_ready_phase_advances_without_manager(game):
    c, _ = game
    created = engine.create_game_session(PlayBootstrapRequest(humanPlayers=1, aiPlayers=0, gmMode='human_gm', stagedLaunch=True,
        managerCode='owner', joinCode='join', voteCategoriesAllowed=[], setupVoteCategories=[]).model_dump())
    sid = created['sessionId']; state = engine._load_session_state(sid)
    assert state['lobby']['phase'] == 'character_build'
    assert state['lobby']['parameterGovernance']['voteCategoriesAllowed'] == []
    r = c.post(f'/api/play/sessions/{sid}/lobby/join',json={'seatName':'Player','password':'join'}).json()
    headers = {'X-Table-Capability':r['playerCapability']['token']}
    vote = c.post(f'/api/play/sessions/{sid}/lobby/vote',json={'seatId':r['joinedSeatId'],'category':'world','optionId':'anything'},headers=headers)
    assert vote.status_code == 422
    ready = c.post(f'/api/play/sessions/{sid}/lobby/ready',json={'seatId':r['joinedSeatId'],'ready':True},headers=headers)
    assert ready.status_code == 200, ready.text
    assert ready.json()['lobby']['phase'] == 'ready_check'


def test_opt_in_votes_apply_and_advance_then_can_be_disabled(game):
    c, _ = game
    created = engine.create_game_session(PlayBootstrapRequest(humanPlayers=1, aiPlayers=0, gmMode='human_gm', stagedLaunch=True,
        managerCode='owner', joinCode='join', scenarioMode='generate', setupVoteCategories=['world','ruleset']).model_dump())
    sid = created['sessionId']
    r = c.post(f'/api/play/sessions/{sid}/lobby/join',json={'seatName':'Player','password':'join'}).json()
    headers = {'X-Table-Capability':r['playerCapability']['token']}
    catalog = engine.list_catalog()
    for category, kind, phase in [('world','worlds','rules_vote'), ('ruleset','rulesets','character_build')]:
        choice = catalog[kind][-1]['id']
        vote = c.post(f'/api/play/sessions/{sid}/lobby/vote',json={'seatId':r['joinedSeatId'],'category':category,'optionId':choice},headers=headers)
        assert vote.status_code == 200, vote.text
        state = engine._load_session_state(sid)
        assert state['lobby']['phase'] == phase
        assert state['content'][category]['id'] == choice
    engine.char_service.validate_party(state)
    disabled = c.post(f'/api/play/sessions/{sid}/lobby/disable-votes',json={'managerCode':'owner'})
    assert disabled.status_code == 200, disabled.text
    assert not engine._load_session_state(sid)['config']['setupVoteCategories']


def test_provider_recovery_accepts_existing_operator_after_redaction(game, monkeypatch):
    c, sid = game
    token = issue_capability(sid, role='operator')['token']
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: {'text':'OK'})
    r = c.post(f'/api/play/sessions/{sid}/provider/recover',json={'managerCode':'[redacted]', 'provider':'openai', 'model':'gpt-4o'},headers={'X-Table-Capability':token})
    assert r.status_code == 200, r.text
    assert engine._load_session_state(sid)['provider']['model'] == 'gpt-4o'


def test_internal_resolver_refuses_human_automatic_dice(game):
    _, sid = game
    state = engine._load_session_state(sid)
    with pytest.raises(ValueError, match='joueur'):
        engine._resolve_turn(state, actor=state['actors']['humans'][0], text='Je frappe', requested_roll=None)


def test_menu_action_and_prior_free_dice_still_wait_for_a_fresh_click(game):
    c, sid, token, actor, target = target_scene(game)
    free = command(c, sid, token, 'roll', {'actorId':actor, 'formula':'2d6'})
    assert free.status_code == 200
    response = command(c, sid, token, 'action', {'actorId':actor, 'text':'Je passe à l’action.', 'actionId':'attack', 'targetActorId':target})
    assert response.status_code == 200, response.text
    row = engine._pending_roll_requests(engine._load_session_state(sid))[0]
    assert row['arbitrationDecision']['suggestedRoll']['label'] == 'attack'
    before = engine._load_session_state(sid)['turn']
    cancelled = command(c, sid, token, 'round/yield', {'actorId':actor})
    assert cancelled.status_code == 200
    again = command(c, sid, token, 'action', {'actorId':actor, 'text':'Je frappe Echo Mar.'})
    assert again.status_code == 200
    new = engine._pending_roll_requests(engine._load_session_state(sid))[0]
    assert new['id'] != row['id']
    stale = command(c, sid, token, 'roll', {'actorId':actor, 'requestId':row['id']})
    assert stale.status_code == 422
    assert engine._load_session_state(sid)['turn'] == before


def test_failed_npc_response_is_reported_without_a_fabricated_repeated_quote(game, monkeypatch):
    _, sid, _, actor, target = target_scene(game)
    state = engine._load_session_state(sid)
    monkeypatch.setattr(engine, '_role_conversation_line_if_available', lambda *a, **kw: {'ok':False, 'reason':'test_timeout'})
    engine._append_conversation_reaction(state, actor=engine._get_actor_by_id(state,actor), actor_name='Alice', text='Où est la sortie ?',
        player_intent={'expressionClass':'roleplay_utterance','addressedToActorId':target})
    assert state['history'][-1]['source'] == 'provider_unavailable_notice'
    assert 'prouvez-le' not in state['history'][-1]['text']
    assert 'n’a pas pu être produite' in state['history'][-1]['text']


def test_human_reaction_also_waits_for_a_click(game):
    c, sid, token, actor, target = target_scene(game)
    state = engine._load_session_state(sid)
    reaction = {'open':True, 'eligibleActorIds':[actor], 'sourceActorId':target, 'trigger':'attack'}
    state['runtimeTurnState']['reactionWindow'] = reaction
    state['scene']['reactionWindow'] = deepcopy(reaction)
    persist(sid, state)
    before = state['turn']
    r = command(c, sid, token, 'reaction', {'actorId':actor, 'text':'Je résiste au choc.'})
    assert r.status_code == 200, r.text
    state = engine._load_session_state(sid)
    assert state['turn'] == before
    request = engine._pending_roll_requests(state)[0]
    assert request['pendingAction']['kind'] == 'reaction'
    r = command(c, sid, token, 'roll', {'actorId':actor, 'requestId':request['id']})
    assert r.status_code == 200, r.text
    state = engine._load_session_state(sid)
    assert state['lastResolution']['phase'] == 'reaction'
    assert state['turn'] == before + 1


def test_reading_interval_starts_after_slow_generation(game, monkeypatch):
    _, sid, _, _, _ = target_scene(game)
    state = engine._load_session_state(sid)
    state['tablePacing'] = {'startedAt':1}; persist(sid, state)
    table_round._activity.clear()
    clock = [1000]
    monkeypatch.setattr(table_round.time, 'time', lambda: clock[0])
    def slow(*args, **kw):
        clock[0] = 1080
    monkeypatch.setattr(engine, 'advance_ai_table', slow)
    assert table_round.auto_step(sid)['advanced']
    pacing = engine._load_session_state(sid)['tablePacing']
    assert pacing['lastAiAt'] == 1080 and pacing['readUntil'] >= 1125
    assert not table_round.auto_step(sid)['advanced']
