from __future__ import annotations

from copy import deepcopy
from typing import Any

_WAIT_TEXTURE_RESET_ROWS = [
    {'value': 'none', 'label': 'No wait-texture reset claim'},
    {'value': 'scene_break_reset', 'label': 'Scene-break reset'},
    {'value': 'continuity_boundary_reset', 'label': 'Continuity-boundary reset'},
    {'value': 'carryover_wait_voice_blocked', 'label': 'Carryover wait voice blocked'},
]

_WAIT_TEXTURE_RESET_THRESHOLDS_MS = {
    'wait_visibility_floor': 2200,
}


def wait_texture_reset_rows() -> list[dict[str, str]]:
    return [dict(row) for row in _WAIT_TEXTURE_RESET_ROWS]


def wait_texture_reset_label(state: str) -> str:
    return {
        'none': 'No wait-texture reset claim',
        'scene_break_reset': 'Scene-break reset',
        'continuity_boundary_reset': 'Continuity-boundary reset',
        'carryover_wait_voice_blocked': 'Carryover wait voice blocked',
    }.get(str(state or ''), str(state or 'unknown'))


def wait_texture_reset_band(state: str) -> str:
    if state in {'scene_break_reset', 'continuity_boundary_reset', 'carryover_wait_voice_blocked'}:
        return 'watch'
    return 'idle'


def build_wait_texture_reset_truth_manifest() -> dict[str, Any]:
    return {
        'states': wait_texture_reset_rows(),
        'thresholdsMs': deepcopy(_WAIT_TEXTURE_RESET_THRESHOLDS_MS),
        'sceneBoundaryAware': True,
        'continuityBoundaryAware': True,
        'noCarryoverWaitVoice': True,
        'resetSceneScopedHistory': True,
        'sharedAcrossPlayAndTable': True,
        'bands': {
            'idle': 'no reset claim needed',
            'watch': 'the shared wait texture is being cleared or blocked from carrying over',
        },
    }


def resolve_wait_texture_reset_truth(
    *,
    scene_break: bool = False,
    continuity_boundary: bool = False,
    wait_visible: bool = False,
    previous_hint_owner: str = '',
    current_hint_owner: str = '',
) -> dict[str, Any]:
    scene_break = bool(scene_break)
    continuity_boundary = bool(continuity_boundary)
    wait_visible = bool(wait_visible)
    previous_hint_owner = str(previous_hint_owner or '')
    current_hint_owner = str(current_hint_owner or '')

    if scene_break and previous_hint_owner and previous_hint_owner != 'wait_surface' and not wait_visible:
        state = 'carryover_wait_voice_blocked'
        guidance = 'A new scene must not inherit the old wait voice once the prior scene has broken.'
        reset_history = True
        clear_carryover_wait_voice = True
    elif scene_break:
        state = 'scene_break_reset'
        guidance = 'A real scene break resets scene-scoped wait-texture history.'
        reset_history = True
        clear_carryover_wait_voice = True
    elif continuity_boundary:
        state = 'continuity_boundary_reset'
        guidance = 'A lighter continuity boundary dissolves the previous wait voice without a large purge.'
        reset_history = False
        clear_carryover_wait_voice = True
    else:
        state = 'none'
        guidance = 'No shared wait-texture reset is needed.'
        reset_history = False
        clear_carryover_wait_voice = False

    return {
        'waitTextureResetState': state,
        'waitTextureResetLabel': wait_texture_reset_label(state),
        'waitTextureResetBand': wait_texture_reset_band(state),
        'guidance': guidance,
        'resetHistory': reset_history,
        'clearCarryoverWaitVoice': clear_carryover_wait_voice,
        'sceneBoundaryAware': True,
        'continuityBoundaryAware': True,
        'noCarryoverWaitVoice': True,
        'sharedAcrossPlayAndTable': True,
        'previousHintOwner': previous_hint_owner,
        'currentHintOwner': current_hint_owner,
    }
