from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.wait_texture_policy import build_wait_texture_policy_manifest, resolve_wait_texture_policy


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v222.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_wait_texture_policy_manifest_and_single_hint_owner_priority() -> None:
    manifest = build_wait_texture_policy_manifest()
    assert manifest['sharedAcrossPlayAndTable'] is True
    assert manifest['crossSurfaceNudgeCoherence'] is True
    assert manifest['preferSingleHintOwner'] is True
    assert manifest['noDuelingWaitSurfaces'] is True
    assert manifest['hintPriority'] == ['micro_nudge', 'continuity_watch', 'wait_surface']
    assert manifest['lineBanks']['fr']['long_wait_hold'][0] == 'La scène retient son souffle.'

    micro = resolve_wait_texture_policy(
        wait_visible=True,
        wait_hint='Le monde répond…',
        continuity_state='hold_turn_owner',
        continuity_hint='Le tour en cours reste le même pendant cette attente.',
        micro_state='one_breath_diegetic_nudge',
        micro_line='Quelque chose reste en suspens.',
    )
    continuity = resolve_wait_texture_policy(
        wait_visible=True,
        wait_hint='Le monde répond…',
        continuity_state='hold_turn_owner',
        continuity_hint='Le tour en cours reste le même pendant cette attente.',
        micro_state='keep_wait_surface_only',
        micro_line='',
    )
    wait_only = resolve_wait_texture_policy(
        wait_visible=True,
        wait_hint='Le monde répond…',
        continuity_state='bounded_nudge_eligible',
        continuity_hint='Un très léger rappel peut venir.',
        micro_state='withheld_repeat_guard',
        micro_line='',
    )

    assert micro['waitTextureState'] == 'micro_nudge_overlay'
    assert micro['hintOwner'] == 'micro_nudge'
    assert micro['hintText'] == 'Quelque chose reste en suspens.'
    assert continuity['waitTextureState'] == 'continuity_watch_only'
    assert continuity['hintOwner'] == 'continuity_watch'
    assert wait_only['waitTextureState'] == 'wait_surface_only'
    assert wait_only['hintOwner'] == 'wait_surface'


def test_catalog_and_shell_surface_expose_shared_wait_texture_policy() -> None:
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'waitTexturePolicyConfig' in play_js
    assert 'waitTexturePolicyConfig' in table_js
    assert 'micro_nudge_overlay' in play_js
    assert 'micro_nudge_overlay' in table_js
    assert 'lineBanks' in play_js
    assert 'lineBanks' in table_js
    assert 'long_wait_hold' in play_js
    assert 'long_wait_hold' in table_js


def test_gm_regie_and_assist_surface_wait_texture_policy_truth(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'micro_nudge_overlay' for row in payload['waitTexturePolicyStates'])
    assert payload['waitTexturePolicyConfig']['noDuelingWaitSurfaces'] is True

    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Wait texture proof',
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
        'seed': 96,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['waitTexturePolicy']['sharedAcrossPlayAndTable'] is True
    assert data['runtimeControls']['telemetryLegend']['waitTexturePolicy']['noDuelingWaitSurfaces'] is True

    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    assist_data = assist.json()['assist']
    assert assist_data['waitTexturePolicy']['crossSurfaceNudgeCoherence'] is True
