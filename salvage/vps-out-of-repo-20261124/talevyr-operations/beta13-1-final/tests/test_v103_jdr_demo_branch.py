from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path) -> tuple[TestClient, object]:
    db_path = tmp_path / 'jdr_demo.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app), main


def test_play_catalog_exposes_bounded_content_and_local_first_provider_options(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.get('/api/play/catalog')
    assert response.status_code == 200
    data = response.json()
    assert {item['id'] for item in data['worlds']} >= {'emberfall_low_fantasy', 'noir_mirage_city'}
    assert {item['id'] for item in data['rulesets']} >= {'d20_light', 'edge_2d6'}
    assert {item['id'] for item in data['casts']} >= {'frontier_company', 'noir_crew'}
    assert {item['id'] for item in data['scenarios']} >= {'watchtower_relic', 'debt_ledger'}
    provider_values = [item['value'] for item in data['providers']]
    assert provider_values[:3] == ['ollama', 'lm_studio', 'llama_cpp']


def test_play_bootstrap_reuses_project_session_substrate_and_module_branch_seam(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'humanPlayers': 2,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': '',
    })
    assert response.status_code == 200
    data = response.json()
    assert data['projectId']
    assert data['sessionId']
    state = data['state']
    assert state['config']['humanPlayers'] == 2
    assert state['config']['aiPlayers'] == 1
    assert state['content']['world']['id'] == 'emberfall_low_fantasy'
    assert state['scene']['status'] == 'active'
    runtime = state['runtimeSettings']
    module_ids = runtime['loadedModuleIds']
    assert module_ids == [
        'module_emberfall_world',
        'module_d20_light_rules',
        'module_frontier_company_cast',
        'module_watchtower_scenario',
    ]
    assert all(entry['lineage'] == 'branch_overlay' for entry in runtime['moduleLibrary'])

    project_response = client.get(f"/api/projects/{data['projectId']}")
    assert project_response.status_code == 200
    payload = json.loads(project_response.json()['data'])
    assert payload['branchDemo']['type'] in {'tabletop_rpg_demo_v1', 'tabletop_rpg_demo_v2', 'tabletop_rpg_demo_v3'}
    assert payload['runtimeSettings']['loadedModuleIds'] == module_ids
    assert payload['projectMode'] == 'langgraph'
    assert payload['workspaceMeta']['playUi'] == 'retro_tabletop_shell'


def test_play_turn_executes_real_dice_resolution_and_resume(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    bootstrap = client.post('/api/play/bootstrap', json={
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': '',
        'seed': 42,
    })
    assert bootstrap.status_code == 200
    session_id = bootstrap.json()['sessionId']
    actor_id = bootstrap.json()['state']['actors']['humans'][0]['id']

    turn = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'I search the stairwell for hidden mechanisms.',
        'roll': {'formula': '1d20+1', 'label': 'search'},
    })
    assert turn.status_code == 200
    state = turn.json()['state']
    assert state['turn'] == 1
    assert state['lastResolution']['actionKind'] == 'search'
    assert state['lastResolution']['roll']['formula'] == '1d20+1'
    assert state['lastResolution']['roll']['band'] in {'success', 'mixed', 'failure', 'critical', 'mishap'}
    assert any(entry['type'] == 'roll' for entry in state['history'])
    assert any(entry['type'] == 'gm' for entry in state['history'])
    assert any(entry['type'] == 'ai' for entry in state['history'])

    resumed = client.get(f'/api/play/sessions/{session_id}')
    assert resumed.status_code == 200
    resumed_state = resumed.json()['state']
    assert resumed_state['turn'] == 1
    assert resumed_state['lastResolution']['roll']['formula'] == '1d20+1'

    listing = client.get('/api/play/sessions')
    assert listing.status_code == 200
    rows = listing.json()
    assert any(row['sessionId'] == session_id for row in rows)


def test_play_route_serves_player_facing_shell_instead_of_editor_index(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.get('/play')
    assert response.status_code == 200
    text = response.text
    assert 'Tabletop / JDR demo branch' in text
    assert 'hidden-engine play mode' in text
    assert 'Start playable slice' in text
    assert 'Campaign studio' in text
