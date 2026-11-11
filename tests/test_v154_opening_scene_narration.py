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
    db_path = tmp_path / 'jdr_demo_v154.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, staged: bool) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v154 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': 154,
        'stagedLaunch': staged,
        'language': 'fr',
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_live_bootstrap_starts_with_a_gm_opening_scene_frame(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged=False)
    history = bundle['state']['history']
    assert history, 'history should not be empty for a live in-play bootstrap'
    opening = history[0]
    assert opening['type'] == 'gm'
    assert opening['speaker'] == 'MJ'
    assert opening['source'] == 'opening_scene_frame'
    assert opening['details']['kind'] == 'opening_scene_frame'
    assert len(str(opening['text'])) > 120
    assert '\n\n' in str(opening['text'])
    assert 'quelque chose ne va pas' not in str(opening['text']).lower()


def test_staged_launch_emits_opening_scene_only_when_the_table_goes_live(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged=True)
    session_id = bundle['sessionId']
    state = bundle['state']
    assert not any(str(row.get('source') or '') == 'opening_scene_frame' for row in (state.get('history') or []))

    manager_code = str(((state.get('lobby') or {}).get('managerCode')) or '')
    assert manager_code
    advance = client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={
        'managerCode': manager_code,
        'phase': 'in_play',
    })
    assert advance.status_code == 200, advance.text

    session = client.get(f'/api/play/sessions/{session_id}').json()
    history = session['state']['history']
    opening_events = [row for row in history if str(row.get('source') or '') == 'opening_scene_frame']
    assert len(opening_events) == 1
    assert opening_events[0]['speaker'] == 'MJ'
    assert 'Entrée en scène' in str(opening_events[0]['details'].get('title') or '')


def test_manifest_docs_and_ui_expose_opening_scene_narration_layer() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_opening_scene_narration_guide.md').read_text(encoding='utf-8')
    engine_py = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'openingSceneNarrationGuide' in manifest
    assert 'opening_scene_narration' in manifest
    assert 'GM-framed scene' in guide
    assert 'opening_scene_directive' in engine_py
    assert 'Ouverture MJ' in table_js
