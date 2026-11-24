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
    db_path = tmp_path / 'jdr_demo_v104.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app), main


def test_catalog_exposes_prompt_profiles(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.get('/api/play/catalog')
    assert response.status_code == 200
    data = response.json()
    assert {item['id'] for item in data['promptProfiles']} >= {'structured_ai_gm', 'grim_clockwork'}


def test_bootstrap_accepts_campaign_prep_assets_and_builds_prompt_dossier(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Ashes Under Glass',
        'saveSlotName': 'slot-alpha',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'promptProfileId': 'structured_ai_gm',
        'customWorld': {
            'title': 'Glass March',
            'description': 'Custom test world.',
            'game': {
                'summary': 'Bleak borderland.',
                'startingLocations': ['Glass Causeway'],
                'hooks': ['A bell tolls underground.'],
                'sceneTags': ['glass', 'march'],
            },
        },
        'customPromptBundle': {
            'gmDirectives': 'Keep the mystery procedural.',
            'npcDirectives': 'NPCs conceal fear with routine.',
            'sceneStats': {'clockTarget': 6},
        },
        'prepNotes': 'No comic relief.',
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': '',
    })
    assert response.status_code == 200, response.text
    data = response.json()
    state = data['state']
    assert state['meta']['campaignName'] == 'Ashes Under Glass'
    assert state['meta']['currentSaveSlot'] == 'slot-alpha'
    assert state['content']['world']['title'] == 'Glass March'
    assert state['scene']['clockTarget'] == 6
    assert 'gmMasterPrompt' in state['promptDossier']
    assert state['promptDossier']['npcPrompts']
    assert state['hiddenEnginePlan']['backendAuthoritativeSystems']

    project_response = client.get(f"/api/projects/{data['projectId']}")
    assert project_response.status_code == 200
    payload = json.loads(project_response.json()['data'])
    assert payload['branchDemo']['campaignName'] == 'Ashes Under Glass'
    assert payload['branchDemo']['selectedContent']['promptProfileId'] == 'structured_ai_gm'


def test_save_slots_and_debug_endpoint_work(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    bootstrap = client.post('/api/play/bootstrap', json={
        'campaignName': 'Noir Test',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'noir_mirage_city',
        'rulesetId': 'edge_2d6',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'promptProfileId': 'grim_clockwork',
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': '',
        'seed': 7,
    })
    assert bootstrap.status_code == 200
    session_id = bootstrap.json()['sessionId']
    actor_id = bootstrap.json()['state']['actors']['humans'][0]['id']

    turn = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'I search the office for the missing ledger.',
        'roll': {'formula': '2d6+1', 'label': 'search'},
    })
    assert turn.status_code == 200
    state = turn.json()['state']
    assert state['scene']['turnOrder']
    assert 'totalProgressDelta' in state['lastResolution']

    save = client.post(f'/api/play/sessions/{session_id}/save', json={'slotName': 'checkpoint-1', 'note': 'After first search'})
    assert save.status_code == 200
    saved_state = save.json()['state']
    assert saved_state['meta']['currentSaveSlot'] == 'checkpoint-1'
    assert saved_state['sessionId'] != session_id

    debug = client.get(f"/api/play/sessions/{saved_state['sessionId']}/debug")
    assert debug.status_code == 200
    debug_data = debug.json()
    assert debug_data['hiddenEnginePlan']['layers']
    assert 'gmMasterPrompt' in debug_data['promptDossierPreview']

    listing = client.get('/api/play/sessions')
    assert listing.status_code == 200
    rows = listing.json()
    assert any(row['saveSlotName'] == 'checkpoint-1' for row in rows)
