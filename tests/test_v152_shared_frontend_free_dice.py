from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v152.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v152 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': 152,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_shared_frontend_free_rolls_appear_in_table_sync(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    join = client.post(f'/api/play/sessions/{session_id}/join-seat', json={
        'seatId': 'quentin',
        'displayName': 'Quentin',
        'actorId': actor_id,
        'role': 'player',
    })
    assert join.status_code == 200, join.text

    shared = client.post(f'/api/play/sessions/{session_id}/table/free-roll-share', json={
        'seatId': 'quentin',
        'actorId': actor_id,
        'formula': '1d20',
        'label': 'free toss',
        'reason': 'table fun',
        'rolls': [13],
        'total': 13,
        'count': 1,
        'sides': 20,
        'modifier': 0,
        'natural': 13,
        'source': 'frontend_free_roll',
    })
    assert shared.status_code == 200, shared.text
    payload = shared.json()
    assert payload['sharedFreeRoll']['rolls'] == [13]
    assert payload['sharedFreeRoll']['sharedVisualOnly'] is True

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    assert sync.status_code == 200, sync.text
    recent = sync.json()['recentFreeRolls']
    assert recent
    assert recent[-1]['displayName'] == 'Quentin'
    assert recent[-1]['formula'] == '1d20'
    assert recent[-1]['total'] == 13


def test_table_portal_exposes_shared_free_roll_surface() -> None:
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'id="table-shared-free-rolls"' in html
    assert 'function renderSharedFreeRolls()' in js
    assert '/table/free-roll-share' in js
    assert 'Jet libre visible' in js


def test_manifest_and_docs_expose_shared_free_dice_guide() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_shared_frontend_free_dice_guide.md').read_text(encoding='utf-8')
    assert 'sharedFrontendFreeDiceGuide' in manifest
    assert 'shared across connected table clients' in guide
    assert 'does **not** become mechanically valid by itself' in guide
