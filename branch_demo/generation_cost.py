from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


GENERATION_COST_POLICY_VERSION = 'generation_cost_policy_v1'
GENERATION_COST_RUNTIME_VERSION = 'generation_cost_runtime_v2'

_PROFILE_PRESETS: dict[str, dict[str, Any]] = {
    'economy': {
        'preGame': {
            'providerTasks': [],
            'maxCalls': 0,
            'maxRequestedTokens': 0,
            'maxTokensPerCall': 640,
            'timeoutScale': 0.75,
        },
        'canonicalization': {'mode': 'deterministic_only', 'maxProposalsPerGmCall': 0, 'autoCommitGroundedShared': False},
        'live': {
            'maxCallsPerTurn': 2,
            'maxCallsPerRound': 20,
            'maxRequestedTokensPerTurn': 760,
            'narrativeFloor': {'gmResolvedBeat': True, 'reservedCallsPerTurn': 1},
            'maxProviderAttemptsPerRole': 1,
            'roleMaxTokens': {
                'gm_presenter': 420,
                'companion_director': 260,
                'npc_director': 260,
                'narrator': 360,
                'rules_arbiter': 220,
            },
            'timeoutScale': 0.8,
        },
    },
    'balanced': {
        'preGame': {
            'providerTasks': ['scenario_plan', 'npc_and_cast', 'opening_frame'],
            'maxCalls': 3,
            'maxRequestedTokens': 8192,
            'maxTokensPerCall': 4096,
            'timeoutScale': 1.0,
        },
        'canonicalization': {'mode': 'same_call_bounded', 'maxProposalsPerGmCall': 1, 'autoCommitGroundedShared': True},
        'live': {
            'maxCallsPerTurn': 6,
            'maxCallsPerRound': 48,
            'narrativeFloor': {'gmResolvedBeat': True, 'reservedCallsPerTurn': 1},
            'maxRequestedTokensPerTurn': 3600,
            'maxProviderAttemptsPerRole': 2,
            'roleMaxTokens': {
                'gm_presenter': 720,
                'companion_director': 360,
                'npc_director': 360,
                'narrator': 520,
                'rules_arbiter': 320,
            },
            'timeoutScale': 1.0,
        },
    },
    'rich': {
        'preGame': {
            # Lot21: rich prep may mobilize world_foundry + creative_critique in addition
            # to the three launch enrichers. Call count stays adaptive via maxCalls.
            'providerTasks': ['world_foundry', 'scenario_plan', 'npc_and_cast', 'opening_frame', 'creative_critique'],
            'maxCalls': 6,
            'maxRequestedTokens': 16384,
            'maxTokensPerCall': 6144,
            'timeoutScale': 1.35,
        },
        'canonicalization': {'mode': 'same_call_bounded', 'maxProposalsPerGmCall': 3, 'autoCommitGroundedShared': True},
        'live': {
            'maxCallsPerTurn': 10,
            'maxCallsPerRound': 96,
            'narrativeFloor': {'gmResolvedBeat': True, 'reservedCallsPerTurn': 1},
            'maxRequestedTokensPerTurn': 8000,
            'maxProviderAttemptsPerRole': 3,
            'roleMaxTokens': {
                'gm_presenter': 1200,
                'companion_director': 620,
                'npc_director': 620,
                'narrator': 900,
                'rules_arbiter': 520,
            },
            'timeoutScale': 1.25,
        },
    },
}


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _positive_int(value: Any, fallback: int, low: int, high: int) -> int:
    try:
        parsed = int(value)
    except Exception:
        parsed = fallback
    return max(low, min(high, parsed))


def _positive_float(value: Any, fallback: float, low: float, high: float) -> float:
    try:
        parsed = float(value)
    except Exception:
        parsed = fallback
    return max(low, min(high, parsed))


def _phase_policies(value):
    from branch_demo.regie import PHASES, policy
    if value is None:
        return {}  # Existing installations retain their provider settings.
    if not isinstance(value, dict) or any(k not in PHASES for k in value):
        raise ValueError('Phase de génération inconnue')
    return {phase: policy(phase, value) for phase in value}


def normalize_generation_cost_policy(payload: dict[str, Any] | None) -> dict[str, Any]:
    raw = payload if isinstance(payload, dict) else {}
    profile = str(raw.get('profile') or 'balanced').strip().lower()
    if profile not in {'economy', 'balanced', 'rich', 'custom'}:
        profile = 'balanced'
    base_profile = 'balanced' if profile == 'custom' else profile
    base = deepcopy(_PROFILE_PRESETS[base_profile])

    raw_pre = raw.get('preGame') if isinstance(raw.get('preGame'), dict) else {}
    raw_live = raw.get('live') if isinstance(raw.get('live'), dict) else {}
    raw_canon = raw.get('canonicalization') if isinstance(raw.get('canonicalization'), dict) else {}
    pre = base['preGame']
    live = base['live']
    canonicalization = base.get('canonicalization') if isinstance(base.get('canonicalization'), dict) else {'mode': 'deterministic_only', 'maxProposalsPerGmCall': 0, 'autoCommitGroundedShared': False}
    mode = str(raw_canon.get('mode') or canonicalization.get('mode') or 'deterministic_only').strip().lower()
    if mode not in {'deterministic_only', 'same_call_bounded'}:
        mode = 'deterministic_only'
    canonicalization['mode'] = mode
    canonicalization['maxProposalsPerGmCall'] = _positive_int(raw_canon.get('maxProposalsPerGmCall'), int(canonicalization.get('maxProposalsPerGmCall') or 0), 0, 5)
    if 'autoCommitGroundedShared' in raw_canon:
        canonicalization['autoCommitGroundedShared'] = bool(raw_canon.get('autoCommitGroundedShared'))
    else:
        canonicalization['autoCommitGroundedShared'] = bool(canonicalization.get('autoCommitGroundedShared', False))
    if mode == 'deterministic_only':
        canonicalization['maxProposalsPerGmCall'] = 0
        canonicalization['autoCommitGroundedShared'] = False

    if isinstance(raw_pre.get('providerTasks'), list):
        # Lot21 rich prep may include world_foundry + creative_critique; keep them
        # when a policy is re-normalized with an echoed providerTasks list.
        allowed = {
            'world_foundry', 'creative_critique',
            'scenario_plan', 'npc_and_cast', 'opening_frame',
        }
        pre['providerTasks'] = [str(value) for value in raw_pre['providerTasks'] if str(value) in allowed]
    pre['maxCalls'] = _positive_int(raw_pre.get('maxCalls'), int(pre['maxCalls']), 0, 20)
    pre['maxRequestedTokens'] = _positive_int(raw_pre.get('maxRequestedTokens'), int(pre['maxRequestedTokens']), 0, 50000)
    pre['maxTokensPerCall'] = _positive_int(raw_pre.get('maxTokensPerCall'), int(pre['maxTokensPerCall']), 64, 8192)
    pre['timeoutScale'] = _positive_float(raw_pre.get('timeoutScale'), float(pre['timeoutScale']), 0.25, 3.0)

    live['maxCallsPerTurn'] = _positive_int(raw_live.get('maxCallsPerTurn'), int(live['maxCallsPerTurn']), 1, 12)
    live['maxCallsPerRound'] = _positive_int(raw_live.get('maxCallsPerRound'), int(live['maxCallsPerRound']), 1, 240)
    live['maxRequestedTokensPerTurn'] = _positive_int(raw_live.get('maxRequestedTokensPerTurn'), int(live['maxRequestedTokensPerTurn']), 128, 20000)
    live['maxProviderAttemptsPerRole'] = _positive_int(raw_live.get('maxProviderAttemptsPerRole'), int(live['maxProviderAttemptsPerRole']), 1, 4)
    live['timeoutScale'] = _positive_float(raw_live.get('timeoutScale'), float(live['timeoutScale']), 0.25, 3.0)
    floor = live.get('narrativeFloor') if isinstance(live.get('narrativeFloor'), dict) else {'gmResolvedBeat': True, 'reservedCallsPerTurn': 1}
    raw_floor = raw_live.get('narrativeFloor') if isinstance(raw_live.get('narrativeFloor'), dict) else {}
    floor['gmResolvedBeat'] = bool(raw_floor.get('gmResolvedBeat', floor.get('gmResolvedBeat', True)))
    floor['reservedCallsPerTurn'] = _positive_int(raw_floor.get('reservedCallsPerTurn'), int(floor.get('reservedCallsPerTurn') or 1), 0, 2)
    live['narrativeFloor'] = floor
    role_limits = live.get('roleMaxTokens') if isinstance(live.get('roleMaxTokens'), dict) else {}
    raw_role_limits = raw_live.get('roleMaxTokens') if isinstance(raw_live.get('roleMaxTokens'), dict) else {}
    for role, fallback in list(role_limits.items()):
        role_limits[role] = _positive_int(raw_role_limits.get(role), int(fallback), 64, 8192)
    for role, value in raw_role_limits.items():
        if str(role) not in role_limits:
            role_limits[str(role)] = _positive_int(value, 512, 64, 8192)
    live['roleMaxTokens'] = role_limits
    # Financed parties historically forced a single attempt. Keep that default for
    # single-connection tables, but do not collapse multi-slot failover when the
    # host explicitly provisioned more than one provider attempt / pool.
    if raw.get('phases'):
        explicit_attempts = raw_live.get('maxProviderAttemptsPerRole')
        multi_slot = bool(raw.get('supportsMultipleProviders') or raw.get('providerPoolSize', 0) and int(raw.get('providerPoolSize') or 0) > 1)
        if explicit_attempts is None and not multi_slot:
            live['maxProviderAttemptsPerRole'] = 1

    return {
        'version': GENERATION_COST_POLICY_VERSION,
        'profile': profile,
        'phases': _phase_policies(raw.get('phases')),
        'preGame': pre,
        'canonicalization': canonicalization,
        'live': live,
        'truth': {
            'unit': 'provider calls and requested output-token ceilings; not a currency estimate',
            'narrativeFloor': 'a resolved table beat reserves GM narration before auxiliary calls',
            'actualBillingKnown': False,
            'promptTokensMeasured': False,
            'providerUsageMayDiffer': True,
        },
        'updatedAt': _utc_stamp(),
    }


def ensure_generation_cost_runtime(state: dict[str, Any]) -> dict[str, Any]:
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    policy = normalize_generation_cost_policy(config.get('generationCostPolicy') if isinstance(config.get('generationCostPolicy'), dict) else None)
    config['generationCostPolicy'] = policy
    state['config'] = config
    runtime = state.get('generationCostRuntime') if isinstance(state.get('generationCostRuntime'), dict) else {}
    if runtime.get('version') != GENERATION_COST_RUNTIME_VERSION:
        # v285 adds savings counters.  Preserve the accumulated usage from v1
        # rather than making a profile/runtime migration look like free budget.
        previous = deepcopy(runtime) if isinstance(runtime, dict) else {}
        previous_pre = previous.get('preGame') if isinstance(previous.get('preGame'), dict) else {}
        previous_live = previous.get('live') if isinstance(previous.get('live'), dict) else {}
        runtime = {
            'version': GENERATION_COST_RUNTIME_VERSION,
            'preGame': {
                'calls': int(previous_pre.get('calls') or 0),
                'requestedTokens': int(previous_pre.get('requestedTokens') or 0),
            },
            'live': {
                'calls': int(previous_live.get('calls') or 0),
                'requestedTokens': int(previous_live.get('requestedTokens') or 0),
                'avoidedCalls': int(previous_live.get('avoidedCalls') or 0),
                'avoidedTokenCeiling': int(previous_live.get('avoidedTokenCeiling') or 0),
                'byTurn': deepcopy(previous_live.get('byTurn') or {}),
                'byRound': deepcopy(previous_live.get('byRound') or {}),
            },
            'records': deepcopy(previous.get('records') or [])[-160:],
            'policyProfile': policy['profile'],
            'updatedAt': _utc_stamp(),
        }
    runtime.setdefault('preGame', {'calls': 0, 'requestedTokens': 0})
    runtime.setdefault('live', {'calls': 0, 'requestedTokens': 0, 'avoidedCalls': 0, 'avoidedTokenCeiling': 0, 'byTurn': {}, 'byRound': {}})
    runtime['live'].setdefault('avoidedCalls', 0)
    runtime['live'].setdefault('avoidedTokenCeiling', 0)
    runtime.setdefault('records', [])
    runtime['policyProfile'] = policy['profile']
    state['generationCostRuntime'] = runtime
    return runtime


def generation_cost_policy(state: dict[str, Any]) -> dict[str, Any]:
    ensure_generation_cost_runtime(state)
    return deepcopy((state.get('config') or {}).get('generationCostPolicy') or {})


def preparation_provider_task_enabled(state: dict[str, Any], task_id: str) -> bool:
    policy = generation_cost_policy(state)
    pre = policy.get('preGame') if isinstance(policy.get('preGame'), dict) else {}
    allowed = {str(value) for value in (pre.get('providerTasks') or [])}
    return str(task_id) in allowed and int(pre.get('maxCalls') or 0) > 0 and int(pre.get('maxRequestedTokens') or 0) > 0


def clamp_preparation_budget(state: dict[str, Any], *, task_id: str, budget: dict[str, Any]) -> dict[str, Any]:
    policy = generation_cost_policy(state)
    pre = policy.get('preGame') if isinstance(policy.get('preGame'), dict) else {}
    row = deepcopy(budget)
    row['maxTokens'] = min(int(row.get('maxTokens') or 768), int(pre.get('maxTokensPerCall') or 768))
    row['timeoutSeconds'] = max(3.0, float(row.get('timeoutSeconds') or 60.0) * float(pre.get('timeoutScale') or 1.0))
    row['generationCostProfile'] = str(policy.get('profile') or 'balanced')
    row['generationPhase'] = 'preGame'
    return row


def clamp_live_budget(state: dict[str, Any], *, role: str, budget: dict[str, Any]) -> dict[str, Any]:
    policy = generation_cost_policy(state)
    live = policy.get('live') if isinstance(policy.get('live'), dict) else {}
    row = deepcopy(budget)
    role_limits = live.get('roleMaxTokens') if isinstance(live.get('roleMaxTokens'), dict) else {}
    role_limit = int(role_limits.get(str(role)) or row.get('maxTokens') or 512)
    row['maxTokens'] = min(int(row.get('maxTokens') or role_limit), role_limit)
    row['timeoutSeconds'] = max(3.0, float(row.get('timeoutSeconds') or 60.0) * float(live.get('timeoutScale') or 1.0))
    row['generationCostProfile'] = str(policy.get('profile') or 'balanced')
    row['generationPhase'] = 'live'
    return row


def _turn_round_keys(state: dict[str, Any], *, turn_offset: int = 0) -> tuple[str, str]:
    turn_state = state.get('runtimeTurnState') if isinstance(state.get('runtimeTurnState'), dict) else {}
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    round_no = max(1, int(turn_state.get('round') or scene.get('round') or 1))
    turn_no = max(0, int(state.get('turn') or 0) + int(turn_offset or 0))
    from branch_demo.provider_effect_runtime import active_provider_effect_context
    context = active_provider_effect_context()
    if context is not None:
        # Speaking does not advance combat initiative. Its compute allowance
        # belongs to the accepted command, including all its retries/roles.
        # In free play there is no finite combat round to exhaust forever.
        key = f'command:{context.command_id}'
        return key, f'r{round_no}' if scene.get('flowMode') == 'round_strict' else key
    return f'r{round_no}:t{turn_no}', f'r{round_no}'


def reserve_generation_call(
    state: dict[str, Any],
    *,
    phase: str,
    role: str = '',
    task_id: str = '',
    requested_tokens: int = 0,
    turn_offset: int = 0,
) -> dict[str, Any]:
    runtime = ensure_generation_cost_runtime(state)
    policy = generation_cost_policy(state)
    requested_tokens = max(0, int(requested_tokens or 0))
    now = _utc_stamp()
    if phase == 'preGame':
        pre = policy['preGame']
        usage = runtime['preGame']
        allowed = preparation_provider_task_enabled(state, task_id)
        reason = ''
        if not allowed:
            reason = 'task_disabled_by_generation_cost_policy'
        elif int(usage.get('calls') or 0) - int(usage.get('allowanceBaselineCalls') or 0) >= int(pre.get('maxCalls') or 0):
            allowed, reason = False, 'pregame_call_budget_exhausted'
        elif int(usage.get('requestedTokens') or 0) - int(usage.get('allowanceBaselineTokens') or 0) + requested_tokens > int(pre.get('maxRequestedTokens') or 0):
            allowed, reason = False, 'pregame_requested_token_budget_exhausted'
        if allowed:
            usage['calls'] = int(usage.get('calls') or 0) + 1
            usage['requestedTokens'] = int(usage.get('requestedTokens') or 0) + requested_tokens
        record = {'at': now, 'phase': phase, 'taskId': task_id, 'role': role, 'requestedTokens': requested_tokens, 'allowed': bool(allowed), 'reason': reason}
    else:
        live = policy['live']
        usage = runtime['live']
        turn_key, round_key = _turn_round_keys(state, turn_offset=turn_offset)
        by_turn = usage.setdefault('byTurn', {})
        by_round = usage.setdefault('byRound', {})
        turn_usage = by_turn.setdefault(turn_key, {'calls': 0, 'requestedTokens': 0})
        round_usage = by_round.setdefault(round_key, {'calls': 0, 'requestedTokens': 0})
        allowed, reason = True, ''
        floor = live.get('narrativeFloor') if isinstance(live.get('narrativeFloor'), dict) else {}
        reserved_gm = int(floor.get('reservedCallsPerTurn') or 0) if bool(floor.get('gmResolvedBeat', False)) else 0
        current_calls = int(turn_usage.get('calls') or 0)
        max_calls = int(live.get('maxCallsPerTurn') or 1)
        # Non-GM auxiliary/actor calls may not consume the final reserved slot
        # needed for the table-facing GM beat. The GM itself may use the full cap.
        if str(role or '') != 'gm_presenter' and reserved_gm > 0 and current_calls >= max(0, max_calls - reserved_gm):
            allowed, reason = False, 'live_turn_narrative_floor_reserved'
        elif current_calls >= max_calls:
            allowed, reason = False, 'live_turn_call_budget_exhausted'
        elif int(round_usage.get('calls') or 0) >= int(live.get('maxCallsPerRound') or 1):
            allowed, reason = False, 'live_round_call_budget_exhausted'
        elif int(turn_usage.get('requestedTokens') or 0) + requested_tokens > int(live.get('maxRequestedTokensPerTurn') or 128):
            allowed, reason = False, 'live_turn_requested_token_budget_exhausted'
        if allowed:
            usage['calls'] = int(usage.get('calls') or 0) + 1
            usage['requestedTokens'] = int(usage.get('requestedTokens') or 0) + requested_tokens
            turn_usage['calls'] += 1
            turn_usage['requestedTokens'] += requested_tokens
            round_usage['calls'] += 1
            round_usage['requestedTokens'] += requested_tokens
            # Keep only recent turn/round counters.
            if len(by_turn) > 80:
                for key in list(by_turn)[:-80]:
                    by_turn.pop(key, None)
            if len(by_round) > 24:
                for key in list(by_round)[:-24]:
                    by_round.pop(key, None)
        record = {'at': now, 'phase': 'live', 'turnKey': turn_key, 'roundKey': round_key, 'taskId': task_id, 'role': role, 'requestedTokens': requested_tokens, 'allowed': bool(allowed), 'reason': reason}
    records = runtime.get('records') if isinstance(runtime.get('records'), list) else []
    records.append(record)
    runtime['records'] = records[-160:]
    runtime['updatedAt'] = now
    state['generationCostRuntime'] = runtime
    return record



def record_avoided_generation_call(
    state: dict[str, Any],
    *,
    role: str,
    reason: str,
    token_ceiling: int = 0,
    task_id: str = '',
) -> dict[str, Any]:
    """Record a provider call deliberately not made because local truth sufficed.

    token_ceiling is the configured output ceiling that would have been available,
    not measured provider usage or a billing estimate.
    """
    runtime = ensure_generation_cost_runtime(state)
    live = runtime.setdefault('live', {})
    live['avoidedCalls'] = int(live.get('avoidedCalls') or 0) + 1
    live['avoidedTokenCeiling'] = int(live.get('avoidedTokenCeiling') or 0) + max(0, int(token_ceiling or 0))
    now = _utc_stamp()
    record = {
        'at': now,
        'phase': 'live',
        'kind': 'provider_call_avoided',
        'role': str(role or ''),
        'taskId': str(task_id or ''),
        'tokenCeiling': max(0, int(token_ceiling or 0)),
        'allowed': True,
        'reason': str(reason or 'deterministic_outcome_sufficient'),
    }
    runtime.setdefault('records', []).append(record)
    runtime['records'] = runtime['records'][-160:]
    runtime['updatedAt'] = now
    state['generationCostRuntime'] = runtime
    return record

def max_provider_attempts_per_role(state: dict[str, Any]) -> int:
    policy = generation_cost_policy(state)
    live = policy.get('live') if isinstance(policy.get('live'), dict) else {}
    return max(1, int(live.get('maxProviderAttemptsPerRole') or 1))


def consequence_capture_policy(state: dict[str, Any]) -> dict[str, Any]:
    policy = generation_cost_policy(state)
    row = policy.get('canonicalization') if isinstance(policy.get('canonicalization'), dict) else {}
    return {
        'mode': str(row.get('mode') or 'deterministic_only'),
        'maxProposalsPerGmCall': max(0, int(row.get('maxProposalsPerGmCall') or 0)),
        'autoCommitGroundedShared': bool(row.get('autoCommitGroundedShared', False)),
    }


def update_generation_cost_policy(state: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    current = generation_cost_policy(state)
    # Changing the named profile means "load that preset from a clean base".
    # Otherwise the previous profile's expanded sections would silently override
    # the new preset and a switch balanced -> economy would remain balanced in fact.
    if 'profile' in patch:
        merged: dict[str, Any] = {'profile': patch.get('profile')}
    else:
        merged = deepcopy(current)
    for section in ('preGame', 'canonicalization', 'live', 'phases'):
        if isinstance(patch.get(section), dict):
            merged.setdefault(section, {})
            merged[section].update(deepcopy(patch[section]))
    normalized = normalize_generation_cost_policy(merged)
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    config['generationCostPolicy'] = normalized
    state['config'] = config
    runtime = ensure_generation_cost_runtime(state)
    runtime['policyProfile'] = normalized['profile']
    runtime['updatedAt'] = _utc_stamp()
    runtime.setdefault('records', []).append({'at': runtime['updatedAt'], 'phase': 'policy', 'kind': 'policy_updated', 'profile': normalized['profile'], 'allowed': True, 'reason': 'operator_update'})
    runtime['records'] = runtime['records'][-160:]
    state['generationCostRuntime'] = runtime
    return normalized


def generation_cost_summary(state: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_generation_cost_runtime(state)
    policy = generation_cost_policy(state)
    return {
        'version': GENERATION_COST_RUNTIME_VERSION,
        'policy': policy,
        'usage': {
            'preGame': deepcopy(runtime.get('preGame') or {}),
            'live': {
                'calls': int((runtime.get('live') or {}).get('calls') or 0),
                'requestedTokens': int((runtime.get('live') or {}).get('requestedTokens') or 0),
                'avoidedCalls': int((runtime.get('live') or {}).get('avoidedCalls') or 0),
                'avoidedTokenCeiling': int((runtime.get('live') or {}).get('avoidedTokenCeiling') or 0),
                'currentTurn': deepcopy(((runtime.get('live') or {}).get('byTurn') or {}).get(_turn_round_keys(state)[0]) or {}),
                'currentRound': deepcopy(((runtime.get('live') or {}).get('byRound') or {}).get(_turn_round_keys(state)[1]) or {}),
            },
        },
        'recent': deepcopy((runtime.get('records') or [])[-20:]),
        'truth': deepcopy(policy.get('truth') or {}),
    }
