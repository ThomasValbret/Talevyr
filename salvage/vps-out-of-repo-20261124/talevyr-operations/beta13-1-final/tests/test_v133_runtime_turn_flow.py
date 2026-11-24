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
    db_path = tmp_path / 'jdr_demo_v133.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, human_players: int = 2, ai_players: int = 0, gm_mode: str = 'ai_gm') -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Runtime turn flow proof',
        'saveSlotName': 'autosave',
        'humanPlayers': human_players,
        'aiPlayers': ai_players,
        'npcEnabled': False,
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': gm_mode,
        'provider': 'ollama',
        'model': '',
        'seed': 133,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_bootstrap_exposes_runtime_turn_state_and_regie_summary(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    state = bundle['state']
    turn_state = state['runtimeTurnState']
    assert turn_state['version'] == 'runtime_turn_state_v1'
    assert turn_state['phase'] == 'awaiting_action'
    assert turn_state['activeActorId']
    assert len(turn_state['turnOrder']) >= 2

    regie = client.get(f"/api/play/sessions/{bundle['sessionId']}/gm-regie")
    assert regie.status_code == 200, regie.text
    payload = regie.json()['regie']
    assert payload['runtimeTurnState']['version'] == 'runtime_turn_state_v1'
    assert payload['actorRuntimeSummary']['turnPhase'] == 'awaiting_action'


def test_submit_action_opens_reaction_window_and_spends_budget(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    active_actor_id = bundle['state']['runtimeTurnState']['activeActorId']

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': active_actor_id,
        'text': 'I attack the cultist before he can escape.',
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    turn_state = state['runtimeTurnState']
    active_row = turn_state['actors'][active_actor_id]
    assert turn_state['phase'] == 'awaiting_reaction'
    assert turn_state['reactionWindow']['open'] is True
    assert turn_state['reactionWindow']['eligibleActorIds']
    assert active_row['currentBudgets']['actions'] == 0


def test_submit_reaction_closes_window_and_advances_turn(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    active_actor_id = bundle['state']['runtimeTurnState']['activeActorId']

    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': active_actor_id,
        'text': 'I attack and force the issue.',
    })
    assert action.status_code == 200, action.text
    mid_state = action.json()['state']
    reaction_window = mid_state['runtimeTurnState']['reactionWindow']
    reactor_id = reaction_window['eligibleActorIds'][0]

    reaction = client.post(f'/api/play/sessions/{session_id}/reaction', json={
        'actorId': reactor_id,
        'text': 'I react at once and cover the retreat.',
    })
    assert reaction.status_code == 200, reaction.text
    state = reaction.json()['state']
    turn_state = state['runtimeTurnState']
    reactor_row = turn_state['actors'][reactor_id]
    assert turn_state['phase'] == 'awaiting_action'
    assert turn_state['reactionWindow']['open'] is False
    assert reactor_row['lastReactionRound'] is None or reactor_row['currentBudgets']['reactions'] <= reactor_row['baseBudgets']['reactions']
    assert state['scene']['activeActorId']
    assert state['lastResolution']['phase'] == 'reaction'


def test_generation_manifest_and_play_frontend_expose_runtime_turn_flow_truth(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['documents']['runtimeTurnFlowGuide'] == 'docs/jdr_runtime_turn_flow_guide.md'
    runtime_keys = {row['key'] for row in data['mechanisms']['runtime']}
    assert 'runtime_turn_flow' in runtime_keys

    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert "'reaction'" in js or '/reaction' in js
    assert 'reaction window' in js.lower() or 'Reaction window' in js


def test_all_ai_table_can_advance_through_action_and_reaction_without_stalling(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, human_players=0, ai_players=2, gm_mode='all_ai_table')
    session_id = bundle['sessionId']
    response = client.post(f'/api/play/sessions/{session_id}/advance-ai', json={'steps': 2})
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['runtimeTurnState']['version'] == 'runtime_turn_state_v1'
    assert state['turn'] >= 1
