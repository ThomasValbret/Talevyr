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
    db_path = tmp_path / 'jdr_demo_v113.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient):
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Structured Prep',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'vault_under_sapphire_way',
        'gmMode': 'ai_gm',
        'interactionMode': 'shared_text',
        'provider': 'ollama',
        'model': 'qwen2.5:7b-instruct',
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_play_shell_exposes_structured_authoring_widgets(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    body = play.text
    assert 'id="structured-authoring-grid"' in body
    assert 'id="apply-world-builder"' in body
    assert 'id="apply-rules-builder"' in body
    assert 'id="apply-cast-builder"' in body
    assert 'id="apply-scenario-builder"' in body
    assert 'id="character-roster-summary"' in body
    assert 'id="runtime-telemetry-legend"' in body
    assert 'Advanced JSON authoring' in body


def test_catalog_and_regie_expose_runtime_hints(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    roles = catalog.json()['directorRoles']
    gm_presenter = next(row for row in roles if row['role'] == 'gm_presenter')
    assert gm_presenter['runtimeHints']['costTier'] in {'medium', 'high'}
    assert gm_presenter['runtimeHints']['swapPolicy']

    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert 'telemetryLegend' in data['runtimeControls']
    role = next(row for row in data['directorRoles'] if row['role'] == 'gm_presenter')
    assert role['runtimeHints']['latencyTier']
    assert role['runtimeHints']['costTier']
