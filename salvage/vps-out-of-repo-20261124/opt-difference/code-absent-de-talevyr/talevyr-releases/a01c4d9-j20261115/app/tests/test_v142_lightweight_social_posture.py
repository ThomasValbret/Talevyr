from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v142') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 142, ruleset_id: str = 'd20_light') -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v142 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': ruleset_id,
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': seed,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_social_arbitration_exposes_lightweight_target_posture(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path, suffix='v142_frame')
    bundle = _bootstrap(client, seed=142)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    npc = bundle['state']['actors']['npcs'][0]

    response = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor['id'],
        'text': 'I interrogate the prisoner to get the secret code.',
        'targetActorId': npc['id'],
    })
    assert response.status_code == 200, response.text
    frame = response.json()['arbitrationDecision']['socialResolutionFrame']
    posture = frame['targetSocialPosture']
    assert posture['source'] in {'derived_lightweight', 'actor_override'}
    assert posture['detailLevel'] in {'figure', 'secondary', 'major'}
    assert posture['attitude']
    assert posture['pressureState']
    assert posture['dominantLever']
    assert posture['commitmentStrength']
    assert posture['stakesLevel']
    assert 'postureAdjustment' in frame
    defense = frame['defenseProfile']
    assert defense['modifier'] == defense['baseModifier'] + defense['postureModifier']


def test_social_posture_override_is_respected_by_social_frame() -> None:
    from branch_demo import engine

    bundle = engine.create_game_session({
        'campaignName': 'v142 direct',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'seed': 144,
    })
    state = bundle['state']
    actor = state['actors']['humans'][0]
    npc = state['actors']['npcs'][0]
    npc['socialPosture'] = {
        'attitude': 'wary',
        'pressureState': 'fearful',
        'dominantLever': 'fear',
        'commitmentStrength': 'weak',
        'stakesLevel': 'medium',
        'note': 'This NPC is tired and wants to survive the scene.',
    }
    social_attempt = {
        'gated': True,
        'kind': 'social_information_attempt',
        'informationStake': True,
        'subtype': 'information_extraction',
    }
    frame = engine._build_social_resolution_frame(state, actor=actor, target_actor=npc, text='I interrogate the prisoner to get the secret code.', social_attempt=social_attempt)
    posture = frame['targetSocialPosture']
    assert posture['source'] == 'actor_override'
    assert posture['pressureState'] == 'fearful'
    assert posture['dominantLever'] == 'fear'
    assert posture['note']
    assert frame['postureAdjustment']['reasons']
    assert frame['defenseProfile']['modifier'] == frame['defenseProfile']['baseModifier'] + frame['defenseProfile']['postureModifier']


def test_generation_manifest_docs_and_play_shell_expose_lightweight_social_posture() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_lightweight_social_posture_guide.md').read_text(encoding='utf-8')
    assert 'lightweight_social_posture' in manifest
    assert 'lightweightSocialPostureGuide' in manifest
    assert 'lightweight social posture' in js
    assert 'targetSocialPosture' in guide
