from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.turn_wait_truth import build_turn_wait_truth_manifest, resolve_turn_wait_state


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v218.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_turn_wait_truth_manifest_and_state_progression_stay_bounded() -> None:
    manifest = build_turn_wait_truth_manifest()
    assert manifest['thresholdsMs']['perceptible'] == 320
    assert manifest['thresholdsMs']['sustained'] == 1800
    assert manifest['thresholdsMs']['soft_stall'] == 4800
    assert manifest['noFakeProgressTelemetry'] is True

    none_state = resolve_turn_wait_state(elapsed_ms=0, pending_count=0)
    grace = resolve_turn_wait_state(elapsed_ms=100, pending_count=1)
    perceptible = resolve_turn_wait_state(elapsed_ms=600, pending_count=1)
    sustained = resolve_turn_wait_state(elapsed_ms=2400, pending_count=1)
    soft_stall = resolve_turn_wait_state(elapsed_ms=6200, pending_count=1)

    assert none_state['waitState'] == 'none'
    assert grace['waitState'] == 'grace_window'
    assert perceptible['waitState'] == 'perceptible_wait'
    assert sustained['waitState'] == 'sustained_wait'
    assert soft_stall['waitState'] == 'soft_stall_watch'
    assert soft_stall['softStall'] is True
    assert 'model-loading theatre' in soft_stall['guidance']


def test_catalog_and_surfaces_expose_wait_truth_without_console_language(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'soft_stall_watch' for row in payload['turnWaitTruthStates'])
    assert payload['turnWaitTruthConfig']['noFakeProgressTelemetry'] is True

    play = client.get('/play')
    assert play.status_code == 200, play.text
    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'id="play-runtime-activity"' in play.text
    assert 'id="table-runtime-activity"' in table.text

    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'La scène prend un peu plus de temps…' in play_js
    assert 'La table attend encore un peu…' in table_js
    assert 'no progress bar and no fake technical signal' in play_js
    assert 'sans ETA, pourcentage ni faux chargement de modèle' in table_js



def test_gm_regie_bundle_surfaces_turn_wait_truth_manifest(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Wait truth proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'ai_gm',
        'interactionMode': 'shared_text',
        'provider': 'ollama',
        'model': 'qwen2.5:7b',
        'seed': 88,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['turnWaitTruth']['noFakeProgressTelemetry'] is True
    assert any(row['value'] == 'sustained_wait' for row in data['turnWaitTruth']['states'])
    legend = data['runtimeControls']['telemetryLegend']['turnWaitTruth']
    assert legend['bands']['watch'] == 'bounded visible wait only'
