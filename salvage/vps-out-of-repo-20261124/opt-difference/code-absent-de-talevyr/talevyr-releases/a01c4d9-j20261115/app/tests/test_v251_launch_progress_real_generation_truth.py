from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v251_launch_progress_truth.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app

PLAY_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.js'
ENGINE = ROOT / 'branch_demo' / 'engine.py'
CSS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.css'


def read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_launch_progress_is_task_truth_not_decorative_phase_only():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v251 real progress',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': True,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': 251,
        'asyncPreparationSpeed': 'instant',
        'managerCode': 'MJ251',
        'joinCode': 'TABLE251',
        'aiLaunchSlots': [
            {'id': 'main', 'label': 'MJ local smoke', 'provider': 'local_smoke', 'model': 'stub', 'validationOk': True, 'roles': ['all']}
        ],
        'embeddingPlan': {'enabled': True, 'provider': 'none', 'model': 'poor', 'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 360},
    }))
    corridor = created['lobby']['launchCorridor']
    truth = corridor['progressTruth']
    assert truth['version'] == 'launch_preparation_truth_v1'
    assert 0 < truth['percent'] < 100
    assert truth['totalCount'] >= 10
    assert truth['generationDoneCount'] >= 5
    assert truth['remainingCount'] > 0
    assert any(step['id'] == 'memory_seed' and step['status'] == 'done' for step in corridor['progressSteps'])
    assert any(step['id'] == 'player_join_and_character_finalization' and step['status'] in {'active', 'pending'} for step in corridor['progressSteps'])
    assert any(row['id'] == 'player_join_and_character_finalization' for row in corridor['remainingPreparation'])
    assert 'La barre indique les tâches de préparation réellement générées' in truth['guidance']

    ready = _json(client.post(f"/api/play/sessions/{created['sessionId']}/lobby/advance", json={'managerCode': 'MJ251', 'phase': 'ready_check'}))
    ready_truth = ready['lobby']['launchCorridor']['progressTruth']
    assert ready_truth['percent'] >= truth['percent']
    assert any(step['id'] == 'opening_frame' and step['status'] == 'done' for step in ready['lobby']['launchCorridor']['progressSteps'])


def test_frontend_progress_copy_mentions_real_preparation_truth():
    js = read(PLAY_JS)
    css = read(CSS)
    engine = read(ENGINE)
    assert '_launch_generation_task_rows' in engine
    assert '_launch_progress_summary' in engine
    assert 'progressTruth' in engine
    assert 'remainingPreparation' in engine
    assert 'Préparation réelle de la table' in js
    assert 'generationRemainingCount' in js
    assert 'La barre suit les tâches réellement générées' in js
    assert '.launch-progress-truth-row' in css
    assert '.launch-progress-remaining' in css
