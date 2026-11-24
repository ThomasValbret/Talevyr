from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_table_portal_html_exposes_table_preset_roll_focus() -> None:
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    assert 'tabletop-player-portal' in html
    assert 'Preset table · jets visibles animés' in html
    assert 'Plateau de dés visible' in html


def test_table_portal_js_renders_animated_public_dice_faces() -> None:
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'function rollDiceMarkup(last)' in js
    assert 'tabletop-dice-emphasis' in js
    assert 'dice-board tabletop-roll-board' in js
    assert 'Le jet public visible et son animation restent le repère de table' in js


def test_table_portal_css_contains_tabletop_preset_styles() -> None:
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert 'body.tabletop-player-portal' in css
    assert '.tabletop-roll-focus' in css
    assert '.tabletop-dice-emphasis .die' in css
    assert 'table preset' in css


def test_manifest_and_docs_expose_player_portal_table_preset_guide() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_player_portal_table_preset_guide.md').read_text(encoding='utf-8')
    assert 'playerPortalTablePresetGuide' in manifest
    assert 'table-like visual shell' in guide
    assert 'animated public dice faces' in guide
