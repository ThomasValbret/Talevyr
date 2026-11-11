from __future__ import annotations

from copy import deepcopy
from typing import Any

WAIT_STATE_THRESHOLDS_MS = {
    'perceptible': 320,
    'sustained': 1800,
    'soft_stall': 4800,
}

_WAIT_STATE_ROWS = [
    {'value': 'none', 'label': 'No wait state'},
    {'value': 'grace_window', 'label': 'Grace window'},
    {'value': 'perceptible_wait', 'label': 'Perceptible wait'},
    {'value': 'sustained_wait', 'label': 'Sustained wait'},
    {'value': 'soft_stall_watch', 'label': 'Soft stall watch'},
]


def wait_state_rows() -> list[dict[str, str]]:
    return [dict(row) for row in _WAIT_STATE_ROWS]


def wait_state_label(state: str) -> str:
    return {
        'none': 'No wait state',
        'grace_window': 'Grace window',
        'perceptible_wait': 'Perceptible wait',
        'sustained_wait': 'Sustained wait',
        'soft_stall_watch': 'Soft stall watch',
    }.get(str(state or ''), str(state or 'unknown'))


def wait_state_band(state: str) -> str:
    if state in {'perceptible_wait', 'sustained_wait', 'soft_stall_watch'}:
        return 'watch'
    if state == 'grace_window':
        return 'idle'
    return 'idle'


def build_turn_wait_truth_manifest() -> dict[str, Any]:
    return {
        'states': wait_state_rows(),
        'thresholdsMs': deepcopy(WAIT_STATE_THRESHOLDS_MS),
        'bands': {
            'idle': 'no visible wait needed yet',
            'watch': 'bounded visible wait only',
        },
        'noFakeProgressTelemetry': True,
        'noModelLeakOnPlaySurface': True,
        'softStallIsHintOnly': True,
    }


def resolve_turn_wait_state(*, elapsed_ms: int | float = 0, pending_count: int = 0) -> dict[str, Any]:
    elapsed = max(0, int(elapsed_ms or 0))
    pending = max(0, int(pending_count or 0))
    if pending <= 0:
        state = 'none'
        visible = False
        soft_stall = False
        pacing_cue = 'no_wait_surface'
        guidance = 'No visible wait guidance is needed when nothing is pending.'
    elif elapsed < WAIT_STATE_THRESHOLDS_MS['perceptible']:
        state = 'grace_window'
        visible = False
        soft_stall = False
        pacing_cue = 'keep_wait_invisible'
        guidance = 'Very short waits should not harden into a visible pacing surface.'
    elif elapsed < WAIT_STATE_THRESHOLDS_MS['sustained']:
        state = 'perceptible_wait'
        visible = True
        soft_stall = False
        pacing_cue = 'show_light_wait_only'
        guidance = 'Show only a light fiction-compatible wait signal, with no fake progress claim.'
    elif elapsed < WAIT_STATE_THRESHOLDS_MS['soft_stall']:
        state = 'sustained_wait'
        visible = True
        soft_stall = False
        pacing_cue = 'hold_continuity_without_progress_bar'
        guidance = 'The wait is now clearly perceptible, but continuity should stay light and non-technical.'
    else:
        state = 'soft_stall_watch'
        visible = True
        soft_stall = True
        pacing_cue = 'acknowledge_delay_without_console_language'
        guidance = 'A soft stall hint is justified, but the branch still refuses bars, ETAs, or model-loading theatre.'
    return {
        'waitState': state,
        'waitStateLabel': wait_state_label(state),
        'waitStateBand': wait_state_band(state),
        'elapsedMs': elapsed,
        'visible': visible,
        'softStall': soft_stall,
        'pacingCue': pacing_cue,
        'noFakeProgressTelemetry': True,
        'guidance': guidance,
    }
