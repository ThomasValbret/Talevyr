from __future__ import annotations

from copy import deepcopy
from typing import Any

CONTINUITY_NUDGE_THRESHOLDS_MS = {
    'eligible_after_long_wait': 7600,
}

_CONTINUITY_NUDGE_ROWS = [
    {'value': 'none', 'label': 'No continuity nudge truth'},
    {'value': 'hold_turn_owner', 'label': 'Hold current turn owner'},
    {'value': 'bounded_nudge_eligible', 'label': 'Bounded continuity nudge eligible'},
    {'value': 'blocked_reaction_window', 'label': 'Blocked by reaction window'},
    {'value': 'blocked_missing_turn_owner', 'label': 'Blocked: missing turn owner'},
]


def continuity_nudge_rows() -> list[dict[str, str]]:
    return [dict(row) for row in _CONTINUITY_NUDGE_ROWS]


def continuity_nudge_label(state: str) -> str:
    return {
        'none': 'No continuity nudge truth',
        'hold_turn_owner': 'Hold current turn owner',
        'bounded_nudge_eligible': 'Bounded continuity nudge eligible',
        'blocked_reaction_window': 'Blocked by reaction window',
        'blocked_missing_turn_owner': 'Blocked: missing turn owner',
    }.get(str(state or ''), str(state or 'unknown'))


def continuity_nudge_band(state: str) -> str:
    if state == 'bounded_nudge_eligible':
        return 'ready'
    if state in {'hold_turn_owner', 'blocked_reaction_window', 'blocked_missing_turn_owner'}:
        return 'watch'
    return 'idle'


def build_continuity_nudge_truth_manifest() -> dict[str, Any]:
    return {
        'states': continuity_nudge_rows(),
        'thresholdsMs': deepcopy(CONTINUITY_NUDGE_THRESHOLDS_MS),
        'bands': {
            'idle': 'no continuity nudge claim needed',
            'watch': 'hold turn ownership without fake turn advance',
            'ready': 'at most one light continuity nudge may be justified',
        },
        'preserveTurnOwnership': True,
        'noFakeTurnAdvance': True,
        'maxOneLightNudge': True,
        'nudgeIsHintOnly': True,
    }


def resolve_continuity_nudge_truth(*, elapsed_ms: int | float = 0, pending_count: int = 0, wait_state: str = 'none', active_actor_id: str = '', reaction_window_open: bool = False) -> dict[str, Any]:
    elapsed = max(0, int(elapsed_ms or 0))
    pending = max(0, int(pending_count or 0))
    wait_state = str(wait_state or 'none')
    active_actor_id = str(active_actor_id or '')
    reaction_window_open = bool(reaction_window_open)

    if pending <= 0:
        state = 'none'
        eligible = False
        cue = 'no_nudge_needed'
        guidance = 'No continuity nudge truth is needed when nothing is pending.'
    elif reaction_window_open:
        state = 'blocked_reaction_window'
        eligible = False
        cue = 'hold_reaction_window'
        guidance = 'A reaction window is open, so the branch keeps turn ownership explicit and refuses any fake turn advance.'
    elif not active_actor_id:
        state = 'blocked_missing_turn_owner'
        eligible = False
        cue = 'hold_without_owner_claim'
        guidance = 'A long wait without a clear turn owner cannot justify a continuity nudge.'
    elif wait_state != 'soft_stall_watch' or elapsed < CONTINUITY_NUDGE_THRESHOLDS_MS['eligible_after_long_wait']:
        state = 'hold_turn_owner'
        eligible = False
        cue = 'hold_current_turn'
        guidance = 'The current turn owner keeps the turn while the branch waits; no fake turn advance is allowed.'
    else:
        state = 'bounded_nudge_eligible'
        eligible = True
        cue = 'single_light_continuity_nudge_only'
        guidance = 'A single light continuity nudge may be justified, but it must preserve turn ownership and must not pretend the turn has advanced.'

    return {
        'continuityNudgeState': state,
        'continuityNudgeLabel': continuity_nudge_label(state),
        'continuityNudgeBand': continuity_nudge_band(state),
        'eligible': eligible,
        'elapsedMs': elapsed,
        'waitState': wait_state,
        'preserveTurnOwnership': True,
        'noFakeTurnAdvance': True,
        'maxOneLightNudge': True,
        'nudgeCue': cue,
        'guidance': guidance,
    }
