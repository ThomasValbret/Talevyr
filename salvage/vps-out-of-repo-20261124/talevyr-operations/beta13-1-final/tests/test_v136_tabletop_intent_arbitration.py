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
    db_path = tmp_path / 'jdr_demo_v136.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Intent arbitration proof',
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
        'seed': 136,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_arbitrate_intent_endpoint_returns_structured_requires_resolution_decision(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    response = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor_id,
        'text': 'I climb the wet watchtower stones before the guard can spot me.',
        'actionId': '',
        'targetActorId': '',
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['playerIntent']['kind'] == 'player_intent'
    assert data['arbitrationDecision']['kind'] == 'arbitration_decision'
    assert data['arbitrationDecision']['status'] == 'requires_resolution'
    assert data['arbitrationDecision']['rollRequired'] is True
    assert data['arbitrationDecision']['suggestedRoll']['formula'].startswith('1d20')
    assert 'authoritative_roll' in data['arbitrationDecision']['dependsOn']


def test_freeform_intent_can_defer_to_roll_then_complete_resolution(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'I climb the wet watchtower stones before the guard can spot me.',
        'actionId': '',
        'targetActorId': '',
    })
    assert response.status_code == 200, response.text
    data = response.json()
    state = data['state']
    assert state['lastResolution']['phase'] == 'arbitration'
    assert state['lastResolution']['status'] == 'deferred'
    request = data['request']
    assert request['source'] == 'intent_arbitration'
    assert request['playerIntent']['text'].startswith('I climb')
    assert request['arbitrationDecision']['status'] == 'requires_resolution'

    resolved = client.post(f'/api/play/sessions/{session_id}/roll', json={'requestId': request['id']})
    assert resolved.status_code == 200, resolved.text
    state = resolved.json()['state']
    assert state['lastResolution']['phase'] == 'action'
    assert state['lastResolution']['requestId'] == request['id']
    assert state['lastResolution']['playerIntent']['text'].startswith('I climb')
    assert state['lastResolution']['arbitrationDecision']['status'] == 'requires_resolution'
    assert state['lastResolution']['rollRequest']['id'] == request['id']
    assert state['lastResolution']['rollResult']['requestId'] == request['id']
    assert state['lastResolution']['resolutionOutcome']['status'] in {'critical success', 'success', 'mixed success', 'failure', 'mishap'}
    assert not state['rollArbitration']['pendingRequests']


def test_low_uncertainty_freeform_intent_can_resolve_without_roll_request(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'I take a breath and quietly look at the room before speaking.',
        'actionId': '',
        'targetActorId': '',
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['lastResolution']['phase'] == 'action'
    assert state['lastResolution']['arbitrationDecision']['status'] == 'can'
    assert state['lastResolution']['arbitrationDecision']['rollRequired'] is False
    assert state['lastResolution']['playerIntent']['kind'] == 'player_intent'
    assert not state['rollArbitration']['pendingRequests']


def test_generation_manifest_and_play_shell_expose_intent_first_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    data = response.json()
    runtime_keys = {row['key'] for row in data['mechanisms']['runtime']}
    assert 'intent_arbitration' in runtime_keys
    assert data['documents']['tabletopIntentArbitrationGuide'] == 'docs/jdr_tabletop_intent_arbitration_guide.md'

    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'Structured aid (optional)' in html
    assert '<span>Intent</span>' in html
    assert 'Free declaration (primary)' in js
