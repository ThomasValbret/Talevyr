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
    db_path = tmp_path / 'jdr_demo_v140.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v140 proof',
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
        'seed': 140,
    })
    assert response.status_code == 200, response.text
    return response.json()


def _first_npc(bundle: dict) -> dict:
    npcs = bundle['state']['actors']['npcs']
    assert npcs, 'expected at least one NPC in low-density bootstrap'
    return npcs[0]


def test_declared_social_information_attempt_requires_arbitration_before_npc_answer(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    npc = _first_npc(bundle)

    response = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor['id'],
        'text': 'I interrogate the prisoner to get the secret code.',
        'actionId': '',
        'targetActorId': npc['id'],
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['playerIntent']['expressionClass'] == 'declared_intent'
    assert data['playerIntent']['socialAttemptCandidate'] is True
    assert data['arbitrationDecision']['status'] == 'requires_resolution'
    assert data['arbitrationDecision']['rollRequired'] is True
    assert data['arbitrationDecision']['mediationKind'] == 'social_information_attempt'
    assert data['arbitrationDecision']['npcResponsePolicy'] == 'await_arbitration'
    assert 'target answers' in data['arbitrationDecision']['mediation'] or 'target answers' in data['arbitrationDecision']['notYetSettledBecause']


def test_addressed_roleplay_can_be_promoted_to_social_attempt_pending_arbitration(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    npc = _first_npc(bundle)

    response = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor['id'],
        'text': 'I ask, "Prisoner, give me the secret code."',
        'actionId': '',
        'targetActorId': '',
        'addressedToActorId': npc['id'],
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['playerIntent']['expressionClass'] == 'roleplay_utterance'
    assert data['arbitrationDecision']['status'] == 'requires_resolution'
    assert data['arbitrationDecision']['mechanicalIntent'] is True
    assert data['arbitrationDecision']['rollRequired'] is True
    assert data['arbitrationDecision']['npcResponsePolicy'] == 'await_arbitration'


def test_social_attempt_action_defers_into_roll_request_without_immediate_npc_answer(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    npc = _first_npc(bundle)

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor['id'],
        'text': 'I interrogate the prisoner to get the secret code.',
        'actionId': '',
        'targetActorId': npc['id'],
    })
    assert response.status_code == 200, response.text
    data = response.json()
    state = data['state']
    request = data['request']
    assert state['lastResolution']['phase'] == 'arbitration'
    assert state['lastResolution']['status'] == 'deferred'
    assert state['lastResolution']['arbitrationDecision']['npcResponsePolicy'] == 'await_arbitration'
    assert request['source'] == 'social_attempt_arbitration'
    assert request['arbitrationDecision']['mediationKind'] == 'social_information_attempt'
    assert state['history'][-1]['speaker'] == 'MJ'
    assert state['history'][-1]['source'] == 'intent_arbitration'
    assert 'before the target answers' in state['history'][-1]['text'].lower() or 'before the target' in state['history'][-1]['text'].lower()


def test_generation_manifest_and_play_shell_expose_social_attempt_gating_surface() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_social_attempt_gating_guide.md').read_text(encoding='utf-8')
    assert 'social_attempt_gating' in manifest
    assert 'socialAttemptGatingGuide' in manifest
    assert 'spoken roleplay with a social stake' in js
    assert 'before the target answers' in guide
