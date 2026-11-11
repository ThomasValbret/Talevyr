from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_table_view_exposes_dice_policy_without_cockpit_growth() -> None:
    engine = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    assert 'def _table_dice_policy' in engine
    assert 'freeRollsAllowed' in engine
    assert 'firstResponderWins' in engine
    assert 'tableDicePolicy' in engine
    assert 'staleFirstFollowup' in engine  # existing cockpit layer remains, but this pass adds no new cockpit helper.
    assert 'cockpit_v239' not in engine


def test_player_table_join_recovery_and_join_code_prefill_are_client_side() -> None:
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'function hasCurrentSeatClaim' in js
    assert "return currentPhase() === 'in_play'" in js
    assert 'els.sendDeclaration.disabled = !currentActorId()' in js
    assert 'window.localStorage.removeItem(\'play_table_seat\')' in js
    assert "params.get('joinCode') || params.get('code')" in js
    assert 'els.joinCode.value = joinCode' in js


def test_table_free_dice_lock_when_mj_ai_roll_request_is_pending() -> None:
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert 'function applyDiceControlState' in js
    assert 'tabletop-consequence-dice-pending' in js
    assert 'button.disabled = consequencePending' in js
    assert 'els.freeRollCustom.disabled = consequencePending' in js
    assert 'frontend_requested_roll' in js
    assert 'die-consequence' in js
    assert 'die-free' in js
    assert 'tabletop-consequence-dice-pending' in css
    assert '.die.die-consequence' in css
    assert '.die.die-free' in css


def test_operator_lobby_link_can_include_join_code_for_real_player_entry() -> None:
    engine = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'tableUrlWithCode' in engine
    assert '&joinCode=' in play_js
