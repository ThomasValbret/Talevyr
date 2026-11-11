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
    db_path = tmp_path / 'jdr_demo_v112.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient):
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'AI MJ Console',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'vault_under_sapphire_way',
        'gmMode': 'ai_gm',
        'interactionMode': 'seat_whispers',
        'directorStack': {
            'runtimePolicy': {
                'allocationMode': 'auto_single_active',
                'allowAutoUnload': True,
                'warmRoles': ['npc_director', 'gm_presenter'],
            },
            'providers': {
                'gm_presenter': {'provider': 'ollama', 'model': 'qwen2.5:7b-instruct'},
                'npc_director': {'provider': 'ollama', 'model': 'qwen2.5:7b-instruct'},
            },
        },
        'provider': 'ollama',
        'model': 'qwen2.5:7b-instruct',
        'seed': 19,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_catalog_exposes_director_role_blueprint_and_runtime_options(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    data = catalog.json()
    assert any(row['role'] == 'gm_presenter' for row in data['directorRoles'])
    assert any(row['value'] == 'manual_pinned' for row in data['runtimeAllocationModes'])
    assert any(row['value'] == 'gm_only' for row in data['npcMediationModes'])


def test_gm_regie_bundle_exposes_runtime_controls_for_widget_ui(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['gmMode'] == 'ai_gm'
    assert data['facadeRole'] == 'gm_presenter'
    assert any(row['value'] == 'auto_single_active' for row in data['runtimeControls']['allocationModes'])
    assert any(row['value'] == 'quoted_if_allowed' for row in data['runtimeControls']['npcMediationModes'])
