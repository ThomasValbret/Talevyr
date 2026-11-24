from __future__ import annotations

from copy import deepcopy
from typing import Any

from branch_demo.slot_readiness import CONTINUITY_ROLES, PRESENTATION_ROLES, provider_scope_kind


def slot_model_truth_label(state: str) -> str:
    return {
        'missing_provider': 'Missing provider',
        'missing_model': 'Missing model',
        'blocked_missing_api_key': 'Blocked: missing API key env',
        'blocked_missing_base_url': 'Blocked: missing base URL',
        'configured_unassigned': 'Configured / unassigned',
        'configured_model_only': 'Configured model only',
        'reachable_endpoint_model_unconfirmed': 'Reachable endpoint / model unconfirmed',
        'role_bearing_limited': 'Role-bearing truth limited',
        'role_bearing_confident': 'Role-bearing confidence bounded',
        'unreachable_role_path': 'Unreachable role path',
    }.get(str(state or ''), str(state or 'unknown'))


def slot_model_truth_band(state: str) -> str:
    if state in {'role_bearing_confident'}:
        return 'ready'
    if state in {'configured_model_only', 'reachable_endpoint_model_unconfirmed', 'role_bearing_limited'}:
        return 'watch'
    if state in {'missing_provider', 'missing_model', 'blocked_missing_api_key', 'blocked_missing_base_url', 'unreachable_role_path'}:
        return 'blocked'
    return 'idle'


def role_bearing_confidence_label(confidence: str) -> str:
    return {
        'high': 'High bounded confidence',
        'medium': 'Medium bounded confidence',
        'low': 'Low bounded confidence',
        'blocked': 'Blocked confidence',
        'idle': 'No live confidence needed',
    }.get(str(confidence or ''), str(confidence or 'unknown'))


def _confidence_band(confidence: str) -> str:
    if confidence == 'high':
        return 'ready'
    if confidence in {'medium', 'low'}:
        return 'watch'
    if confidence == 'blocked':
        return 'blocked'
    return 'idle'


BLOCKED_STATES = {'missing_provider', 'missing_model', 'blocked_missing_api_key', 'blocked_missing_base_url'}


def _guidance(*, state: str, confidence: str, provider_kind: str, assigned_roles: list[str], active_roles: list[str], critical_roles: list[str], presentation_roles: list[str], recent_fault_count: int) -> str:
    if state == 'missing_provider':
        return 'No model truth is possible here until a provider exists.'
    if state == 'missing_model':
        return 'No role-bearing truth is possible until a model is named.'
    if state == 'blocked_missing_api_key':
        return 'Credential truth blocks any honest role-bearing confidence here.'
    if state == 'blocked_missing_base_url':
        return 'Endpoint truth blocks any honest role-bearing confidence here.'
    if state == 'configured_unassigned':
        return 'No hidden GM role is routed here, so the branch should not invent a live model claim.'
    if state == 'unreachable_role_path':
        if critical_roles:
            return 'A routed continuity role points here, but the current bounded runtime probe failed; do not trust this path for rescue.'
        return 'A routed role points here, but the current bounded runtime probe failed.'
    if state == 'configured_model_only':
        if provider_kind == 'cloud_api':
            return 'The named model path is configured, but the branch refuses to turn cloud/API naming into fake live-load telemetry.'
        return 'The named model is configured on paper only; the branch does not claim it is already loaded.'
    if state == 'reachable_endpoint_model_unconfirmed':
        return 'The endpoint was reachable, but reachability alone does not prove the named model is actually loaded on that path.'
    if state == 'role_bearing_limited':
        if active_roles:
            return 'This slot currently bears an active role, but confidence stays bounded because the branch refuses fake model-load telemetry.'
        if critical_roles:
            return 'This slot can plausibly bear a routed continuity role, but confidence remains limited and fallback should stay nearby.'
        return 'This slot plausibly bears its routed role, but confidence stays limited.'
    if state == 'role_bearing_confident':
        if recent_fault_count:
            return 'This slot is the strongest current role-bearing path, but recent contained faults mean confidence remains bounded, not absolute.'
        if presentation_roles:
            return 'This is the strongest current bounded path for the active table-facing role.'
        if critical_roles:
            return 'This is the strongest current bounded path for a continuity-bearing role.'
        return 'This is the strongest current bounded role-bearing path.'
    return 'No bounded model-truth guidance available.'


def build_slot_model_truth_snapshot(
    *,
    provider_pool: list[dict[str, Any]] | None,
    per_role_slot: dict[str, str] | None,
    director_runtime: dict[str, Any] | None = None,
    slot_readiness_rows: list[dict[str, Any]] | None = None,
    slot_reachability_rows: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    pool = [deepcopy(row) for row in (provider_pool or []) if isinstance(row, dict)]
    routing = per_role_slot if isinstance(per_role_slot, dict) else {}
    runtime = director_runtime if isinstance(director_runtime, dict) else {}
    readiness_map = {str(row.get('slotId') or ''): deepcopy(row) for row in (slot_readiness_rows or []) if isinstance(row, dict)}
    reachability_map = {str(row.get('slotId') or ''): deepcopy(row) for row in (slot_reachability_rows or []) if isinstance(row, dict)}
    active_role = str(runtime.get('activeRole') or '')
    rows: list[dict[str, Any]] = []
    for slot in pool:
        slot_id = str(slot.get('id') or '')
        provider = str(slot.get('provider') or '')
        provider_kind = provider_scope_kind(provider)
        model = str(slot.get('model') or '')
        assigned_roles = [str(role or '') for role, mapped in routing.items() if str(mapped or '') == slot_id]
        active_roles = [role for role in assigned_roles if role == active_role]
        critical_roles = [role for role in assigned_roles if role in CONTINUITY_ROLES]
        presentation_roles = [role for role in assigned_roles if role in PRESENTATION_ROLES]
        readiness = readiness_map.get(slot_id, {}) if isinstance(readiness_map.get(slot_id), dict) else {}
        reachability = reachability_map.get(slot_id, {}) if isinstance(reachability_map.get(slot_id), dict) else {}
        readiness_state = str(readiness.get('readinessState') or '')
        reachability_state = str(reachability.get('reachabilityState') or '')
        recent_fault_count = int(readiness.get('recentFaultCount') or 0)

        if readiness_state in BLOCKED_STATES:
            model_truth_state = readiness_state
            confidence = 'blocked'
        elif not assigned_roles:
            model_truth_state = 'configured_unassigned'
            confidence = 'idle'
        elif reachability_state == 'bounded_probe_unreachable':
            model_truth_state = 'unreachable_role_path'
            confidence = 'blocked'
        elif readiness_state == 'hot_active' and reachability_state == 'bounded_probe_reachable':
            if recent_fault_count:
                model_truth_state = 'role_bearing_limited'
                confidence = 'medium'
            else:
                model_truth_state = 'role_bearing_confident'
                confidence = 'high'
        elif readiness_state == 'loaded_standby' and reachability_state == 'bounded_probe_reachable':
            model_truth_state = 'role_bearing_limited'
            confidence = 'medium'
        elif reachability_state == 'bounded_probe_reachable':
            model_truth_state = 'reachable_endpoint_model_unconfirmed'
            confidence = 'low'
        elif provider_kind == 'cloud_api' and readiness_state in {'hot_active', 'loaded_standby', 'warm_cold_ambiguous', 'configured_cold'}:
            model_truth_state = 'role_bearing_limited' if readiness_state in {'hot_active', 'loaded_standby'} else 'configured_model_only'
            confidence = 'medium' if readiness_state in {'hot_active', 'loaded_standby'} else 'low'
        else:
            model_truth_state = 'configured_model_only'
            confidence = 'low'

        rows.append({
            'slotId': slot_id,
            'slotLabel': str(slot.get('label') or slot_id),
            'provider': provider,
            'providerKind': provider_kind,
            'model': model,
            'assignedRoles': assigned_roles,
            'criticalRoles': critical_roles,
            'presentationRoles': presentation_roles,
            'activeRoles': active_roles,
            'readinessState': readiness_state,
            'reachabilityState': reachability_state,
            'modelTruthState': model_truth_state,
            'modelTruthBand': slot_model_truth_band(model_truth_state),
            'modelTruthLabel': slot_model_truth_label(model_truth_state),
            'roleBearingConfidence': confidence,
            'roleBearingConfidenceBand': _confidence_band(confidence),
            'roleBearingConfidenceLabel': role_bearing_confidence_label(confidence),
            'noFakeLoadTelemetry': True,
            'boundedModelTruthGuidance': _guidance(
                state=model_truth_state,
                confidence=confidence,
                provider_kind=provider_kind,
                assigned_roles=assigned_roles,
                active_roles=active_roles,
                critical_roles=critical_roles,
                presentation_roles=presentation_roles,
                recent_fault_count=recent_fault_count,
            ),
        })
    return rows
