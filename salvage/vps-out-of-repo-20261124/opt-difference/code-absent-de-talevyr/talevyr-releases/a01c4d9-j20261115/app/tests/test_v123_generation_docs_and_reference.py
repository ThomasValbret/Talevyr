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
    db_path = tmp_path / 'jdr_demo_v123.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_generation_docs_manifest_lists_mechanisms_and_doc_paths(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['mechanismCount'] >= 30
    assert data['mechanismCountsByLayer']['world'] >= 10
    assert data['mechanismCountsByLayer']['campaign'] >= 10
    assert data['mechanismCountsByLayer']['runtime'] >= 1
    assert 'docs/jdr_generation_mechanism_reference.md' == data['documents']['generationMechanismReference']
    assert 'branch_demo.world_studio.generate_world_frame' in data['extractionSeams']
    assert data['memoryBridge']['connectorCount'] == 9


def test_memory_connector_manifest_points_to_new_docs(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/memory/connectors')
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['roadbook']['generationMechanismReference'] == 'docs/jdr_generation_mechanism_reference.md'
    assert data['roadbook']['generatorExtractionRoadmap'] == 'docs/jdr_generator_extraction_roadmap.md'
    for rel in data['roadbook'].values():
        assert (ROOT / rel).exists(), rel


def test_docs_describe_key_world_and_scenario_mechanisms_in_natural_language(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    guide = (ROOT / 'docs' / 'jdr_world_and_scenario_generation_guide.md').read_text().lower()
    ref = (ROOT / 'docs' / 'jdr_generation_mechanism_reference.md').read_text().lower()
    roadmap = (ROOT / 'docs' / 'jdr_generator_extraction_roadmap.md').read_text().lower()
    assert 'meeting affordances' in guide
    assert 'lead web' in guide
    assert 'player discovery model' in guide
    assert 'story engines' in guide
    assert 'world critique lane' in guide
    assert 'campaign critique lane' in guide
    assert 'what it means in play' in ref
    assert 'what it does in the code' in ref
    assert 'why it exists' in ref
    assert 'extract' in roadmap
    assert 'world_studio.generate_world_frame' in roadmap


def test_generation_guide_page_is_served(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/generation-guide')
    assert response.status_code == 200, response.text
    assert 'JDR generation guide' in response.text
