from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

os.environ['DB_PATH'] = '/tmp/langsuite_player_view_privacy.db'
Path(os.environ['DB_PATH']).unlink(missing_ok=True)

from main import app


def test_player_view_redacts_host_codes_and_other_character_secrets() -> None:
    client = TestClient(app)
    created = client.post('/api/play/bootstrap', json={
        'campaignName': 'Player view privacy regression',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': True,
        'provider': 'local_smoke',
        'model': '',
        'stagedLaunch': True,
        'managerCode': 'host-private-code',
        'joinCode': 'player-join-code',
    })
    assert created.status_code == 200, created.text
    payload = created.json()
    session_id = payload['sessionId']
    actors = payload['state']['actors']['humans']
    actors[0]['privateObjective'] = 'objective-visible-only-to-first-player'
    actors[1]['privateObjective'] = 'objective-that-must-not-leak'

    import branch_demo.engine as engine

    engine._sessions_api().update_session_workspace_state(session_id, json.dumps(payload['state']))
    joined = client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Alice',
        'password': 'player-join-code',
        'actorId': actors[0]['id'],
    })
    assert joined.status_code == 200, joined.text
    seat_id = joined.json()['joinedSeatId']

    view = client.get(f'/api/play/sessions/{session_id}/view', params={'actorId': actors[0]['id'], 'seatId': seat_id})
    assert view.status_code == 200, view.text
    body = view.json()
    serialized = json.dumps(body)
    assert body['view']['private']['privateObjective'] == 'objective-visible-only-to-first-player'
    assert 'objective-that-must-not-leak' not in serialized
    assert 'host-private-code' not in serialized
    assert 'player-join-code' not in serialized

    wrong_claim = client.get(f'/api/play/sessions/{session_id}/view', params={'actorId': actors[1]['id'], 'seatId': seat_id})
    assert wrong_claim.status_code == 200, wrong_claim.text
    assert wrong_claim.json()['view']['actorId'] == ''
    assert wrong_claim.json()['view']['private'] == {}
