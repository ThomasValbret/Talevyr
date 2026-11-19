"""Lot 21 — inspectable, audience-scoped traces of functional role invocations."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

TRACE_VERSION = 'invocation_trace_v1'
MAX_TRACES = 48


def _utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def ensure_invocation_trace(state: dict[str, Any]) -> dict[str, Any]:
    row = state.get('invocationTrace') if isinstance(state.get('invocationTrace'), dict) else {}
    if row.get('version') != TRACE_VERSION:
        row = {'version': TRACE_VERSION, 'events': [], 'updatedAt': _utc()}
    events = row.get('events') if isinstance(row.get('events'), list) else []
    row['events'] = events
    state['invocationTrace'] = row
    return row


def record_invocation(
    state: dict[str, Any],
    *,
    trigger: str,
    requested_role: str,
    executed_role: str = '',
    actor_id: str = '',
    actor_name: str = '',
    routing_policy: dict[str, Any] | None = None,
    context_builder: str = '',
    context_sources: list[str] | None = None,
    provider: str = '',
    model: str = '',
    finance_owner: str = '',
    finance_grant_id: str = '',
    cost_nusd: int | None = None,
    attempt_status: str = '',
    proposed_result: str = '',
    applied_effect: str = '',
    ok: bool | None = None,
    detail: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ledger = ensure_invocation_trace(state)
    event = {
        'id': f'inv_{uuid4().hex[:12]}',
        'at': _utc(),
        'trigger': str(trigger or '')[:120],
        'requestedRole': str(requested_role or '')[:64],
        'executedRole': str(executed_role or requested_role or '')[:64],
        'actorId': str(actor_id or '')[:80],
        'actorName': str(actor_name or '')[:120],
        'routingPolicy': deepcopy(routing_policy or {}),
        'contextBuilder': str(context_builder or '')[:120],
        'contextSources': [str(x)[:80] for x in (context_sources or [])[:12]],
        'provider': str(provider or '')[:80],
        'model': str(model or '')[:120],
        # Never store secrets; owner/grant ids are opaque provenance only.
        'financeOwner': str(finance_owner or '')[:80],
        'financeGrantId': str(finance_grant_id or '')[:80],
        'costNusd': int(cost_nusd) if isinstance(cost_nusd, int) else None,
        'attemptStatus': str(attempt_status or '')[:64],
        'proposedResultPreview': str(proposed_result or '')[:280],
        'appliedEffect': str(applied_effect or '')[:280],
        'ok': ok,
        'detail': deepcopy(detail or {}),
    }
    ledger['events'].append(event)
    if len(ledger['events']) > MAX_TRACES:
        del ledger['events'][:-MAX_TRACES]
    ledger['updatedAt'] = event['at']
    state['invocationTrace'] = ledger
    return event


def public_invocation_trace(state: dict[str, Any]) -> dict[str, Any]:
    """Backward-compatible alias: operator-expurgated technical projection."""
    return project_invocation_trace(state, audience='operator')


def project_invocation_trace(
    state: dict[str, Any],
    *,
    audience: str = 'player',
    viewer_account_id: str = '',
    viewer_actor_id: str = '',
) -> dict[str, Any]:
    """Audience-scoped projection.

    - player: processing status + costs for the viewer's own financed attempts / actor lines
    - human_gm: regie routing + proposals under GM authority (no other owners' secrets)
    - operator: technical diagnostics, still without secrets
    """
    ledger = ensure_invocation_trace(state)
    role = str(audience or 'player').strip().lower() or 'player'
    events = []
    for row in ledger.get('events') or []:
        if not isinstance(row, dict):
            continue
        owner = str(row.get('financeOwner') or '')
        actor = str(row.get('actorId') or '')
        if role == 'player':
            own_finance = bool(viewer_account_id) and owner == viewer_account_id
            own_actor = bool(viewer_actor_id) and actor == viewer_actor_id
            if owner and viewer_account_id and not own_finance and not own_actor:
                continue
            events.append({
                'id': row.get('id'),
                'at': row.get('at'),
                'trigger': row.get('trigger'),
                'requestedRole': row.get('requestedRole'),
                'executedRole': row.get('executedRole'),
                'actorName': row.get('actorName') if own_actor or not actor else None,
                'attemptStatus': row.get('attemptStatus'),
                'costNusd': row.get('costNusd') if own_finance else None,
                'ok': row.get('ok'),
                'appliedEffect': 'present' if row.get('appliedEffect') else 'none',
            })
        elif role in {'human_gm', 'gm'}:
            events.append({
                'id': row.get('id'),
                'at': row.get('at'),
                'trigger': row.get('trigger'),
                'requestedRole': row.get('requestedRole'),
                'executedRole': row.get('executedRole'),
                'actorId': row.get('actorId'),
                'actorName': row.get('actorName'),
                'contextBuilder': row.get('contextBuilder'),
                'contextSources': list(row.get('contextSources') or []),
                'provider': row.get('provider'),
                'model': row.get('model'),
                'attemptStatus': row.get('attemptStatus'),
                'proposedResultPreview': row.get('proposedResultPreview'),
                'appliedEffect': row.get('appliedEffect'),
                'ok': row.get('ok'),
                'routingMode': ((row.get('routingPolicy') or {}) if isinstance(row.get('routingPolicy'), dict) else {}).get('mode'),
                # Owner ids only when the GM is also that owner; otherwise opaque presence.
                'financeOwner': owner if (not viewer_account_id or owner == viewer_account_id) else ('other' if owner else ''),
                'costNusd': row.get('costNusd') if (not viewer_account_id or owner == viewer_account_id) else None,
            })
        else:
            # operator / technical
            events.append({
                'id': row.get('id'),
                'at': row.get('at'),
                'trigger': row.get('trigger'),
                'requestedRole': row.get('requestedRole'),
                'executedRole': row.get('executedRole'),
                'actorId': row.get('actorId'),
                'actorName': row.get('actorName'),
                'contextBuilder': row.get('contextBuilder'),
                'contextSources': list(row.get('contextSources') or []),
                'provider': row.get('provider'),
                'model': row.get('model'),
                'financeOwner': row.get('financeOwner'),
                'financeGrantId': row.get('financeGrantId'),
                'costNusd': row.get('costNusd'),
                'attemptStatus': row.get('attemptStatus'),
                'proposedResultPreview': row.get('proposedResultPreview'),
                'appliedEffect': row.get('appliedEffect'),
                'ok': row.get('ok'),
                'routingMode': ((row.get('routingPolicy') or {}) if isinstance(row.get('routingPolicy'), dict) else {}).get('mode'),
            })
    return {
        'version': TRACE_VERSION,
        'audience': role,
        'events': events,
        'updatedAt': ledger.get('updatedAt'),
        'note': 'A redacted technical trace is not automatically authorized for every audience.',
    }
