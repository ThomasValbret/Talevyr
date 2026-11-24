from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.slot_readiness import build_slot_readiness_snapshot


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v215.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_slot_readiness_snapshot_marks_missing_model_and_warm_cold_ambiguity() -> None:
    rows = build_slot_readiness_snapshot(
        provider_pool=[
            {'id': 'slot_story', 'label': 'Story', 'provider': 'ollama', 'model': 'qwen2.5:7b'},
            {'id': 'slot_rules', 'label': 'Rules', 'provider': 'lm_studio', 'model': ''},
        ],
        per_role_slot={'gm_presenter': 'slot_story', 'rules_arbiter': 'slot_rules'},
        director_runtime={
            'activeRole': '',
            'loadedRoles': [],
            'warmRoles': ['gm_presenter'],
            'roleAssignments': {},
        },
        fault_state={},
        env={},
    )
    by_slot = {row['slotId']: row for row in rows}
    assert by_slot['slot_story']['readinessState'] == 'warm_cold_ambiguous'
    assert 'presenter fallback' in by_slot['slot_story']['boundedLiveFallbackGuidance']
    assert by_slot['slot_rules']['readinessState'] == 'missing_model'
    assert 'model' in by_slot['slot_rules']['boundedLiveFallbackGuidance'].lower()


def test_slot_readiness_snapshot_marks_missing_api_key_for_cloud_slot() -> None:
    rows = build_slot_readiness_snapshot(
        provider_pool=[
            {'id': 'slot_cloud', 'label': 'Cloud', 'provider': 'openai', 'model': 'gpt-4o-mini', 'apiKeyEnv': 'OPENAI_API_KEY'},
        ],
        per_role_slot={'gm_presenter': 'slot_cloud'},
        director_runtime={
            'activeRole': '',
            'loadedRoles': [],
            'warmRoles': [],
            'roleAssignments': {},
        },
        fault_state={},
        env={},
    )
    row = rows[0]
    assert row['readinessState'] == 'blocked_missing_api_key'
    assert 'presentation-facing slot' in row['boundedLiveFallbackGuidance']


def test_catalog_and_play_shell_expose_slot_readiness_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'hot_active' for row in payload['slotReadinessStates'])
    openai_row = next(row for row in payload['providers'] if row['value'] == 'openai')
    assert 'requiresApiKeyEnv' in openai_row

    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-slot-readiness-summary"' in html
    assert 'id="regie-slot-readiness-summary"' in html


def test_gm_regie_bundle_surfaces_slot_readiness_truth_and_live_guidance(tmp_path: Path) -> None:
    os.environ.pop('OPENAI_API_KEY', None)
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Slot readiness proof',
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
        'directorStack': {
            'runtimePolicy': {
                'allocationMode': 'manual_pinned',
                'allowAutoUnload': True,
                'warmRoles': ['gm_presenter'],
            },
            'providerPool': [
                {
                    'id': 'slot_story',
                    'label': 'Story slot',
                    'provider': 'ollama',
                    'model': 'qwen2.5:7b',
                    'ownerScope': 'server',
                    'supportsHotSwap': True,
                },
                {
                    'id': 'slot_cloud',
                    'label': 'Cloud slot',
                    'provider': 'openai',
                    'model': 'gpt-4o-mini',
                    'ownerScope': 'server',
                    'supportsHotSwap': False,
                    'apiKeyEnv': 'OPENAI_API_KEY',
                },
            ],
            'routing': {
                'mode': 'manual_per_role',
                'perRoleSlot': {
                    'gm_presenter': 'slot_story',
                    'narrator': 'slot_story',
                    'rules_arbiter': 'slot_cloud',
                },
            },
        },
        'provider': 'ollama',
        'model': 'qwen2.5:7b',
        'seed': 31,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={'activateRole': 'gm_presenter'})
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    by_slot = {row['slotId']: row for row in data['slotReadiness']}
    assert by_slot['slot_story']['readinessState'] == 'hot_active'
    assert 'table-facing role' in by_slot['slot_story']['boundedLiveFallbackGuidance']
    assert by_slot['slot_cloud']['readinessState'] == 'blocked_missing_api_key'
    assert 'blocked for live continuity' in by_slot['slot_cloud']['boundedLiveFallbackGuidance']
