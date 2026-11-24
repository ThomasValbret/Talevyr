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
    db_path = tmp_path / 'jdr_demo_v156.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v156 proof',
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
        'seed': 156,
        'stagedLaunch': False,
        'language': 'fr',
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_bootstrap_compiles_generation_plan_and_beat_seed_kit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    prepared = bundle['state']['preparedScenario']

    plan = prepared['scenarioGenerationPlan']
    kit = prepared['beatSeedKit']
    assert plan['kind'] == 'compiled_scenario_generation_plan'
    assert plan['worldFrame']['title']
    assert plan['intrigueFrame']['skeletonType']
    assert plan['narrationFrame']['profileTitle']
    assert plan['teamFrame']['supportMode']
    assert kit['kind'] == 'beat_seed_kit'
    assert kit['openingSeeds']
    assert kit['transitionSeeds']
    assert kit['escalationSeeds']
    assert kit['consequenceSeeds']
    assert bundle['state']['openingSceneFrame']['beatSeedId']


def test_view_and_sync_expose_table_exposition_beat_cue(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    view = client.get(f'/api/play/sessions/{session_id}/view', params={'actorId': actor_id}).json()
    sync = client.get(f'/api/play/sessions/{session_id}/sync').json()

    exposition = view['view']['tableExposition']
    assert exposition['beatCueText']
    assert exposition['beatCueKind'] in {'transition', 'escalation', 'consequence'}
    assert sync['tableExposition']['beatCueText'] == exposition['beatCueText']


def test_physical_world_exposition_uses_consequence_seed_language(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'Je fouille le bureau pour trouver la clef.',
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
            'forcedRolls': [17],
        })
        assert roll.status_code == 200, roll.text
        state = roll.json()['state']
    else:
        state = payload['state']
    rows = [row for row in state['history'] if str(row.get('source') or '') == 'physical_world_exposition']
    assert rows
    text = str(rows[-1]['text']).lower()
    assert 'scène appelle' in text or 'scene most naturally pushes' in text or 'le monde accuse le coup' in text or 'world takes the blow' in text
    assert rows[-1]['details']['beatSeedFamily'] == 'consequence'
    assert rows[-1]['details']['beatSeedId']


def test_manifest_docs_and_table_ui_expose_compiled_generation_layer() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_compiled_generation_plan_and_beat_seed_kit_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    engine_py = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    assert 'compiledGenerationPlanGuide' in manifest
    assert 'compiled_generation_plan_and_beat_seed_kit' in manifest
    assert 'teamFrame' in guide and 'beat seed kit' in guide.lower()
    assert 'beatCueText' in table_js
    assert 'scenarioGenerationPlan' in engine_py and 'beatSeedKit' in engine_py
