from __future__ import annotations

from typing import Any


def _row_list(value: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [row for row in (value or []) if isinstance(row, dict)]


def _normalize_section(section_id: str, label: str, reason: str, *, flow_id: str, flow_kind: str, label_text: str, priority_rank: int = 0) -> dict[str, Any]:
    return {
        'guidanceId': f"open::{flow_id}",
        'flowId': flow_id,
        'flowKind': flow_kind,
        'label': label_text,
        'openFirstSectionId': section_id,
        'openFirstSectionLabel': label,
        'whySummary': reason,
        'singleFollowupSummary': f"Open {label} first — {reason}",
        'priorityRank': int(priority_rank or 0),
        'currentTruthOnly': True,
        'runtimeSuccessNotImplied': True,
    }



def build_cockpit_detail_opening_truth(
    seam_flow_rows: list[dict[str, Any]] | None,
    repair_priority_rows: list[dict[str, Any]] | None,
    commit_seam_rows: list[dict[str, Any]] | None,
    post_commit_rows: list[dict[str, Any]] | None,
    post_commit_reread_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    flows = _row_list(seam_flow_rows)
    priority_rows = _row_list(repair_priority_rows)
    commit_rows = _row_list(commit_seam_rows)
    post_rows = _row_list(post_commit_rows)
    reread_rows = _row_list(post_commit_reread_rows)

    top_priority = priority_rows[0] if priority_rows else {}
    commit_first = commit_rows[0] if commit_rows else {}
    post_first = post_rows[0] if post_rows else {}
    reread_first = reread_rows[0] if reread_rows else {}

    rows: list[dict[str, Any]] = []
    for flow in flows[:3]:
        flow_kind = str(flow.get('flowKind') or '')
        flow_id = str(flow.get('flowId') or flow_kind or 'flow')
        label = str(flow.get('label') or 'Cockpit follow-up')
        priority_rank = int(flow.get('priorityRank') or 0)
        if flow_kind == 'post_commit_acknowledged':
            reread_label = str(reread_first.get('label') or 'Post-commit reread guidance')
            reason = 'a recent explicit commit exists, so the next bounded follow-up is to re-read current runtime truth rather than hunt through earlier staged sections'
            rows.append(_normalize_section(
                'reread',
                reread_label,
                reason,
                flow_id=flow_id,
                flow_kind=flow_kind,
                label_text=label,
                priority_rank=0,
            ))
            continue
        if flow_kind == 'staged_commit_reread':
            preview_label = str(top_priority.get('label') or commit_first.get('label') or 'Repair preview')
            reason = 'this flow is still staged only, so the first useful detailed follow-up is the bounded repair preview / priority view rather than the post-commit area'
            rows.append(_normalize_section(
                'preview',
                preview_label,
                reason,
                flow_id=flow_id,
                flow_kind=flow_kind,
                label_text=label,
                priority_rank=priority_rank,
            ))
            continue
        rows.append(_normalize_section(
            'summary',
            'Operator routing snapshot',
            'start from the current bounded cockpit snapshot first',
            flow_id=flow_id,
            flow_kind=flow_kind or 'unknown',
            label_text=label,
            priority_rank=priority_rank,
        ))

    if not rows and (priority_rows or commit_rows or post_rows or reread_rows):
        if post_rows and reread_rows:
            rows.append(_normalize_section(
                'reread',
                str(reread_first.get('label') or 'Post-commit reread guidance'),
                'a recent explicit commit exists, so bounded reread guidance is the most useful detail block to open first',
                flow_id='fallback::post_commit',
                flow_kind='post_commit_acknowledged',
                label_text=str(post_first.get('label') or 'Recent explicit cockpit commit'),
                priority_rank=0,
            ))
        elif priority_rows or commit_rows:
            rows.append(_normalize_section(
                'preview',
                str(top_priority.get('label') or commit_first.get('label') or 'Repair preview'),
                'the staged seam is still unresolved, so bounded preview/priority detail is the first useful follow-up',
                flow_id='fallback::staged',
                flow_kind='staged_commit_reread',
                label_text=str(top_priority.get('label') or commit_first.get('label') or 'Staged repair'),
                priority_rank=int((top_priority or {}).get('priorityRank') or 0),
            ))

    rows = sorted(rows, key=lambda row: (int(row.get('priorityRank') or 0), str(row.get('flowId') or '')))

    return {
        'version': 'cockpit_detail_opening_truth_v1',
        'detailOpeningDiscipline': {
            'mode': 'bounded_followup_targeting_only',
            'maxGuidanceRows': 3,
            'noSectionHunting': True,
            'singleFollowupTarget': True,
            'currentTruthOnly': True,
            'runtimeSuccessNotImplied': True,
            'truthBoundary': 'bounded detail-opening guidance only; tells the operator which cockpit block to open first after the single-glance seam view, without implying runtime success or forcing a workflow',
        },
        'detailOpeningRows': rows[:3],
        'detailOpeningCount': min(len(rows), 3),
        'hasDetailOpeningGuidance': bool(rows),
    }
