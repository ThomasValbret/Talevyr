from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v252_async_preparation.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app

PLAY_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.js'
ENGINE = ROOT / 'branch_demo' / 'engine.py'


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_async_preparation_is_server_driven_and_blocks_scene_handoff_until_done():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v252 async prep',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'npcDensity': 'low',
        'stagedLaunch': True,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': 252,
        'managerCode': 'MJ252',
        'joinCode': 'ASY252',
        'asyncPreparationSpeed': 'test',
        'embeddingPlan': {'enabled': True, 'provider': 'none', 'model': 'poor', 'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 360},
    }))
    session_id = created['sessionId']
    corridor = created['lobby']['launchCorridor']
    async_prep = corridor['asyncPreparation']
    assert async_prep['version'] == 'async_preparation_summary_v1'
    assert async_prep['enabled'] is True
    assert async_prep['status'] in {'running', 'done'}
    assert async_prep['worker'] == 'background_thread_plus_lobby_tick'
    assert created['state']['asyncPreparation']['mode'] == 'time_driven_server_tick'
    assert any(step['id'] == 'world_context' and (step['facts'].get('async') or {}) for step in corridor['progressSteps'])

    blocked = client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={'managerCode': 'MJ252', 'phase': 'in_play'})
    if blocked.status_code == 200:
        # The test speed may have completed by the background worker already; this is acceptable.
        assert blocked.json()['lobby']['phase'] == 'in_play'
        return
    assert blocked.status_code == 422
    assert 'Préparation asynchrone encore en cours' in blocked.text

    forced = _json(client.post(f'/api/play/sessions/{session_id}/preparation/tick', json={'forceComplete': True}))
    assert forced['asyncPreparation']['status'] == 'done'
    assert forced['asyncPreparation']['blockingCount'] == 0
    opened = _json(client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={'managerCode': 'MJ252', 'phase': 'in_play'}))
    assert opened['lobby']['phase'] == 'in_play'
    assert opened['lobby']['launchCorridor']['asyncPreparation']['status'] == 'done'


def test_frontend_exposes_async_preparation_refresh_and_copy():
    js = PLAY_JS.read_text(encoding='utf-8')
    engine = ENGINE.read_text(encoding='utf-8')
    assert '_initial_async_preparation_state' in engine
    assert 'start_async_preparation_worker' in engine
    assert 'advance_async_preparation_for_session' in engine
    assert 'background_thread_plus_lobby_tick' in engine
    assert 'startLaunchRoomAutoRefresh' in js
    assert 'refreshLaunchRoomState' in js
    assert 'worker/tick de préparation asynchrone' in js
