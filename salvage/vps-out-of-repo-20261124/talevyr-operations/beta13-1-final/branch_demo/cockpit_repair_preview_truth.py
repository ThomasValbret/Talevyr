from __future__ import annotations

from typing import Any

CONTINUITY_CRITICAL_ROLES = {'gm_presenter', 'narrator', 'npc_director', 'companion_director', 'rules_arbiter'}
TABLE_FACING_ROLES = {'gm_presenter', 'narrator'}


def _usable_band(value: str) -> bool:
    return str(value or '') in {'ready', 'watch'}


def _normalize_slot_cards(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    rows = [row for row in (snapshot.get('slotCards') or []) if isinstance(row, dict)]
    out: list[dict[str, Any]] = []
    for row in rows:
        out.append({
            'slotId': str(row.get('slotId') or ''),
            'slotLabel': str(row.get('slotLabel') or row.get('slotId') or ''),
            'readinessBand': str(row.get('readinessBand') or ''),
            'readinessLabel': str(row.get('readinessLabel') or ''),
            'launchReachabilityBand': str(row.get('launchReachabilityBand') or ''),
            'launchReachabilityLabel': str(row.get('launchReachabilityLabel') or ''),
            'runtimeReachabilityBand': str(row.get('runtimeReachabilityBand') or ''),
            'runtimeReachabilityLabel': str(row.get('runtimeReachabilityLabel') or ''),
            'modelTruthBand': str(row.get('modelTruthBand') or ''),
            'modelTruthLabel': str(row.get('modelTruthLabel') or ''),
            'roleBearingConfidenceLabel': str(row.get('roleBearingConfidenceLabel') or ''),
        })
    return out


def _recompute(snapshot: dict[str, Any], patch: dict[str, str]) -> dict[str, Any]:
    slot_cards = _normalize_slot_cards(snapshot)
    by_slot = {str(row.get('slotId') or ''): row for row in slot_cards}
    source_role_rows = [row for row in (snapshot.get('roleRows') or []) if isinstance(row, dict)]
    role_rows: list[dict[str, Any]] = []
    for row in source_role_rows:
        role = str(row.get('role') or '')
        slot_id = str(patch.get(role) or row.get('slotId') or '')
        role_rows.append({
            'role': role,
            'label': str(row.get('label') or role.replace('_', ' ').title()),
            'groupId': str(row.get('groupId') or ''),
            'groupLabel': str(row.get('groupLabel') or ''),
            'slotId': slot_id,
            'slotLabel': str((by_slot.get(slot_id) or {}).get('slotLabel') or slot_id),
            'continuityCritical': bool(row.get('continuityCritical')),
            'tableFacing': bool(row.get('tableFacing')),
            'faultContainmentCoverage': str(row.get('faultContainmentCoverage') or 'none'),
        })

    for slot_card in slot_cards:
        slot_id = str(slot_card.get('slotId') or '')
        assigned = [row for row in role_rows if str(row.get('slotId') or '') == slot_id]
        slot_card['assignedRoles'] = [str(row.get('role') or '') for row in assigned]
        slot_card['continuityRoleCount'] = len([row for row in assigned if bool(row.get('continuityCritical'))])
        slot_card['tableFacingRoleCount'] = len([row for row in assigned if bool(row.get('tableFacing'))])

    for row in role_rows:
        if not bool(row.get('continuityCritical')):
            row['fallbackCoverage'] = 'not_needed'
            continue
        slot_id = str(row.get('slotId') or '')
        current_slot = by_slot.get(slot_id, {})
        alternates = [
            card for card in slot_cards
            if str(card.get('slotId') or '') != slot_id
            and _usable_band(str(card.get('readinessBand') or ''))
            and _usable_band(str(card.get('modelTruthBand') or ''))
        ]
        if not slot_id:
            row['fallbackCoverage'] = 'none'
        elif alternates:
            row['fallbackCoverage'] = 'bounded'
        elif _usable_band(str(current_slot.get('runtimeReachabilityBand') or '')) and _usable_band(str(current_slot.get('modelTruthBand') or '')):
            row['fallbackCoverage'] = 'thin'
        else:
            row['fallbackCoverage'] = 'none'
        row['slotLabel'] = str(current_slot.get('slotLabel') or row.get('slotId') or '')

    warnings: list[dict[str, Any]] = []
    for slot_card in slot_cards:
        if int(slot_card.get('continuityRoleCount') or 0) >= 3:
            warnings.append({'code': 'continuity_role_concentration', 'severity': 'watch', 'text': f"{slot_card['slotLabel']} carries {slot_card['continuityRoleCount']} continuity-critical roles."})
        if int(slot_card.get('tableFacingRoleCount') or 0) >= 2 and str(slot_card.get('modelTruthBand') or '') != 'ready':
            warnings.append({'code': 'table_facing_role_fragility', 'severity': 'watch', 'text': f"{slot_card['slotLabel']} carries multiple table-facing roles while model-truth confidence stays limited."})
        if int(slot_card.get('tableFacingRoleCount') or 0) >= 2 and str(slot_card.get('runtimeReachabilityBand') or '') == 'blocked':
            warnings.append({'code': 'table_facing_runtime_blocked', 'severity': 'blocked', 'text': f"{slot_card['slotLabel']} still bears table-facing pressure, but the live reachable path looks blocked."})

    for row in role_rows:
        if bool(row.get('continuityCritical')) and str(row.get('fallbackCoverage') or '') in {'thin', 'none'}:
            fallback = str(row.get('fallbackCoverage') or '')
            warnings.append({'code': 'continuity_role_fallback_thin', 'severity': 'watch' if fallback == 'thin' else 'blocked', 'text': f"{row['label']} on {row['slotLabel'] or 'unassigned slot'} has {fallback} fallback coverage."})

    routing_mode = str(((snapshot.get('operatorSummary') or {}).get('routingMode')) or '')
    if routing_mode == 'manual_per_role' and any(bool(row.get('continuityCritical')) and str(row.get('fallbackCoverage') or '') == 'none' for row in role_rows):
        warnings.append({'code': 'manual_routing_fragility', 'severity': 'watch', 'text': 'Manual per-role routing is active while at least one continuity-critical role still points to a blocked or uncertain live path.'})

    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, Any]] = []
    for row in warnings:
        key = (str(row.get('code') or ''), str(row.get('text') or ''))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)

    return {
        'roleRows': role_rows,
        'slotCards': slot_cards,
        'warnings': deduped,
        'operatorSummary': {
            'routingMode': routing_mode,
            'warningCount': len(deduped),
        },
    }


def _build_role_move_rows(before: dict[str, Any], after: dict[str, Any]) -> list[dict[str, Any]]:
    before_roles = {str(row.get('role') or ''): row for row in (before.get('roleRows') or []) if isinstance(row, dict)}
    after_roles = {str(row.get('role') or ''): row for row in (after.get('roleRows') or []) if isinstance(row, dict)}
    out: list[dict[str, Any]] = []
    for role, after_row in after_roles.items():
        before_row = before_roles.get(role, {})
        before_slot = str(before_row.get('slotId') or '')
        after_slot = str(after_row.get('slotId') or '')
        if before_slot == after_slot:
            continue
        out.append({
            'role': role,
            'label': str(after_row.get('label') or role.replace('_', ' ').title()),
            'groupLabel': str(after_row.get('groupLabel') or ''),
            'fromSlotId': before_slot,
            'fromSlotLabel': str(before_row.get('slotLabel') or before_slot),
            'toSlotId': after_slot,
            'toSlotLabel': str(after_row.get('slotLabel') or after_slot),
            'continuityCritical': bool(after_row.get('continuityCritical')),
            'tableFacing': bool(after_row.get('tableFacing')),
        })
    return out


def _build_pressure_delta_rows(before: dict[str, Any], after: dict[str, Any], role_move_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    before_slots = {str(row.get('slotId') or ''): row for row in (before.get('slotCards') or []) if isinstance(row, dict)}
    after_slots = {str(row.get('slotId') or ''): row for row in (after.get('slotCards') or []) if isinstance(row, dict)}
    touched_slot_ids = {str(row.get('fromSlotId') or '') for row in role_move_rows} | {str(row.get('toSlotId') or '') for row in role_move_rows}
    touched_slot_ids.discard('')
    out: list[dict[str, Any]] = []
    for slot_id in sorted(touched_slot_ids):
        before_row = before_slots.get(slot_id, {})
        after_row = after_slots.get(slot_id, {})
        continuity_before = int(before_row.get('continuityRoleCount') or 0)
        continuity_after = int(after_row.get('continuityRoleCount') or 0)
        table_before = int(before_row.get('tableFacingRoleCount') or 0)
        table_after = int(after_row.get('tableFacingRoleCount') or 0)
        if continuity_before == continuity_after and table_before == table_after:
            continue
        out.append({
            'slotId': slot_id,
            'slotLabel': str(after_row.get('slotLabel') or before_row.get('slotLabel') or slot_id),
            'continuityBefore': continuity_before,
            'continuityAfter': continuity_after,
            'tableFacingBefore': table_before,
            'tableFacingAfter': table_after,
        })
    return out


def _distribution_summary(role_move_rows: list[dict[str, Any]]) -> str:
    if not role_move_rows:
        return 'Preview only: no role-distribution change is visible from the current staged repair.'
    bits = []
    for row in role_move_rows[:2]:
        bits.append(f"{row.get('label') or 'role'} {row.get('fromSlotLabel') or row.get('fromSlotId') or '∅'} → {row.get('toSlotLabel') or row.get('toSlotId') or '∅'}")
    extra = len(role_move_rows) - len(bits)
    suffix = f" (+{extra} more)" if extra > 0 else ''
    return f"Preview only: static routing preview suggests {'; '.join(bits)}{suffix}."


def _pressure_summary(pressure_delta_rows: list[dict[str, Any]]) -> str:
    if not pressure_delta_rows:
        return 'Static glimpse only: no bounded pressure redistribution is visible from the current staged repair.'
    bits = []
    for row in pressure_delta_rows[:2]:
        bits.append(
            f"{row.get('slotLabel') or row.get('slotId') or 'slot'} continuity {int(row.get('continuityBefore') or 0)}→{int(row.get('continuityAfter') or 0)}, table-facing {int(row.get('tableFacingBefore') or 0)}→{int(row.get('tableFacingAfter') or 0)}"
        )
    extra = len(pressure_delta_rows) - len(bits)
    suffix = f" (+{extra} more)" if extra > 0 else ''
    return f"Static glimpse only: {'; '.join(bits)}{suffix}."


def build_cockpit_repair_preview_truth(snapshot: dict[str, Any] | None, repair_actions: list[dict[str, Any]] | None) -> dict[str, Any]:
    data = snapshot if isinstance(snapshot, dict) else {}
    actions = [row for row in (repair_actions or []) if isinstance(row, dict)]
    before = _recompute(data, {})
    before_codes = {str(row.get('code') or '') for row in (before.get('warnings') or []) if str(row.get('code') or '')}
    previews: list[dict[str, Any]] = []
    for action in actions:
        patch = action.get('perRoleSlotPatch') if isinstance(action.get('perRoleSlotPatch'), dict) else {}
        patch_map = {str(k): str(v) for k, v in patch.items() if str(k) and str(v)}
        after = _recompute(data, patch_map)
        after_codes = {str(row.get('code') or '') for row in (after.get('warnings') or []) if str(row.get('code') or '')}
        resolved = sorted(before_codes - after_codes)
        introduced = sorted(after_codes - before_codes)
        unchanged = sorted(before_codes & after_codes)
        role_move_rows = _build_role_move_rows(before, after)
        pressure_delta_rows = _build_pressure_delta_rows(before, after, role_move_rows)
        if resolved and not introduced:
            delta_kind = 'warning_reduction'
            delta_summary = f"Preview only: this staged repair would likely clear {len(resolved)} bounded warning(s) from the current cockpit snapshot."
        elif resolved and introduced:
            delta_kind = 'mixed_delta'
            delta_summary = f"Preview only: this staged repair would likely trade {len(resolved)} warning(s) for {len(introduced)} other warning(s) in the current cockpit snapshot."
        elif introduced:
            delta_kind = 'risk_shift'
            delta_summary = f"Preview only: this staged repair would likely introduce {len(introduced)} new bounded warning(s) in the current cockpit snapshot."
        else:
            delta_kind = 'no_visible_warning_delta'
            delta_summary = 'Preview only: no bounded warning delta is visible from the current cockpit snapshot.'
        previews.append({
            'actionId': str(action.get('actionId') or ''),
            'label': str(action.get('label') or action.get('actionId') or 'repair action'),
            'rolesTouched': [str(item) for item in (action.get('rolesTouched') or []) if str(item)],
            'warningCountBefore': int((before.get('operatorSummary') or {}).get('warningCount') or 0),
            'warningCountAfter': int((after.get('operatorSummary') or {}).get('warningCount') or 0),
            'resolvedWarningCodes': resolved,
            'introducedWarningCodes': introduced,
            'unchangedWarningCodes': unchanged,
            'deltaKind': delta_kind,
            'deltaSummary': delta_summary,
            'roleMoveRows': role_move_rows,
            'pressureDeltaRows': pressure_delta_rows,
            'distributionSummary': _distribution_summary(role_move_rows),
            'pressureSummary': _pressure_summary(pressure_delta_rows),
            'noOutcomeGuarantee': True,
            'currentTruthOnly': True,
            'runtimeApplyNotImplied': True,
            'noRuntimeSimulation': True,
        })

    return {
        'version': 'cockpit_repair_preview_truth_v1',
        'previewDiscipline': {
            'mode': 'warning_delta_only',
            'noOutcomeGuarantee': True,
            'currentTruthOnly': True,
            'runtimeApplyNotImplied': True,
            'noRuntimeSimulation': True,
            'roleDistributionPreview': 'static_reassignment_only',
            'pressureRedistributionPreview': 'bounded_glimpse_only',
            'truthBoundary': 'bounded staged-repair preview only; warning deltas and redistribution glimpses come from current cockpit truth and do not simulate runtime outcome',
        },
        'repairPreviews': previews,
        'previewCount': len(previews),
    }
