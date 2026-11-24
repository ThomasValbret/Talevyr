from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.wait_voice_reentry_truth import build_wait_voice_reentry_truth_manifest, resolve_wait_voice_reentry_truth


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v224.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_wait_voice_reentry_manifest_and_reset_reentry_rules() -> None:
    manifest = build_wait_voice_reentry_truth_manifest()
    assert manifest['sharedAcrossPlayAndTable'] is True
    assert manifest['freshWaitVoiceAfterReset'] is True
    assert manifest['firstHintRestraint'] is True
    assert manifest['noResumedCadence'] is True

    restrained = resolve_wait_voice_reentry_truth(
        wait_texture_reset_state='scene_break_reset',
        wait_state='perceptible_wait',
        proposed_hint_owner='continuity_watch',
        previous_reset_hint_owner='continuity_watch',
        elapsed_since_reset_ms=1200,
    )
    blocked = resolve_wait_voice_reentry_truth(
        wait_texture_reset_state='carryover_wait_voice_blocked',
        wait_state='soft_stall_watch',
        proposed_hint_owner='micro_nudge',
        previous_reset_hint_owner='micro_nudge',
        elapsed_since_reset_ms=4000,
    )
    ready = resolve_wait_voice_reentry_truth(
        wait_texture_reset_state='scene_break_reset',
        wait_state='soft_stall_watch',
        proposed_hint_owner='micro_nudge',
        previous_reset_hint_owner='continuity_watch',
        elapsed_since_reset_ms=12000,
    )

    assert restrained['waitVoiceReentryState'] == 'first_hint_restrained'
    assert restrained['allowProposedOwner'] is False
    assert blocked['waitVoiceReentryState'] == 'resumed_cadence_blocked'
    assert blocked['fallbackHintOwner'] == 'wait_surface'
    assert ready['waitVoiceReentryState'] == 'fresh_wait_voice_ready'
    assert ready['allowProposedOwner'] is True


def test_catalog_and_shell_surfaces_expose_wait_voice_reentry_truth() -> None:
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'waitVoiceReentryConfig' in play_js
    assert 'waitVoiceReentryConfig' in table_js
    assert 'first_hint_restrained' in play_js
    assert 'resumed_cadence_blocked' in table_js
    assert 'lastWaitVoiceResetAt' in play_js
    assert 'lastWaitVoiceResetOwner' in table_js


def test_gm_regie_and_assist_surface_expose_wait_voice_reentry_truth(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'fresh_wait_voice_ready' for row in payload['waitVoiceReentryStates'])
    assert payload['waitVoiceReentryConfig']['noResumedCadence'] is True

    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Wait voice reentry proof',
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
        'seed': 102,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['waitVoiceReentryTruth']['freshWaitVoiceAfterReset'] is True
    assert data['runtimeControls']['telemetryLegend']['waitVoiceReentryTruth']['firstHintRestraint'] is True

    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    assist_data = assist.json()['assist']
    assert assist_data['waitVoiceReentryTruth']['noResumedCadence'] is True
