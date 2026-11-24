from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v253_async_connector_consolidation.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app

ENGINE = ROOT / 'branch_demo' / 'engine.py'
PLAY_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.js'


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_async_preparation_records_connector_artifacts_and_memory_branch_checkpoint():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v253 connector consolidation',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'stagedLaunch': True,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': 253,
        'managerCode': 'MJ253',
        'joinCode': 'CON253',
        'asyncPreparationSpeed': 'test',
        'embeddingPlan': {'enabled': False, 'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 420},
    }))
    session_id = created['sessionId']

    forced = _json(client.post(f'/api/play/sessions/{session_id}/preparation/tick', json={'forceComplete': True}))
    async_prep = forced['asyncPreparation']
    branching = async_prep['branching']
    artifacts = async_prep['artifacts']

    assert branching['version'] == 'preparation_branching_v1'
    assert branching['memoryBranch']['activeBackend'] == 'poor_embedding_summary_grep_v1'
    assert branching['memoryBranch']['poorFallbackActive'] is True
    assert branching['providerBranch']['nextBinding'] == 'task_level_provider_calls_for_scenario_npc_opening'
    assert branching['artifactCount'] >= 6
    assert len(branching['taskConnectors']) >= 6
    assert any(row['taskId'] == 'memory_seed' and row['effectApplied'] for row in branching['taskConnectors'])
    assert artifacts['version'] == 'async_preparation_artifacts_v1'
    assert artifacts['tasks']['memory_seed']['facts']['backend'] == 'poor_embedding_summary_grep_v1'
    assert artifacts['tasks']['scenario_plan']['connector']['nextBinding'] == 'provider_scenario_planner'

    lobby = forced['lobby']
    corridor = lobby['launchCorridor']
    assert corridor['preparationBranching']['version'] == 'preparation_branching_v1'
    assert corridor['preparationArtifacts']['tasks']['opening_frame']['effectApplied'] is True

    memory = _json(client.get(f'/api/play/sessions/{session_id}/memory'))
    assert memory['lastMemoryContext']['purpose'] == 'async_preparation_memory_seed'
    assert memory['lastMemoryContext']['memoryRuntime']['activeBackend'] == 'poor_embedding_summary_grep_v1'


def test_frontend_and_engine_expose_connector_truth_for_next_binding_pass():
    engine = ENGINE.read_text(encoding='utf-8')
    js = PLAY_JS.read_text(encoding='utf-8')
    assert '_apply_async_preparation_task_effect' in engine
    assert '_preparation_branching_summary' in engine
    assert 'provider_scenario_planner' in engine
    assert 'embedding_adapter_then_vector_store_when_available' in engine
    assert 'Branchements :' in js
    assert 'checkpoint(s) appliqué(s)' in js
