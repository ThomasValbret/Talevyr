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
    db_path = tmp_path / 'jdr_demo_v111.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient):
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Regie Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'vault_under_sapphire_way',
        'gmMode': 'human_gm_ai_team',
        'interactionMode': 'seat_whispers',
        'directorStack': {
            'runtimePolicy': {
                'allocationMode': 'auto_single_active',
                'allowAutoUnload': True,
                'warmRoles': ['npc_director', 'gm_presenter'],
            },
            'providers': {
                'gm_presenter': {'provider': 'ollama', 'model': 'qwen2.5:7b-instruct'},
                'npc_director': {'provider': 'ollama', 'model': 'qwen2.5:7b-instruct'},
            },
        },
        'provider': 'ollama',
        'model': 'qwen2.5:7b-instruct',
        'seed': 17,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_play_shell_exposes_gm_regie_and_private_view_controls(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200
    assert 'id="load-gm-regie"' in play.text
    assert 'id="director-runtime-cards"' in play.text
    assert 'id="npc-regie-form"' in play.text
    assert 'id="private-view-summary"' in play.text
    assert 'id="director-role-workshop"' in play.text
    assert 'id="director-runtime-json"' not in play.text
    assert 'id="npc-regie-json"' not in play.text
    assert 'id="director-stack-json"' not in play.text


def test_gm_regie_exposes_runtime_npcs_and_private_view_options(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    join = client.post(f'/api/play/sessions/{session_id}/join-seat', json={
        'seatId': 'seat_alpha',
        'displayName': 'Seat Alpha',
        'actorId': actor_id,
        'role': 'player',
    })
    assert join.status_code == 200, join.text

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert str(data['directorRuntime']['version']).startswith('director_runtime_v')
    assert data['directorRuntime']['allocationMode'] == 'auto_single_active'
    assert any(row['role'] == 'gm_presenter' for row in data['directorRoles'])
    assert data['npcRegie']
    assert any(row['seatId'] == 'seat_alpha' for row in data['privateViewOptions'])


def test_runtime_and_npc_regie_updates_apply_live(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    npc_id = bundle['state']['actors']['npcs'][0]['id']

    runtime = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={
        'allocationMode': 'manual_pinned',
        'activateRole': 'npc_director',
        'roles': {
            'npc_director': {'provider': 'ollama', 'model': 'llama3.1:8b', 'pinned': True},
            'gm_presenter': {'provider': 'ollama', 'model': 'qwen2.5:14b', 'pinned': True},
        },
    })
    assert runtime.status_code == 200, runtime.text
    runtime_data = runtime.json()['regie']['directorRuntime']
    assert runtime_data['allocationMode'] == 'manual_pinned'
    assert runtime_data['activeRole'] == 'npc_director'
    assert 'npc_director' in runtime_data['loadedRoles']
    assert runtime_data['roleAssignments']['npc_director']['model'] == 'llama3.1:8b'
    assert runtime_data['roleAssignments']['gm_presenter']['pinned'] is True

    npc = client.patch(f'/api/play/sessions/{session_id}/npcs/{npc_id}', json={
        'enabled': False,
        'agenda': 'Delay the party and protect the relic.',
        'promptOverride': 'Speak as if every answer costs blood or leverage.',
        'gmNotes': 'Keep the NPC careful and withholding.',
        'mediation': 'gm_only',
        'temperament': 'guarded',
    })
    assert npc.status_code == 200, npc.text
    npc_rows = npc.json()['regie']['npcRegie']
    target = next(row for row in npc_rows if row['id'] == npc_id)
    assert target['enabled'] is False
    assert target['agenda'].startswith('Delay the party')
    assert target['promptOverride'].startswith('Speak as if every answer')
    assert target['temperament'] == 'guarded'
    assert 'blood or leverage' in target['promptPreview']
