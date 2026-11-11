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
    db_path = tmp_path / 'jdr_demo_v129.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient):
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'AI routing proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'all_ai_table',
        'interactionMode': 'seat_whispers',
        'directorStack': {
            'runtimePolicy': {
                'allocationMode': 'manual_pinned',
                'allowAutoUnload': True,
                'warmRoles': ['npc_director', 'gm_presenter'],
            },
            'providerPool': [
                {
                    'id': 'slot_story',
                    'label': 'Story slot',
                    'provider': 'ollama',
                    'model': 'qwen2.5:7b-instruct',
                    'ownerScope': 'server',
                    'supportsHotSwap': True,
                },
                {
                    'id': 'slot_rules',
                    'label': 'Rules slot',
                    'provider': 'lm_studio',
                    'model': 'qwen3-8b-instruct',
                    'baseUrl': 'http://127.0.0.1:1234/v1',
                    'ownerScope': 'player',
                    'supportsHotSwap': True,
                },
            ],
            'routing': {
                'mode': 'deterministic_split',
            },
            'actorRagPolicy': {
                'aiPlayers': {'enabled': True, 'mode': 'standard', 'topK': 5},
                'npcs': {'enabled': False, 'mode': 'disabled', 'topK': 0},
            },
            'providers': {
                'gm_presenter': {'provider': 'ollama', 'model': 'qwen2.5:14b'},
                'npc_director': {'provider': 'ollama', 'model': 'llama3.1:8b'},
            },
        },
        'provider': 'ollama',
        'model': 'qwen2.5:7b-instruct',
        'seed': 29,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_play_shell_exposes_llm_routing_and_actor_rag_controls(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200
    html = play.text
    assert 'id="director-routing-mode"' in html
    assert 'id="provider-pool-list"' in html
    assert 'id="actor-rag-ai-enabled"' in html
    assert 'id="actor-rag-npc-enabled"' in html
    assert 'id="regie-routing-mode"' in html
    assert 'id="regie-provider-pool-list"' in html
    assert 'id="regie-actor-rag-ai-enabled"' in html
    assert 'id="regie-actor-rag-npc-enabled"' in html



def test_catalog_and_gm_regie_expose_routing_modes_slots_and_separate_actor_rag(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'single_llm_multi_role' for row in payload['providerRoutingModes'])
    assert any(row['value'] == 'deterministic_split' for row in payload['providerRoutingModes'])
    assert any(row['value'] == 'manual_per_role' for row in payload['providerRoutingModes'])
    assert any(row['value'] == 'standard' for row in payload['actorRagModes'])

    bundle = _bootstrap(client)
    session_id = bundle['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['providerRouting']['mode'] == 'deterministic_split'
    assert len(data['providerRouting']['providerPool']) == 2
    assert data['providerRouting']['providerPool'][1]['id'] == 'slot_rules'
    assert data['actorRagPolicy']['aiPlayers']['enabled'] is True
    assert data['actorRagPolicy']['aiPlayers']['mode'] == 'standard'
    assert data['actorRagPolicy']['npcs']['enabled'] is False
    assert data['actorRagPolicy']['npcs']['mode'] == 'disabled'

    role_map = {row['role']: row for row in data['directorRoles']}
    assert role_map['world_foundry']['slotId'] == 'slot_story'
    assert role_map['campaign_architect']['slotId'] == 'slot_story'
    assert role_map['rules_arbiter']['slotId'] == 'slot_rules'
    assert role_map['perception_dispatcher']['slotId'] == 'slot_rules'
    assert role_map['npc_director']['slotId'] == 'slot_story'
    assert role_map['gm_presenter']['slotId'] == 'slot_rules'



def test_director_runtime_patch_can_switch_to_manual_slot_routing_and_actor_rag_per_bucket(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']

    runtime = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={
        'allocationMode': 'manual_pinned',
        'routingMode': 'manual_per_role',
        'activateRole': 'gm_presenter',
        'providerPool': [
            {
                'id': 'slot_story',
                'label': 'Story slot',
                'provider': 'ollama',
                'model': 'qwen2.5:7b-instruct',
                'ownerScope': 'server',
                'supportsHotSwap': True,
            },
            {
                'id': 'slot_rules',
                'label': 'Rules slot',
                'provider': 'lm_studio',
                'model': 'qwen3-8b-instruct',
                'baseUrl': 'http://127.0.0.1:1234/v1',
                'ownerScope': 'player',
                'supportsHotSwap': True,
            },
            {
                'id': 'slot_party',
                'label': 'Party slot',
                'provider': 'ollama',
                'model': 'llama3.1:8b',
                'ownerScope': 'player',
                'supportsHotSwap': False,
            },
        ],
        'actorRagPolicy': {
            'aiPlayers': {'enabled': True, 'mode': 'deep', 'topK': 8},
            'npcs': {'enabled': True, 'mode': 'light', 'topK': 2},
        },
        'roles': {
            'gm_presenter': {'slotId': 'slot_story', 'provider': 'ollama', 'model': 'qwen2.5:14b', 'pinned': True},
            'npc_director': {'slotId': 'slot_party', 'provider': 'ollama', 'model': 'llama3.1:8b', 'pinned': True},
            'rules_arbiter': {'slotId': 'slot_rules', 'provider': 'lm_studio', 'model': 'qwen3-8b-instruct'},
        },
    })
    assert runtime.status_code == 200, runtime.text
    regie = runtime.json()['regie']
    assert regie['providerRouting']['mode'] == 'manual_per_role'
    assert len(regie['providerRouting']['providerPool']) == 3
    assert regie['actorRagPolicy']['aiPlayers']['mode'] == 'deep'
    assert regie['actorRagPolicy']['npcs']['enabled'] is True
    assert regie['actorRagPolicy']['npcs']['mode'] == 'light'
    role_map = {row['role']: row for row in regie['directorRoles']}
    assert role_map['gm_presenter']['slotId'] == 'slot_story'
    assert role_map['npc_director']['slotId'] == 'slot_party'
    assert role_map['rules_arbiter']['slotId'] == 'slot_rules'
    assert regie['directorRuntime']['roleAssignments']['npc_director']['pinned'] is True
    assert regie['directorRuntime']['activeRole'] == 'gm_presenter'

