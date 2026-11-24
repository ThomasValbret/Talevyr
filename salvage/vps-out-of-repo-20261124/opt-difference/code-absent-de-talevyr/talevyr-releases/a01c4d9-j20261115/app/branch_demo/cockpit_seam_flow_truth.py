from __future__ import annotations

from typing import Any


def _normalize_commit_rows(commit_seam_rows: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    rows = [row for row in (commit_seam_rows or []) if isinstance(row, dict)]
    return sorted(rows, key=lambda row: (int(row.get('priorityRank') or 9999), str(row.get('actionId') or '')))


def _build_staged_flow_row(row: dict[str, Any]) -> dict[str, Any]:
    label = str(row.get('label') or row.get('actionId') or 'repair action')
    next_step = str(row.get('nextStepSummary') or 'Explicit commit still required before anything changes live.')
    return {
        'flowId': f"staged::{str(row.get('actionId') or label)}",
        'flowKind': 'staged_commit_reread',
        'label': label,
        'stageSummary': 'Staged only.',
        'commitSummary': next_step,
        'rereadSummary': 'After any explicit commit, re-read current runtime truth manually.',
        'singleGlanceSummary': f"Staged only → {next_step} → re-read current runtime truth manually.",
        'sourceSection': 'commit_seam',
        'priorityRank': int(row.get('priorityRank') or 0),
        'currentTruthOnly': True,
        'runtimeSuccessNotImplied': True,
    }



def _build_post_commit_flow_row(post_row: dict[str, Any], reread_row: dict[str, Any] | None) -> dict[str, Any]:
    reread = reread_row if isinstance(reread_row, dict) else {}
    reread_summary = str(reread.get('summary') or 'Re-read current runtime truth manually.')
    reread_label = str(reread.get('label') or 're-read current runtime truth')
    commit_summary = str(post_row.get('summary') or 'Explicit cockpit commit recorded. Runtime success is not implied.')
    return {
        'flowId': f"post_commit::{str(post_row.get('ackId') or 'latest_explicit_commit')}",
        'flowKind': 'post_commit_acknowledged',
        'label': str(post_row.get('label') or 'Recent explicit cockpit commit'),
        'stageSummary': 'The staged markers for that explicit commit should now be treated as cleared.',
        'commitSummary': commit_summary,
        'rereadSummary': reread_summary,
        'singleGlanceSummary': f"Explicit commit recorded → staged markers cleared for that commit → {reread_label}.",
        'sourceSection': 'post_commit_and_reread',
        'priorityRank': 0,
        'currentTruthOnly': True,
        'runtimeSuccessNotImplied': True,
    }



def build_cockpit_seam_flow_truth(
    commit_seam_rows: list[dict[str, Any]] | None,
    post_commit_rows: list[dict[str, Any]] | None,
    post_commit_reread_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    seam_rows = _normalize_commit_rows(commit_seam_rows)
    post_rows = [row for row in (post_commit_rows or []) if isinstance(row, dict)]
    reread_rows = [row for row in (post_commit_reread_rows or []) if isinstance(row, dict)]

    flow_rows: list[dict[str, Any]] = []
    if post_rows:
        flow_rows.append(_build_post_commit_flow_row(post_rows[0], reread_rows[0] if reread_rows else None))
    remaining_slots = max(0, 3 - len(flow_rows))
    for row in seam_rows[:remaining_slots]:
        flow_rows.append(_build_staged_flow_row(row))

    return {
        'version': 'cockpit_seam_flow_truth_v1',
        'seamFlowDiscipline': {
            'mode': 'single_glance_only',
            'compressesSections': ['commit_seam', 'post_commit', 'post_commit_reread'],
            'maxFlowRows': 3,
            'noCockpitBloat': True,
            'currentTruthOnly': True,
            'runtimeSuccessNotImplied': True,
            'truthBoundary': 'bounded single-glance seam flow only; detailed staged, commit, and reread rows remain authoritative if the operator needs to inspect further',
        },
        'seamFlowRows': flow_rows,
        'seamFlowCount': len(flow_rows),
        'hasSingleGlanceSeamFlow': bool(flow_rows),
    }
