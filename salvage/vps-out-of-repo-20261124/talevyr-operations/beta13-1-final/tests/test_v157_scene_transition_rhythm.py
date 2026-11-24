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
    db_path = tmp_path / 'jdr_demo_v157.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v157 proof',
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
        'seed': 157,
        'language': 'fr',
    })
    assert response.status_code == 200, response.text
    return response.json()


def _resolve_action(client: TestClient, session_id: str, actor_id: str, *, text: str, forced_rolls: list[int]) -> dict:
    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': text,
        'actionId': '',
        'targetActorId': '',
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
            'forcedRolls': forced_rolls,
        })
        assert roll.status_code == 200, roll.text
        return roll.json()['state']
    return payload['state']


def test_successful_physical_action_emits_scene_transition_frame_and_table_exposition(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    state = _resolve_action(
        client,
        session_id,
        actor_id,
        text='Je grimpe au parapet avant que le guetteur ne me voie.',
        forced_rolls=[19],
    )

    rows = [row for row in state['history'] if str(row.get('source') or '') == 'scene_transition_frame']
    assert rows, state['history'][-6:]
    last = rows[-1]
    assert last['details']['beatSeedFamily'] in {'transition', 'exit', 'escalation'}
    assert last['details']['beatSeedId']
    assert 'scène' in str(last['text']).lower() or 'scene' in str(last['text']).lower()

    sync = client.get(f'/api/play/sessions/{session_id}/sync').json()
    exposition = sync['tableExposition']
    assert exposition['transitionText']
    assert exposition['transitionKind'] in {'transition', 'exit', 'escalation'}
    assert exposition['transitionRhythm']


def test_failed_physical_action_can_emit_escalation_frame(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    state = _resolve_action(
        client,
        session_id,
        actor_id,
        text='Je force le passage sur les pierres humides malgré l’angle mort incertain.',
        forced_rolls=[1],
    )

    rows = [row for row in state['history'] if str(row.get('source') or '') == 'scene_transition_frame']
    assert rows
    last = rows[-1]
    assert last['details']['beatSeedFamily'] in {'escalation', 'transition', 'exit'}
    if last['details']['beatSeedFamily'] == 'escalation':
        assert 'pression' in str(last['text']).lower() or 'danger' in str(last['text']).lower()


def test_manifest_guide_and_table_ui_expose_scene_transition_layer() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_scene_transition_and_rhythm_exposition_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    engine_py = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')

    assert 'scene_transition_and_rhythm_exposition' in manifest
    assert 'sceneTransitionRhythmGuide' in manifest
    assert 'lastSceneTransitionFrame' in guide
    assert 'transitionText' in table_js and 'scene_transition_frame' in table_js
    assert '_maybe_create_scene_transition_frame' in engine_py and 'lastSceneTransitionFrame' in engine_py
