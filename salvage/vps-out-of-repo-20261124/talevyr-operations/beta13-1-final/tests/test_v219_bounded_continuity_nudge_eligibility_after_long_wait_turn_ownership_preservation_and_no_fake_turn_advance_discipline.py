from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.continuity_nudge_truth import build_continuity_nudge_truth_manifest, resolve_continuity_nudge_truth


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v219.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_continuity_nudge_manifest_and_state_progression_stay_bounded() -> None:
    manifest = build_continuity_nudge_truth_manifest()
    assert manifest['thresholdsMs']['eligible_after_long_wait'] == 7600
    assert manifest['preserveTurnOwnership'] is True
    assert manifest['noFakeTurnAdvance'] is True

    none_state = resolve_continuity_nudge_truth(elapsed_ms=0, pending_count=0)
    hold_state = resolve_continuity_nudge_truth(elapsed_ms=6200, pending_count=1, wait_state='soft_stall_watch', active_actor_id='player_1')
    blocked_state = resolve_continuity_nudge_truth(elapsed_ms=9000, pending_count=1, wait_state='soft_stall_watch', active_actor_id='player_1', reaction_window_open=True)
    eligible_state = resolve_continuity_nudge_truth(elapsed_ms=9000, pending_count=1, wait_state='soft_stall_watch', active_actor_id='player_1')

    assert none_state['continuityNudgeState'] == 'none'
    assert hold_state['continuityNudgeState'] == 'hold_turn_owner'
    assert blocked_state['continuityNudgeState'] == 'blocked_reaction_window'
    assert eligible_state['continuityNudgeState'] == 'bounded_nudge_eligible'
    assert eligible_state['eligible'] is True
    assert eligible_state['preserveTurnOwnership'] is True
    assert eligible_state['noFakeTurnAdvance'] is True
    assert 'single light continuity nudge' in eligible_state['guidance']


def test_catalog_and_shell_surfaces_expose_continuity_nudge_truth_without_fake_turn_advance(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'bounded_nudge_eligible' for row in payload['continuityNudgeTruthStates'])
    assert payload['continuityNudgeTruthConfig']['preserveTurnOwnership'] is True
    assert payload['continuityNudgeTruthConfig']['noFakeTurnAdvance'] is True

    play = client.get('/play')
    table = client.get('/table')
    assert play.status_code == 200, play.text
    assert table.status_code == 200, table.text

    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'Le tour en cours reste le même pendant cette attente.' in play_js
    assert 'Un très léger rappel de continuité peut survenir, sans voler le tour ni prétendre qu’il a avancé.' in play_js
    assert 'Un très léger rappel de continuité peut arriver, sans voler le tour ni prétendre qu’il a avancé.' in table_js


def test_gm_regie_and_gm_assist_bundle_surface_continuity_nudge_truth(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Continuity nudge proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'ai_gm',
        'interactionMode': 'shared_text',
        'provider': 'ollama',
        'model': 'qwen2.5:7b',
        'seed': 89,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['continuityNudgeTruth']['preserveTurnOwnership'] is True
    assert any(row['value'] == 'hold_turn_owner' for row in data['continuityNudgeTruth']['states'])
    legend = data['runtimeControls']['telemetryLegend']['continuityNudgeTruth']
    assert legend['bands']['ready'] == 'at most one light continuity nudge may be justified'

    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    assist_data = assist.json()['assist']
    assert assist_data['continuityNudgeTruth']['noFakeTurnAdvance'] is True
