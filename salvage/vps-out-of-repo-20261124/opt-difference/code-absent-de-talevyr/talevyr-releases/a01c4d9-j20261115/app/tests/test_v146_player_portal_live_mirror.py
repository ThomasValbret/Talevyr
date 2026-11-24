from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_table_portal_html_exposes_live_mirror_surface() -> None:
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    assert 'table-play-section' in html
    assert 'table-transcript' in html
    assert 'table-pending-rolls' in html
    assert 'table-declaration-input' in html
    assert 'Refresh live view' in html


def test_table_portal_js_fetches_live_view_and_rolls() -> None:
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'refreshLiveMirror' in js
    assert '/api/play/sessions/${sid}/view?' in js
    assert '/api/play/sessions/${sid}/sync' in js
    assert '/api/play/sessions/${sid}/action' in js
    assert '/api/play/sessions/${sid}/roll' in js
    assert 'pendingRollRequests' in js
    assert 'scheduleLiveRefresh' in js


def test_manifest_and_docs_expose_player_portal_live_mirror_guide() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_player_portal_live_mirror_guide.md').read_text(encoding='utf-8')
    assert 'playerPortalLiveMirrorGuide' in manifest
    assert 'minimal player mirror' in guide
    assert 'secondary surface' in guide
