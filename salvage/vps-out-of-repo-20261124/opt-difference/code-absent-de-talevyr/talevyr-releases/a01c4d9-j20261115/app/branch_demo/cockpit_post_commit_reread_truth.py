from __future__ import annotations

from typing import Any

TABLE_FACING_ROLES = {'gm_presenter', 'narrator'}


def _slot_card_lookup(operator_cockpit: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows = [row for row in (operator_cockpit.get('slotCards') or []) if isinstance(row, dict)] if isinstance(operator_cockpit, dict) else []
    return {str(row.get('slotId') or ''): row for row in rows if str(row.get('slotId') or '')}


def _role_row_lookup(operator_cockpit: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows = [row for row in (operator_cockpit.get('roleRows') or []) if isinstance(row, dict)] if isinstance(operator_cockpit, dict) else []
    return {str(row.get('role') or ''): row for row in rows if str(row.get('role') or '')}


def _join_labels(values: list[str]) -> str:
    items = [str(v) for v in values if str(v)]
    if not items:
        return 'selected runtime truth'
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f'{items[0]} and {items[1]}'
    return ', '.join(items[:-1]) + f', and {items[-1]}'



def build_cockpit_post_commit_reread_truth(
    commit_event: dict[str, Any] | None,
    operator_cockpit: dict[str, Any] | None,
) -> dict[str, Any]:
    event = commit_event if isinstance(commit_event, dict) else {}
    cockpit = operator_cockpit if isinstance(operator_cockpit, dict) else {}
    if not bool(event.get('explicitCommitRecorded')):
        return {
            'version': 'cockpit_post_commit_reread_truth_v1',
            'postCommitRereadDiscipline': {
                'mode': 'manual_reread_only',
                'noAutoVerification': True,
                'currentRuntimeTruthOnly': True,
                'noRuntimeSuccessInference': True,
                'truthBoundary': 'bounded reread guidance only; no automatic verification or success claim',
            },
            'postCommitRereadRows': [],
            'postCommitRereadCount': 0,
            'hasPostCommitRereadGuidance': False,
        }

    role_by_id = _role_row_lookup(cockpit)
    slot_by_id = _slot_card_lookup(cockpit)

    affected_role_ids: list[str] = []
    for value in list(event.get('changedRoleIds') or []) + ([event.get('requestedActiveRole')] if event.get('activateRoleRequested') else []):
        role = str(value or '')
        if role and role not in affected_role_ids:
            affected_role_ids.append(role)

    affected_role_rows = [role_by_id[role] for role in affected_role_ids if role in role_by_id]
    affected_role_labels = [str(row.get('label') or row.get('role') or '') for row in affected_role_rows]
    affected_slot_ids: list[str] = []
    for row in affected_role_rows:
        slot_id = str(row.get('slotId') or '')
        if slot_id and slot_id not in affected_slot_ids:
            affected_slot_ids.append(slot_id)
    affected_slot_cards = [slot_by_id[slot_id] for slot_id in affected_slot_ids if slot_id in slot_by_id]
    affected_slot_labels = [str(card.get('slotLabel') or card.get('slotId') or '') for card in affected_slot_cards]

    rows: list[dict[str, Any]] = []
    rows.append({
        'stepRank': 1,
        'focusKind': 'operator_snapshot',
        'surfaceId': 'cockpit_summary',
        'label': 'Re-read current operator snapshot first',
        'summary': (
            f"Start with the current operator snapshot for {_join_labels(affected_role_labels) if affected_role_labels else 'the touched routing state'}. "
            'This is still a manual reread of current truth, not a verification result.'
        ),
        'targetRoleIds': affected_role_ids,
        'targetSlotIds': affected_slot_ids,
        'noAutoVerification': True,
    })

    if affected_role_rows:
        rows.append({
            'stepRank': 2,
            'focusKind': 'affected_role_rows',
            'surfaceId': 'role_rows',
            'label': 'Then re-read the affected role rows',
            'summary': (
                f"Check current role mapping, fallback coverage, and fault-containment coverage for {_join_labels(affected_role_labels)}. "
                'Treat these rows as the current runtime truth focus after commit.'
            ),
            'targetRoleIds': affected_role_ids,
            'targetSlotIds': affected_slot_ids,
            'noAutoVerification': True,
        })

    runtime_focus_slots = [
        card for card in affected_slot_cards
        if str(card.get('runtimeReachabilityBand') or '') in {'blocked', 'watch'}
    ]
    model_focus_slots = [
        card for card in affected_slot_cards
        if str(card.get('modelTruthBand') or '') not in {'ready', 'watch'} or str(card.get('roleBearingConfidenceBand') or '') not in {'ready', 'watch'}
    ]
    if runtime_focus_slots:
        labels = [str(card.get('slotLabel') or card.get('slotId') or '') for card in runtime_focus_slots]
        rows.append({
            'stepRank': len(rows) + 1,
            'focusKind': 'runtime_reachability',
            'surfaceId': 'slot_runtime_reachability',
            'label': 'Re-read runtime reachability for the touched slots',
            'summary': f"Focus next on runtime reachability for {_join_labels(labels)} before inferring anything from the commit.",
            'targetRoleIds': affected_role_ids,
            'targetSlotIds': [str(card.get('slotId') or '') for card in runtime_focus_slots],
            'noAutoVerification': True,
        })
    elif model_focus_slots:
        labels = [str(card.get('slotLabel') or card.get('slotId') or '') for card in model_focus_slots]
        rows.append({
            'stepRank': len(rows) + 1,
            'focusKind': 'model_truth',
            'surfaceId': 'slot_model_truth',
            'label': 'Re-read model truth for the touched slots',
            'summary': f"Focus next on model-truth and role-bearing confidence for {_join_labels(labels)}. This remains a bounded reread, not a success check.",
            'targetRoleIds': affected_role_ids,
            'targetSlotIds': [str(card.get('slotId') or '') for card in model_focus_slots],
            'noAutoVerification': True,
        })
    elif any(role in TABLE_FACING_ROLES for role in affected_role_ids):
        rows.append({
            'stepRank': len(rows) + 1,
            'focusKind': 'table_facing_role_truth',
            'surfaceId': 'role_rows',
            'label': 'Re-read the table-facing role truth last',
            'summary': 'Because a table-facing role was touched, finish by re-reading its current role row rather than inferring live success from the commit itself.',
            'targetRoleIds': [role for role in affected_role_ids if role in TABLE_FACING_ROLES],
            'targetSlotIds': affected_slot_ids,
            'noAutoVerification': True,
        })

    return {
        'version': 'cockpit_post_commit_reread_truth_v1',
        'postCommitRereadDiscipline': {
            'mode': 'manual_reread_only',
            'noAutoVerification': True,
            'currentRuntimeTruthOnly': True,
            'noRuntimeSuccessInference': True,
            'boundedFocusCount': len(rows),
            'truthBoundary': 'bounded post-commit reread guidance only; operator still needs to inspect current runtime truth manually',
        },
        'postCommitRereadRows': rows,
        'postCommitRereadCount': len(rows),
        'hasPostCommitRereadGuidance': bool(rows),
    }
