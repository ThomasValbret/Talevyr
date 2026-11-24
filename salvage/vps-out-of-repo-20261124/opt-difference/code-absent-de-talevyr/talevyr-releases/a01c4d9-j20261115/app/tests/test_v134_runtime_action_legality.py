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
    db_path = tmp_path / 'jdr_demo_v134.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, human_players: int = 2, ai_players: int = 0, gm_mode: str = 'ai_gm') -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Runtime legality proof',
        'saveSlotName': 'autosave',
        'humanPlayers': human_players,
        'aiPlayers': ai_players,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': gm_mode,
        'provider': 'ollama',
        'model': '',
        'seed': 134,
    })
    assert response.status_code == 200, response.text
    return response.json()


def _active_actor_catalog(bundle: dict) -> tuple[str, list[dict]]:
    turn_state = bundle['state']['runtimeTurnState']
    actor_id = turn_state['activeActorId']
    actor_row = turn_state['actors'][actor_id]
    return actor_id, list(actor_row.get('actionCatalog') or [])


def test_bootstrap_exposes_action_catalog_and_targeting_truth(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    actor_id, catalog = _active_actor_catalog(bundle)
    assert actor_id
    assert catalog
    freeform = next((row for row in catalog if row['actionId'] == 'freeform'), None)
    assert freeform is not None
    assert freeform['legal'] is True
    targeted = [row for row in catalog if row.get('targetPolicy') in {'other_actor', 'self_or_other', 'any_actor_or_scene'}]
    assert targeted, catalog
    assert any(isinstance(row.get('allowedTargetIds'), list) for row in targeted)


def test_submit_action_uses_explicit_action_tag_target_and_budget_plan(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id, catalog = _active_actor_catalog(bundle)
    choice = next((row for row in catalog if row.get('legal') and row.get('targetPolicy') == 'other_actor' and row.get('allowedTargetIds')), None)
    assert choice is not None, catalog
    target_actor_id = choice['allowedTargetIds'][0]

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'actionId': choice['actionId'],
        'targetActorId': target_actor_id,
        'text': f"I use {choice['actionId']} against the target.",
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    resolution = state['lastResolution']
    assert resolution['phase'] == 'action'
    assert resolution['actionLegality']['actionId'] == choice['actionId']
    assert resolution['actionLegality']['legal'] is True
    assert resolution['targetActorId'] == target_actor_id
    assert isinstance(resolution['budgetPlan'], dict)
    assert any(amount > 0 for amount in resolution['budgetPlan'].values())


def test_missing_required_target_is_rejected_with_422(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id, catalog = _active_actor_catalog(bundle)
    choice = next((row for row in catalog if row.get('legal') and row.get('targetPolicy') == 'other_actor' and row.get('allowedTargetIds')), None)
    assert choice is not None, catalog

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'actionId': choice['actionId'],
        'text': 'I try it without naming a target.',
    })
    assert response.status_code == 422, response.text
    assert 'target' in response.text.lower()


def test_generation_manifest_and_frontend_expose_action_legality_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['documents']['runtimeActionLegalityGuide'] == 'docs/jdr_runtime_action_legality_guide.md'
    runtime_keys = {row['key'] for row in data['mechanisms']['runtime']}
    assert 'runtime_action_legality' in runtime_keys

    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    assert 'action-legality-hint' in js or 'actionLegalityHint' in js
    assert 'target-actor-select' in html
    assert 'action-select' in html
