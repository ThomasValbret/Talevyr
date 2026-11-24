from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_table_portal_defaults_to_paper_first_declutter() -> None:
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    assert 'toggle-table-join-details' in html
    assert 'toggle-table-details' in html
    assert 'Optional join preferences' in html
    assert 'Vote utile maintenant' in html
    assert 'table-details-panel' in html
    assert 'table-live-state' in html


def test_table_portal_js_hides_irrelevant_controls_by_phase() -> None:
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'applyTablePortalState' in js
    assert "showVotes && phase === 'world_vote'" in js
    assert "showVotes && phase === 'rules_vote'" in js
    assert "phase === 'character_build' || phase === 'ready_check'" in js
    assert 'The portal remains intentionally light' in js or 'portail reste volontairement léger' in js


def test_generation_manifest_and_docs_expose_paper_first_player_portal_guide() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_paper_first_player_portal_guide.md').read_text(encoding='utf-8')
    assert 'paperFirstPlayerPortalGuide' in manifest
    assert 'player portal' in guide
    assert 'Vote utile maintenant' not in guide
    assert 'secondary surface' in guide
