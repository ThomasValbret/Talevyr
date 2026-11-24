from __future__ import annotations

from typing import Any

_HIGH_VALUE_CODES = {
    'table_facing_runtime_blocked',
    'table_facing_role_fragility',
    'continuity_role_concentration',
    'continuity_role_fallback_thin',
}


def _value_band(preview: dict[str, Any]) -> str:
    resolved = [str(code) for code in (preview.get('resolvedWarningCodes') or []) if str(code)]
    introduced = [str(code) for code in (preview.get('introducedWarningCodes') or []) if str(code)]
    high_value_hits = len([code for code in resolved if code in _HIGH_VALUE_CODES])
    if high_value_hits >= 1 or (len(resolved) >= 2 and not introduced):
        return 'high'
    if resolved and len(introduced) <= len(resolved):
        return 'medium'
    return 'low'


def _effort_band(preview: dict[str, Any]) -> str:
    role_moves = [row for row in (preview.get('roleMoveRows') or []) if isinstance(row, dict)]
    table_facing_moves = len([row for row in role_moves if bool(row.get('tableFacing'))])
    if len(role_moves) <= 1 and table_facing_moves == 0:
        return 'low'
    if len(role_moves) <= 1:
        return 'medium'
    return 'medium'


def _priority_band(preview: dict[str, Any]) -> str:
    value = _value_band(preview)
    effort = _effort_band(preview)
    introduced = len([str(code) for code in (preview.get('introducedWarningCodes') or []) if str(code)])
    resolved = len([str(code) for code in (preview.get('resolvedWarningCodes') or []) if str(code)])
    if value == 'high' and effort == 'low' and resolved >= introduced:
        return 'strong_first_look'
    if value in {'high', 'medium'} and resolved:
        return 'consider_next'
    return 'situational_only'


def _effort_value_hint(preview: dict[str, Any]) -> str:
    value = _value_band(preview)
    effort = _effort_band(preview)
    if value == 'high' and effort == 'low':
        return 'Bounded first look: low operator effort for a comparatively strong warning reduction glimpse.'
    if value == 'high' and effort == 'medium':
        return 'Useful staged option: stronger possible warning relief, but inspect the affected role movement before applying.'
    if value == 'medium' and effort == 'low':
        return 'Light staged option: modest improvement with limited operator effort.'
    if value == 'medium':
        return 'Mixed staged option: some value is visible, but inspect the warning trade carefully.'
    return 'Situational only: keep this as a bounded alternative, not as an implied best repair.'


def _sort_key(preview: dict[str, Any]) -> tuple[int, int, int, int, int, str]:
    resolved = [str(code) for code in (preview.get('resolvedWarningCodes') or []) if str(code)]
    introduced = [str(code) for code in (preview.get('introducedWarningCodes') or []) if str(code)]
    role_moves = [row for row in (preview.get('roleMoveRows') or []) if isinstance(row, dict)]
    pressure_rows = [row for row in (preview.get('pressureDeltaRows') or []) if isinstance(row, dict)]
    high_value_hits = len([code for code in resolved if code in _HIGH_VALUE_CODES])
    continuity_gain = len([
        row for row in pressure_rows
        if int(row.get('continuityAfter') or 0) < int(row.get('continuityBefore') or 0)
        or int(row.get('tableFacingAfter') or 0) < int(row.get('tableFacingBefore') or 0)
    ])
    return (
        -high_value_hits,
        -len(resolved),
        len(introduced),
        len(role_moves),
        -continuity_gain,
        str(preview.get('actionId') or ''),
    )


def build_cockpit_repair_priority_truth(
    repair_actions: list[dict[str, Any]] | None,
    repair_previews: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    actions = [row for row in (repair_actions or []) if isinstance(row, dict)]
    previews = [row for row in (repair_previews or []) if isinstance(row, dict)]
    action_by_id = {str(row.get('actionId') or ''): row for row in actions if str(row.get('actionId') or '')}
    ordered = sorted(previews, key=_sort_key)
    rows: list[dict[str, Any]] = []
    for index, preview in enumerate(ordered, start=1):
        action_id = str(preview.get('actionId') or '')
        action = action_by_id.get(action_id, {})
        rows.append({
            'actionId': action_id,
            'label': str(preview.get('label') or action.get('label') or action_id or 'repair action'),
            'priorityRank': index,
            'priorityBand': _priority_band(preview),
            'valueBand': _value_band(preview),
            'effortBand': _effort_band(preview),
            'effortValueHint': _effort_value_hint(preview),
            'resolvedWarningCount': len([str(code) for code in (preview.get('resolvedWarningCodes') or []) if str(code)]),
            'introducedWarningCount': len([str(code) for code in (preview.get('introducedWarningCodes') or []) if str(code)]),
            'rolesTouched': [str(item) for item in (preview.get('rolesTouched') or action.get('rolesTouched') or []) if str(item)],
            'noOptimalRepairClaim': True,
            'currentTruthOnly': True,
            'runtimeOutcomeNotImplied': True,
        })
    return {
        'version': 'cockpit_repair_priority_truth_v1',
        'priorityDiscipline': {
            'mode': 'bounded_operator_hint_only',
            'rankingBasis': 'warning_delta_plus_effort_hint',
            'noOptimalRepairClaim': True,
            'currentTruthOnly': True,
            'runtimeOutcomeNotImplied': True,
            'truthBoundary': 'bounded priority hints only; ranking uses current staged preview truth and does not claim a globally best or runtime-guaranteed repair',
        },
        'priorityRows': rows,
        'priorityCount': len(rows),
    }
