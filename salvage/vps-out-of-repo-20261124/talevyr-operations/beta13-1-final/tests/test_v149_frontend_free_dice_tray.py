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
    db_path = tmp_path / 'jdr_demo_v149.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v149 proof',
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
        'seed': 149,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_frontend_forced_rolls_become_public_reference_when_request_is_resolved(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    request = client.post(f'/api/play/sessions/{session_id}/roll-request', json={
        'actorId': actor_id,
        'formula': '1d20+2',
        'label': 'climb',
        'visibility': 'public',
        'requestedBy': 'gm',
        'reason': 'wet stones',
        'difficulty': 'hard',
        'stat': 'agility',
        'skill': 'athletics',
    })
    assert request.status_code == 200, request.text
    request_id = request.json()['request']['id']

    roll = client.post(f'/api/play/sessions/{session_id}/roll', json={
        'requestId': request_id,
        'formula': '1d20+2',
        'actorId': actor_id,
        'label': 'climb',
        'visibility': 'public',
        'shareToHistory': True,
        'forcedRolls': [17],
    })
    assert roll.status_code == 200, roll.text
    state = roll.json()['state']
    assert state['diceTray']['lastRoll']['rolls'] == [17]
    assert state['diceTray']['lastRoll']['total'] == 19
    assert state['lastResolution']['frontendManaged'] is True


def test_table_portal_exposes_frontend_free_dice_tray_controls() -> None:
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'Dés libres de table' in html
    assert 'id="table-free-roll-buttons"' in html
    assert 'id="table-free-roll-tray"' in html
    assert 'function throwFreeRoll(formula, options = {})' in js
    assert 'forcedRolls: Array.isArray(candidate.rolls) ? candidate.rolls : []' in js
    assert 'Utiliser le dernier jet libre' in js


def test_manifest_and_docs_expose_frontend_free_dice_tray_guide() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_frontend_free_dice_tray_guide.md').read_text(encoding='utf-8')
    assert 'frontendFreeDiceTrayGuide' in manifest
    assert 'players can toss public dice freely in the frontend' in guide
    assert 'does **not** count mechanically by default' in guide
