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
    db_path = tmp_path / 'jdr_demo_v122.sqlite3'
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


def test_world_preview_exposes_meeting_affordances_and_assembly_docs(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    response = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {
            'title': 'Waystation of Knives',
            'genre': 'grim_scifi',
            'complexityLevel': 'major',
            'seed': 42,
        },
    })
    assert response.status_code == 200, response.text
    preview = response.json()['generated']['preview']
    assert len(preview['meetingAffordances']) >= 3
    assert preview['documentBundle']['assemblyAtlas']


def test_campaign_preview_exposes_entry_frames_lead_web_and_lane_matrix(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Grey Basin', 'genre': 'mythos_horror', 'complexityLevel': 'extended', 'seed': 5},
    }).json()['generated']['record']
    response = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Whisper Ledger', 'skeletonType': 'investigation', 'complexityLevel': 'extended', 'seed': 9},
        'customWorld': world,
    })
    assert response.status_code == 200, response.text
    preview = response.json()['generated']['preview']
    assert len(preview['entryFrames']) >= 2
    assert len(preview['leadWeb']) >= 3
    assert len(preview['laneMatrix']) >= 3
    assert preview['playerDiscoveryModel']['defaultMode']
    assert preview['documentBundle']['playerStartSheet']
    assert preview['documentBundle']['gmEntrySheet']


def test_bootstrap_prepared_scenario_keeps_entry_and_multi_path_layers(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Border Noon', 'genre': 'fantasy', 'complexityLevel': 'major', 'seed': 12},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Cask of Ashes', 'skeletonType': 'frontier_expedition', 'complexityLevel': 'major', 'seed': 13},
        'customWorld': world,
    }).json()['generated']['record']
    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Entry Web',
        'humanPlayers': 2,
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
    assert prepared['selectedEntryFrame']['playerFacingFrame']
    assert len(prepared['entryFrames']) >= 2
    assert len(prepared['leadWeb']) >= 3
    assert len(prepared['laneMatrix']) >= 3
    assert prepared['playerDiscoveryModel']['tableDiscoveryRule']
    assert 'Lead lanes:' in prepared['summary']


def test_docs_cover_entry_frames_and_multi_path_logic(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = client.get('/api/play/memory/connectors')
    assert bundle.status_code == 200, bundle.text
    guide = (ROOT / 'docs' / 'jdr_world_and_scenario_generation_guide.md').read_text().lower()
    roadbook = (ROOT / 'docs' / 'jdr_memory_connector_roadbook.md').read_text().lower()
    assert 'stranger-first campaign entry logic' in guide
    assert 'multi-lane scenario logic instead of a corridor' in guide
    assert 'meeting affordances' in roadbook
    assert 'lead webs' in roadbook or 'lead web' in roadbook
