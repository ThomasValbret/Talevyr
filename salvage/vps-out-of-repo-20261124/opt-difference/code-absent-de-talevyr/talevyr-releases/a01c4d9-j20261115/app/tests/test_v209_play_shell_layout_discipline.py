from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_play_shell_css_rebalances_prelaunch_width_and_live_header_layout() -> None:
    css = (ROOT / "branch_demo_static" / "play-assets" / "play.css").read_text(encoding="utf-8")
    assert '.grid { display: grid; grid-template-columns: minmax(0, 1fr);' in css
    assert "body.session-live.show-play-setup #main-grid" in css
    assert "grid-template-columns: minmax(460px, 560px) minmax(0, 1fr);" in css
    assert '.hero-actions {' in css
    assert "grid-template-columns: repeat(2, minmax(180px, 1fr));" in css
    assert '.play-header {' in css
    assert '.play-header .pill-row {' in css


def test_play_shell_actor_cards_no_longer_emit_raw_stats_json() -> None:
    js = (ROOT / "branch_demo_static" / "play-assets" / "play.js").read_text(encoding="utf-8")
    assert "function renderActorStatPills(stats)" in js
    assert 'class="cast-stats"' in js
    assert 'class="stat-pill"' in js
    assert "Stats ${escapeHtml(JSON.stringify(row.stats || {}))}" not in js


def test_layout_discipline_docs_exist_and_update_the_shell_guide() -> None:
    guide = (ROOT / "docs" / "jdr_play_shell_width_rebalancing_topbar_untangling_and_overflow_discipline_guide.md").read_text(encoding="utf-8")
    shell_guide = (ROOT / "docs" / "jdr_paper_first_play_shell_guide.md").read_text(encoding="utf-8")
    assert "pre-launch shell" in guide
    assert "top-right navigation cluster" in guide
    assert "right rail actor cards" in guide
    assert "Width and overflow discipline" in shell_guide
