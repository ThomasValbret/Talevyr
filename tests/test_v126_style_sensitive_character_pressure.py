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
    db_path = tmp_path / 'jdr_demo_v126.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _admin_token(client: TestClient) -> str:
    client.post('/api/play/admin/configure', json={'password': 'worldpass'})
    login = client.post('/api/play/admin/login', json={'password': 'worldpass'})
    assert login.status_code == 200, login.text
    return login.json()['token']


def test_table_style_profile_distinguishes_heroic_adventure_from_mythic_horror(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)

    fantasy_world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Golden Marches', 'genre': 'fantasy', 'complexityLevel': 'major', 'seed': 71},
    }).json()['generated']['record']
    mythos_world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Low Glass', 'genre': 'mythos_horror', 'complexityLevel': 'major', 'seed': 72},
    }).json()['generated']['record']

    heroic = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': fantasy_world,
        'payload': {'title': 'Road of Bells', 'skeletonType': 'frontier_expedition', 'complexityLevel': 'major', 'seed': 73},
    })
    horror = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': mythos_world,
        'payload': {'title': 'Salt Archive', 'skeletonType': 'occult_descent', 'complexityLevel': 'major', 'seed': 74},
    })
    assert heroic.status_code == 200, heroic.text
    assert horror.status_code == 200, horror.text

    heroic_preview = heroic.json()['generated']['preview']
    horror_preview = horror.json()['generated']['preview']

    assert heroic_preview['tableStyleProfile']['mode'] in {'heroic_adventure', 'mission_ensemble'}
    assert horror_preview['tableStyleProfile']['mode'] == 'mythic_horror'
    assert heroic_preview['playerCharacterFrame']['defaultPrivateBriefingMode'] in {'light', 'standard'}
    assert horror_preview['playerCharacterFrame']['defaultPrivateBriefingMode'] == 'dense'
    assert heroic_preview['playerCharacterFrame']['defaultRelationshipDramaMode'] in {'light', 'standard'}
    assert horror_preview['playerCharacterFrame']['defaultRelationshipDramaMode'] == 'loaded'


def test_explicit_overrides_can_reject_style_recommendation(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Drowned Choir', 'genre': 'mythos_horror', 'complexityLevel': 'major', 'seed': 75},
    }).json()['generated']['record']

    response = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'Open Lanterns',
            'skeletonType': 'investigation',
            'complexityLevel': 'major',
            'seed': 76,
            'characterProvisionMode': 'player_selected',
            'characterAuthorshipMode': 'player_authored_only',
            'secretObjectiveMode': 'none',
            'secretRevealMode': 'none',
            'privateBriefingMode': 'light',
            'relationshipDramaMode': 'light',
        },
    })
    assert response.status_code == 200, response.text
    preview = response.json()['generated']['preview']
    assert preview['tableStyleProfile']['mode'] == 'mythic_horror'
    frame = preview['playerCharacterFrame']
    assert frame['defaultProvisionMode'] == 'player_selected'
    assert frame['defaultAuthorshipMode'] == 'player_authored_only'
    assert frame['defaultSecretRevealMode'] == 'none'
    assert frame['defaultPrivateBriefingMode'] == 'light'
    assert frame['defaultRelationshipDramaMode'] == 'light'


def test_memory_and_runtime_keep_table_style_profile_visible(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Velvet Relay', 'genre': 'urban_gothic', 'complexityLevel': 'major', 'seed': 77},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {'title': 'The Third Guest', 'skeletonType': 'court_intrigue', 'complexityLevel': 'major', 'seed': 78},
    }).json()['generated']['record']

    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Style Memory Test',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'customWorld': world,
        'customScenario': scenario,
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'gmMode': 'ai_gm',
        'language': 'en',
        'provider': 'ollama',
        'model': '',
    })
    assert boot.status_code == 200, boot.text
    state = boot.json()['state']
    assert state['characterControl']['tableStyleMode'] == 'intrigue_web'
    assert state['preparedScenario']['tableStyleProfile']['mode'] == 'intrigue_web'

    memory = client.post(f"/api/play/sessions/{state['sessionId']}/memory/search", json={
        'query': 'style profile intrigue',
        'collectionKeys': ['campaign_frame'],
        'topK': 5,
    })
    assert memory.status_code == 200, memory.text
    items = memory.json()['search']['items']
    assert items
    assert any('Table style profile' in str(item.get('body') or '') for item in items)
