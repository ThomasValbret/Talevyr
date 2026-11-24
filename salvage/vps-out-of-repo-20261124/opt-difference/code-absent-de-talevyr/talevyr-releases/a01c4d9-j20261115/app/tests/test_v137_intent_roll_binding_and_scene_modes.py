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
    db_path = tmp_path / 'jdr_demo_v137.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, human_players: int = 1) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v137 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': human_players,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': 137,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_visible_public_roll_can_bind_later_intent_request(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    text = 'I climb the wet watchtower stones before the guard can spot me.'

    preview = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor_id,
        'text': text,
        'actionId': '',
        'targetActorId': '',
    })
    assert preview.status_code == 200, preview.text
    suggested = preview.json()['arbitrationDecision']['suggestedRoll']
    formula = suggested['formula']

    pre_roll = client.post(f'/api/play/sessions/{session_id}/roll', json={
        'actorId': actor_id,
        'formula': formula,
        'label': suggested['label'],
        'visibility': 'public',
        'shareToHistory': True,
    })
    assert pre_roll.status_code == 200, pre_roll.text
    assert pre_roll.json()['state']['lastResolution']['type'] == 'table_roll_candidate'

    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': text,
        'actionId': '',
        'targetActorId': '',
    })
    assert action.status_code == 200, action.text
    state = action.json()['state']
    assert state['lastResolution']['phase'] == 'action'
    assert state['lastResolution']['rollResult']['reference'] == 'visible_tray_result'
    assert state['lastResolution']['rollResult']['settledPublicResult']['formula'] == formula
    assert not state['rollArbitration']['pendingRequests']


def test_wrong_free_roll_stays_visible_but_unbound_until_correct_dice_arrive(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    text = 'I climb the wet watchtower stones before the guard can spot me.'

    preview = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor_id,
        'text': text,
        'actionId': '',
        'targetActorId': '',
    })
    assert preview.status_code == 200, preview.text
    suggested = preview.json()['arbitrationDecision']['suggestedRoll']
    formula = suggested['formula']
    wrong_formula = '2d6+1' if formula != '2d6+1' else '1d20+1'

    wrong = client.post(f'/api/play/sessions/{session_id}/roll', json={
        'actorId': actor_id,
        'formula': wrong_formula,
        'label': 'wrong_try',
        'visibility': 'public',
        'shareToHistory': True,
    })
    assert wrong.status_code == 200, wrong.text
    assert wrong.json()['state']['lastResolution']['type'] == 'table_roll_candidate'

    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': text,
        'actionId': '',
        'targetActorId': '',
    })
    assert action.status_code == 200, action.text
    state = action.json()['state']
    assert state['lastResolution']['phase'] == 'arbitration'
    assert state['lastResolution']['status'] == 'deferred'
    request_id = action.json()['request']['id']
    assert len(state['rollArbitration']['pendingRequests']) == 1

    correct = client.post(f'/api/play/sessions/{session_id}/roll', json={
        'actorId': actor_id,
        'formula': formula,
        'label': suggested['label'],
        'visibility': 'public',
        'shareToHistory': True,
    })
    assert correct.status_code == 200, correct.text
    state = correct.json()['state']
    assert state['lastResolution']['phase'] == 'action'
    assert state['lastResolution']['requestId'] == request_id
    assert state['lastResolution']['rollResult']['reference'] == 'visible_tray_result'
    assert not state['rollArbitration']['pendingRequests']


def test_free_scene_keeps_broadcast_open_and_sync_exposes_flow_mode(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, human_players=2)
    session_id = bundle['sessionId']
    humans = bundle['state']['actors']['humans']
    assert bundle['state']['scene']['flowMode'] == 'free'
    active_actor_id = bundle['state']['scene'].get('activeActorId') or bundle['state']['runtimeTurnState']['activeActorId']
    secondary_actor = next(row for row in humans if row['id'] != active_actor_id)

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': secondary_actor['id'],
        'text': 'I quietly look at the room before speaking.',
        'actionId': '',
        'targetActorId': '',
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['lastResolution']['phase'] == 'action'
    assert state['lastResolution']['publicActionBroadcast']['actorId'] == secondary_actor['id']
    assert not any(row.get('speaker') == 'Initiative' for row in (state.get('history') or []))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    assert sync.status_code == 200, sync.text
    data = sync.json()
    assert data['sceneFlowMode'] == 'free'
    assert data['lastIntentBroadcast']['actorId'] == secondary_actor['id']


def test_generation_manifest_and_play_shell_expose_scene_flow_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    data = response.json()
    runtime_keys = {row['key'] for row in data['mechanisms']['runtime']}
    assert 'scene_flow_modes' in runtime_keys
    assert data['documents']['sceneFlowModesGuide'] == 'docs/jdr_scene_flow_modes_guide.md'

    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'id="action-turn-indicator"' in html
    assert 'syncActionInputState' in js
