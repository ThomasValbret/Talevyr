from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.mj_cockpit_distribution_truth import build_mj_cockpit_distribution_truth


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v225.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_distribution_truth_warns_on_concentrated_continuity_and_thin_fallback() -> None:
    snapshot = build_mj_cockpit_distribution_truth(
        director_roles=[
            {'role': 'gm_presenter', 'slotId': 'slot_story', 'runtimeHints': {'faultContainmentLadder': ['a']}},
            {'role': 'narrator', 'slotId': 'slot_story', 'runtimeHints': {'faultContainmentLadder': ['a']}},
            {'role': 'npc_director', 'slotId': 'slot_story', 'runtimeHints': {'faultContainmentLadder': ['a']}},
            {'role': 'rules_arbiter', 'slotId': 'slot_rules', 'runtimeHints': {'faultContainmentLadder': ['a']}},
        ],
        provider_pool=[
            {'id': 'slot_story', 'label': 'Story slot'},
            {'id': 'slot_rules', 'label': 'Rules slot'},
        ],
        provider_routing_mode='manual_per_role',
        slot_readiness_rows=[
            {'slotId': 'slot_story', 'readinessBand': 'ready', 'readinessLabel': 'Hot active'},
            {'slotId': 'slot_rules', 'readinessBand': 'blocked', 'readinessLabel': 'Blocked'},
        ],
        slot_launch_reachability_rows=[
            {'slotId': 'slot_story', 'reachabilityBand': 'watch', 'reachabilityLabel': 'Launch truth limited'},
            {'slotId': 'slot_rules', 'reachabilityBand': 'blocked', 'reachabilityLabel': 'Blocked'},
        ],
        slot_runtime_reachability_rows=[
            {'slotId': 'slot_story', 'reachabilityBand': 'ready', 'reachabilityLabel': 'Reachable'},
            {'slotId': 'slot_rules', 'reachabilityBand': 'blocked', 'reachabilityLabel': 'Blocked'},
        ],
        slot_model_truth_rows=[
            {'slotId': 'slot_story', 'modelTruthBand': 'ready', 'modelTruthLabel': 'Role-bearing confidence bounded', 'roleBearingConfidenceLabel': 'High bounded confidence'},
            {'slotId': 'slot_rules', 'modelTruthBand': 'blocked', 'modelTruthLabel': 'Unreachable role path', 'roleBearingConfidenceLabel': 'Blocked confidence'},
        ],
    )
    codes = {row['code'] for row in snapshot['warnings']}
    assert 'continuity_role_concentration' in codes
    assert 'continuity_role_fallback_thin' in codes or 'manual_routing_fragility' in codes
    story_slot = next(row for row in snapshot['slotCards'] if row['slotId'] == 'slot_story')
    assert story_slot['continuityRoleCount'] == 3


def test_play_shell_exposes_cockpit_summary_surfaces_without_touching_table_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-cockpit-summary"' in html
    assert 'id="director-cockpit-warnings"' in html
    assert 'id="regie-cockpit-summary"' in html
    assert 'id="regie-cockpit-warnings"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'director-cockpit-summary' not in table.text
    assert 'regie-cockpit-summary' not in table.text


def test_gm_regie_bundle_exposes_operator_cockpit_summary_and_warning_case(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit audit',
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
                    'id': 'slot_backup',
                    'label': 'Backup slot',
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
                    'npc_director': 'slot_story',
                    'companion_director': 'slot_story',
                    'rules_arbiter': 'slot_backup',
                },
            },
        },
        'provider': 'ollama',
        'model': 'qwen2.5:7b',
        'seed': 71,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={'activateRole': 'gm_presenter'})
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    cockpit = data['operatorCockpit']
    assert str(cockpit['version']).startswith('mj_cockpit_distribution_truth_v')
    assert cockpit['operatorSummary']['slotCount'] >= 2
    assert any(row['bucketId'] == 'presentation' for row in cockpit['roleBuckets'])
    assert any(row['slotLabel'] == 'Story slot' for row in cockpit['slotCards'])
    warning_codes = {row['code'] for row in cockpit['warnings']}
    assert 'continuity_role_concentration' in warning_codes
