from __future__ import annotations

from typing import Any


def _row_list(value: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [row for row in (value or []) if isinstance(row, dict)]


def _compress_reason(section_id: str, row: dict[str, Any]) -> tuple[str, str]:
    flow_kind = str(row.get('flowKind') or '')
    if section_id == 'reread' or flow_kind == 'post_commit_acknowledged':
        return (
            'recent_commit_first',
            'a recent explicit commit exists; reread current runtime truth before reopening older staged detail',
        )
    if section_id == 'preview':
        return (
            'staged_preview_first',
            'this seam is still staged only; preview is the quickest bounded detail before any explicit commit step',
        )
    if section_id == 'summary':
        return (
            'snapshot_first',
            'the operator snapshot is the quickest truthful re-entry point before opening deeper cockpit detail',
        )
    return (
        'bounded_followup_first',
        'this is the smallest truthful follow-up block to open first right now',
    )



def build_cockpit_why_this_first_truth(
    detail_opening_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for source in _row_list(detail_opening_rows)[:3]:
        section_id = str(source.get('openFirstSectionId') or '')
        reason_kind, reason_text = _compress_reason(section_id, source)
        rows.append({
            'guidanceId': str(source.get('guidanceId') or source.get('flowId') or section_id or 'why-first'),
            'flowId': str(source.get('flowId') or ''),
            'flowKind': str(source.get('flowKind') or ''),
            'label': str(source.get('label') or 'Cockpit follow-up'),
            'openFirstSectionId': section_id,
            'openFirstSectionLabel': str(source.get('openFirstSectionLabel') or section_id or 'detail block'),
            'reasonKind': reason_kind,
            'reasonText': reason_text,
            'boundedReasonText': True,
            'currentTruthOnly': True,
            'runtimeSuccessNotImplied': True,
        })

    return {
        'version': 'cockpit_why_this_first_truth_v1',
        'whyThisFirstDiscipline': {
            'mode': 'bounded_reason_only',
            'maxReasonRows': 3,
            'boundedReasonText': True,
            'noDetailDuplication': True,
            'currentTruthOnly': True,
            'runtimeSuccessNotImplied': True,
            'truthBoundary': 'bounded why-this-first reason text only; adds a short reason for the already selected follow-up block without duplicating the block content or implying runtime success',
        },
        'whyThisFirstRows': rows,
        'whyThisFirstCount': len(rows),
        'hasWhyThisFirstGuidance': bool(rows),
    }
