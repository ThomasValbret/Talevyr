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
    db_path = tmp_path / 'jdr_demo_v155.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v155 proof',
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
        'seed': 155,
        'stagedLaunch': False,
        'language': 'fr',
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_view_and_sync_expose_table_exposition_frame(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    view = client.get(f'/api/play/sessions/{session_id}/view', params={'actorId': actor_id}).json()
    sync = client.get(f'/api/play/sessions/{session_id}/sync').json()

    exposition = view['view']['tableExposition']
    assert exposition['title']
    assert exposition['pressureText']
    assert exposition['invitationText']
    assert exposition['source'] in {'opening_scene_frame', 'scene_state', 'physical_world_exposition', 'social_world_exposition', 'proactive_world_beat'}
    assert sync['tableExposition']['title'] == exposition['title']


def test_physical_resolution_adds_world_exposition_history_line(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'Je fouille le bureau pour trouver la clef.',
        'actionId': 'search',
        'expressionClass': 'declared_intent',
    })
    assert action.status_code == 200, action.text
    payload = action.json()
    request = payload.get('request')
    if isinstance(request, dict):
        roll = client.post(f'/api/play/sessions/{session_id}/roll', json={
            'requestId': request['id'],
            'formula': request['formula'],
            'actorId': actor_id,
            'label': request['label'],
            'visibility': 'public',
            'forcedRolls': [17],
        })
        assert roll.status_code == 200, roll.text
        state = roll.json()['state']
    else:
        state = payload['state']
    history = state['history']
    world_rows = [row for row in history if str(row.get('source') or '') == 'physical_world_exposition']
    assert world_rows, 'expected a GM world exposition row after physical resolution'
    assert world_rows[-1]['speaker'] == 'MJ'
    assert 'scène' in str(world_rows[-1]['text']).lower() or 'scene' in str(world_rows[-1]['text']).lower()


def test_manifest_docs_and_player_portal_expose_table_narration_layer() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_table_narration_exposition_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    table_html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    assert 'tableNarrationExpositionGuide' in manifest
    assert 'table-facing scene frame' in guide
    assert 'Conséquence du monde' in table_js
    assert 'Cadre de scène' in table_html
