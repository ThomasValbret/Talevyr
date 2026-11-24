from __future__ import annotations

from typing import Any


def _rows(value: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [row for row in (value or []) if isinstance(row, dict)]


def _guidance_id(row: dict[str, Any]) -> str:
    return str(row.get('guidanceId') or row.get('flowId') or row.get('openFirstSectionId') or 'followup')


def build_cockpit_stale_first_followup_truth(
    detail_opening_rows: list[dict[str, Any]] | None,
    stale_truth_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    detail_rows = _rows(detail_opening_rows)
    stale_row = _rows(stale_truth_rows)[:1]
    rows: list[dict[str, Any]] = []
    if detail_rows and stale_row:
        first = detail_rows[0]
        stale = stale_row[0]
        bucket = str(stale.get('snapshotAgeBucket') or 'unknown')
        kind = str(stale.get('hintKind') or '')
        if bucket in {'aging', 'stale'} or kind == 'timestamp_missing_no_freshness_claim':
            if kind == 'timestamp_missing_no_freshness_claim':
                text = 'Before opening deeper detail, reread the current operator summary first because no bounded freshness timestamp is available.'
            elif bucket == 'stale':
                text = 'Before opening deeper detail, reread the current operator summary first because this cockpit snapshot may now be stale.'
            else:
                text = 'Reread the current operator summary first if the next operator move matters, then open the bounded detail block already targeted.'
            rows.append({
                'guidanceId': _guidance_id(first),
                'flowId': str(first.get('flowId') or ''),
                'flowKind': str(first.get('flowKind') or ''),
                'label': str(first.get('label') or 'Cockpit follow-up'),
                'openFirstSectionId': str(first.get('openFirstSectionId') or ''),
                'openFirstSectionLabel': str(first.get('openFirstSectionLabel') or ''),
                'staleFirstKind': 'summary_reread_first',
                'staleFirstText': text,
                'noExtraCockpitBranch': True,
                'currentTruthOnly': True,
                'runtimeSuccessNotImplied': True,
            })

    return {
        'version': 'cockpit_stale_first_followup_truth_v1',
        'staleFirstFollowupDiscipline': {
            'mode': 'summary_reread_nudge_only',
            'staleFirstRestraint': True,
            'noExtraCockpitBranch': True,
            'currentTruthOnly': True,
            'runtimeSuccessNotImplied': True,
            'truthBoundary': 'bounded stale-first followup restraint only; if cockpit truth is aging or stale, nudge the operator to reread the current summary first before opening the already targeted detail block, without creating a new cockpit branch.',
        },
        'staleFirstFollowupRows': rows[:1],
        'staleFirstFollowupCount': min(len(rows), 1),
        'hasStaleFirstFollowupGuidance': bool(rows),
    }
