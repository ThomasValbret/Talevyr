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
    db_path = tmp_path / 'jdr_demo_v121.sqlite3'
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


def test_world_preview_exposes_critique_state_vectors_and_documents(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    response = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {
            'title': 'Signal Marsh',
            'genre': 'mythos_horror',
            'complexityLevel': 'major',
            'seed': 33,
        },
    })
    assert response.status_code == 200, response.text
    preview = response.json()['generated']['preview']
    assert preview['worldCritique']['strengths']
    assert preview['worldCritique']['contradictionRisks']
    assert preview['worldStateVectors']
    assert preview['documentBundle']['contradictionSheet']
    assert preview['documentBundle']['gmEscalationSheet']
    assert preview['documentBundle']['tableSituation']


def test_campaign_preview_exposes_critique_state_vectors_and_documents(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Ash Meridian', 'genre': 'transhuman_scifi', 'complexityLevel': 'extended', 'seed': 5},
    }).json()['generated']['record']
    response = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Relay Fall', 'skeletonType': 'investigation', 'complexityLevel': 'extended', 'seed': 6},
        'customWorld': world,
    })
    assert response.status_code == 200, response.text
    preview = response.json()['generated']['preview']
    assert preview['campaignCritique']['strengths']
    assert preview['campaignCritique']['rescueMoves']
    assert preview['campaignStateVectors']
    assert preview['documentBundle']['contradictionSheet']
    assert preview['documentBundle']['gmRescueSheet']
    assert preview['documentBundle']['tableSituation']


def test_bootstrap_prepared_scenario_keeps_world_and_campaign_review_layers(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Black Signal', 'genre': 'grim_scifi', 'complexityLevel': 'major', 'seed': 11},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Choir of Static', 'skeletonType': 'heist', 'complexityLevel': 'major', 'seed': 12},
        'customWorld': world,
    }).json()['generated']['record']
    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Review Layers',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'customWorld': world,
        'customScenario': scenario,
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'gmMode': 'ai_gm',
        'language': 'en',
        'provider': 'ollama',
    })
    assert boot.status_code == 200, boot.text
    prepared = boot.json()['state']['preparedScenario']
    assert prepared['worldCritique']['confidence']
    assert prepared['campaignCritique']['confidence']
    assert prepared['worldStateVectors']
    assert prepared['campaignStateVectors']
    assert prepared['worldDocuments']['contradictionSheet']
    assert prepared['campaignDocuments']['gmRescueSheet']


def test_docs_cover_critique_lane_and_memory_bridge(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = client.get('/api/play/memory/connectors')
    assert bundle.status_code == 200, bundle.text
    guide = (ROOT / 'docs' / 'jdr_world_and_scenario_generation_guide.md').read_text().lower()
    roadbook = (ROOT / 'docs' / 'jdr_memory_connector_roadbook.md').read_text().lower()
    assert 'world critique lane' in guide
    assert 'campaign critique lane' in guide
    assert 'current total: **9 connectors**'.lower() in roadbook
    assert 'world contradiction sheet' in roadbook
