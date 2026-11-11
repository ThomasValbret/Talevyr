from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from core.provider_contracts import normalize_provider
from branch_demo.director_stack import DIRECTOR_ROLE_ORDER, ROLE_LABELS

GENERALIST_ROLE = 'all'
AI_POWER_TIERS = [
    {'value': 'api', 'label': 'API / haute capacité', 'score': 300},
    {'value': 'local_high_b', 'label': 'Local B élevé', 'score': 220},
    {'value': 'local_mid_b', 'label': 'Local B moyen', 'score': 170},
    {'value': 'local_low_b', 'label': 'Local B faible', 'score': 110},
    {'value': 'unknown', 'label': 'Puissance non déclarée', 'score': 60},
]


def ai_role_options() -> list[dict[str, str]]:
    return [{'value': GENERALIST_ROLE, 'label': 'all · MJ généraliste'}] + [
        {'value': role, 'label': ROLE_LABELS.get(role, role.replace('_', ' ').title())}
        for role in DIRECTOR_ROLE_ORDER
    ]


def _tier_score(value: str) -> int:
    row = next((item for item in AI_POWER_TIERS if item['value'] == value), None)
    return int((row or AI_POWER_TIERS[-1])['score'])


def infer_power_tier(*, provider: str = '', model: str = '', base_url: str = '', declared: str = '') -> str:
    declared = str(declared or '').strip()
    if declared in {item['value'] for item in AI_POWER_TIERS}:
        return declared
    provider_name = normalize_provider(provider)
    base = str(base_url or '').lower()
    model_name = str(model or '').lower()
    if provider_name == 'openai' or (provider_name == 'openai_compat' and base and not any(token in base for token in ('127.0.0.1', 'localhost', '0.0.0.0'))):
        return 'api'
    if 'mixtral' in model_name or any(token in model_name for token in ('32b', '70b', '72b')):
        return 'local_high_b'
    matches = re.findall(r'(\d+(?:\.\d+)?)\s*b\b', model_name)
    if matches:
        size_b = max(float(item) for item in matches)
        if size_b >= 20:
            return 'local_high_b'
        if size_b >= 10:
            return 'local_mid_b'
        return 'local_low_b'
    if any(token in model_name for token in ('gpt-', 'o3', 'o4', 'large', 'opus', 'sonnet')):
        return 'api'
    if any(token in model_name for token in ('12b', '14b', '13b')):
        return 'local_mid_b'
    if any(token in model_name for token in ('8b', '7b', '4b', '3b', 'mini', 'small')):
        return 'local_low_b'
    return 'unknown'


def _normalize_roles(raw_roles: Any) -> list[str]:
    if isinstance(raw_roles, str):
        roles = [raw_roles]
    elif isinstance(raw_roles, list):
        roles = [str(item) for item in raw_roles]
    else:
        roles = []
    normalized: list[str] = []
    for role in roles:
        value = str(role or '').strip()
        if not value:
            continue
        if value == GENERALIST_ROLE:
            return [GENERALIST_ROLE]
        if value in DIRECTOR_ROLE_ORDER and value not in normalized:
            normalized.append(value)
    return normalized or [GENERALIST_ROLE]


def normalize_ai_launch_slot(slot: dict[str, Any] | None, *, index: int = 0, default_role: str = GENERALIST_ROLE) -> dict[str, Any]:
    row = slot if isinstance(slot, dict) else {}
    provider = normalize_provider(row.get('provider') or '')
    model = str(row.get('model') or '').strip()
    base_url = str(row.get('baseUrl') or row.get('endpoint') or row.get('apiBaseUrl') or '').strip()
    api_key_env = str(row.get('apiKeyEnv') or '').strip()
    roles = _normalize_roles(row.get('roles') if 'roles' in row else row.get('role') or default_role)
    power_tier = infer_power_tier(provider=provider, model=model, base_url=base_url, declared=str(row.get('powerTier') or row.get('power') or ''))
    slot_id = str(row.get('id') or row.get('slotId') or ('primary_ai' if index == 0 else f'ai_{index + 1}')).strip()
    hyperparameters = row.get('hyperparameters') if isinstance(row.get('hyperparameters'), dict) else {}
    validation_token = str(row.get('validationToken') or '').strip()
    validation_ok = bool(row.get('validationOk') or row.get('validated'))
    configured = bool(provider and model)
    return {
        'id': slot_id,
        'label': str(row.get('label') or ('IA MJ principale' if index == 0 else f'IA spécialisée {index}')).strip(),
        'provider': provider,
        'model': model,
        'baseUrl': base_url,
        'apiKeyEnv': api_key_env,
        'roles': roles,
        'powerTier': power_tier,
        'powerScore': _tier_score(power_tier),
        'hyperparametersEnabled': bool(row.get('hyperparametersEnabled') or bool(hyperparameters)),
        'hyperparameters': deepcopy(hyperparameters),
        'validationOk': validation_ok,
        'validationToken': validation_token,
        'configured': configured,
        'usable': configured and validation_ok,
        'planned': configured or bool(row.get('planned', True)),
        'missingReason': '' if configured else 'missing_provider_or_model',
    }


def _slot_sort_key(slot: dict[str, Any]) -> tuple[int, int, str]:
    return (
        int(slot.get('powerScore') or 0),
        1 if str(slot.get('provider') or '') == 'openai' else 0,
        str(slot.get('id') or ''),
    )


def build_ai_launch_plan(*, slots: list[dict[str, Any]] | None = None, primary: dict[str, Any] | None = None, roles: list[str] | None = None, delegated_to_players: bool = False, embedding_plan: dict[str, Any] | None = None) -> dict[str, Any]:
    role_order = [role for role in (roles or DIRECTOR_ROLE_ORDER) if role in DIRECTOR_ROLE_ORDER]
    raw_slots = list(slots or [])
    if primary is not None:
        raw_slots = [primary] + raw_slots
    normalized = [normalize_ai_launch_slot(row, index=index) for index, row in enumerate(raw_slots) if isinstance(row, dict)]
    if not normalized and primary is None:
        normalized = [normalize_ai_launch_slot({}, index=0)]

    configured = [slot for slot in normalized if slot.get('configured')]
    validated = [slot for slot in configured if slot.get('validationOk')]
    planned_missing = [slot for slot in normalized if not slot.get('configured')]
    strongest = max(validated or configured, key=_slot_sort_key, default=None)

    explicit_assignments: dict[str, str] = {}
    generalist_ids: list[str] = []
    for slot in validated or configured:
        slot_roles = [str(item) for item in slot.get('roles') or []]
        if GENERALIST_ROLE in slot_roles:
            generalist_ids.append(str(slot.get('id') or ''))
            continue
        for role in slot_roles:
            if role in role_order and role not in explicit_assignments:
                explicit_assignments[role] = str(slot.get('id') or '')

    generalist = strongest
    if generalist_ids:
        candidates = [slot for slot in (validated or configured) if str(slot.get('id') or '') in generalist_ids]
        if candidates:
            generalist = max(candidates, key=_slot_sort_key)
    if not generalist:
        generalist = strongest

    fallback_roles = [role for role in role_order if role not in explicit_assignments]
    effective_assignments = dict(explicit_assignments)
    if generalist:
        for role in fallback_roles:
            effective_assignments[role] = str(generalist.get('id') or '')

    role_rows = []
    slots_by_id = {str(slot.get('id') or ''): slot for slot in normalized}
    for role in role_order:
        slot_id = effective_assignments.get(role, '')
        slot = slots_by_id.get(slot_id, {})
        role_rows.append({
            'role': role,
            'label': ROLE_LABELS.get(role, role.replace('_', ' ').title()),
            'slotId': slot_id,
            'provider': str(slot.get('provider') or ''),
            'model': str(slot.get('model') or ''),
            'assignmentKind': 'explicit' if explicit_assignments.get(role) == slot_id and slot_id else ('generalist_fallback' if slot_id else 'unassigned'),
            'covered': bool(slot_id),
        })

    return {
        'version': 'ai_launch_plan_v1',
        'roles': role_rows,
        'slots': normalized,
        'configuredSlotCount': len(configured),
        'validatedSlotCount': len(validated),
        'plannedMissingSlotCount': len(planned_missing),
        'plannedMissingSlots': planned_missing,
        'strongestGeneralistSlotId': str((generalist or {}).get('id') or ''),
        'strongestGeneralistLabel': str((generalist or {}).get('label') or ''),
        'explicitRoleAssignments': explicit_assignments,
        'fallbackRoles': fallback_roles,
        'effectiveRoleAssignments': effective_assignments,
        'canLaunchWithOneAI': bool(generalist and configured),
        'launchValidated': bool(validated),
        'selectionDelegatedToPlayers': bool(delegated_to_players),
        'embeddingPlan': normalize_embedding_plan(embedding_plan or {}),
        'rule': 'API / haute capacité > local B élevé > local B faible; uncovered roles are carried by the strongest configured generalist.',
    }


def normalize_embedding_plan(plan: dict[str, Any] | None) -> dict[str, Any]:
    row = plan if isinstance(plan, dict) else {}
    top_k_raw = row.get('topK', row.get('top_k', 6))
    chunk_raw = row.get('chunkSize', row.get('chunk_size', 900))
    try:
        top_k = max(0, min(20, int(top_k_raw)))
    except (TypeError, ValueError):
        top_k = 6
    try:
        chunk_size = max(128, min(6000, int(chunk_raw)))
    except (TypeError, ValueError):
        chunk_size = 900
    return {
        'version': 'embedding_launch_plan_v1',
        'inheritPrimary': bool(row.get('inheritPrimary', False)),
        'memoryMode': str(row.get('memoryMode') or 'session_ephemeral'),
        'provider': normalize_provider(row.get('provider') or row.get('embeddingProvider') or ''),
        'model': str(row.get('model') or row.get('embeddingModel') or '').strip(),
        'baseUrl': str(row.get('baseUrl') or '').strip(),
        'apiKeyEnv': str(row.get('apiKeyEnv') or '').strip(),
        'retrievalMode': str(row.get('retrievalMode') or 'optional'),
        'topK': top_k,
        'chunkSize': chunk_size,
        'instantiation': str(row.get('instantiation') or 'launch_declared_not_blocking'),
        'enabled': bool(row['enabled']) if 'enabled' in row else bool(row.get('provider') or row.get('embeddingProvider') or row.get('model') or row.get('embeddingModel')),
    }


def director_stack_request_from_plan(plan: dict[str, Any]) -> dict[str, Any]:
    slots = [slot for slot in (plan.get('slots') or []) if isinstance(slot, dict) and slot.get('configured')]
    slot_rows = []
    for slot in slots:
        slot_rows.append({
            'id': str(slot.get('id') or ''),
            'label': str(slot.get('label') or slot.get('id') or ''),
            'provider': str(slot.get('provider') or ''),
            'model': str(slot.get('model') or ''),
            'baseUrl': str(slot.get('baseUrl') or ''),
            'apiKeyEnv': str(slot.get('apiKeyEnv') or ''),
            'ownerScope': 'server',
            'supportsHotSwap': bool(slot.get('hyperparametersEnabled')),
        })
    if not slot_rows:
        return {}
    providers: dict[str, dict[str, str]] = {}
    slots_by_id = {str(slot.get('id') or ''): slot for slot in slots}
    per_role_slot = {}
    for role, slot_id in (plan.get('effectiveRoleAssignments') or {}).items():
        if role not in DIRECTOR_ROLE_ORDER:
            continue
        slot = slots_by_id.get(str(slot_id or ''))
        if not slot:
            continue
        per_role_slot[role] = str(slot_id)
        providers[role] = {
            'provider': str(slot.get('provider') or ''),
            'model': str(slot.get('model') or ''),
            'baseUrl': str(slot.get('baseUrl') or ''),
            'apiKeyEnv': str(slot.get('apiKeyEnv') or ''),
        }
    return {
        'providerPool': slot_rows,
        'routing': {'mode': 'manual_per_role', 'perRoleSlot': per_role_slot},
        'providers': providers,
    }


def merge_director_stack_request(base: dict[str, Any] | None, plan_request: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base if isinstance(base, dict) else {})
    if not plan_request:
        return merged
    if not merged.get('providerPool'):
        merged['providerPool'] = deepcopy(plan_request.get('providerPool') or [])
    routing = merged.get('routing') if isinstance(merged.get('routing'), dict) else {}
    plan_routing = plan_request.get('routing') if isinstance(plan_request.get('routing'), dict) else {}
    routing = {**deepcopy(plan_routing), **deepcopy(routing)}
    per_role = {**deepcopy(plan_routing.get('perRoleSlot') or {}), **deepcopy(routing.get('perRoleSlot') or {})}
    routing['perRoleSlot'] = per_role
    merged['routing'] = routing
    providers = {**deepcopy(plan_request.get('providers') or {}), **deepcopy(merged.get('providers') or {})}
    merged['providers'] = providers
    return merged
