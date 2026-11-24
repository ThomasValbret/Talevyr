from __future__ import annotations

from typing import Any


def _priority_lookup(priority_rows: list[dict[str, Any]] | None) -> dict[str, dict[str, Any]]:
    rows = [row for row in (priority_rows or []) if isinstance(row, dict)]
    return {str(row.get('actionId') or ''): row for row in rows if str(row.get('actionId') or '')}


def _preview_lookup(previews: list[dict[str, Any]] | None) -> dict[str, dict[str, Any]]:
    rows = [row for row in (previews or []) if isinstance(row, dict)]
    return {str(row.get('actionId') or ''): row for row in rows if str(row.get('actionId') or '')}


def _next_step_band(priority_band: str, resolved: int, introduced: int) -> str:
    band = str(priority_band or '')
    if band == 'strong_first_look' and resolved >= introduced:
        return 'explicit_review_then_commit'
    if resolved > 0:
        return 'explicit_review_before_commit'
    return 'explicit_hold_or_defer'


def _next_step_summary(next_step_band: str) -> str:
    if next_step_band == 'explicit_review_then_commit':
        return 'Staging only. Review the bounded preview, then commit explicitly if this still looks worthwhile.'
    if next_step_band == 'explicit_review_before_commit':
        return 'Staging only. Inspect the warning delta and role movement first, then decide explicitly whether to commit.'
    return 'Staging only. Keep this as a bounded option unless a deliberate operator decision still justifies a commit.'


def build_cockpit_commit_seam_truth(
    repair_actions: list[dict[str, Any]] | None,
    repair_previews: list[dict[str, Any]] | None,
    repair_priority_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    actions = [row for row in (repair_actions or []) if isinstance(row, dict)]
    preview_by_id = _preview_lookup(repair_previews)
    priority_by_id = _priority_lookup(repair_priority_rows)
    seam_rows: list[dict[str, Any]] = []
    for action in actions:
        action_id = str(action.get('actionId') or '')
        if not action_id:
            continue
        preview = preview_by_id.get(action_id, {})
        priority = priority_by_id.get(action_id, {})
        priority_band = str(priority.get('priorityBand') or '')
        resolved = int(priority.get('resolvedWarningCount') or len([str(code) for code in (preview.get('resolvedWarningCodes') or []) if str(code)]))
        introduced = int(priority.get('introducedWarningCount') or len([str(code) for code in (preview.get('introducedWarningCodes') or []) if str(code)]))
        next_step_band = _next_step_band(priority_band, resolved, introduced)
        seam_rows.append({
            'actionId': action_id,
            'label': str(action.get('label') or action_id or 'repair action'),
            'priorityRank': int(priority.get('priorityRank') or 0),
            'priorityBand': priority_band,
            'stageState': 'staged_not_committed',
            'nextStepBand': next_step_band,
            'nextStepSummary': _next_step_summary(next_step_band),
            'workshopNextStepLabel': 'Save or launch explicitly to commit this staged workshop repair.',
            'liveNextStepLabel': 'Click Apply AI runtime changes explicitly to commit this staged live repair.',
            'nothingLiveChangedYet': True,
            'saveOrApplyStillRequired': True,
            'implicitLiveApplyBlocked': True,
            'runtimeStateStillCurrent': True,
            'noCommitGuarantee': True,
        })
    return {
        'version': 'cockpit_commit_seam_truth_v1',
        'commitSeamDiscipline': {
            'mode': 'explicit_next_step_only',
            'stageDoesNotCommit': True,
            'nothingLiveChangedYet': True,
            'saveOrApplyStillRequired': True,
            'implicitLiveApplyBlocked': True,
            'noCommitGuarantee': True,
            'truthBoundary': 'bounded commit seam only; staged repair remains staged until an explicit save, launch, or runtime apply step is taken',
        },
        'commitSeamRows': seam_rows,
        'commitSeamCount': len(seam_rows),
        'hasExplicitNextStepContract': bool(seam_rows),
    }
