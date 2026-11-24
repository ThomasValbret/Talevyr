from __future__ import annotations

from copy import deepcopy
from typing import Any

_WAIT_TEXTURE_POLICY_ROWS = [
    {'value': 'wait_surface_only', 'label': 'Wait surface only'},
    {'value': 'continuity_watch_only', 'label': 'Continuity watch only'},
    {'value': 'micro_nudge_overlay', 'label': 'Micro-nudge overlay'},
]

_SHARED_LINE_BANKS = {
    'fr': {
        'gm_prep_hold': ['Quelque chose se prépare encore.', 'La scène cherche encore son fil.'],
        'roll_resolution_hold': ['Le sort du jet tient encore.', 'Le résultat se fait attendre.'],
        'delayed_reaction_hold': ['La réaction tarde encore.', 'Le geste appelle encore sa réponse.'],
        'scene_transition_hold': ['La scène n’a pas encore tranché.', 'Le prochain battement tarde encore.'],
        'long_wait_hold': ['La scène retient son souffle.', 'Quelque chose reste en suspens.'],
    },
    'en': {
        'gm_prep_hold': ['Something is still taking shape.', 'The scene is still finding its thread.'],
        'roll_resolution_hold': ['The roll still hangs unresolved.', 'The result is still taking shape.'],
        'delayed_reaction_hold': ['The reaction still hangs back.', 'The move still awaits its answer.'],
        'scene_transition_hold': ['The scene has not tipped yet.', 'The next beat still holds back.'],
        'long_wait_hold': ['The scene holds its breath.', 'Something still hangs in the air.'],
    },
}


def wait_texture_policy_rows() -> list[dict[str, str]]:
    return [dict(row) for row in _WAIT_TEXTURE_POLICY_ROWS]


def build_wait_texture_policy_manifest() -> dict[str, Any]:
    return {
        'states': wait_texture_policy_rows(),
        'hintPriority': ['micro_nudge', 'continuity_watch', 'wait_surface'],
        'lineBanks': deepcopy(_SHARED_LINE_BANKS),
        'sharedAcrossPlayAndTable': True,
        'crossSurfaceNudgeCoherence': True,
        'preferSingleHintOwner': True,
        'noDuelingWaitSurfaces': True,
        'causeKeys': ['gm_prep_hold', 'roll_resolution_hold', 'delayed_reaction_hold', 'scene_transition_hold', 'long_wait_hold'],
        'bands': {
            'idle': 'no explicit wait-texture claim needed',
            'watch': 'one shared wait hint owner stays primary',
            'ready': 'a shared micro-nudge may briefly become the single hint owner',
        },
    }


def resolve_wait_texture_policy(
    *,
    wait_visible: bool = False,
    wait_hint: str = '',
    continuity_state: str = 'none',
    continuity_hint: str = '',
    micro_state: str = 'none',
    micro_line: str = '',
) -> dict[str, Any]:
    wait_visible = bool(wait_visible)
    wait_hint = str(wait_hint or '')
    continuity_state = str(continuity_state or 'none')
    continuity_hint = str(continuity_hint or '')
    micro_state = str(micro_state or 'none')
    micro_line = str(micro_line or '')

    if micro_line and micro_state == 'one_breath_diegetic_nudge':
        return {
            'waitTextureState': 'micro_nudge_overlay',
            'hintOwner': 'micro_nudge',
            'hintText': micro_line,
            'band': 'ready',
            'preferSingleHintOwner': True,
            'noDuelingWaitSurfaces': True,
        }
    if continuity_hint and continuity_state != 'bounded_nudge_eligible':
        return {
            'waitTextureState': 'continuity_watch_only',
            'hintOwner': 'continuity_watch',
            'hintText': continuity_hint,
            'band': 'watch',
            'preferSingleHintOwner': True,
            'noDuelingWaitSurfaces': True,
        }
    return {
        'waitTextureState': 'wait_surface_only' if wait_visible else 'wait_surface_only',
        'hintOwner': 'wait_surface',
        'hintText': wait_hint,
        'band': 'watch' if wait_visible and wait_hint else 'idle',
        'preferSingleHintOwner': True,
        'noDuelingWaitSurfaces': True,
    }
