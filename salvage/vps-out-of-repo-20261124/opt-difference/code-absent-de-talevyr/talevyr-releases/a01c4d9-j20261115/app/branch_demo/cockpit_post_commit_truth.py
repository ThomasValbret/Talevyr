from __future__ import annotations

from typing import Any


def _build_summary(event: dict[str, Any]) -> str:
    parts: list[str] = []
    changed_role_count = int(event.get('changedRoleCount') or 0)
    if changed_role_count > 0:
        parts.append(f"{changed_role_count} role mapping(s) updated")
    if bool(event.get('routingModeChanged')):
        parts.append('routing mode updated')
    if bool(event.get('allocationModeChanged')):
        parts.append('allocation mode updated')
    if bool(event.get('runtimePolicyChanged')):
        parts.append('runtime policy updated')
    if bool(event.get('warmRolesChanged')):
        parts.append('warm-role plan updated')
    if bool(event.get('activateRoleRequested')):
        requested = str(event.get('requestedActiveRole') or '')
        parts.append(f"activation request recorded for {requested or 'selected role'}")
    if not parts:
        return 'Explicit commit recorded. Current cockpit truth has been refreshed. Runtime success is not implied.'
    return 'Explicit commit recorded: ' + '; '.join(parts) + '. Runtime success is not implied.'


def build_cockpit_post_commit_truth(commit_event: dict[str, Any] | None) -> dict[str, Any]:
    event = commit_event if isinstance(commit_event, dict) else {}
    rows: list[dict[str, Any]] = []
    if bool(event.get('explicitCommitRecorded')):
        rows.append({
            'ackId': str(event.get('ackId') or 'latest_explicit_commit'),
            'ackKind': str(event.get('ackKind') or 'director_runtime_commit'),
            'label': 'Recent explicit cockpit commit',
            'summary': _build_summary(event),
            'changedRoleCount': int(event.get('changedRoleCount') or 0),
            'changedRoleIds': [str(x) for x in (event.get('changedRoleIds') or []) if str(x)],
            'routingModeChanged': bool(event.get('routingModeChanged')),
            'allocationModeChanged': bool(event.get('allocationModeChanged')),
            'runtimePolicyChanged': bool(event.get('runtimePolicyChanged')),
            'warmRolesChanged': bool(event.get('warmRolesChanged')),
            'activateRoleRequested': bool(event.get('activateRoleRequested')),
            'requestedActiveRole': str(event.get('requestedActiveRole') or ''),
            'stagedStateCleared': True,
            'runtimeSuccessNotImplied': True,
            'currentRuntimeTruthStillAuthoritative': True,
            'noHealthyRuntimeClaim': True,
        })
    return {
        'version': 'cockpit_post_commit_truth_v1',
        'postCommitDiscipline': {
            'mode': 'explicit_ack_only',
            'clearStagedStateAfterCommit': True,
            'runtimeSuccessNotImplied': True,
            'noHealthyRuntimeClaim': True,
            'truthBoundary': 'acknowledges that an explicit cockpit commit happened and that staged markers should clear; does not claim runtime success or healthy execution',
        },
        'postCommitRows': rows,
        'postCommitCount': len(rows),
        'hasRecentExplicitCommit': bool(rows),
    }
