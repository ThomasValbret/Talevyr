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
    db_path = tmp_path / 'jdr_demo_v160.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 160, memory_policy: str = 'harvest') -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v160 proof',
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
        'worldMemoryPolicy': memory_policy,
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


def test_bootstrap_initializes_lightweight_world_memory_bundle(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']

    response = client.get(f'/api/play/sessions/{session_id}/world-memory')
    assert response.status_code == 200, response.text
    memory = response.json()['worldMemory']
    assert memory['policy'] == 'harvest'
    assert memory['currentSceneNo'] == 1
    assert memory['locationCount'] >= 1
    assert memory['currentLocation']['baselineText']
    assert memory['entryCount'] >= 1


def test_physical_consequence_updates_location_memory_and_revisit_frame(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, seed=161)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    original_location = bundle['state']['scene']['location']

    _resolve_action(client, session_id, actor_id, text='Je force la porte malgré les gonds rouillés et le vacarme du couloir.', forced_rolls=[15])
    memory = client.get(f'/api/play/sessions/{session_id}/world-memory').json()['worldMemory']
    assert any(row['kind'] == 'physical_consequence' for row in memory['entries'])

    reframe = client.post(f'/api/play/sessions/{session_id}/scene/reframe', json={
        'location': 'Archives noyées',
        'objective': 'Comprendre où le registre a disparu.',
        'danger': 'L’eau et les témoins indésirables gagnent du terrain.',
        'reason': 'fallback room',
    })
    assert reframe.status_code == 200, reframe.text

    back = client.post(f'/api/play/sessions/{session_id}/scene/reframe', json={
        'location': original_location,
        'reason': 'return after detour',
    })
    assert back.status_code == 200, back.text
    payload = back.json()
    revisit = payload['revisitFrame']
    assert revisit['kind'] == 'changed_return'
    assert original_location in revisit['text']

    sync = client.get(f'/api/play/sessions/{session_id}/sync').json()
    assert sync['tableExposition']['locationMemoryText']
    history = payload['state']['history']
    assert any(str(row.get('source') or '') == 'location_revisit_frame' for row in history if isinstance(row, dict))


def test_world_memory_can_be_cleared_while_harvesting_seeds(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, seed=162)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _resolve_action(client, session_id, actor_id, text='Je cherche vite une sortie en bousculant les meubles du passage.', forced_rolls=[13])
    cleared = client.post(f'/api/play/sessions/{session_id}/world-memory/clear', json={'preserveSeeds': True})
    assert cleared.status_code == 200, cleared.text
    memory = cleared.json()['worldMemory']
    assert memory['entryCount'] == 0
    assert memory['locationCount'] >= 1
    assert memory['currentLocation']['baselineText']
    assert memory['harvestedSeeds']


def test_manifest_router_table_ui_and_prompt_expose_lightweight_world_memory() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    router = (ROOT / 'branch_demo' / 'router.py').read_text(encoding='utf-8')
    engine = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_lightweight_world_memory_guide.md').read_text(encoding='utf-8')

    assert 'lightweight_world_memory' in manifest
    assert 'lightweightWorldMemoryGuide' in manifest
    assert '/world-memory' in router and '/scene/reframe' in router
    assert 'locationMemoryText' in engine and 'location_revisit_frame' in engine
    assert 'Retour sur le lieu' in table_js and 'mémoire du lieu' in table_js
    assert 'baseline + delta' in guide.lower()
