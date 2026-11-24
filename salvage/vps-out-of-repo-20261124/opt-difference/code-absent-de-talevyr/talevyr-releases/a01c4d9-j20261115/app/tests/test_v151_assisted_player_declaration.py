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
    db_path = tmp_path / 'jdr_demo_v151.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v151 proof',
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
        'seed': 151,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_action_endpoint_accepts_explicit_table_talk_expression_class(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'On attend encore une minute.',
        'expressionClass': 'table_talk',
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['lastResolution']['expressionClass'] == 'table_talk'
    assert state['lastResolution']['playerIntent']['expressionClassSource'] == 'explicit'
    assert state['history'][-1]['details']['messageClass'] == 'table_talk'


def test_table_portal_exposes_optional_assisted_declaration_controls() -> None:
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'Optional declaration aid' in html
    assert 'table-assisted-declaration-enabled' in html
    assert 'table-expression-class' in html
    assert 'table-addressed-actor' in html
    assert 'table-mechanical-target' in html
    assert "window.localStorage.getItem('table_assisted_declaration') === '1'" in js
    assert 'inferDeclarationExpressionClass' in js
    assert 'Use assisted declaration for this seat' in html


def test_manifest_and_docs_expose_assisted_player_declaration_guide() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_assisted_player_declaration_guide.md').read_text(encoding='utf-8')
    assert 'assistedPlayerDeclarationGuide' in manifest
    assert 'optional' in guide
    assert 'local LLMs' in guide
