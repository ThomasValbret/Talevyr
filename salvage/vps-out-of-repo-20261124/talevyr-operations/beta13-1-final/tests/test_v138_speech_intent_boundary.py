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
    db_path = tmp_path / 'jdr_demo_v138.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v138 proof',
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
        'seed': 138,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_arbitrate_intent_classifies_roleplay_utterance_without_mechanical_resolution(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    response = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor_id,
        'text': '"Open the gate and nobody gets hurt."',
        'actionId': '',
        'targetActorId': '',
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['playerIntent']['expressionClass'] == 'roleplay_utterance'
    assert data['playerIntent']['mechanicalIntent'] is False
    assert data['arbitrationDecision']['status'] == 'can'
    assert data['arbitrationDecision']['mechanicalIntent'] is False
    assert data['arbitrationDecision']['determinismMode'] == 'table_speech'
    assert data['arbitrationDecision']['rollRequired'] is False


def test_roleplay_utterance_is_shared_without_spending_turn_or_creating_roll_request(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    initial_turn = int(bundle['state']['turn'])

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor['id'],
        'text': 'I whisper, "Stay behind me."',
        'actionId': '',
        'targetActorId': '',
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['turn'] == initial_turn
    assert state['lastResolution']['phase'] == 'utterance'
    assert state['lastResolution']['expressionClass'] == 'roleplay_utterance'
    assert state['lastResolution']['playerIntent']['mechanicalIntent'] is False
    assert not state['rollArbitration']['pendingRequests']
    assert state['history'][-1]['speaker'] == actor['name']
    assert state['history'][-1]['details']['messageClass'] == 'roleplay_utterance'
    assert state['tableSync']['lastVisibleExpression']['expressionClass'] == 'roleplay_utterance'


def test_table_talk_is_shared_immediately_and_sync_exposes_latest_visible_expression(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][1]

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor['id'],
        'text': '/ooc I can cover the stairs if you take the relic.',
        'actionId': '',
        'targetActorId': '',
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['lastResolution']['phase'] == 'utterance'
    assert state['lastResolution']['expressionClass'] == 'table_talk'

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    assert sync.status_code == 200, sync.text
    sync_data = sync.json()
    assert sync_data['lastVisibleExpression']['expressionClass'] == 'table_talk'
    assert actor['name'] in sync_data['lastVisibleExpression']['summary'] or sync_data['lastVisibleExpression']['text'].startswith('/ooc')


def test_generation_manifest_and_play_shell_expose_speech_intent_boundary_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    data = response.json()
    runtime_keys = {row['key'] for row in data['mechanisms']['runtime']}
    assert 'speech_intent_boundary' in runtime_keys
    assert data['documents']['speechIntentBoundaryGuide'] == 'docs/jdr_speech_intent_boundary_guide.md'

    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'id="action-mode-hint"' in html
    assert 'localExpressionClass' in js
    assert 'Speak line' in js
