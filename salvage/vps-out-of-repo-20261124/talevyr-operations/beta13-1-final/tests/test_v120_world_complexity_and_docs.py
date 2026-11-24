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
    db_path = tmp_path / 'jdr_demo_v120.sqlite3'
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


def test_world_complexity_levels_change_output_density(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    minimal = client.post('/api/play/world-studio/generate', json={'adminToken': token, 'payload': {'title': 'Thin World', 'genre': 'fantasy', 'complexityLevel': 'minimal', 'seed': 2}})
    extended = client.post('/api/play/world-studio/generate', json={'adminToken': token, 'payload': {'title': 'Dense World', 'genre': 'fantasy', 'complexityLevel': 'extended', 'seed': 2}})
    assert minimal.status_code == 200, minimal.text
    assert extended.status_code == 200, extended.text
    mini_preview = minimal.json()['generated']['preview']
    ext_preview = extended.json()['generated']['preview']
    assert mini_preview['complexityLevel'] == 'minimal'
    assert ext_preview['complexityLevel'] == 'extended'
    assert len(mini_preview['regions']) < len(ext_preview['regions'])
    assert len(mini_preview['worldTimeline']) < len(ext_preview['worldTimeline'])
    assert len(mini_preview['worldClockworks']) < len(ext_preview['worldClockworks'])


def test_campaign_complexity_inherits_and_expands_outputs(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={'adminToken': token, 'payload': {'title': 'Mercury Expanse', 'genre': 'transhuman_scifi', 'complexityLevel': 'major', 'seed': 7}}).json()['generated']
    campaign = client.post('/api/play/campaign-studio/generate', json={'adminToken': token, 'payload': {'title': 'Ghost Relay', 'skeletonType': 'investigation', 'seed': 9}, 'customWorld': world['record']})
    assert campaign.status_code == 200, campaign.text
    preview = campaign.json()['generated']['preview']
    assert preview['complexityLevel'] == 'major'
    assert len(preview['narrativeBeats']) >= 5
    assert preview['revealSchedule']
    assert preview['pressureForecast']


def test_memory_connector_manifest_includes_type_counts_and_docs(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = client.get('/api/play/memory/connectors')
    assert bundle.status_code == 200, bundle.text
    data = bundle.json()
    assert data['connectorCount'] == 9
    assert data['connectorTypeCounts']['http_read'] == 1
    assert data['connectorTypeCounts']['python_context'] == 1
    roadbook = ROOT / data['roadbook']['memoryConnectorRoadbook']
    logic = ROOT / data['roadbook']['worldScenarioLogicGuide']
    assert roadbook.exists()
    assert logic.exists()
    assert 'Connector count' in roadbook.read_text()
    assert 'world and scenario generation pipeline' in logic.read_text().lower()
