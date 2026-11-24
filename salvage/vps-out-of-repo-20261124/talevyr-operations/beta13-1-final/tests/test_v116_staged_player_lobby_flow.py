from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path):
    db_path = tmp_path / 'jdr_demo_v116.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_table_page_is_served(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/table')
    assert response.status_code == 200, response.text
    body = response.text
    assert 'Portail joueur' in body
    assert 'table-join-form' in body
    assert '/play-assets/table.js' in body


def test_staged_lobby_join_vote_bio_ready_and_launch(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Lobby Test',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'ai_gm',
        'interactionMode': 'shared_text',
        'provider': 'ollama',
        'model': 'qwen2.5:7b-instruct',
        'language': 'fr',
        'stagedLaunch': True,
        'managerCode': 'MGR123',
        'joinCode': 'JOIN42',
    })
    assert boot.status_code == 200, boot.text
    payload = boot.json()
    session_id = payload['sessionId']
    assert payload['state']['scene']['status'] == 'staged'
    assert payload['lobby']['phase'] == 'world_vote'

    lobby = client.get(f'/api/play/sessions/{session_id}/lobby')
    assert lobby.status_code == 200
    assert lobby.json()['lobby']['phase'] == 'world_vote'

    bad_join = client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Quentin',
        'password': 'WRONG',
        'actorId': payload['state']['actors']['humans'][0]['id'],
    })
    assert bad_join.status_code == 403

    join = client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Quentin',
        'password': 'JOIN42',
        'actorId': payload['state']['actors']['humans'][0]['id'],
        'bio': 'Archiviste fatigué, ancien syndicaliste, mémoire précise.',
    })
    assert join.status_code == 200, join.text
    joined = join.json()
    seat_id = joined['joinedSeatId']
    assert seat_id
    assert joined['lobby']['joinedSeats'] == 1

    vote = client.post(f'/api/play/sessions/{session_id}/lobby/vote', json={
        'seatId': seat_id,
        'category': 'world',
        'optionId': 'black_lodge_mythos',
    })
    assert vote.status_code == 200, vote.text
    assert vote.json()['lobby']['votes']['world'][seat_id] == 'black_lodge_mythos'

    bio = client.post(f'/api/play/sessions/{session_id}/lobby/bio', json={
        'seatId': seat_id,
        'bio': 'A des dettes, collectionne les coupures de presse, craint les ascenseurs.',
    })
    assert bio.status_code == 200
    assert bio.json()['lobby']['bioNotes'][seat_id].startswith('A des dettes')

    ready = client.post(f'/api/play/sessions/{session_id}/lobby/ready', json={
        'seatId': seat_id,
        'ready': True,
    })
    assert ready.status_code == 200
    assert ready.json()['lobby']['readySeats'] == 1

    advance = client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={
        'managerCode': 'MGR123',
        'phase': 'in_play',
    })
    assert advance.status_code == 200, advance.text
    assert advance.json()['lobby']['phase'] == 'in_play'

    session = client.get(f'/api/play/sessions/{session_id}')
    assert session.status_code == 200
    data = session.json()
    assert data['state']['scene']['status'] == 'active'
    assert data['state']['lobby']['phase'] == 'in_play'
    assert 'coupures de presse' in data['state']['actors']['humans'][0].get('biography', '')
