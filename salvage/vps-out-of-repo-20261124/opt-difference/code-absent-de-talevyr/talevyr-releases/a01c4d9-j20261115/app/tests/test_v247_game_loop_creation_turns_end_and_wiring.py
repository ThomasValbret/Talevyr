from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v247_game_loop.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app

SMOKE_CLIENT = ROOT / 'qa' / 'jdr_game_loop_smoke_client.py'


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _first_option(options: dict, category: str, fallback: str) -> str:
    rows = (((options or {}).get('parameters') or {}).get(category) or []) if category not in {'worlds', 'rulesets'} else ((options or {}).get(category) or [])
    for row in rows:
        if isinstance(row, dict) and str(row.get('id') or '').strip():
            return str(row.get('id'))
    return fallback


def _resolve_if_pending_roll(client: TestClient, session_id: str, state: dict) -> dict:
    pending = (((state.get('rollArbitration') or {}).get('pendingRequests')) or [])
    open_pending = [row for row in pending if isinstance(row, dict) and str(row.get('status') or 'pending') == 'pending']
    if not open_pending:
        return state
    request = open_pending[-1]
    response = client.post(f'/api/play/sessions/{session_id}/roll', json={
        'requestId': str(request.get('id') or ''),
        'formula': str(request.get('formula') or '1d20'),
        'actorId': str(request.get('actorId') or ''),
        'label': str(request.get('label') or 'loop requested roll'),
        'shareToHistory': True,
        'visibility': str(request.get('visibility') or 'public'),
        'forcedRolls': [20],
    })
    return _json(response)['state']


def _skip_reaction_if_open(client: TestClient, session_id: str, state: dict) -> dict:
    reaction = (((state.get('lastResolution') or {}).get('reactionWindow')) or {})
    if not reaction.get('open'):
        return state
    response = client.post(f'/api/play/sessions/{session_id}/reaction', json={'skip': True})
    return _json(response)['state']


def test_v247_full_game_loop_creation_lobby_turns_scene_end_and_surface_wiring():
    client = TestClient(app)

    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v247 game loop smoke',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': False,
        'npcDensity': 'low',
        'stagedLaunch': True,
        'joinCode': 'loop247',
        'managerCode': 'host247',
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': 2,
        'asyncPreparationSpeed': 'instant',
        'embeddingPlan': {'enabled': True, 'provider': 'local_smoke', 'model': 'stub-embed', 'retrievalMode': 'hybrid', 'topK': 4, 'chunkSize': 800},
    }))
    session_id = created['sessionId']
    manager_code = created['managerCode']
    assert created['lobby']['phase'] == 'world_vote'
    assert created['state']['scene']['status'] == 'staged'
    assert created['lobby']['launchCorridor']['embeddingDeclared'] is True

    # The creator remains in the launch room before the first scene.
    preplay = client.get(f'/play?session={session_id}', follow_redirects=False)
    assert preplay.status_code == 200

    actor_ids = [row['id'] for row in created['state']['actors']['humans'][:2]]
    assert len(actor_ids) == 2

    joined_a = _json(client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Alice',
        'password': 'loop247',
        'actorId': actor_ids[0],
        'bio': 'Alice cherche la faille décisive sans quitter la table.',
    }))
    joined_b = _json(client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Boris',
        'password': 'loop247',
        'actorId': actor_ids[1],
        'bio': 'Boris garde le groupe ensemble quand la pression monte.',
    }))
    seat_a = joined_a['joinedSeatId']
    seat_b = joined_b['joinedSeatId']
    assert seat_a and seat_b and seat_a != seat_b

    lobby_bundle = _json(client.get(f'/api/play/sessions/{session_id}/lobby'))
    options = lobby_bundle['options']
    world_vote = _first_option(options, 'worlds', created['state']['content']['world']['id'])
    rules_vote = _first_option(options, 'rulesets', created['state']['content']['ruleset']['id'])
    assert _json(client.post(f'/api/play/sessions/{session_id}/lobby/chat', json={'seatId': seat_a, 'displayName': 'Alice', 'text': 'Prête pour le test de boucle.'}))['lobby']['chat']
    assert _json(client.post(f'/api/play/sessions/{session_id}/lobby/vote', json={'seatId': seat_a, 'category': 'world', 'optionId': world_vote}))['lobby']['launchCorridor']['voteCounts']['world'] == 1
    assert _json(client.post(f'/api/play/sessions/{session_id}/lobby/vote', json={'seatId': seat_b, 'category': 'ruleset', 'optionId': rules_vote}))['lobby']['launchCorridor']['voteCounts']['ruleset'] == 1
    assert _json(client.post(f'/api/play/sessions/{session_id}/lobby/ready', json={'seatId': seat_a, 'ready': True}))['lobby']['readySeats'] == 1
    assert _json(client.post(f'/api/play/sessions/{session_id}/lobby/ready', json={'seatId': seat_b, 'ready': True}))['lobby']['readySeats'] == 2

    # Actions before in_play are intentionally ignored by the engine.
    blocked_action = _json(client.post(f'/api/play/sessions/{session_id}/action', json={'actorId': actor_ids[0], 'text': 'I search before the scene is open'}))
    assert blocked_action['state']['turn'] == 0
    assert blocked_action['state']['scene']['status'] == 'staged'

    for phase in ['rules_vote', 'character_build', 'ready_check', 'in_play']:
        advanced = _json(client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={'managerCode': manager_code, 'phase': phase}))
        assert advanced['lobby']['phase'] == phase
        assert advanced['lobby']['launchCorridor']['phase'] == phase

    handoff = client.get(f'/play?session={session_id}', follow_redirects=False)
    assert handoff.status_code == 307
    assert handoff.headers['location'].startswith(f'/table?session={session_id}')
    assert client.get(f'/player?session={session_id}&joinCode=loop247').status_code == 200
    assert client.get(f'/table?session={session_id}&joinCode=loop247').status_code == 200

    state = _json(client.get(f'/api/play/sessions/{session_id}'))['state']
    assert state['scene']['status'] == 'active'
    assert state['lobby']['phase'] == 'in_play'
    assert len(state['history']) >= 1

    # Few real turns, with explicit player action endpoint and reaction/pending-roll branches resolved when they appear.
    for idx in range(8):
        pre_sync = _json(client.get(f'/api/play/sessions/{session_id}/sync'))
        active_actor_id = str(pre_sync.get('activeActorId') or '')
        actor_id = active_actor_id if active_actor_id in actor_ids else actor_ids[idx % len(actor_ids)]
        response = client.post(f'/api/play/sessions/{session_id}/action', json={
            'actorId': actor_id,
            'text': 'I search the place carefully for the decisive clue',
            'roll': {'formula': '1d20+20', 'label': 'search'},
        })
        state = _json(response)['state']
        state = _resolve_if_pending_roll(client, session_id, state)
        state = _skip_reaction_if_open(client, session_id, state)
        sync = _json(client.get(f'/api/play/sessions/{session_id}/sync'))
        view = _json(client.get(f'/api/play/sessions/{session_id}/view?seatId={seat_a}&actorId={actor_ids[0]}'))
        assert sync['sceneFlowMode']
        assert 'tableResolutionTruth' in sync
        assert view['view']['seatId'] == seat_a
        if state['scene']['status'] != 'active':
            break

    assert state['turn'] >= 3
    assert state['scene']['status'] == 'resolved'
    assert state['scene']['progress'] >= state['scene']['clockTarget']
    assert (state.get('lastResolution') or {}).get('resolutionOutcome', {}).get('sceneStatus') == 'resolved'

    saved = _json(client.post(f'/api/play/sessions/{session_id}/save', json={'slotName': 'v247 loop end', 'note': 'End of simulated game loop'}))
    assert saved['sessionId'] != session_id
    slots = _json(client.get(f'/api/play/sessions/{saved["sessionId"]}/slots'))
    assert any(row.get('name') == 'v247 loop end' for row in slots)


def test_http_smoke_client_waits_for_preparation_and_uses_live_table_handoff():
    text = SMOKE_CLIENT.read_text(encoding='utf-8')
    assert "/preparation/tick" in text
    assert "{'forceComplete': True}" in text
    assert "startswith(f'/table?session={session_id}')" in text
