from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.micro_nudge_cooldown_truth import build_micro_nudge_cooldown_truth_manifest, resolve_micro_nudge_cooldown_truth


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v221.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_micro_nudge_cooldown_manifest_and_scene_cause_progression() -> None:
    manifest = build_micro_nudge_cooldown_truth_manifest()
    assert manifest['thresholdsMs']['same_scene_repeat_cooldown'] == 15000
    assert manifest['sceneAwareCooldown'] is True
    assert manifest['causeSensitiveVariation'] is True
    assert manifest['antiRhythmicWaitLoop'] is True

    same_scene_blocked = resolve_micro_nudge_cooldown_truth(
        continuity_nudge_state='bounded_nudge_eligible',
        scene_signature='docks|debt|active',
        cause_key='gm_prep_hold',
        recent_entries=[{'sceneSignature': 'docks|debt|active', 'causeKey': 'gm_prep_hold', 'ageMs': 4000}],
    )
    varied_ready = resolve_micro_nudge_cooldown_truth(
        continuity_nudge_state='bounded_nudge_eligible',
        scene_signature='docks|debt|active',
        cause_key='roll_resolution_hold',
        recent_entries=[{'sceneSignature': 'docks|debt|active', 'causeKey': 'gm_prep_hold', 'ageMs': 7000}],
    )
    loop_guard = resolve_micro_nudge_cooldown_truth(
        continuity_nudge_state='bounded_nudge_eligible',
        scene_signature='docks|debt|active',
        cause_key='scene_transition_hold',
        recent_entries=[
            {'sceneSignature': 'docks|debt|active', 'causeKey': 'gm_prep_hold', 'ageMs': 9000},
            {'sceneSignature': 'docks|debt|active', 'causeKey': 'roll_resolution_hold', 'ageMs': 17000},
        ],
    )

    assert same_scene_blocked['microNudgeCooldownState'] == 'withheld_scene_cooldown'
    assert varied_ready['microNudgeCooldownState'] == 'varied_cause_ready'
    assert varied_ready['allowNudge'] is True
    assert loop_guard['microNudgeCooldownState'] == 'withheld_rhythmic_loop_guard'
    assert loop_guard['allowNudge'] is False


def test_catalog_and_shell_surface_scene_aware_cooldown_without_wait_loop_console_drift(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'varied_cause_ready' for row in payload['microNudgeCooldownTruthStates'])
    assert payload['microNudgeCooldownTruthConfig']['sceneAwareCooldown'] is True
    assert payload['microNudgeCooldownTruthConfig']['antiRhythmicWaitLoop'] is True

    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'withheld_rhythmic_loop_guard' in play_js
    assert 'roll_resolution_hold' in play_js
    assert 'gm_prep_hold' in table_js


def test_gm_regie_and_gm_assist_bundle_surface_micro_nudge_cooldown_truth(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Micro nudge cooldown proof',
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
        'seed': 92,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['microNudgeCooldownTruth']['sceneAwareCooldown'] is True
    assert any(row['value'] == 'withheld_rhythmic_loop_guard' for row in data['microNudgeCooldownTruth']['states'])
    legend = data['runtimeControls']['telemetryLegend']['microNudgeCooldownTruth']
    assert legend['bands']['ready'] == 'one varied micro-nudge may appear if the scene has breathed enough'

    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    assist_data = assist.json()['assist']
    assert assist_data['microNudgeCooldownTruth']['causeSensitiveVariation'] is True
