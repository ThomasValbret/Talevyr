from __future__ import annotations

from copy import deepcopy
from typing import Any

from branch_demo.runtime_fault_containment import ladder_for_role

ROLE_LABELS = {
    'world_foundry': 'World foundry',
    'campaign_architect': 'Campaign architect',
    'rules_arbiter': 'Rules arbiter',
    'perception_dispatcher': 'Perception dispatcher',
    'npc_director': 'NPC director',
    'companion_director': 'Companion director',
    'narrator': 'Narrator',
    'gm_presenter': 'GM presenter',
}

RUNTIME_ALLOCATION_MODES = [
    {'value': 'auto_single_active', 'label': 'Auto single active'},
    {'value': 'manual_pinned', 'label': 'Manual pinned'},
    {'value': 'prompt_or_backend_only', 'label': 'Prompt or backend only'},
]

NPC_MEDIATION_MODES = [
    {'value': 'gm_only', 'label': 'GM only'},
    {'value': 'quoted_if_allowed', 'label': 'Quoted if allowed'},
]

PROVIDER_ROUTING_MODES = [
    {'value': 'single_llm_multi_role', 'label': 'Single LLM / many roles'},
    {'value': 'deterministic_split', 'label': 'Deterministic split'},
    {'value': 'manual_per_role', 'label': 'Manual per-role slot'},
]

SCENE_SPEAKER_ROUTING_MODES = [
    {'value': 'scene_router', 'label': 'Scene router disciplined'},
    {'value': 'gm_facade_only', 'label': 'GM facade only'},
]

DIRECT_SPEECH_POLICIES = [
    {'value': 'gm_mediated', 'label': 'GM mediated'},
    {'value': 'router_if_room', 'label': 'Router if room'},
]

AI_INITIATIVE_POLICIES = [
    {'value': 'their_turn_only', 'label': 'Their turn only'},
    {'value': 'router_when_active', 'label': 'Router when active'},
]

ACTOR_RAG_MODES = [
    {'value': 'disabled', 'label': 'Disabled'},
    {'value': 'light', 'label': 'Light'},
    {'value': 'standard', 'label': 'Standard'},
    {'value': 'deep', 'label': 'Deep'},
]

ROLE_RUNTIME_HINTS = {
    'world_foundry': {'latencyTier': 'high', 'costTier': 'medium', 'swapPolicy': 'cold_start_ok'},
    'campaign_architect': {'latencyTier': 'medium', 'costTier': 'medium', 'swapPolicy': 'burst_only'},
    'rules_arbiter': {'latencyTier': 'low', 'costTier': 'low', 'swapPolicy': 'keep_hot_if_busy'},
    'perception_dispatcher': {'latencyTier': 'low', 'costTier': 'low', 'swapPolicy': 'backend_first'},
    'npc_director': {'latencyTier': 'medium', 'costTier': 'medium', 'swapPolicy': 'warm_for_dialogue'},
    'companion_director': {'latencyTier': 'medium', 'costTier': 'medium', 'swapPolicy': 'warm_for_party_turns'},
    'narrator': {'latencyTier': 'medium', 'costTier': 'medium', 'swapPolicy': 'burst_only'},
    'gm_presenter': {'latencyTier': 'medium', 'costTier': 'high', 'swapPolicy': 'prefer_hot'},
}

ROLE_MEMORY_PLANES = {
    'world_foundry': 'world',
    'campaign_architect': 'campaign',
    'rules_arbiter': 'rules',
    'perception_dispatcher': 'perception',
    'npc_director': 'npc',
    'companion_director': 'party',
    'narrator': 'narration',
    'gm_presenter': 'presentation',
}


def _default_controller_for_role(role: str, gm_mode: str) -> str:
    if role == 'rules_arbiter':
        return 'backend_authoritative'
    if role == 'perception_dispatcher':
        return 'backend_policy'
    if gm_mode == 'ai_gm':
        return 'provider_or_fallback' if role == 'gm_presenter' else 'provider_or_backend'
    if gm_mode == 'all_ai_table':
        return 'provider_or_backend' if role in {'gm_presenter', 'npc_director', 'companion_director', 'narrator'} else 'backend_policy'
    if gm_mode == 'human_gm_ai_team':
        if role == 'gm_presenter':
            return 'human'
        if role in {'npc_director', 'companion_director', 'narrator'}:
            return 'provider_or_prompt_kit'
        return 'backend_policy'
    if gm_mode == 'co_gm_ai_support':
        if role == 'gm_presenter':
            return 'human'
        if role in {'npc_director', 'companion_director', 'narrator', 'campaign_architect'}:
            return 'provider_or_prompt_kit'
        return 'backend_policy'
    if gm_mode == 'human_facilitated':
        if role == 'gm_presenter':
            return 'human'
        if role in {'npc_director', 'companion_director', 'narrator'}:
            return 'prompt_kit'
        return 'backend_policy'
    return 'backend_policy'

DIRECTOR_ROLE_ORDER = [
    'world_foundry',
    'campaign_architect',
    'rules_arbiter',
    'perception_dispatcher',
    'npc_director',
    'companion_director',
    'narrator',
    'gm_presenter',
]


def build_director_stack(*, prompt_dossier: dict[str, Any], provider_settings: dict[str, Any], gm_mode: str, interaction_policy: dict[str, Any], world_frame: dict[str, Any] | None = None, campaign_frame: dict[str, Any] | None = None, requested: dict[str, Any] | None = None) -> dict[str, Any]:
    requested = requested if isinstance(requested, dict) else {}
    per_role = requested.get('providers') if isinstance(requested.get('providers'), dict) else {}
    requested_controllers = requested.get('controllers') if isinstance(requested.get('controllers'), dict) else {}
    provider_bound = bool(str(provider_settings.get('provider') or '').strip() and str(provider_settings.get('model') or '').strip())
    routing_plan = build_provider_routing_plan(provider_settings=provider_settings, requested=requested, roles=DIRECTOR_ROLE_ORDER)
    slots = {str(row.get('id') or ''): row for row in (routing_plan.get('providerPool') or []) if isinstance(row, dict)}
    roles: list[dict[str, Any]] = []
    prompts = {
        'world_foundry': str(prompt_dossier.get('worldGenesisPrompt') or prompt_dossier.get('gmMasterPrompt') or ''),
        'campaign_architect': str(prompt_dossier.get('campaignGenesisPrompt') or prompt_dossier.get('gmMasterPrompt') or ''),
        'rules_arbiter': str(prompt_dossier.get('rulesPrompt') or ''),
        'perception_dispatcher': str(prompt_dossier.get('perceptionPrompt') or ''),
        'npc_director': str(prompt_dossier.get('npcDirectorPrompt') or ''),
        'companion_director': str(prompt_dossier.get('companionDirectorPrompt') or ''),
        'narrator': str(prompt_dossier.get('narratorPrompt') or ''),
        'gm_presenter': str(prompt_dossier.get('gmMasterPrompt') or ''),
    }
    for role in DIRECTOR_ROLE_ORDER:
        cfg = per_role.get(role) if isinstance(per_role.get(role), dict) else {}
        slot_id = str((routing_plan.get('perRoleSlot') or {}).get(role) or '').strip()
        slot = slots.get(slot_id) if slot_id else {}
        provider_name = str(cfg.get('provider') or ((slot or {}).get('provider')) or provider_settings.get('provider') or '')
        model = str(cfg.get('model') or ((slot or {}).get('model')) or provider_settings.get('model') or '')
        controller = str(requested_controllers.get(role) or _default_controller_for_role(role, gm_mode))
        from branch_demo.launch_round import connection_fields
        connection = connection_fields(provider_settings, {**(slot or {}), **{k:v for k,v in cfg.items() if v}})
        roles.append({
            'role': role,
            'enabled': bool(prompts.get(role) or role in {'gm_presenter', 'rules_arbiter'}),
            'provider': provider_name,
            'model': model,
            'slotId': slot_id,
            'baseUrl': connection['baseUrl'],
            'apiKeyEnv': connection['apiKeyEnv'],
            'promptBound': bool(prompts.get(role)),
            'mode': 'provider' if provider_bound and provider_name and model and gm_mode == 'ai_gm' else 'fallback_or_backend',
            'controller': controller,
            'memoryPlane': ROLE_MEMORY_PLANES.get(role, 'shared'),
            'substitutableByHuman': role not in {'rules_arbiter', 'perception_dispatcher'},
            'handoffSurface': 'gm_assist_bundle' if controller in {'human', 'prompt_kit', 'provider_or_prompt_kit'} else 'session_runtime',
        })
    active_pipeline = ['rules_arbiter', 'perception_dispatcher', 'npc_director', 'narrator', 'gm_presenter']
    if gm_mode in {'human_facilitated', 'human_gm_ai_team', 'co_gm_ai_support'}:
        active_pipeline = ['world_foundry', 'campaign_architect', 'rules_arbiter', 'perception_dispatcher', 'npc_director', 'companion_director', 'gm_presenter']
    runtime_policy = requested.get('runtimePolicy') if isinstance(requested.get('runtimePolicy'), dict) else {}
    allocation_mode = str(runtime_policy.get('allocationMode') or ('auto_single_active' if provider_bound else 'prompt_or_backend_only'))
    return {
        'version': 'director_stack_v4',
        'gmMode': gm_mode,
        'providerBound': provider_bound,
        'interactionPolicy': deepcopy(interaction_policy or {}),
        'worldFrame': deepcopy(world_frame or {}),
        'campaignFrame': deepcopy(campaign_frame or {}),
        'roles': roles,
        'activePipeline': active_pipeline,
        'facadeRole': 'gm_presenter',
        'supportsHumanSubstitution': True,
        'controllerSummary': {row['role']: row['controller'] for row in roles},
        'providerRouting': routing_plan,
        'runtimePolicy': {
            'allocationMode': allocation_mode,
            'allowAutoUnload': bool(runtime_policy.get('allowAutoUnload', True)),
            'warmRoles': [str(x) for x in (runtime_policy.get('warmRoles') or []) if str(x)],
            'fallbackModel': str(runtime_policy.get('fallbackModel') or ''),
        },
    }


def list_director_role_blueprint() -> list[dict[str, Any]]:
    gm_modes = ['ai_gm', 'co_gm_ai_support', 'human_gm_ai_team', 'human_facilitated', 'all_ai_table']
    rows: list[dict[str, Any]] = []
    for role in DIRECTOR_ROLE_ORDER:
        rows.append({
            'role': role,
            'label': ROLE_LABELS.get(role, role.replace('_', ' ').title()),
            'memoryPlane': ROLE_MEMORY_PLANES.get(role, 'shared'),
            'substitutableByHuman': role not in {'rules_arbiter', 'perception_dispatcher'},
            'defaultControllers': {mode: _default_controller_for_role(role, mode) for mode in gm_modes},
            'runtimeHints': {**deepcopy(ROLE_RUNTIME_HINTS.get(role, {})), 'faultContainmentLadder': ladder_for_role(role)},
        })
    return rows


ROLE_FAMILIES = {
    'world_foundry': 'foundation',
    'campaign_architect': 'foundation',
    'rules_arbiter': 'adjudication',
    'perception_dispatcher': 'adjudication',
    'npc_director': 'cast',
    'companion_director': 'cast',
    'narrator': 'presentation',
    'gm_presenter': 'presentation',
}


def _normalize_provider_slot(slot: dict[str, Any] | None, *, index: int, fallback: dict[str, Any]) -> dict[str, Any]:
    row = deepcopy(slot) if isinstance(slot, dict) else {}
    if row.get('inheritPrimary'):
        row.update({k: fallback.get(k, '') for k in ('provider','model','baseUrl','apiKeyEnv')})
    slot_id = str(row.get('id') or row.get('slotId') or f'slot_{index + 1}').strip() or f'slot_{index + 1}'
    provider = str(row.get('provider') or fallback.get('provider') or '').strip()
    model = str(row.get('model') or fallback.get('model') or '').strip()
    from branch_demo.launch_round import connection_fields
    connection = connection_fields(fallback, {**row, 'baseUrl':row.get('baseUrl') or row.get('apiBaseUrl') or ''})
    base_url = connection['baseUrl']
    api_key_env = connection['apiKeyEnv']
    return {
        'id': slot_id,
        'inheritPrimary': bool(row.get('inheritPrimary')),
        'label': str(row.get('label') or f'Slot {index + 1}').strip() or f'Slot {index + 1}',
        'provider': provider,
        'model': model,
        'baseUrl': base_url,
        'apiKeyEnv': api_key_env,
        'ownerScope': str(row.get('ownerScope') or 'server').strip() or 'server',
        'supportsHotSwap': bool(row.get('supportsHotSwap', False)),
    }


def build_provider_routing_plan(*, provider_settings: dict[str, Any], requested: dict[str, Any] | None = None, roles: list[str] | None = None) -> dict[str, Any]:
    requested = requested if isinstance(requested, dict) else {}
    routing = requested.get('routing') if isinstance(requested.get('routing'), dict) else {}
    requested_pool = requested.get('providerPool') if isinstance(requested.get('providerPool'), list) else []
    fallback = {
        'provider': str(provider_settings.get('provider') or ''),
        'model': str(provider_settings.get('model') or ''),
        'baseUrl': str(provider_settings.get('baseUrl') or ''),
        'apiKeyEnv': str(provider_settings.get('apiKeyEnv') or ''),
    }
    pool = [_normalize_provider_slot(row, index=index, fallback=fallback) for index, row in enumerate(requested_pool) if isinstance(row, dict)]
    if not pool:
        pool = [_normalize_provider_slot({'id': 'primary', 'label': 'Primary table LLM'}, index=0, fallback=fallback)]
    slot_ids = [row['id'] for row in pool]
    mode = str(routing.get('mode') or ('single_llm_multi_role' if len(pool) <= 1 else 'deterministic_split')).strip()
    if mode not in {item['value'] for item in PROVIDER_ROUTING_MODES}:
        mode = 'single_llm_multi_role' if len(pool) <= 1 else 'deterministic_split'
    per_role_slot_requested = routing.get('perRoleSlot') if isinstance(routing.get('perRoleSlot'), dict) else {}
    role_order = list(roles or DIRECTOR_ROLE_ORDER)
    family_order = ['foundation', 'adjudication', 'cast', 'presentation']
    family_assignments: dict[str, str] = {}
    if mode == 'single_llm_multi_role':
        family_assignments = {family: slot_ids[0] for family in family_order}
    elif mode == 'deterministic_split':
        for idx, family in enumerate(family_order):
            family_assignments[family] = slot_ids[idx % len(slot_ids)]
    per_role_slot: dict[str, str] = {}
    for role in role_order:
        explicit = str(per_role_slot_requested.get(role) or '').strip()
        if explicit and explicit in slot_ids:
            per_role_slot[role] = explicit
            continue
        if mode == 'manual_per_role' and slot_ids:
            per_role_slot[role] = slot_ids[0]
            continue
        family = ROLE_FAMILIES.get(role, 'presentation')
        per_role_slot[role] = family_assignments.get(family, slot_ids[0])
    return {
        'mode': mode,
        'providerPool': pool,
        'perRoleSlot': per_role_slot,
        'familyAssignments': family_assignments,
        'deterministic': True,
        'supportsMultipleProviders': len(pool) > 1,
        'note': (
            'One configured model can carry several hidden roles; deterministic splitting only starts when multiple provider slots are present.'
            if mode == 'single_llm_multi_role'
            else 'Roles are pinned deterministically to provider slots by family unless manually overridden.'
        ),
    }
