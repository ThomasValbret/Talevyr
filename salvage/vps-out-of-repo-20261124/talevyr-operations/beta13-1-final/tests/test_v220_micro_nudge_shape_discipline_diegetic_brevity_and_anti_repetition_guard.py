from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.micro_nudge_shape_truth import build_micro_nudge_shape_truth_manifest, resolve_micro_nudge_shape_truth


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v220.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_micro_nudge_shape_manifest_and_repeat_guard_stay_light() -> None:
    manifest = build_micro_nudge_shape_truth_manifest()
    assert manifest['thresholdsMs']['repeat_cooldown'] == 11000
    assert manifest['diegeticOnly'] is True
    assert manifest['preferBrevityOverExplanation'] is True
    assert manifest['antiRepetitionGuard'] is True

    quiet = resolve_micro_nudge_shape_truth(continuity_nudge_state='hold_turn_owner', active_actor_id='player_1')
    first = resolve_micro_nudge_shape_truth(continuity_nudge_state='bounded_nudge_eligible', active_actor_id='player_1', lang='fr')
    repeated = resolve_micro_nudge_shape_truth(
        continuity_nudge_state='bounded_nudge_eligible',
        active_actor_id='player_1',
        lang='fr',
        last_line=first['line'],
        last_line_elapsed_ms=4000,
    )

    assert quiet['microNudgeShapeState'] == 'keep_wait_surface_only'
    assert first['microNudgeShapeState'] == 'one_breath_diegetic_nudge'
    assert repeated['microNudgeShapeState'] == 'withheld_repeat_guard'
    assert len(first['line']) <= first['maxChars']
    assert len(first['line'].split()) <= first['maxWords']
    assert repeated['line'] == ''


def test_catalog_and_shell_expose_micro_nudge_shape_truth_without_console_drift(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'one_breath_diegetic_nudge' for row in payload['microNudgeShapeTruthStates'])
    assert payload['microNudgeShapeTruthConfig']['diegeticOnly'] is True
    assert payload['microNudgeShapeTruthConfig']['antiRepetitionGuard'] is True

    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'lineBanks' in play_js
    assert 'lineBanks' in table_js
    assert 'long_wait_hold' in play_js
    assert 'long_wait_hold' in table_js
    assert 'withheld_repeat_guard' in play_js
    assert 'withheld_repeat_guard' in table_js


def test_gm_regie_and_gm_assist_bundle_surface_micro_nudge_shape_truth(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Micro nudge proof',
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
        'seed': 90,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['microNudgeShapeTruth']['diegeticOnly'] is True
    assert any(row['value'] == 'withheld_repeat_guard' for row in data['microNudgeShapeTruth']['states'])
    legend = data['runtimeControls']['telemetryLegend']['microNudgeShapeTruth']
    assert legend['bands']['ready'] == 'one brief diegetic micro-nudge may be shown once'

    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    assist_data = assist.json()['assist']
    assert assist_data['microNudgeShapeTruth']['antiRepetitionGuard'] is True
