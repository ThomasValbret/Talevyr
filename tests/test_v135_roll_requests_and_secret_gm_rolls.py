from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path) -> tuple[TestClient, object]:
    db_path = tmp_path / 'jdr_demo_v135.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app), main


def _bootstrap(client: TestClient):
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Roll Request Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': 31,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_roll_request_is_visible_in_private_view_and_resolves_publicly(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    created = client.post(f'/api/play/sessions/{session_id}/roll-request', json={
        'actorId': actor_id,
        'formula': '1d20+2',
        'label': 'climb',
        'visibility': 'public',
        'requestedBy': 'gm',
        'reason': 'slippery ledge',
        'difficulty': '14',
        'stat': 'agility',
        'skill': 'athletics',
    })
    assert created.status_code == 200, created.text
    request_id = created.json()['request']['id']

    view = client.get(f'/api/play/sessions/{session_id}/view', params={'actorId': actor_id})
    assert view.status_code == 200
    pending = view.json()['view']['pendingRollRequests']
    assert len(pending) == 1
    assert pending[0]['id'] == request_id
    assert pending[0]['formula'] == '1d20+2'

    resolved = client.post(f'/api/play/sessions/{session_id}/roll', json={'requestId': request_id})
    assert resolved.status_code == 200, resolved.text
    state = resolved.json()['state']
    assert state['diceTray']['lastRoll']['formula'] == '1d20+2'
    assert state['lastResolution']['requestId'] == request_id
    assert state['lastResolution']['visibility'] == 'public'
    assert not state['rollArbitration']['pendingRequests']


def test_secret_gm_roll_stays_out_of_public_tray_and_is_only_in_regie(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']

    created = client.post(f'/api/play/sessions/{session_id}/roll-request', json={
        'actorId': '',
        'formula': '1d100',
        'label': 'awareness',
        'visibility': 'secret_gm',
        'requestedBy': 'gm',
        'reason': 'hidden antagonist check',
    })
    assert created.status_code == 200, created.text
    request_id = created.json()['request']['id']

    resolved = client.post(f'/api/play/sessions/{session_id}/roll', json={'requestId': request_id})
    assert resolved.status_code == 200, resolved.text
    state = resolved.json()['state']
    assert state['lastResolution']['type'] == 'secret_table_roll'
    assert state['lastResolution']['trayEntry'] is None
    assert state['diceTray']['lastRoll'] is None

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200
    secret_history = regie.json()['regie']['rollArbitration']['secretHistory']
    assert len(secret_history) == 1
    assert secret_history[0]['requestId'] == request_id
    assert secret_history[0]['visibility'] == 'secret_gm'


def test_play_shell_exposes_roll_request_controls(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.get('/play')
    assert response.status_code == 200
    text = response.text
    assert 'id="request-roll"' in text
    assert 'id="dice-visibility"' in text
    assert 'id="pending-roll-requests"' in text
