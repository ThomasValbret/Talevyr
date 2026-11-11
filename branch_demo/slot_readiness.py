from __future__ import annotations

import os
from branch_demo.provider_credentials import key_available
from copy import deepcopy
from typing import Any

from core.provider_contracts import (
    normalize_provider,
    provider_default_api_base_url,
    provider_default_api_key_env,
    provider_requires_api_base_url,
    provider_requires_api_key_env,
)

CONTINUITY_ROLES = {'gm_presenter', 'narrator', 'npc_director', 'companion_director', 'rules_arbiter'}
PRESENTATION_ROLES = {'gm_presenter', 'narrator'}
CAST_ROLES = {'npc_director', 'companion_director'}
FOUNDATION_ROLES = {'world_foundry', 'campaign_architect'}


LOCAL_NATIVE_PROVIDERS = {'ollama'}
LOCAL_OPENAI_COMPAT_PROVIDERS = {'lm_studio', 'llama_cpp', 'openai_compat'}
CLOUD_API_PROVIDERS = {'openai', 'ollama_cloud'}


def provider_scope_kind(provider: str | None) -> str:
    normalized = normalize_provider(provider)
    if normalized in LOCAL_NATIVE_PROVIDERS:
        return 'local_native'
    if normalized in LOCAL_OPENAI_COMPAT_PROVIDERS:
        return 'local_openai_compat'
    if normalized in CLOUD_API_PROVIDERS:
        return 'cloud_api'
    if normalized:
        return 'other_provider'
    return 'unconfigured'


def slot_readiness_label(state: str) -> str:
    return {
        'missing_provider': 'Missing provider',
        'missing_model': 'Missing model',
        'blocked_missing_api_key': 'Blocked: missing API key env',
        'blocked_missing_base_url': 'Blocked: missing base URL',
        'configured_unassigned': 'Configured / unassigned',
        'configured_cold': 'Configured / cold',
        'warm_cold_ambiguous': 'Warm/cold ambiguous',
        'loaded_standby': 'Loaded standby',
        'hot_active': 'Hot active',
    }.get(str(state or ''), str(state or 'unknown'))


def slot_readiness_band(state: str) -> str:
    if state in {'hot_active', 'loaded_standby'}:
        return 'ready'
    if state in {'warm_cold_ambiguous', 'configured_cold'}:
        return 'watch'
    if state in {'missing_provider', 'missing_model', 'blocked_missing_api_key', 'blocked_missing_base_url'}:
        return 'blocked'
    return 'idle'


def _recent_slot_faults(slot_id: str, fault_state: dict[str, Any] | None) -> list[dict[str, Any]]:
    row = fault_state if isinstance(fault_state, dict) else {}
    events = row.get('recentEvents') if isinstance(row.get('recentEvents'), list) else []
    out: list[dict[str, Any]] = []
    for event in events:
        if not isinstance(event, dict):
            continue
        if str(event.get('slotId') or '') != str(slot_id or ''):
            continue
        if str(event.get('status') or '') == 'ok':
            continue
        out.append(deepcopy(event))
    return out[-6:]


def _bounded_live_fallback_guidance(*, state: str, assigned_roles: list[str], critical_roles: list[str], presentation_roles: list[str], cast_roles: list[str], recent_faults: list[dict[str, Any]]) -> str:
    if state == 'missing_provider':
        if presentation_roles:
            return 'Do not leave presentation routed here; move presenter/narrator elsewhere or expect minimum continuity fallback.'
        if critical_roles:
            return 'This slot cannot support live continuity until a provider is configured.'
        return 'This slot is inert until a provider is configured.'
    if state == 'missing_model':
        if presentation_roles:
            return 'A presenter/narrator slot without a model is not live-ready; remap or degrade explicitly.'
        if critical_roles:
            return 'Do not rely on this slot for continuity until a model is named.'
        return 'Set a model before assigning live roles here.'
    if state in {'blocked_missing_api_key', 'blocked_missing_base_url'}:
        if presentation_roles:
            return 'This presentation-facing slot is configured only on paper; keep table-facing roles on another slot for now.'
        if critical_roles:
            return 'Treat this slot as blocked for live continuity until its credential/path requirement is satisfied.'
        return 'This slot is configured but still blocked by a missing requirement.'
    if state == 'configured_unassigned':
        return 'No hidden GM role is routed here right now.'
    if state == 'configured_cold':
        if presentation_roles:
            return 'Cold-start risk for presenter/narrator; prefer a hotter slot until the next scene break.'
        if critical_roles:
            return 'Cold-start risk for continuity roles; keep this as bounded fallback rather than first live choice.'
        if cast_roles:
            return 'Cast-only cold slot: acceptable to degrade here before disturbing presenter quality.'
        return 'Configured but cold: safe only as a secondary live path.'
    if state == 'warm_cold_ambiguous':
        if presentation_roles:
            return 'Warm intent exists, but runtime cannot prove this slot is already hot; keep a live presenter fallback nearby.'
        if critical_roles:
            return 'Warm/cold ambiguity remains; usable, but do not over-trust it for the first rescue path.'
        return 'Warm intent exists, but heat is still ambiguous.'
    if state == 'loaded_standby':
        if recent_faults:
            return 'Standby-ready, but recent contained faults already touched this slot; use as bounded fallback, not as a miracle path.'
        if presentation_roles:
            return 'Good standby fallback for presentation if the active slot degrades.'
        if critical_roles:
            return 'Loaded standby: suitable bounded live fallback for continuity roles.'
        return 'Loaded standby slot available.'
    if state == 'hot_active':
        if recent_faults:
            return 'Currently active, but recent contained failures touched this slot; keep fallback mapping close.'
        if presentation_roles:
            return 'Keep this slot hot while the table-facing role stays active.'
        if critical_roles:
            return 'This is the hottest current continuity path.'
        return 'Currently active and ready.'
    return 'No bounded live fallback guidance available.'


def build_slot_readiness_snapshot(
    *,
    provider_pool: list[dict[str, Any]] | None,
    per_role_slot: dict[str, str] | None,
    director_runtime: dict[str, Any] | None = None,
    fault_state: dict[str, Any] | None = None,
    env: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    pool = [deepcopy(row) for row in (provider_pool or []) if isinstance(row, dict)]
    routing = per_role_slot if isinstance(per_role_slot, dict) else {}
    runtime = director_runtime if isinstance(director_runtime, dict) else {}
    assignments = runtime.get('roleAssignments') if isinstance(runtime.get('roleAssignments'), dict) else {}
    active_role = str(runtime.get('activeRole') or '')
    loaded_roles = {str(x) for x in (runtime.get('loadedRoles') or []) if str(x)}
    warm_roles = {str(x) for x in (runtime.get('warmRoles') or []) if str(x)}
    env_map = env if isinstance(env, dict) else os.environ
    rows: list[dict[str, Any]] = []
    for slot in pool:
        slot_id = str(slot.get('id') or '')
        provider = str(slot.get('provider') or '')
        normalized_provider = normalize_provider(provider)
        model = str(slot.get('model') or '')
        base_url = str(slot.get('baseUrl') or provider_default_api_base_url(normalized_provider) or '')
        api_key_env = str(slot.get('apiKeyEnv') or provider_default_api_key_env(normalized_provider) or '')
        assigned_roles = [role for role, mapped in routing.items() if str(mapped or '') == slot_id]
        active_roles = [role for role in assigned_roles if role == active_role]
        loaded_here = [role for role in assigned_roles if role in loaded_roles]
        warm_intent_roles = [role for role in assigned_roles if role in warm_roles]
        critical_roles = [role for role in assigned_roles if role in CONTINUITY_ROLES]
        presentation_roles = [role for role in assigned_roles if role in PRESENTATION_ROLES]
        cast_roles = [role for role in assigned_roles if role in CAST_ROLES]
        recent_faults = _recent_slot_faults(slot_id, fault_state)

        if not normalized_provider:
            readiness_state = 'missing_provider'
            reason = 'provider_missing'
        elif not model.strip():
            readiness_state = 'missing_model'
            reason = 'model_missing'
        elif provider_requires_api_key_env(normalized_provider) and api_key_env and not (key_available(normalized_provider, base_url, api_key_env) if api_key_env.startswith('talevyr-key:') else bool(env_map.get(api_key_env))):
            readiness_state = 'blocked_missing_api_key'
            reason = f'missing_env:{api_key_env}'
        elif provider_requires_api_base_url(normalized_provider) and not base_url:
            readiness_state = 'blocked_missing_base_url'
            reason = 'missing_base_url'
        elif not assigned_roles:
            readiness_state = 'configured_unassigned'
            reason = 'no_role_routed_here'
        elif active_roles:
            readiness_state = 'hot_active'
            reason = 'active_role_on_slot'
        elif loaded_here:
            readiness_state = 'loaded_standby'
            reason = 'loaded_role_on_slot'
        elif warm_intent_roles:
            readiness_state = 'warm_cold_ambiguous'
            reason = 'warm_intent_without_hot_proof'
        else:
            readiness_state = 'configured_cold'
            reason = 'configured_but_not_loaded'

        guidance = _bounded_live_fallback_guidance(
            state=readiness_state,
            assigned_roles=assigned_roles,
            critical_roles=critical_roles,
            presentation_roles=presentation_roles,
            cast_roles=cast_roles,
            recent_faults=recent_faults,
        )
        rows.append({
            'slotId': slot_id,
            'slotLabel': str(slot.get('label') or slot_id),
            'provider': provider,
            'providerKind': provider_scope_kind(provider),
            'model': model,
            'baseUrlResolved': base_url,
            'apiKeyEnvResolved': api_key_env,
            'supportsHotSwap': bool(slot.get('supportsHotSwap')),
            'assignedRoles': assigned_roles,
            'criticalRoles': critical_roles,
            'presentationRoles': presentation_roles,
            'castRoles': cast_roles,
            'activeRoles': active_roles,
            'loadedRoles': loaded_here,
            'warmIntentRoles': warm_intent_roles,
            'readinessState': readiness_state,
            'readinessBand': slot_readiness_band(readiness_state),
            'readinessLabel': slot_readiness_label(readiness_state),
            'reason': reason,
            'recentFaultCount': len(recent_faults),
            'recentFaultRoles': [str(event.get('role') or '') for event in recent_faults],
            'boundedLiveFallbackGuidance': guidance,
        })
    return rows
