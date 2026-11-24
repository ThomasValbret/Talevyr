from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_play_shell_defaults_to_paper_first_declutter() -> None:
    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    assert 'toggle-setup-panel' in html
    assert 'toggle-table-details' in html
    assert 'toggle-regie-panels' in html
    assert 'Optional play aids' in html
    assert 'composer-aids-panel' in html
    assert 'scene-clocks-block' in html
    assert 'initiative-block' in html
    assert 'secondary-play-block' in html
    assert 'regie-play-block' in html


def test_play_shell_js_gates_visibility_and_hides_setup_in_live_play() -> None:
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'applyPlayShellState' in js
    assert 'applyContextualPlayVisibility' in js
    assert "show-play-setup" in js
    assert "show-table-details" in js
    assert "show-regie-panels" in js
    assert 'Free declaration is primary here. Structured aids stay secondary and can remain folded.' in js
    assert "if (state.ui.showRegie)" in js


def test_generation_manifest_and_docs_expose_paper_first_play_shell_guide() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_paper_first_play_shell_guide.md').read_text(encoding='utf-8')
    assert 'paperFirstPlayShellGuide' in manifest
    assert 'paper-first JDR shell' in guide
    assert 'Optional play aids' in guide
