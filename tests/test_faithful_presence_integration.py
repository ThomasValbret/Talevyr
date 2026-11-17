"""Native preparation, player projection and physical mutation regressions.

Only provider responses are simulated. Data/identity paths are isolated before
imports; no beta-running service or historical recipe is modified.
"""
import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest

RUN = Path(tempfile.mkdtemp(prefix='talevyr-faithful-presence-integration-'))
os.environ.update(DB_PATH=str(RUN/'game.sqlite'), TALEVYR_BETA_ROOT=str(RUN/'control'),
                  TALEVYR_BETA_SPACES=str(RUN/'spaces'), TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'transport'),
                  TALEVYR_REGIE_DB=str(RUN/'regie.sqlite'), TALEVYR_CREDENTIALS_FILE=str(RUN/'none.json'),
                  TALEVYR_SERVER_PROFILE='rpg', TALEVYR_INFERENCE_PAUSED='1')
from test_prompt12_campaign_frame import game


def provider_fixture(monkeypatch, engine, *, invalid=False):
    from branch_demo import providers
    calls = []
    def provider(**kw):
        try:
            request = json.loads(kw['user_prompt'])
        except (ValueError, TypeError):
            request = {}
        task = request.get('task', '')
        calls.append(request)
        if 'enrich_or_replace' in task:
            payload = {'title': 'Le relais de quartier', 'summary': 'Une panne locale invite à choisir une approche sans urgence imposée.',
                       'fronts': [{'name': 'Quartier', 'pressure': 'La circulation est limitée.'}],
                       'beats': [{'label': 'Observer', 'purpose': 'Comprendre la panne.'}]}
        elif 'refine_npc_and_cast' in task:
            payload = {'npcUpdates': [], 'castNotes': ['Les identités acceptées restent distinctes.']}
        elif 'write_opening_frame' in task:
            place = request['locationContract']['locationRef']
            places = request['campaignFrame']['accepted']['locations']
            elsewhere = next(p for p in places if p['id'] != place['id'])
            humans = request['campaignFrame']['characters']
            positions = [{'actorId': human['id'], 'locationRef': deepcopy(place) if i == 0 else {'id': elsewhere['id'], 'label': elsewhere['name']}}
                         for i, human in enumerate(humans)]
            if invalid:
                positions[-1]['locationRef']['id'] = 'outside-accepted-world'
            payload = {'title': 'Choisir une approche', 'locationRef': place,
                       'text': 'Une panne de relais peut être examinée sans imposer une méthode. Les outils ordinaires sont disponibles et chacun garde ses choix. Vous pouvez observer, poser une question ou décliner la proposition.',
                       'firstChoices': ['Observer le relais', 'Demander une information'], 'initialPositions': positions}
        else:
            return {'text': 'OK', 'provider': kw['provider'], 'model': kw['model']}
        return {'text': json.dumps(payload, ensure_ascii=False), 'provider': kw['provider'], 'model': kw['model']}
    monkeypatch.setattr(engine, 'call_chat_provider', provider)
    monkeypatch.setattr(providers, 'call_chat_provider', provider)
    # Public tick drives the real preparation; only its automatic worker is
    # suppressed so the controlled provider barrier remains deterministic.
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)
    return calls


def create_pair(game, monkeypatch, *, invalid=False):
    client, engine, create, state, tick, _, _ = game
    calls = provider_fixture(monkeypatch, engine, invalid=invalid)
    ctx = create(humanPlayers=2, gmMode='ai_gm', scenarioMode='library', customWorld={
        'id': 'faithful-pair-world', 'title': 'Atelier et quai', 'module': {'themeHints': ['fantasy']},
        'game': {'summary': 'Deux lieux acceptés pour des personnages distincts.',
                 'startingLocations': ['Atelier du canal', 'Quai réservé']}})
    joined = client.post('/api/play/sessions/'+ctx['sid']+'/lobby/join',
                         json={'seatName': 'Bob', 'password': 'p12-fixture-join'})
    assert joined.status_code == 200
    b = joined.json()
    return client, engine, ctx, b, state, tick, calls


def test_native_opening_establishes_distinct_positions_without_private_projection_leak(game, monkeypatch):
    client, engine, ctx, bob, state, tick, calls = create_pair(game, monkeypatch)
    assert Path(engine.__file__).resolve().is_relative_to(Path(__file__).resolve().parents[1])
    before = state(ctx)
    assert before['meta']['openingPresenceProtocol'] == 'initial_positions_v1'
    assert all(not a.get('currentLocation') for a in before['actors']['humans'])
    after = tick(ctx)
    assert after['asyncPreparation']['tasks']['opening_frame']['status'] == 'done'
    people = {a['id']: a for a in after['actors']['humans']}
    assert people[ctx['actor']]['currentLocation'] != people[bob['joinedActorId']]['currentLocation']
    for aid, seat, cap, other in [(ctx['actor'], ctx['seat'], ctx['player'], bob['joinedActorId']),
                                   (bob['joinedActorId'], bob['joinedSeatId'], bob['playerCapability']['token'], ctx['actor'])]:
        response = client.get('/api/play/sessions/'+ctx['sid']+'/view', params={'actorId': aid, 'seatId': seat},
                              headers={'X-Table-Capability': cap})
        assert response.status_code == 200
        view = response.json()
        assert view['view']['locations']['playerLocation'] == people[aid]['currentLocation']
        assert view['view']['locations']['sceneLocation'] == after['scene']['location']
        other_actor = next(a for a in view['state']['actors']['humans'] if a['id'] == other)
        assert 'currentLocation' not in other_actor
        facts = after['actorBeliefRuntime']['actors'][aid]['facts']
        assert facts['actor.'+aid+'.location']['value'] == people[aid]['currentLocation']
        assert 'actor.'+other+'.location' not in facts
    positions = [e for e in after['canonicalTimeline']['events'] if e['kind'] == 'opening_presence_established']
    assert len(positions) == 2 and all(e['visibility'] == 'actors' for e in positions)
    count = len(calls)
    tick(ctx)
    assert len(calls) == count
    assert [e for e in state(ctx)['canonicalTimeline']['events'] if e['kind'] == 'opening_presence_established'] == positions


def test_invalid_native_opening_does_not_partly_place_players_or_replace_opening(game, monkeypatch):
    _, _, ctx, _, state, tick, _ = create_pair(game, monkeypatch, invalid=True)
    before = state(ctx)
    after = tick(ctx)
    assert after['asyncPreparation']['tasks']['opening_frame']['status'] == 'failed'
    assert after['preparationArtifacts']['tasks']['scenario_plan']['effectApplied'] is True
    assert after['preparationArtifacts']['tasks']['world_context']['effectApplied'] is True
    assert after['preparationArtifacts']['tasks']['rules_context']['effectApplied'] is True
    assert after['openingSceneFrame']['text'] == before['openingSceneFrame']['text']
    assert all(not a.get('currentLocation') for a in after['actors']['humans'])
    assert not any(e['kind'] == 'opening_presence_established' for e in after['canonicalTimeline']['events'])


def test_actor_normalization_preserves_authored_position_without_replacing_it_by_scene():
    from branch_demo import engine
    from branch_demo.content import get_pack
    actor = engine._normalize_actor({'name': 'Alice', 'currentLocation': 'Quai réservé'}, fallback_id='alice',
                                   fallback_name='Alice', fallback_role='player', actor_kind='human',
                                   ruleset_pack=get_pack('rulesets', 'd20_light'))
    assert actor['currentLocation'] == 'Quai réservé'
    unknown = engine._normalize_actor({'name': 'Bob'}, fallback_id='bob', fallback_name='Bob',
                                     fallback_role='player', actor_kind='human', ruleset_pack=get_pack('rulesets', 'd20_light'))
    assert 'currentLocation' not in unknown


def test_valid_local_handoff_does_not_place_or_teach_unknown_bystander():
    from branch_demo import state_changes
    s = {'scene': {'location': 'Atelier', 'status': 'active'}, 'actors': {
        'humans': [{'id': 'alice', 'name': 'Alice', 'type': 'human', 'currentLocation': 'Atelier', 'inventory': ['Corde']},
                   {'id': 'bob', 'name': 'Bob', 'type': 'human', 'inventory': []}],
        'npcs': [{'id': 'guide', 'name': 'Guide', 'type': 'npc', 'currentLocation': 'Atelier', 'inventory': []}]}}
    public = 'Alice remet la Corde à Guide. Guide accepte la Corde et la prend.'
    rows = [{'op': 'transfer', 'actorId': 'alice', 'targetActorId': 'guide', 'item': 'Corde', 'mode': 'gift', 'evidence': public}]
    state_changes.apply_changes(s, rows, actor_id='alice', action_text='Je donne la Corde à Guide.', public_text=public, outcome='success')
    assert 'Corde' not in s['actors']['humans'][0]['inventory']
    assert 'Corde' in s['actors']['npcs'][0]['inventory']
    assert 'currentLocation' not in s['actors']['humans'][1]
    assert not any(k.startswith('consequence.possession.') for k in s['actorBeliefRuntime']['actors']['bob']['facts'])


def test_conversation_provider_context_does_not_dump_other_characters_private_positions(game, monkeypatch):
    from branch_demo import providers
    _, engine, ctx, bob, state, tick, _ = create_pair(game, monkeypatch)
    s = tick(ctx)
    assert s['asyncPreparation']['tasks']['opening_frame']['status'] == 'done'
    other = next(a for a in s['actors']['humans'] if a['id'] == bob['joinedActorId'])
    private_location = other['currentLocation']
    sent = []
    def supplier(**kw):
        sent.append(kw)
        return {'text': 'Je peux expliquer le fonctionnement du mécanisme.',
                'provider': kw['provider'], 'model': kw['model']}
    monkeypatch.setattr(engine, 'call_chat_provider', supplier)
    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    result = engine._role_conversation_line_if_available(
        s, role='npc_director', system_prompt='Répondez seulement depuis les connaissances de ce personnage.',
        user_prompt='Alice demande comment fonctionne le mécanisme devant elle.', retry_prompt='')
    assert result['ok'] and sent
    assert private_location not in '\n'.join(kw['system_prompt'] + kw['user_prompt'] for kw in sent)
    assert 'Committed positions' not in '\n'.join(kw['system_prompt'] for kw in sent)


def test_unknown_or_remote_character_is_not_selected_as_local_responder():
    from branch_demo import engine
    s = {'scene': {'location': 'Atelier'}, 'actors': {
        'humans': [{'id': 'alice', 'name': 'Alice', 'type': 'human'}],
        'npcs': [{'id': 'guide', 'name': 'Guide', 'type': 'npc', 'currentLocation': 'Atelier'}]}}
    intent = {'expressionClass': 'roleplay_utterance', 'addressedToActorId': 'guide'}
    assert engine._conversation_candidate_responder(s, actor_id='alice', player_intent=intent) is None
    s['actors']['humans'][0]['currentLocation'] = 'Atelier'
    s['actors']['npcs'][0]['currentLocation'] = 'Quai'
    assert engine._conversation_candidate_responder(s, actor_id='alice', player_intent=intent) is None
    s['actors']['npcs'][0].pop('currentLocation')
    assert engine._conversation_candidate_responder(s, actor_id='alice', player_intent=intent) is None
    s['actors']['npcs'][0]['currentLocation'] = 'Atelier'
    assert engine._conversation_candidate_responder(s, actor_id='alice', player_intent=intent)['id'] == 'guide'
