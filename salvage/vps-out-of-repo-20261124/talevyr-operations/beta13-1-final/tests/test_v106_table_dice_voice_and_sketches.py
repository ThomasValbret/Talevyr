from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path) -> tuple[TestClient, object]:
    db_path = tmp_path / 'jdr_demo_v106.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app), main


def _bootstrap(client: TestClient):
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Dice and Sketch Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': 29,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_catalog_exposes_play_shell_features(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.get('/api/play/catalog')
    assert response.status_code == 200
    data = response.json()
    assert data['features']['tableDice'] is True
    assert data['features']['sceneSketches'] is True
    assert data['features']['browserVoiceInput'] is True


def test_manual_roll_endpoint_updates_visible_dice_tray(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    response = client.post(f'/api/play/sessions/{session_id}/roll', json={
        'formula': '2d6+1',
        'label': 'search',
        'actorId': actor_id,
        'shareToHistory': True,
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    tray = state['diceTray']
    assert tray['lastRoll']['formula'] == '2d6+1'
    assert tray['lastRoll']['label'] == 'search'
    assert len(tray['lastRoll']['rolls']) == 2
    assert any(entry['type'] == 'roll' for entry in state['history'])
    assert state['lastResolution']['type'] == 'table_roll'


def test_scene_sketch_gallery_exists_and_manual_capture_adds_snapshot(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    state = bundle['state']
    assert state['sceneSketches']
    assert state['sceneSketches'][0]['svg'].startswith('<svg')

    gallery = client.get(f'/api/play/sessions/{session_id}/scene-sketch')
    assert gallery.status_code == 200
    data = gallery.json()
    assert data['current']['svg'].startswith('<svg')
    initial_len = len(data['gallery'])

    captured = client.post(f'/api/play/sessions/{session_id}/scene-sketch', json={'reason': 'arrival tableau'})
    assert captured.status_code == 200
    captured_data = captured.json()
    assert len(captured_data['gallery']) == initial_len + 1
    assert captured_data['current']['reason'] == 'arrival tableau'


def test_play_shell_contains_dice_voice_and_sketch_controls(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.get('/play')
    assert response.status_code == 200
    text = response.text
    assert 'id="roll-dice"' in text
    assert 'id="voice-dictate"' in text
    assert 'id="scene-sketch-stage"' in text
