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
    db_path = tmp_path / 'jdr_demo_v139.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v139 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': 139,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_arbitrate_intent_keeps_addressed_roleplay_public_to_table(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    speaker = bundle['state']['actors']['humans'][0]
    addressee = bundle['state']['actors']['humans'][1]

    response = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': speaker['id'],
        'text': 'I say, "Captain, stand down."',
        'actionId': '',
        'targetActorId': '',
        'addressedToActorId': addressee['id'],
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['playerIntent']['expressionClass'] == 'roleplay_utterance'
    assert data['playerIntent']['addressedToActorId'] == addressee['id']
    assert data['playerIntent']['audienceScope'] == 'table'
    assert data['playerIntent']['privacyMode'] == 'public'
    assert data['arbitrationDecision']['status'] == 'can'
    assert data['arbitrationDecision']['rollRequired'] is False


def test_addressed_roleplay_is_shared_publicly_without_spending_turn(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    speaker = bundle['state']['actors']['humans'][0]
    addressee = bundle['state']['actors']['humans'][1]
    initial_turn = int(bundle['state']['turn'])

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': speaker['id'],
        'text': 'I whisper, "Stay behind me."',
        'actionId': '',
        'targetActorId': '',
        'addressedToActorId': addressee['id'],
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['turn'] == initial_turn
    assert state['lastResolution']['phase'] == 'utterance'
    assert state['lastResolution']['playerIntent']['addressedToActorId'] == addressee['id']
    assert state['lastResolution']['playerIntent']['audienceScope'] == 'table'
    assert state['history'][-1]['details']['addressedToActorId'] == addressee['id']
    assert state['history'][-1]['details']['audienceScope'] == 'table'
    assert state['tableSync']['lastVisibleExpression']['addressedToActorId'] == addressee['id']
    assert state['tableSync']['lastVisibleExpression']['audienceScope'] == 'table'


def test_legacy_speech_plus_target_payload_is_coerced_to_public_addressee(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    speaker = bundle['state']['actors']['humans'][0]
    addressee = bundle['state']['actors']['humans'][1]

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': speaker['id'],
        'text': '"Hold the stairs."',
        'actionId': '',
        'targetActorId': addressee['id'],
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['lastResolution']['expressionClass'] == 'roleplay_utterance'
    assert state['lastResolution']['playerIntent']['addressedToActorId'] == addressee['id']
    assert state['lastResolution']['playerIntent']['mechanicalTargetActorId'] == ''
    assert not state['rollArbitration']['pendingRequests']


def test_generation_manifest_and_play_shell_expose_expression_routing_surface() -> None:
    main = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'expression_routing' in main
    assert 'expressionRoutingGuide' in main
    assert 'id="addressed-actor-select"' in html
    assert 'populateAddressedSelector' in js
    assert 'addressedToActorId' in js
