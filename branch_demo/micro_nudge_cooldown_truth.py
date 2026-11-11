from __future__ import annotations

from copy import deepcopy
from typing import Any

MICRO_NUDGE_COOLDOWN_THRESHOLDS_MS = {
    'same_scene_repeat_cooldown': 15000,
    'cause_shift_min_gap': 4200,
    'scene_loop_window': 32000,
    'max_nudges_per_scene_window': 2,
}

_MICRO_NUDGE_COOLDOWN_ROWS = [
    {'value': 'none', 'label': 'No scene-aware cooldown claim'},
    {'value': 'fresh_scene_ready', 'label': 'Fresh scene nudge ready'},
    {'value': 'varied_cause_ready', 'label': 'Cause-shift variation ready'},
    {'value': 'withheld_scene_cooldown', 'label': 'Withheld by scene cooldown'},
    {'value': 'withheld_rhythmic_loop_guard', 'label': 'Withheld by rhythmic-loop guard'},
]


def micro_nudge_cooldown_rows() -> list[dict[str, str]]:
    return [dict(row) for row in _MICRO_NUDGE_COOLDOWN_ROWS]


def micro_nudge_cooldown_label(state: str) -> str:
    return {
        'none': 'No scene-aware cooldown claim',
        'fresh_scene_ready': 'Fresh scene nudge ready',
        'varied_cause_ready': 'Cause-shift variation ready',
        'withheld_scene_cooldown': 'Withheld by scene cooldown',
        'withheld_rhythmic_loop_guard': 'Withheld by rhythmic-loop guard',
    }.get(str(state or ''), str(state or 'unknown'))


def micro_nudge_cooldown_band(state: str) -> str:
    if state in {'fresh_scene_ready', 'varied_cause_ready'}:
        return 'ready'
    if state in {'withheld_scene_cooldown', 'withheld_rhythmic_loop_guard'}:
        return 'watch'
    return 'idle'


def build_micro_nudge_cooldown_truth_manifest() -> dict[str, Any]:
    return {
        'states': micro_nudge_cooldown_rows(),
        'thresholdsMs': deepcopy(MICRO_NUDGE_COOLDOWN_THRESHOLDS_MS),
        'bands': {
            'idle': 'no cooldown claim needed',
            'watch': 'scene still cooling down or rhythmic wait-loop suppressed',
            'ready': 'one varied micro-nudge may appear if the scene has breathed enough',
        },
        'sceneAwareCooldown': True,
        'causeSensitiveVariation': True,
        'antiRhythmicWaitLoop': True,
        'noFakeTurnAdvance': True,
    }


def _normalize_recent_entries(recent_entries: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for raw in list(recent_entries or []):
        if not isinstance(raw, dict):
            continue
        rows.append({
            'sceneSignature': str(raw.get('sceneSignature') or ''),
            'causeKey': str(raw.get('causeKey') or ''),
            'ageMs': max(0, int(raw.get('ageMs') or 0)),
        })
    rows.sort(key=lambda row: int(row.get('ageMs') or 0))
    return rows


def resolve_micro_nudge_cooldown_truth(
    *,
    continuity_nudge_state: str = 'none',
    scene_signature: str = '',
    cause_key: str = 'long_wait_hold',
    recent_entries: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    continuity_nudge_state = str(continuity_nudge_state or 'none')
    scene_signature = str(scene_signature or '')
    cause_key = str(cause_key or 'long_wait_hold')
    recent = _normalize_recent_entries(recent_entries)
    cfg = MICRO_NUDGE_COOLDOWN_THRESHOLDS_MS

    if continuity_nudge_state != 'bounded_nudge_eligible':
        state = 'none'
        guidance = 'No scene-aware cooldown claim is needed while a continuity nudge is not eligible.'
        allow = False
    else:
        same_scene = [
            row for row in recent
            if row.get('sceneSignature') == scene_signature and int(row.get('ageMs') or 0) < cfg['scene_loop_window']
        ]
        last_same_scene = same_scene[0] if same_scene else None
        if len(same_scene) >= int(cfg['max_nudges_per_scene_window']):
            state = 'withheld_rhythmic_loop_guard'
            guidance = 'The branch withholds another micro-nudge so a long wait does not become a rhythmic loop.'
            allow = False
        elif last_same_scene and str(last_same_scene.get('causeKey') or '') == cause_key and int(last_same_scene.get('ageMs') or 0) < cfg['same_scene_repeat_cooldown']:
            state = 'withheld_scene_cooldown'
            guidance = 'The same scene and same cause are still cooling down, so the wait surface stays primary.'
            allow = False
        elif last_same_scene and str(last_same_scene.get('causeKey') or '') != cause_key and int(last_same_scene.get('ageMs') or 0) >= cfg['cause_shift_min_gap']:
            state = 'varied_cause_ready'
            guidance = 'The cause shifted enough within the same scene, so one varied micro-nudge may appear.'
            allow = True
        elif last_same_scene and str(last_same_scene.get('causeKey') or '') != cause_key:
            state = 'withheld_scene_cooldown'
            guidance = 'The cause shifted, but not enough breathing room has passed yet inside the same scene.'
            allow = False
        else:
            state = 'fresh_scene_ready'
            guidance = 'The scene may accept one fresh micro-nudge because no recent same-scene nudge is still cooling down.'
            allow = True

    return {
        'microNudgeCooldownState': state,
        'microNudgeCooldownLabel': micro_nudge_cooldown_label(state),
        'microNudgeCooldownBand': micro_nudge_cooldown_band(state),
        'guidance': guidance,
        'allowNudge': allow,
        'sceneAwareCooldown': True,
        'causeSensitiveVariation': True,
        'antiRhythmicWaitLoop': True,
        'noFakeTurnAdvance': True,
        'sceneSignature': scene_signature,
        'causeKey': cause_key,
    }
