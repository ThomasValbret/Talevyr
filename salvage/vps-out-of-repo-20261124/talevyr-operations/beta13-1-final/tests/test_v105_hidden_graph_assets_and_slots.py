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
    db_path = tmp_path / 'jdr_demo_v105.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app), main


def test_hidden_graph_and_asset_library_are_persisted_in_project_payload(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Graph Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'customWorld': {
            'title': 'Ash Basin',
            'description': 'Custom world for graph persistence.',
            'game': {
                'summary': 'Dry basin of bells.',
                'startingLocations': ['Ash Causeway'],
                'hooks': ['A bell rings under the dust.'],
                'sceneTags': ['ash', 'basin'],
            },
        },
        'customPromptBundle': {
            'name': 'Proof bundle',
            'gmDirectives': 'Stay procedural.',
            'sceneStats': {'clockTarget': 5},
        },
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': '',
    })
    assert response.status_code == 200, response.text
    payload = response.json()
    state = payload['state']
    assert state['hiddenEngineGraph']['nodes']
    assert state['assetLibrary']['worlds']
    assert state['assetLibrary']['promptBundles']

    project_response = client.get(f"/api/projects/{payload['projectId']}")
    assert project_response.status_code == 200
    project_payload = json.loads(project_response.json()['data'])
    assert project_payload['branchDemo']['type'] == 'tabletop_rpg_demo_v3'
    assert project_payload['branchDemo']['hiddenEngineGraph']['nodes']
    assert project_payload['branchDemo']['assetLibrary']['worlds'][0]['title'] == 'Ash Basin'

    debug = client.get(f"/api/play/sessions/{payload['sessionId']}/debug")
    assert debug.status_code == 200
    debug_data = debug.json()
    assert debug_data['hiddenEngineGraph']['edges']
    assert debug_data['editorDebugBundle']['artifactType'] == 'hidden_play_graph'

    assets = client.get(f"/api/play/sessions/{payload['sessionId']}/assets")
    assert assets.status_code == 200
    asset_data = assets.json()
    assert asset_data['assetLibrary']['promptBundles'][0]['name'] == 'Proof bundle'


def test_slots_can_be_listed_and_loaded(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    bootstrap = client.post('/api/play/bootstrap', json={
        'campaignName': 'Slots Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': 11,
    })
    assert bootstrap.status_code == 200
    session_a = bootstrap.json()['sessionId']

    save = client.post(f'/api/play/sessions/{session_a}/save', json={'slotName': 'checkpoint-a', 'note': 'Before trouble'})
    assert save.status_code == 200
    session_b = save.json()['sessionId']
    actor_id = save.json()['state']['actors']['humans'][0]['id']

    turn = client.post(f'/api/play/sessions/{session_b}/action', json={
        'actorId': actor_id,
        'text': 'I search the tower for the mechanism.',
        'roll': {'formula': '1d20+1', 'label': 'search'},
    })
    assert turn.status_code == 200
    assert turn.json()['state']['turn'] == 1

    slots = client.get(f'/api/play/sessions/{session_b}/slots')
    assert slots.status_code == 200
    rows = slots.json()
    assert {row['name'] for row in rows} >= {'autosave', 'checkpoint-a'}

    loaded = client.post(f'/api/play/sessions/{session_b}/load-slot', json={'slotName': 'autosave'})
    assert loaded.status_code == 200
    assert loaded.json()['sessionId'] == session_a
    assert loaded.json()['state']['turn'] == 0


def test_item_use_consumes_inventory_and_can_clear_harm(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    bootstrap = client.post('/api/play/bootstrap', json={
        'campaignName': 'Inventory Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': False,
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': 17,
    })
    assert bootstrap.status_code == 200
    session_id = bootstrap.json()['sessionId']
    actor_id = bootstrap.json()['state']['actors']['humans'][0]['id']

    fail_turn = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'I attack the relic light head-on.',
        'roll': {'formula': '1d20-100', 'label': 'attack'},
    })
    assert fail_turn.status_code == 200
    harmed_state = fail_turn.json()['state']
    actor_after_fail = harmed_state['actors']['humans'][0]
    assert actor_after_fail['harm'] >= 1

    bandage_turn = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'I use bandage to steady myself and keep moving.',
    })
    assert bandage_turn.status_code == 200
    healed_state = bandage_turn.json()['state']
    actor_after_bandage = healed_state['actors']['humans'][0]
    assert healed_state['lastResolution']['itemEffect']['item'] == 'bandage'
    assert healed_state['lastResolution']['itemEffect']['healDelta'] == 1
    assert actor_after_bandage['harm'] == max(0, actor_after_fail['harm'] - 1)
    assert 'bandage' not in actor_after_bandage['inventory']
