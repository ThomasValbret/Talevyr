from __future__ import annotations

from copy import deepcopy
from typing import Any

MICRO_NUDGE_SHAPE_THRESHOLDS_MS = {
    'repeat_cooldown': 11000,
    'max_chars': 52,
    'max_words': 8,
}

_DIEGETIC_LINES = {
    'fr': [
        'La scène retient son souffle.',
        'Quelque chose reste en suspens.',
        'Le fil tient encore.',
        'Un détail attend encore.',
    ],
    'en': [
        'The scene holds its breath.',
        'Something still hangs in the air.',
        'The thread still holds.',
        'One detail is still waiting.',
    ],
}

_MICRO_NUDGE_SHAPE_ROWS = [
    {'value': 'none', 'label': 'No micro-nudge shape claim'},
    {'value': 'keep_wait_surface_only', 'label': 'Keep wait surface only'},
    {'value': 'one_breath_diegetic_nudge', 'label': 'One-breath diegetic micro-nudge'},
    {'value': 'withheld_repeat_guard', 'label': 'Withheld by anti-repetition guard'},
]


def micro_nudge_shape_rows() -> list[dict[str, str]]:
    return [dict(row) for row in _MICRO_NUDGE_SHAPE_ROWS]


def micro_nudge_shape_label(state: str) -> str:
    return {
        'none': 'No micro-nudge shape claim',
        'keep_wait_surface_only': 'Keep wait surface only',
        'one_breath_diegetic_nudge': 'One-breath diegetic micro-nudge',
        'withheld_repeat_guard': 'Withheld by anti-repetition guard',
    }.get(str(state or ''), str(state or 'unknown'))


def micro_nudge_shape_band(state: str) -> str:
    if state == 'one_breath_diegetic_nudge':
        return 'ready'
    if state in {'keep_wait_surface_only', 'withheld_repeat_guard'}:
        return 'watch'
    return 'idle'


def _line_for_seed(seed: str, *, lang: str = 'fr') -> str:
    lines = list(_DIEGETIC_LINES.get(lang) or _DIEGETIC_LINES['fr'])
    if not lines:
        return ''
    total = sum(ord(ch) for ch in str(seed or ''))
    return str(lines[total % len(lines)])


def build_micro_nudge_shape_truth_manifest() -> dict[str, Any]:
    return {
        'states': micro_nudge_shape_rows(),
        'thresholdsMs': deepcopy(MICRO_NUDGE_SHAPE_THRESHOLDS_MS),
        'bands': {
            'idle': 'no micro-nudge shape claim needed',
            'watch': 'wait truth remains primary or repetition is suppressed',
            'ready': 'one brief diegetic micro-nudge may be shown once',
        },
        'diegeticOnly': True,
        'preferBrevityOverExplanation': True,
        'antiRepetitionGuard': True,
        'noFakeTurnAdvance': True,
        'sampleLines': deepcopy(_DIEGETIC_LINES),
    }


def resolve_micro_nudge_shape_truth(
    *,
    continuity_nudge_state: str = 'none',
    active_actor_id: str = '',
    last_line: str = '',
    last_line_elapsed_ms: int | float = 0,
    lang: str = 'fr',
) -> dict[str, Any]:
    continuity_nudge_state = str(continuity_nudge_state or 'none')
    active_actor_id = str(active_actor_id or '')
    last_line = str(last_line or '')
    last_line_elapsed = max(0, int(last_line_elapsed_ms or 0))
    lang = 'fr' if str(lang or 'fr').lower().startswith('fr') else 'en'

    if continuity_nudge_state != 'bounded_nudge_eligible':
        state = 'keep_wait_surface_only'
        line = ''
        guidance = 'Keep the ordinary wait surface and avoid adding an extra continuity line.'
    else:
        seed = active_actor_id or continuity_nudge_state or 'scene'
        line = _line_for_seed(seed, lang=lang)
        if last_line and line == last_line and last_line_elapsed < MICRO_NUDGE_SHAPE_THRESHOLDS_MS['repeat_cooldown']:
            state = 'withheld_repeat_guard'
            line = ''
            guidance = 'A repeated micro-nudge is withheld so the wait surface does not become a rhythmic loop.'
        else:
            state = 'one_breath_diegetic_nudge'
            guidance = 'At most one short diegetic micro-nudge may appear, with no fake turn advance and no technical wording.'

    return {
        'microNudgeShapeState': state,
        'microNudgeShapeLabel': micro_nudge_shape_label(state),
        'microNudgeShapeBand': micro_nudge_shape_band(state),
        'line': line,
        'guidance': guidance,
        'diegeticOnly': True,
        'preferBrevityOverExplanation': True,
        'antiRepetitionGuard': True,
        'noFakeTurnAdvance': True,
        'maxChars': int(MICRO_NUDGE_SHAPE_THRESHOLDS_MS['max_chars']),
        'maxWords': int(MICRO_NUDGE_SHAPE_THRESHOLDS_MS['max_words']),
        'repeatCooldownMs': int(MICRO_NUDGE_SHAPE_THRESHOLDS_MS['repeat_cooldown']),
    }
