from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.wait_texture_reset_truth import (
    build_wait_texture_reset_truth_manifest,
    resolve_wait_texture_reset_truth,
)


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v223.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_manifest_exposes_shared_reset_invariants() -> None:
    manifest = build_wait_texture_reset_truth_manifest()
    assert manifest['sceneBoundaryAware'] is True
    assert manifest['continuityBoundaryAware'] is True
    assert manifest['noCarryoverWaitVoice'] is True
    assert manifest['resetSceneScopedHistory'] is True
    assert {row['value'] for row in manifest['states']} >= {
        'none',
        'scene_break_reset',
        'continuity_boundary_reset',
        'carryover_wait_voice_blocked',
    }


def test_scene_break_and_continuity_boundary_reset_rules() -> None:
    blocked = resolve_wait_texture_reset_truth(
        scene_break=True,
        previous_hint_owner='micro_nudge',
        wait_visible=False,
    )
    dissolved = resolve_wait_texture_reset_truth(
        continuity_boundary=True,
        previous_hint_owner='continuity_watch',
        current_hint_owner='wait_surface',
        wait_visible=True,
    )

    assert blocked['waitTextureResetState'] == 'carryover_wait_voice_blocked'
    assert blocked['resetHistory'] is True
    assert blocked['clearCarryoverWaitVoice'] is True
    assert dissolved['waitTextureResetState'] == 'continuity_boundary_reset'
    assert dissolved['resetHistory'] is False
    assert dissolved['clearCarryoverWaitVoice'] is True


def test_catalog_and_shell_surfaces_expose_wait_texture_reset_truth() -> None:
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'waitTextureResetConfig' in play_js
    assert 'waitTextureResetConfig' in table_js
    assert 'carryover_wait_voice_blocked' in play_js
    assert 'continuity_boundary_reset' in table_js


def test_catalog_exposes_wait_texture_reset_states(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'scene_break_reset' for row in payload['waitTextureResetStates'])
    assert payload['waitTextureResetConfig']['noCarryoverWaitVoice'] is True
