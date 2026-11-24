from __future__ import annotations

from typing import Any


def _row_list(value: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [row for row in (value or []) if isinstance(row, dict)]


def _priority(row: dict[str, Any]) -> int:
    try:
        return int(row.get('priorityRank') or 0)
    except Exception:
        return 0


def _guidance_id(row: dict[str, Any]) -> str:
    return str(row.get('guidanceId') or row.get('flowId') or row.get('openFirstSectionId') or 'followup')


def build_cockpit_followup_stability_truth(
    detail_opening_rows: list[dict[str, Any]] | None,
    why_this_first_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    detail_rows = _row_list(detail_opening_rows)
    why_by_id = {_guidance_id(row): row for row in _row_list(why_this_first_rows)}
    rows: list[dict[str, Any]] = []
    if detail_rows:
        first = detail_rows[0]
        second = detail_rows[1] if len(detail_rows) > 1 else None
        gid = _guidance_id(first)
        why_row = why_by_id.get(gid) or {}
        first_rank = _priority(first)
        second_rank = _priority(second or {}) if second else None
        if second is not None and second_rank == first_rank:
            stability_kind = 'bounded_tie_break'
            stability_text = 'another bounded follow-up is nearly as legitimate; keep this first target unless current truth changes.'
        else:
            stability_kind = 'stable_first_target'
            stability_text = 'this first target is currently stable enough; avoid bouncing to another section unless current truth changes.'
        rows.append({
            'guidanceId': gid,
            'flowId': str(first.get('flowId') or ''),
            'flowKind': str(first.get('flowKind') or ''),
            'label': str(first.get('label') or 'Cockpit follow-up'),
            'openFirstSectionId': str(first.get('openFirstSectionId') or ''),
            'openFirstSectionLabel': str(first.get('openFirstSectionLabel') or ''),
            'reasonKind': str(why_row.get('reasonKind') or ''),
            'stabilityKind': stability_kind,
            'stabilityText': stability_text,
            'boundedTieBreak': stability_kind == 'bounded_tie_break',
            'currentTruthOnly': True,
            'runtimeSuccessNotImplied': True,
        })

    return {
        'version': 'cockpit_followup_stability_truth_v1',
        'followupStabilityDiscipline': {
            'mode': 'bounded_stability_hint_only',
            'maxRows': 1,
            'tieBreakRestraint': True,
            'noGuidanceOscillation': True,
            'currentTruthOnly': True,
            'runtimeSuccessNotImplied': True,
            'truthBoundary': 'bounded follow-up stability hint only; says whether the current first cockpit follow-up should be kept stable or treated as a restrained tie-break, without adding a new workflow or implying runtime success.',
        },
        'followupStabilityRows': rows[:1],
        'followupStabilityCount': min(len(rows), 1),
        'hasFollowupStabilityGuidance': bool(rows),
    }
