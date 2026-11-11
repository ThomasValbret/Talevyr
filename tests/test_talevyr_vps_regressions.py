"""Cases reproduced on the VPS on 11 November; run with an isolated test DB."""
import io
import json
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game
from test_talevyr_lot7 import target_scene, command, persist
from test_talevyr_lot12 import small_state, mutation
from test_talevyr_lot11 import scenario
from branch_demo import engine, providers, character_service
from branch_demo.state_changes import instruction
from branch_demo import table_round
from branch_demo.narrative_focus import replace_generated_plan
from test_talevyr_character_templates import actor_for


@pytest.mark.parametrize('reverse', [False, True])
def test_named_npc_can_guide_player_without_moving_the_rest_of_party(reverse):
    state = small_state()
    prose = 'Alice et Aster arrivent au Moulin par le sentier.'
    rows = [{'op': 'move', 'actorId': aid, 'location': 'Moulin', 'evidence': prose} for aid in ('h', 'n')]
    mutation(state, rows[::-1] if reverse else rows, 'Je quitte la place avec Aster pour le Moulin.', prose)
    assert state['scene']['location'] == 'Moulin'
    assert state['actors']['npcs'][0]['currentLocation'] == 'Moulin'
    assert state['actors']['aiPlayers'][0]['currentLocation'] == 'Place'
    assert engine._conversation_candidate_responder(state, actor_id='h', player_intent={'addressedToActorId': 'n'})['id'] == 'n'


def test_unique_first_name_and_punctuated_evidence_confirm_guided_move():
    state = small_state()
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    prose = 'Alice suit Aster Quill, qui la guide jusqu’au Moulin.'
    rows = [
        {'op': 'move', 'actorId': 'h', 'location': 'Moulin', 'evidence': 'Alice suit Aster Quill'},
        {'op': 'move', 'actorId': 'n', 'location': 'Moulin', 'evidence': 'Aster Quill qui la guide'},
    ]
    mutation(state, rows, 'Je quitte la place et suis Aster vers le Moulin.', prose)
    assert state['scene']['location'] == 'Moulin'
    assert state['actors']['npcs'][0]['currentLocation'] == 'Moulin'
    assert state['actors']['aiPlayers'][0]['currentLocation'] == 'Place'


def test_search_roll_displays_the_sheet_skill_that_supplies_its_modifier():
    actor, _, _ = actor_for('2d6', setting='science_fiction')
    next(row for row in actor['rulesSheet']['skills'] if row['id'] == 'investigation')['value'] = 3
    state = {'content': {'ruleset': {'id': 'graphwrite_edge'}}}
    proposal = engine._suggest_roll_request_from_intent(
        state, actor=actor,
        text='J’analyse les journaux du terminal pour identifier la route du flux.',
    )
    assert proposal['label'] == 'search'
    assert proposal['stat'] == 'wits'
    assert proposal['skill'] == 'investigation'
    assert proposal['formula'] == '2d6+3'


def test_ambiguous_first_name_cannot_authorize_npc_move():
    state = small_state()
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    state['actors']['npcs'].append({'id': 'n2', 'name': 'Aster Vale', 'type': 'npc', 'currentLocation': 'Place'})
    prose = 'Alice suit Aster Quill, qui la guide jusqu’au Moulin.'
    rows = [
        {'op': 'move', 'actorId': 'h', 'location': 'Moulin', 'evidence': 'Alice suit Aster Quill'},
        {'op': 'move', 'actorId': 'n', 'location': 'Moulin', 'evidence': 'Aster Quill qui la guide'},
    ]
    before = deepcopy(state)
    with pytest.raises(ValueError, match='autre personnage'):
        mutation(state, rows, 'Je quitte la place et suis Aster vers le Moulin.', prose)
    assert state == before


def test_private_question_returns_relevant_sentences_and_explicit_unknown(game):
    _, sid = game
    state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    state['history'] = [
        engine._history_event('gm', 'MJ', 'Une fête rassemble les habitants au village. La musique couvre les conversations.', source='director_stack:openai'),
        engine._history_event('gm', 'MJ', 'Aster connaît un sentier qui évite les zones contestées. Il longe la rive ouest de la source et traverse un bosquet ancien.', source='director_stack:openai'),
        engine._history_event('gm', 'MJ', 'Aster confirme : « Je n’ai vu personne récemment sur ce passage. » « Sa déduction s’appuie uniquement sur les empreintes fraîches et sa connaissance du sentier. »', source='director_stack:openai'),
        engine._history_event('gm', 'MJ', 'À Aster Quill, vous posez une question sur ses observations : elle a détecté des présences qui manipulent des équipements de surveillance sur place, sans pouvoir confirmer leur faction.', details={'messageClass': 'conversation_reaction'}, source='conversation_provider:openai'),
        engine._history_event('ai', 'Sable', 'Les villages discutent de l’usage de la source. Ce qui reste incertain est la répartition équitable de l’eau.', details={'messageClass': 'conversation_response'}, source='conversation_provider:openai'),
        engine._history_event('gm', 'MJ', 'Aster connaît un autre sentier vers la rive est.', source='fault_containment_minimum_continuity'),
        engine._history_event('gm', 'MJ', 'Dans la scène, Ilex demande quel sentier Aster connaît pour éviter les zones contestées.', details={'messageClass': 'world_exposition'}, source='physical_world_exposition'),
    ]
    persist(sid, state)
    result = table_round.question(sid, actor['id'], 'Quelle route Aster connaît-elle pour éviter les zones contestées autour de la source, et qu’est-ce qu’elle ignore encore ?')
    answer = result['answer']['answer']
    assert 'rive ouest de la source' in answer
    assert 'Ce qui reste incertain' in answer
    assert 'ignore personnellement' in answer
    assert 'Une fête rassemble' not in answer
    assert 'rive est' not in answer
    assert any(row['source'] == 'observed_companion' for row in result['answer']['evidence'])
    assert all(row['source'] not in {'fault_containment_minimum_continuity', 'physical_world_exposition'} for row in result['answer']['evidence'])
    assert all(len(row['text']) < 400 for row in result['answer']['evidence'])

    observed = table_round.question(sid, actor['id'], 'Qu’est-ce qu’Aster a observé sur place ?')
    assert 'présences' in observed['answer']['answer']
    assert 'surveillance sur place' in observed['answer']['answer']
    assert 'rive est' not in observed['answer']['answer']

    followup = table_round.question(sid, actor['id'], 'Qu’est-ce qu’Aster sait du sentier, a-t-elle vu quelqu’un récemment et que déduit-elle des empreintes ?')
    assert 'Je n’ai vu personne récemment sur ce passage' in followup['answer']['answer']
    assert 'déduction s’appuie uniquement' in followup['answer']['answer']

    unsupported = table_round.question(sid, actor['id'], 'Quel code ouvre l’accès secondaire du sas de maintenance ?')
    assert unsupported['answer']['evidence'] == []
    assert 'ne permettent pas de répondre' in unsupported['answer']['answer']
    assert 'Vos pas résonnent' not in unsupported['answer']['answer']

    from branch_demo.knowledge_retrieval import words
    assert 'aster' in words('qu’Aster')


def test_mutation_contract_requires_evidence_from_public_answer():
    contract = instruction(
        small_state(), 'h', 'Je quitte la place avec Aster pour le Moulin.'
    )
    assert 'never the player declaration' in contract
    assert 'exact item label must also appear in your public prose' in contract


@pytest.mark.parametrize('fault', ['human', 'remote', 'unnamed', 'different_destination', 'no_player_move', 'duplicate'])
def test_accompanying_move_rejects_invalid_bundle_atomically(fault):
    state = small_state()
    npc = state['actors']['npcs'][0]
    prose = 'Alice et Aster arrivent au Moulin ; le Port reste visible.'
    rows = [{'op': 'move', 'actorId': aid, 'location': 'Moulin', 'evidence': prose} for aid in ('h', 'n')]
    action = 'Je quitte la place avec Aster pour le Moulin.'
    if fault == 'human': npc['type'] = 'human'
    if fault == 'remote': npc['currentLocation'] = 'Tour'
    if fault == 'unnamed': action = 'Je quitte la place pour le Moulin.'
    if fault == 'different_destination': rows[1]['location'] = 'Port'
    if fault == 'no_player_move': rows = rows[1:]
    if fault == 'duplicate': rows += [deepcopy(rows[1])]
    before = deepcopy(state)
    with pytest.raises(ValueError): mutation(state, rows, action, prose)
    assert state == before


def test_profession_change_uses_final_scenario_hook(game):
    _, sid = game
    state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    state['characterCatalog']['publicHook'] = 'OLD_BOOTSTRAP_ARTIFACT'
    replace_generated_plan(state, engine._normalize_provider_scenario_plan(scenario()))
    roles = state['characterCatalog']['roles']
    new_role = next(row['id'] for row in roles if row['id'] != actor['characterBuild']['roleId'])
    preview = character_service.preview(state, actor, {'expectedRevision': actor['characterBuild']['revision'], 'roleId': new_role})
    assert preview['scenarioBond']['publicBrief'] == scenario()['summary']
    assert 'OLD_BOOTSTRAP_ARTIFACT' not in preview['biography']
    assert scenario()['summary'] in preview['biography']


def test_host_save_view_is_accessible_after_game_starts(game):
    client, sid, _, _, _ = target_scene(game)
    response = client.get(f'/play?session={sid}&host=1', follow_redirects=False)
    assert response.status_code == 200 and 'save-slots-block' in response.text
    ordinary = client.get(f'/play?session={sid}', follow_redirects=False)
    assert ordinary.status_code == 307 and ordinary.headers['location'].startswith('/table?')


def test_save_list_and_restore_require_host_capability(game):
    client, sid, player_token, _, _ = target_scene(game)
    path = f'/api/play/sessions/{sid}'
    assert client.get(path + '/slots').status_code == 401
    player_headers = {'X-Table-Capability': player_token}
    assert client.get(path + '/slots', headers=player_headers).status_code == 403
    assert client.post(path + '/load-slot', json={'slotName': 'missing'}).status_code == 401
    assert client.post(path + '/load-slot', json={'slotName': 'missing'}, headers=player_headers).status_code == 403

    state = engine._load_session_state(sid)
    authorized = client.post(path + '/authorize-manager', json={'managerCode': state['lobby']['managerCode']})
    assert authorized.status_code == 200
    operator = authorized.json()['operatorCapability']['token']
    operator_headers = {'X-Table-Capability': operator}
    assert client.get(path + '/slots', headers=operator_headers).status_code == 200
    assert client.post(path + '/load-slot', json={'slotName': 'missing'}, headers=operator_headers).status_code == 404


def test_failed_move_has_one_service_notice_and_no_invented_consequence(game, monkeypatch):
    c, sid, token, aid, _ = target_scene(game)
    state = engine._load_session_state(sid)
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'test', 'model': 'test'}
    persist(sid, state)
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider': 'test', 'model': 'test'}])
    # Plausible prose with no state receipt must not move the party or become a memory.
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', lambda *a, **k: {'text': 'Vous quittez la place et arrivez au Moulin. Le sentier est libre et chacun peut poursuivre son chemin.'})
    before = len(state['history'])
    before_turn = state['turn']
    before_turn_state = state['runtimeTurnState']
    before_cursor = before_turn_state['turnCursor']
    before_active = before_turn_state['activeActorId']
    before_budgets = deepcopy(before_turn_state['actors'][aid]['currentBudgets'])
    response = command(c, sid, token, 'action', {'actorId': aid, 'text': 'Je quitte la place pour le Moulin.'})
    assert response.status_code == 200, response.text
    final = engine._load_session_state(sid)
    events = final['history'][before:]
    assert final['scene']['location'] == state['scene']['location']
    assert any('pas pu confirmer' in row.get('text', '') for row in events)
    assert not any(row.get('source') == 'physical_world_exposition' or row.get('details', {}).get('messageClass') == 'physical_resolution' for row in events)
    assert 'The attempt changes' not in json.dumps(events)
    assert not engine._pending_roll_requests(final)
    assert final['turn'] == before_turn
    assert final['runtimeTurnState']['turnCursor'] == before_cursor
    assert final['runtimeTurnState']['activeActorId'] == before_active
    assert final['runtimeTurnState']['actors'][aid]['currentBudgets'] == before_budgets
    assert final['lastResolution']['phase'] == 'technical_failure'
    assert final['lastResolution']['actionNotConsumed'] is True


@pytest.mark.parametrize('stream', [False, True])
@pytest.mark.parametrize('model,expected', [('qwen3:8b', False), ('qwen3:0.6b', False), ('llama3:8b', None)])
def test_qwen3_game_budget_targets_answer_in_sync_and_stream(monkeypatch, stream, model, expected):
    calls = []
    def sync(url, payload, **kwargs):
        calls.append(payload)
        return {'message': {'content': 'Bonjour.'}}
    def streaming(url, payload, **kwargs):
        calls.append(payload)
        yield json.dumps({'message': {'content': 'Bonjour.'}, 'done': True})
    monkeypatch.setattr(providers, '_post_json', sync)
    monkeypatch.setattr(providers, '_post_json_lines', streaming)
    kwargs = dict(provider='ollama', model=model, system_prompt='MJ', user_prompt='Bonjour', max_tokens=96)
    if stream: list(providers.call_chat_provider_stream(**kwargs))
    else: assert providers.call_chat_provider(**kwargs)['text'] == 'Bonjour.'
    assert calls[0].get('think') is expected
    assert calls[0]['options']['num_predict'] == 96


def test_known_multilingual_embedding_is_not_suggested_as_gm(monkeypatch):
    monkeypatch.setattr(providers, '_urlopen', lambda *a, **k: io.BytesIO(json.dumps({'models': [{'name': 'paraphrase-multilingual:latest'}, {'name': 'qwen3:8b'}]}).encode()))
    assert providers.list_provider_models(provider='ollama') == [{'id': 'paraphrase-multilingual:latest', 'kind': 'embedding'}, {'id': 'qwen3:8b', 'kind': 'text'}]
