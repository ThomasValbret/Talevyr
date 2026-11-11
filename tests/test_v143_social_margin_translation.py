from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v143') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 143, ruleset_id: str = 'd20_light') -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v143 proof',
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


def test_social_margin_translation_helper_handles_partial_information_case() -> None:
    from branch_demo import engine

    bundle = engine.create_game_session({
        'campaignName': 'v143 direct',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'seed': 145,
    })
    state = bundle['state']
    actor = state['actors']['humans'][0]
    npc = state['actors']['npcs'][0]
    social_attempt = {
        'gated': True,
        'kind': 'social_information_attempt',
        'informationStake': True,
        'subtype': 'information_extraction',
    }
    frame = engine._build_social_resolution_frame(state, actor=actor, target_actor=npc, text='I interrogate the prisoner to get the secret code.', social_attempt=social_attempt)
    translation = engine._translate_social_margin(
        comparison={'outcome': 'mixed success', 'band': 'mixed', 'margin': 1, 'comparisonMode': 'opposed_total'},
        social_frame=frame,
        target_actor=npc,
    )
    assert translation['responseShape'] == 'partial_reveal'
    assert translation['informationYield'] == 'partial'
    assert translation['worldResponseConstraint']
    assert translation['promptCue']


def test_social_resolution_exposes_narrative_translation_after_roll(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path, suffix='v143_resolution')
    bundle = _bootstrap(client, seed=146)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    npc = bundle['state']['actors']['npcs'][0]

    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor['id'],
        'text': 'I interrogate the prisoner to get the secret code.',
        'targetActorId': npc['id'],
    })
    assert action.status_code == 200, action.text
    request = action.json()['request']

    roll = client.post(f'/api/play/sessions/{session_id}/roll', json={
        'actorId': actor['id'],
        'requestId': request['id'],
        'formula': request['formula'],
    })
    assert roll.status_code == 200, roll.text
    state = roll.json()['state']
    social = state['lastResolution']['socialResolution']
    translation = social['narrativeTranslation']
    assert translation['responseShape']
    assert translation['gmHandle']
    assert translation['worldResponseConstraint']
    assert 'socialNarrative' in state['lastResolution']['resolutionOutcome']


def test_generation_manifest_docs_and_play_shell_expose_social_margin_translation() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_social_margin_translation_guide.md').read_text(encoding='utf-8')
    assert 'social_margin_translation' in manifest
    assert 'socialMarginTranslationGuide' in manifest
    assert 'Social translation' in js
    assert 'narrativeTranslation' in guide
