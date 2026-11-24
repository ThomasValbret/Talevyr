from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v141') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, ruleset_id: str = 'd20_light', seed: int = 141) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v141 proof',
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


def _first_npc(bundle: dict) -> dict:
    npcs = bundle['state']['actors']['npcs']
    assert npcs, 'expected at least one NPC'
    return npcs[0]


def test_social_arbitration_exposes_opposed_resolution_frame_for_d20(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path, suffix='v141_d20')
    bundle = _bootstrap(client, ruleset_id='d20_light', seed=141)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    npc = _first_npc(bundle)

    response = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor['id'],
        'text': 'I interrogate the prisoner to get the secret code.',
        'targetActorId': npc['id'],
    })
    assert response.status_code == 200, response.text
    data = response.json()
    frame = data['arbitrationDecision']['socialResolutionFrame']
    assert frame['resolutionKind'] == 'opposed_check'
    assert frame['rulesetId'] == 'd20_light'
    assert frame['offenseProfile']['visibility'] == 'public'
    assert frame['defenseProfile']['visibility'] == 'secret_gm'
    assert frame['attemptSubtype'] == 'information_extraction'
    assert frame['offenseProfile']['formula'].startswith('1d20')
    assert frame['defenseProfile']['formula'].startswith('1d20')


def test_social_arbitration_uses_ruleset_family_specific_formula_for_edge_2d6(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path, suffix='v141_edge')
    bundle = _bootstrap(client, ruleset_id='edge_2d6', seed=142)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    npc = _first_npc(bundle)

    response = client.post(f'/api/play/sessions/{session_id}/arbitrate-intent', json={
        'actorId': actor['id'],
        'text': 'I try to convince the prisoner to reveal the hidden route.',
        'targetActorId': npc['id'],
    })
    assert response.status_code == 200, response.text
    frame = response.json()['arbitrationDecision']['socialResolutionFrame']
    assert frame['rulesetFamily'] == '2d6'
    assert frame['offenseProfile']['formula'].startswith('2d6')
    assert frame['defenseProfile']['formula'].startswith('2d6')


def test_resolving_social_roll_runs_secret_defense_and_stores_social_resolution(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path, suffix='v141_resolution')
    bundle = _bootstrap(client, ruleset_id='d20_light', seed=143)
    session_id = bundle['sessionId']
    actor = bundle['state']['actors']['humans'][0]
    npc = _first_npc(bundle)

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
    last = state['lastResolution']
    social = last['socialResolution']
    assert social['resolutionKind'] == 'opposed_check'
    assert social['publicReference'] == 'visible_tray_result'
    assert social['defenseRoll']['visibility'] == 'secret_gm'
    assert social['defenseRoll']['entryId']
    assert state['rollArbitration']['secretHistory']
    assert state['rollArbitration']['secretHistory'][-1]['source'] == 'social_opposed_defense'
    assert not any(row['id'] == request['id'] for row in state['rollArbitration']['pendingRequests'])


def test_generation_manifest_docs_and_play_shell_expose_social_opposed_resolution_surface() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_social_opposed_resolution_guide.md').read_text(encoding='utf-8')
    assert 'social_opposed_resolution' in manifest
    assert 'socialOpposedResolutionGuide' in manifest
    assert 'ruleset-shaped opposed social roll' in js or 'ruleset-shaped opposed check' in js
    assert 'public_offense_secret_defense' in guide
