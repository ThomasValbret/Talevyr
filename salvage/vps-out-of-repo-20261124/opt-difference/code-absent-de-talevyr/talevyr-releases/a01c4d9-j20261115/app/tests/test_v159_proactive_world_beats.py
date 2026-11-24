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
    db_path = tmp_path / 'jdr_demo_v159.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, staged_launch: bool = False, seed: int = 159) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v159 proof',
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
        'seed': seed,
        'language': 'fr',
        'stagedLaunch': staged_launch,
    })
    assert response.status_code == 200, response.text
    return response.json()


def _resolve_action(client: TestClient, session_id: str, actor_id: str, *, text: str, forced_rolls: list[int]) -> dict:
    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': text,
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


def test_bootstrap_emits_opening_world_initiative_and_exposes_it_to_table(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged_launch=False)
    state = bundle['state']
    rows = [row for row in state['history'] if str(row.get('source') or '') == 'proactive_world_beat']
    assert rows
    last = rows[-1]
    assert last['details']['messageClass'] == 'world_initiative'
    assert last['details']['beatSeedFamily'] == 'world_initiative'
    assert last['details']['beatProfile'] in {'invitation', 'offer', 'shift', 'pressure'}

    session_id = bundle['sessionId']
    sync = client.get(f'/api/play/sessions/{session_id}/sync').json()
    exposition = sync['tableExposition']
    assert exposition['worldInitiativeText']
    assert exposition['worldInitiativeKind'] in {'invitation', 'offer', 'shift', 'pressure'}


def test_staged_handoff_emits_world_initiative_when_entering_in_play(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged_launch=True)
    session_id = bundle['sessionId']
    manager_code = bundle['managerCode']

    response = client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={
        'managerCode': manager_code,
        'phase': 'in_play',
    })
    assert response.status_code == 200, response.text

    debug = client.get(f'/api/play/sessions/{session_id}/debug').json()
    rows = [row for row in (debug['gmRegiePreview'].get('historyTail') or []) if str(row.get('source') or '') == 'proactive_world_beat']
    if not rows:
        sync = client.get(f'/api/play/sessions/{session_id}/sync').json()
        assert sync['tableExposition']['worldInitiativeText']
    else:
        assert rows[-1]['details']['sourceTrigger'] in {'handoff', 'opening'}


def test_sparse_live_turning_point_can_emit_pressure_world_beat(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, staged_launch=False, seed=162)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    npc_id = bundle['state']['actors']['npcs'][0]['id']

    _resolve_action(client, session_id, actor_id, text='Je force le verrou malgré le bruit du couloir.', forced_rolls=[1])
    state = _resolve_action(client, session_id, npc_id, text='Le garde accourt pour refermer l’accès avant que l’alarme ne sonne.', forced_rolls=[1])

    rows = [row for row in state['history'] if str(row.get('source') or '') == 'proactive_world_beat']
    assert rows
    assert rows[-1]['details']['beatProfile'] in {'pressure', 'shift', 'offer', 'invitation'}
    if rows[-1]['details']['beatProfile'] == 'pressure':
        assert 'monde' in str(rows[-1]['text']).lower() or 'world' in str(rows[-1]['text']).lower()


def test_manifest_guide_and_table_ui_expose_proactive_world_beats() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_proactive_world_beats_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    engine_py = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')

    assert 'proactive_world_beats' in manifest
    assert 'proactiveWorldBeatsGuide' in manifest
    assert 'worldInitiativeSeeds' in guide
    assert 'Initiative du monde' in table_js
    assert 'lastWorldBeatFrame' in engine_py and 'proactive_world_beat' in engine_py
