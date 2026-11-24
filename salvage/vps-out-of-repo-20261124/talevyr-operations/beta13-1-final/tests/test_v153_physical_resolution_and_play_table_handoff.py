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
    db_path = tmp_path / 'jdr_demo_v153.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, staged: bool = False) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v153 proof',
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
        'seed': 153,
        'stagedLaunch': staged,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_play_route_redirects_live_session_to_table(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged=False)
    session_id = bundle['sessionId']

    response = client.get(f'/play?session={session_id}', follow_redirects=False)
    assert response.status_code in {302, 307}
    assert response.headers['location'].endswith(f'/table?session={session_id}')


def test_play_route_keeps_staged_session_in_preparation_shell(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged=True)
    session_id = bundle['sessionId']

    response = client.get(f'/play?session={session_id}', follow_redirects=False)
    assert response.status_code == 200
    assert 'text/html' in response.headers.get('content-type', '')


def test_session_and_lobby_expose_table_portal_access(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged=False)
    session_id = bundle['sessionId']

    session = client.get(f'/api/play/sessions/{session_id}').json()
    lobby = client.get(f'/api/play/sessions/{session_id}/lobby').json()

    assert session['tablePortalAccess']['tableUrl'].endswith(f'/table?session={session_id}')
    assert session['tablePortalAccess']['playLocked'] is True
    assert lobby['tablePortalAccess']['handoffMode'] == 'table_only'


def test_physical_resolution_emits_explicit_outcome_summary(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged=False)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'I search the desk for the key.',
        'actionId': 'search',
        'expressionClass': 'declared_intent',
    })
    assert action.status_code == 200, action.text
    payload = action.json()
    request = payload.get('request')
    if isinstance(request, dict):
        roll = client.post(f'/api/play/sessions/{session_id}/roll', json={
            'requestId': request['id'],
            'formula': request['formula'],
            'actorId': actor_id,
            'label': request['label'],
            'visibility': 'public',
            'forcedRolls': [18],
        })
        assert roll.status_code == 200, roll.text
        state = roll.json()['state']
    else:
        state = payload['state']
    physical = state['lastResolution']['resolutionOutcome']['physicalNarrative']
    assert physical['certainty'] == 'explicit'
    assert 'summaryText' in physical and 'search' in physical['summaryText'].lower()
    assert physical['worldChange'] in {'clear_success', 'partial_with_cost', 'denied_or_reversed', 'unlocked'}
    history = state['history']
    assert any(str(row.get('speaker') or '') == 'Outcome' for row in history)


def test_manifest_docs_and_table_transcript_reference_the_new_seams() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_play_table_separation_and_physical_resolution_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'playTableSeparationGuide' in manifest
    assert '/play remains the preparation and launch surface' in guide
    assert "speaker === 'Outcome'" in table_js
    assert 'handoffSessionToTable' in play_js
