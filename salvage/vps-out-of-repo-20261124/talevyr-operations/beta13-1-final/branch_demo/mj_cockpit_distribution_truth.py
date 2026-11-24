from __future__ import annotations

from copy import deepcopy
from typing import Any

from branch_demo.director_stack import ROLE_LABELS

ROLE_GROUPS = {
    'world_foundry': ('foundation', 'Foundation'),
    'campaign_architect': ('foundation', 'Foundation'),
    'rules_arbiter': ('rules', 'Rules / arbitration'),
    'perception_dispatcher': ('support', 'Support / perception'),
    'npc_director': ('cast', 'Cast / companions'),
    'companion_director': ('cast', 'Cast / companions'),
    'narrator': ('presentation', 'Presentation'),
    'gm_presenter': ('presentation', 'Presentation'),
}
CONTINUITY_CRITICAL_ROLES = {'gm_presenter', 'narrator', 'npc_director', 'companion_director', 'rules_arbiter'}
TABLE_FACING_ROLES = {'gm_presenter', 'narrator'}


def _bandish(row: dict[str, Any] | None, *keys: str) -> str:
    data = row if isinstance(row, dict) else {}
    for key in keys:
        value = str(data.get(key) or '').strip()
        if value:
            return value
    return ''


def _usable_band(value: str) -> bool:
    return str(value or '') in {'ready', 'watch'}


def _warning(code: str, severity: str, text: str, *, source: str = 'mj_cockpit_distribution_truth') -> dict[str, Any]:
    return {'code': code, 'severity': severity, 'text': text, 'source': source}


def build_mj_cockpit_distribution_truth(
    *,
    director_roles: list[dict[str, Any]] | None,
    provider_pool: list[dict[str, Any]] | None,
    provider_routing_mode: str,
    slot_readiness_rows: list[dict[str, Any]] | None,
    slot_launch_reachability_rows: list[dict[str, Any]] | None,
    slot_runtime_reachability_rows: list[dict[str, Any]] | None,
    slot_model_truth_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    roles = [row for row in (director_roles or []) if isinstance(row, dict)]
    provider_rows = [row for row in (provider_pool or []) if isinstance(row, dict)]
    readiness_by_slot = {str(row.get('slotId') or ''): row for row in (slot_readiness_rows or []) if isinstance(row, dict)}
    launch_reachability_by_slot = {str(row.get('slotId') or ''): row for row in (slot_launch_reachability_rows or []) if isinstance(row, dict)}
    runtime_reachability_by_slot = {str(row.get('slotId') or ''): row for row in (slot_runtime_reachability_rows or []) if isinstance(row, dict)}
    model_truth_by_slot = {str(row.get('slotId') or ''): row for row in (slot_model_truth_rows or []) if isinstance(row, dict)}

    slot_cards: list[dict[str, Any]] = []
    by_slot_roles: dict[str, list[dict[str, Any]]] = {}
    for role_row in roles:
        slot_id = str(role_row.get('slotId') or '')
        by_slot_roles.setdefault(slot_id, []).append(role_row)

    for slot in provider_rows:
        slot_id = str(slot.get('id') or '')
        assigned_roles = by_slot_roles.get(slot_id, [])
        continuity_roles = [str(row.get('role') or '') for row in assigned_roles if str(row.get('role') or '') in CONTINUITY_CRITICAL_ROLES]
        table_roles = [str(row.get('role') or '') for row in assigned_roles if str(row.get('role') or '') in TABLE_FACING_ROLES]
        readiness = readiness_by_slot.get(slot_id, {})
        launch_reachability = launch_reachability_by_slot.get(slot_id, {})
        runtime_reachability = runtime_reachability_by_slot.get(slot_id, {})
        model_truth = model_truth_by_slot.get(slot_id, {})
        slot_cards.append({
            'slotId': slot_id,
            'slotLabel': str(slot.get('label') or slot_id),
            'assignedRoles': [str(row.get('role') or '') for row in assigned_roles],
            'continuityRoleCount': len(continuity_roles),
            'tableFacingRoleCount': len(table_roles),
            'readinessBand': _bandish(readiness, 'readinessBand'),
            'readinessLabel': _bandish(readiness, 'readinessLabel', 'readinessState'),
            'launchReachabilityBand': _bandish(launch_reachability, 'reachabilityBand'),
            'launchReachabilityLabel': _bandish(launch_reachability, 'reachabilityLabel', 'reachabilityState'),
            'runtimeReachabilityBand': _bandish(runtime_reachability, 'reachabilityBand'),
            'runtimeReachabilityLabel': _bandish(runtime_reachability, 'reachabilityLabel', 'reachabilityState'),
            'modelTruthBand': _bandish(model_truth, 'modelTruthBand'),
            'modelTruthLabel': _bandish(model_truth, 'modelTruthLabel', 'modelTruthState'),
            'roleBearingConfidenceBand': _bandish(model_truth, 'roleBearingConfidenceBand'),
            'roleBearingConfidenceLabel': _bandish(model_truth, 'roleBearingConfidenceLabel', 'roleBearingConfidence'),
        })

    role_rows: list[dict[str, Any]] = []
    for role_row in roles:
        role = str(role_row.get('role') or '')
        slot_id = str(role_row.get('slotId') or '')
        group_id, group_label = ROLE_GROUPS.get(role, ('other', 'Other'))
        current_slot_card = next((row for row in slot_cards if row['slotId'] == slot_id), {})
        alternate_slots = []
        for slot_card in slot_cards:
            if slot_card['slotId'] == slot_id:
                continue
            if _usable_band(str(slot_card.get('readinessBand') or '')) and _usable_band(str(slot_card.get('modelTruthBand') or '')):
                alternate_slots.append(slot_card)
        if role not in CONTINUITY_CRITICAL_ROLES:
            fallback_coverage = 'not_needed'
        elif not slot_id:
            fallback_coverage = 'none'
        elif alternate_slots:
            fallback_coverage = 'bounded'
        elif _usable_band(str(current_slot_card.get('runtimeReachabilityBand') or '')) and _usable_band(str(current_slot_card.get('modelTruthBand') or '')):
            fallback_coverage = 'thin'
        else:
            fallback_coverage = 'none'
        role_rows.append({
            'role': role,
            'label': ROLE_LABELS.get(role, role.replace('_', ' ').title()),
            'groupId': group_id,
            'groupLabel': group_label,
            'slotId': slot_id,
            'slotLabel': str(current_slot_card.get('slotLabel') or role_row.get('slotId') or ''),
            'continuityCritical': role in CONTINUITY_CRITICAL_ROLES,
            'tableFacing': role in TABLE_FACING_ROLES,
            'slotReadinessLabel': str(current_slot_card.get('readinessLabel') or ''),
            'slotRuntimeReachabilityLabel': str(current_slot_card.get('runtimeReachabilityLabel') or ''),
            'slotModelTruthLabel': str(current_slot_card.get('modelTruthLabel') or ''),
            'roleBearingConfidenceLabel': str(current_slot_card.get('roleBearingConfidenceLabel') or ''),
            'fallbackCoverage': fallback_coverage,
            'faultContainmentCoverage': 'bounded' if role_row.get('runtimeHints', {}).get('faultContainmentLadder') else 'none',
        })

    role_buckets: list[dict[str, Any]] = []
    for bucket_id, bucket_label in [('foundation', 'Foundation'), ('rules', 'Rules / arbitration'), ('cast', 'Cast / companions'), ('presentation', 'Presentation'), ('support', 'Support / perception')]:
        bucket_roles = [row for row in role_rows if row['groupId'] == bucket_id]
        if not bucket_roles:
            continue
        role_buckets.append({
            'bucketId': bucket_id,
            'bucketLabel': bucket_label,
            'roles': [row['label'] for row in bucket_roles],
            'slots': [row['slotLabel'] for row in bucket_roles if row['slotLabel']],
        })

    warnings: list[dict[str, Any]] = []
    for slot_card in slot_cards:
        if int(slot_card.get('continuityRoleCount') or 0) >= 3:
            warnings.append(_warning(
                'continuity_role_concentration',
                'watch',
                f"{slot_card['slotLabel']} carries {slot_card['continuityRoleCount']} continuity-critical roles. This is still valid, but concentration is now fragile.",
            ))
        if int(slot_card.get('tableFacingRoleCount') or 0) >= 2 and not _usable_band(str(slot_card.get('modelTruthBand') or '')):
            warnings.append(_warning(
                'table_facing_role_fragility',
                'watch',
                f"{slot_card['slotLabel']} currently carries multiple table-facing roles while model-truth confidence stays limited.",
            ))
        if int(slot_card.get('tableFacingRoleCount') or 0) >= 2 and str(slot_card.get('runtimeReachabilityBand') or '') == 'blocked':
            warnings.append(_warning(
                'table_facing_runtime_blocked',
                'blocked',
                f"{slot_card['slotLabel']} still bears table-facing pressure, but the bounded runtime reachability truth is blocked.",
            ))

    for role_row in role_rows:
        if role_row['continuityCritical'] and role_row['fallbackCoverage'] in {'thin', 'none'}:
            warnings.append(_warning(
                'continuity_role_fallback_thin',
                'watch' if role_row['fallbackCoverage'] == 'thin' else 'blocked',
                f"{role_row['label']} on {role_row['slotLabel'] or 'unassigned slot'} has {role_row['fallbackCoverage']} fallback coverage.",
            ))

    if provider_routing_mode == 'manual_per_role':
        blocked_manual = [row for row in role_rows if row['continuityCritical'] and not _usable_band(str(next((card for card in slot_cards if card['slotId'] == row['slotId']), {}).get('runtimeReachabilityBand') or ''))]
        if blocked_manual:
            warnings.append(_warning(
                'manual_routing_fragility',
                'watch',
                'Manual per-role routing is active while at least one continuity-critical role still points to a blocked or uncertain live path.',
            ))

    seen: set[tuple[str, str]] = set()
    deduped_warnings: list[dict[str, Any]] = []
    for row in warnings:
        key = (str(row.get('code') or ''), str(row.get('text') or ''))
        if key in seen:
            continue
        seen.add(key)
        deduped_warnings.append(row)

    operator_summary = {
        'routingMode': provider_routing_mode,
        'slotCount': len(slot_cards),
        'roleCount': len(role_rows),
        'continuityRoleCount': len([row for row in role_rows if row['continuityCritical']]),
        'tableFacingRoleCount': len([row for row in role_rows if row['tableFacing']]),
        'warningCount': len(deduped_warnings),
    }
    return {
        'version': 'mj_cockpit_distribution_truth_v1',
        'operatorSummary': operator_summary,
        'roleBuckets': role_buckets,
        'roleRows': role_rows,
        'slotCards': slot_cards,
        'warnings': deduped_warnings,
        'truthBoundary': 'bounded operator synthesis only; no live metrics or fake telemetry',
    }
