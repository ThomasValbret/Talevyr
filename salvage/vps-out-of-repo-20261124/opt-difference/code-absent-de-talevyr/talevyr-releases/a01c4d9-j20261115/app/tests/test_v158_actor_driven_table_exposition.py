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
    db_path = tmp_path / 'jdr_demo_v158.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v158 proof',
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
        'seed': 158,
        'language': 'fr',
    })
    assert response.status_code == 200, response.text
    return response.json()


def _resolve_action(client: TestClient, session_id: str, actor_id: str, *, text: str, forced_rolls: list[int]) -> dict:
    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': text,
        'actionId': '',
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


def test_table_exposition_keeps_player_impulse_and_world_answer_distinct(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]

    _resolve_action(
        client,
        session_id,
        actor['id'],
        text='Je pousse la porte latérale pour passer avant la relève.',
        forced_rolls=[18],
    )

    sync = client.get(f'/api/play/sessions/{session_id}/sync').json()
    exposition = sync['tableExposition']
    assert exposition['actionAnchorText']
    assert 'porte' in exposition['actionAnchorText'].lower()
    assert exposition['actionAnchorSpeaker'] == actor['name']
    assert exposition['worldResponseText']
    assert exposition['worldResponseSource'] in {'physical_world_exposition', 'scene_transition_frame', 'social_world_exposition'}


def test_scene_transition_frame_keeps_origin_actor_metadata(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]

    state = _resolve_action(
        client,
        session_id,
        actor['id'],
        text='Je grimpe au parapet pour dominer la cour malgré les pierres humides.',
        forced_rolls=[19],
    )
    frame = state['lastResolution'].get('sceneTransitionFrame') or state.get('lastSceneTransitionFrame') or {}
    if frame:
        assert frame['originActorName'] == actor['name']
        assert 'parapet' in str(frame['originActionText']).lower()


def test_manifest_guide_and_portal_expose_actor_driven_table_frame() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_actor_driven_table_exposition_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')

    assert 'actorDrivenTableExpositionGuide' in manifest
    assert 'actor-driven table exposition' in guide
    assert 'Impulsion des joueurs' in table_js
    assert 'worldResponseText' in table_js and 'actionAnchorText' in table_js
