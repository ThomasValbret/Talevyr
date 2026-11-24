from __future__ import annotations

import os
from branch_demo.provider_credentials import key_available
import socket
from copy import deepcopy
from typing import Any, Callable
from urllib.parse import urlparse

from core.provider_contracts import (
    normalize_provider,
    provider_default_api_base_url,
    provider_default_api_key_env,
    provider_requires_api_base_url,
    provider_requires_api_key_env,
)

from branch_demo.slot_readiness import CONTINUITY_ROLES, PRESENTATION_ROLES, provider_scope_kind

LOCAL_PROBE_PROVIDER_KINDS = {'local_native', 'local_openai_compat'}
ProbeTransport = Callable[..., bool | dict[str, Any] | tuple[Any, ...]]


def slot_reachability_label(state: str) -> str:
    return {
        'missing_provider': 'Missing provider',
        'missing_model': 'Missing model',
        'blocked_missing_api_key': 'Blocked: missing API key env',
        'blocked_missing_base_url': 'Blocked: missing base URL',
        'configured_unassigned': 'Configured / unassigned',
        'probe_deferred_to_runtime': 'Probe deferred to runtime',
        'credential_ready_unprobed': 'Credential-ready / unprobed',
        'bounded_probe_reachable': 'Bounded probe reachable',
        'bounded_probe_unreachable': 'Bounded probe unreachable',
        'bounded_probe_inconclusive': 'Bounded probe inconclusive',
        'launch_truth_limited': 'Launch truth limited',
        'runtime_truth_limited': 'Runtime truth limited',
    }.get(str(state or ''), str(state or 'unknown'))


def slot_reachability_band(state: str) -> str:
    if state in {'bounded_probe_reachable'}:
        return 'ready'
    if state in {'probe_deferred_to_runtime', 'credential_ready_unprobed', 'bounded_probe_inconclusive', 'launch_truth_limited', 'runtime_truth_limited'}:
        return 'watch'
    if state in {'missing_provider', 'missing_model', 'blocked_missing_api_key', 'blocked_missing_base_url', 'bounded_probe_unreachable'}:
        return 'blocked'
    return 'idle'


def _parse_endpoint(base_url: str) -> tuple[str, int, str]:
    parsed = urlparse(str(base_url or '').strip())
    host = str(parsed.hostname or '').strip()
    if not host:
        return '', 0, str(parsed.scheme or '').strip()
    if parsed.port:
        port = int(parsed.port)
    elif str(parsed.scheme or '').lower() == 'https':
        port = 443
    else:
        port = 80
    return host, port, str(parsed.scheme or '').strip()


def _bounded_tcp_probe(*, host: str, port: int, timeout: float, url: str, transport: ProbeTransport | None = None) -> dict[str, Any]:
    if transport is not None:
        raw = transport(host=host, port=port, timeout=timeout, url=url)
        if isinstance(raw, dict):
            reachable = bool(raw.get('reachable'))
            return {
                'reachable': reachable,
                'attempted': bool(raw.get('attempted', True)),
                'reason': str(raw.get('reason') or ('reachable' if reachable else 'unreachable')),
            }
        if isinstance(raw, tuple):
            reachable = bool(raw[0]) if raw else False
            reason = str(raw[1]) if len(raw) > 1 else ('reachable' if reachable else 'unreachable')
            return {'reachable': reachable, 'attempted': True, 'reason': reason}
        return {'reachable': bool(raw), 'attempted': True, 'reason': 'reachable' if bool(raw) else 'unreachable'}
    try:
        with socket.create_connection((host, int(port)), timeout=float(timeout)):
            return {'reachable': True, 'attempted': True, 'reason': 'tcp_connect_ok'}
    except TimeoutError:
        return {'reachable': False, 'attempted': True, 'reason': 'timeout'}
    except OSError as exc:
        return {'reachable': False, 'attempted': True, 'reason': str(exc.__class__.__name__ or 'os_error')}


def _bounded_probe_guidance(*, phase: str, state: str, assigned_roles: list[str], active_roles: list[str], critical_roles: list[str], provider_kind: str) -> str:
    if state == 'missing_provider':
        return 'This slot cannot be probed because no provider is configured.'
    if state == 'missing_model':
        return 'This slot is not live-usable until a model is named.'
    if state == 'blocked_missing_api_key':
        return 'Credential truth blocks this slot before any bounded live fallback can rely on it.'
    if state == 'blocked_missing_base_url':
        return 'This local/API-compatible slot has no endpoint path to probe.'
    if state == 'configured_unassigned':
        return 'No hidden GM role is routed here, so no bounded reachability claim is needed.'
    if phase == 'launch' and state == 'probe_deferred_to_runtime':
        return 'Launch surface only: configured is not the same thing as reachable; runtime may probe once later.'
    if state == 'credential_ready_unprobed':
        if provider_kind == 'cloud_api':
            return 'Credential truth is present, but the branch intentionally avoids turning cloud/API health into a live monitoring console.'
        return 'This path remains unprobed by design; treat it as configured, not benchmarked.'
    if state == 'bounded_probe_reachable':
        if active_roles:
            return 'A single bounded runtime probe reached this active slot endpoint; keep fallback nearby, but this is the strongest current live path.'
        if critical_roles:
            return 'A single bounded runtime probe reached this slot endpoint; suitable bounded fallback for continuity roles.'
        return 'A single bounded runtime probe reached this slot endpoint.'
    if state == 'bounded_probe_unreachable':
        if critical_roles:
            return 'A single bounded runtime probe failed here; do not leave continuity-critical roles dependent on this slot alone.'
        if assigned_roles:
            return 'A single bounded runtime probe failed here; reroute or keep this slot out of the next rescue path.'
        return 'A single bounded runtime probe failed here.'
    if state == 'bounded_probe_inconclusive':
        return 'The branch attempted one bounded runtime probe, but the result stayed inconclusive; keep fallback guidance conservative.'
    if state == 'launch_truth_limited':
        return 'Launch truth stays configuration-only for this slot family.'
    if state == 'runtime_truth_limited':
        return 'Runtime truth stays bounded here and does not become continuous monitoring.'
    return 'No bounded reachability guidance available.'


def build_slot_reachability_snapshot(
    *,
    provider_pool: list[dict[str, Any]] | None,
    per_role_slot: dict[str, str] | None,
    director_runtime: dict[str, Any] | None = None,
    phase: str = 'runtime',
    env: dict[str, str] | None = None,
    probe_timeout: float = 0.2,
    probe_transport: ProbeTransport | None = None,
) -> list[dict[str, Any]]:
    pool = [deepcopy(row) for row in (provider_pool or []) if isinstance(row, dict)]
    routing = per_role_slot if isinstance(per_role_slot, dict) else {}
    runtime = director_runtime if isinstance(director_runtime, dict) else {}
    active_role = str(runtime.get('activeRole') or '')
    env_map = env if isinstance(env, dict) else os.environ
    normalized_phase = 'launch' if str(phase or '').lower() == 'launch' else 'runtime'
    rows: list[dict[str, Any]] = []
    for slot in pool:
        slot_id = str(slot.get('id') or '')
        provider = str(slot.get('provider') or '')
        normalized_provider = normalize_provider(provider)
        provider_kind = provider_scope_kind(provider)
        model = str(slot.get('model') or '')
        base_url = str(slot.get('baseUrl') or provider_default_api_base_url(normalized_provider) or '')
        api_key_env = str(slot.get('apiKeyEnv') or provider_default_api_key_env(normalized_provider) or '')
        assigned_roles = [str(role or '') for role, mapped in routing.items() if str(mapped or '') == slot_id]
        active_roles = [role for role in assigned_roles if role == active_role]
        critical_roles = [role for role in assigned_roles if role in CONTINUITY_ROLES]
        presentation_roles = [role for role in assigned_roles if role in PRESENTATION_ROLES]
        probe_attempted = False
        probe_reason = ''
        if not normalized_provider:
            state = 'missing_provider'
        elif not model.strip():
            state = 'missing_model'
        elif provider_requires_api_key_env(normalized_provider) and api_key_env and not (key_available(normalized_provider, base_url, api_key_env) if api_key_env.startswith('talevyr-key:') else bool(env_map.get(api_key_env))):
            state = 'blocked_missing_api_key'
        elif provider_requires_api_base_url(normalized_provider) and not base_url:
            state = 'blocked_missing_base_url'
        elif not assigned_roles:
            state = 'configured_unassigned'
        elif normalized_phase == 'launch' and provider_kind in LOCAL_PROBE_PROVIDER_KINDS:
            state = 'probe_deferred_to_runtime'
            probe_reason = 'launch_phase_defers_probe'
        elif provider_kind == 'cloud_api':
            state = 'credential_ready_unprobed'
            probe_reason = 'cloud_probe_intentionally_skipped'
        elif provider_kind in LOCAL_PROBE_PROVIDER_KINDS:
            host, port, _ = _parse_endpoint(base_url)
            if not host or not port:
                state = 'blocked_missing_base_url'
                probe_reason = 'unparseable_endpoint'
            elif normalized_phase == 'launch':
                state = 'probe_deferred_to_runtime'
                probe_reason = 'launch_phase_defers_probe'
            else:
                probe = _bounded_tcp_probe(host=host, port=port, timeout=probe_timeout, url=base_url, transport=probe_transport)
                probe_attempted = bool(probe.get('attempted'))
                probe_reason = str(probe.get('reason') or '')
                if not probe_attempted:
                    state = 'bounded_probe_inconclusive'
                elif bool(probe.get('reachable')):
                    state = 'bounded_probe_reachable'
                else:
                    state = 'bounded_probe_unreachable'
        elif normalized_phase == 'launch':
            state = 'launch_truth_limited'
            probe_reason = 'launch_scope_no_probe'
        else:
            state = 'runtime_truth_limited'
            probe_reason = 'runtime_scope_no_probe'
        guidance = _bounded_probe_guidance(
            phase=normalized_phase,
            state=state,
            assigned_roles=assigned_roles,
            active_roles=active_roles,
            critical_roles=critical_roles,
            provider_kind=provider_kind,
        )
        host, port, scheme = _parse_endpoint(base_url)
        rows.append({
            'slotId': slot_id,
            'slotLabel': str(slot.get('label') or slot_id),
            'phase': normalized_phase,
            'provider': provider,
            'providerKind': provider_kind,
            'model': model,
            'assignedRoles': assigned_roles,
            'criticalRoles': critical_roles,
            'presentationRoles': presentation_roles,
            'activeRoles': active_roles,
            'endpointResolved': base_url,
            'endpointHost': host,
            'endpointPort': port,
            'endpointScheme': scheme,
            'reachabilityState': state,
            'reachabilityBand': slot_reachability_band(state),
            'reachabilityLabel': slot_reachability_label(state),
            'probeAttempted': probe_attempted,
            'probeReason': probe_reason,
            'probeWindow': 'single_snapshot_only',
            'noMonitoringConsoleTruth': True,
            'boundedProbeGuidance': guidance,
        })
    return rows
