from __future__ import annotations

from copy import deepcopy
import re
import uuid
from typing import Any

NPC_RUNTIME_VERSION = 'v161'

NPC_SOURCE_KINDS = {'structural', 'scene_pool', 'reactive', 'promoted', 'imported'}
NPC_RELATION_ROLES = {'ally', 'antagonist', 'neutral', 'mixed', 'uncertain'}
NPC_MORAL_COLORS = {'good', 'bad', 'ambiguous', 'unknown'}
NPC_SIMULATION_TIERS = {'figure', 'secondary', 'major', 'antagonist'}
NPC_SIMULATION_TIER_ORDER = {'figure': 0, 'secondary': 1, 'major': 2, 'antagonist': 3}
NPC_DRAMATIC_FUNCTIONS = {
    'witness', 'obstacle', 'relay', 'guide', 'protector', 'victim', 'temptation', 'false_lead',
    'pressure', 'sanction', 'recruiter', 'broker', 'caretaker', 'combat_support', 'combat_threat',
    'survival_resource', 'survival_burden', 'front_face', 'voice_of_world',
}
NPC_INITIATIVE_HOOK_KINDS = {'warning', 'summons', 'offer', 'request_help', 'betrayal', 'disappearance', 'threat', 'revelation', 'trade', 'migration'}
NPC_PROMOTION_REASONS = {
    'repeat_presence', 'player_attachment', 'plot_relevance', 'combat_escalation', 'investigation_dependency', 'survival_dependency', 'manual_gm_override'
}

NPC_BEAT_SIGNAL_PRIORITY = {
    'friendly': ('offer', 'request_help', 'trade', 'revelation', 'summons'),
    'inquiry': ('revelation', 'warning', 'offer', 'summons', 'trade'),
    'hostile': ('threat', 'warning', 'betrayal', 'disappearance'),
    'neutral': ('summons', 'warning', 'offer', 'trade', 'disappearance'),
}

NPC_HOOK_KIND_DEFAULTS = {
    'warning': {'urgency': 'medium', 'beatProfile': 'pressure'},
    'summons': {'urgency': 'medium', 'beatProfile': 'shift'},
    'offer': {'urgency': 'medium', 'beatProfile': 'offer'},
    'request_help': {'urgency': 'high', 'beatProfile': 'invitation'},
    'betrayal': {'urgency': 'high', 'beatProfile': 'pressure'},
    'disappearance': {'urgency': 'medium', 'beatProfile': 'shift'},
    'threat': {'urgency': 'high', 'beatProfile': 'pressure'},
    'revelation': {'urgency': 'medium', 'beatProfile': 'offer'},
    'trade': {'urgency': 'low', 'beatProfile': 'offer'},
}

NPC_GROUP_FORMATIONS = {'solo', 'pair', 'file', 'line', 'cluster', 'swarm', 'crowd', 'cell'}
NPC_GROUP_SIZE_BANDS = {'solo', 'small', 'medium', 'large'}
NPC_CREDIBILITY_BANDS = {'low', 'medium', 'high'}
NPC_RUMOR_SCOPES = {'local', 'institutional'}

_TEMPLATE_FUNCTION_MAP: dict[str, list[str]] = {
    'witness': ['witness', 'relay'],
    'pressure agent': ['pressure', 'front_face'],
    'ally': ['relay', 'protector'],
    'fixer': ['broker', 'obstacle'],
    'devotee': ['voice_of_world', 'temptation'],
    'broker': ['broker', 'relay'],
    'guide': ['guide', 'relay'],
    'guard': ['obstacle', 'combat_threat'],
    'courier': ['relay'],
    'doctor': ['caretaker', 'survival_resource'],
    'survivor': ['witness', 'survival_burden'],
}

_FRIENDLY_KEYWORDS = (
    'help', 'aid', 'save', 'protect', 'guide', 'merci', 'thank', 'please', 's il vous plait', 's’il vous plaît',
    'parlez', 'explain', 'trust', 'pardon', 'sorry', 'désolé', 'desole',
)
_HOSTILE_KEYWORDS = (
    'attack', 'strike', 'stab', 'shoot', 'threaten', 'force', 'intimidate', 'interrogate', 'steal', 'lie',
    'frappe', 'attaque', 'menace', 'force', 'intimide', 'interroge', 'vole', 'mens', 'bouscule',
)
_INQUIRY_KEYWORDS = (
    'ask', 'question', 'where', 'who', 'how', 'why', 'demande', 'questionne', 'où', 'ou', 'pourquoi', 'comment', 'qui',
)


def _slug(text: Any) -> str:
    value = re.sub(r'[^a-z0-9]+', '_', str(text or '').lower()).strip('_')
    return value or 'npc'


def _current_scene_no(state: dict[str, Any]) -> int:
    world_memory = state.get('worldMemory') if isinstance(state.get('worldMemory'), dict) else {}
    return int(world_memory.get('currentSceneNo') or 1)


def _compact_text(text: Any, *, limit: int = 160) -> str:
    value = ' '.join(str(text or '').strip().split())
    if len(value) <= limit:
        return value
    return value[: max(0, limit - 1)].rstrip() + '…'


def _first_sentence(text: Any) -> str:
    value = str(text or '').strip()
    if not value:
        return ''
    for token in ('. ', '\n', '! ', '? '):
        if token in value:
            return value.split(token, 1)[0].strip()
    return value[:140].strip()


def _normalize_list(values: Any, *, limit: int = 8) -> list[str]:
    rows: list[str] = []
    for value in values or []:
        text = str(value or '').strip()
        if text and text not in rows:
            rows.append(text)
        if len(rows) >= limit:
            break
    return rows


def _actor_alignment(actor: dict[str, Any]) -> str:
    return str(actor.get('actorAlignment') or '').strip().lower()


def _infer_relation_role(*, role: str = '', actor_category: str = '', actor_alignment: str = '') -> str:
    lower = f'{role} {actor_category} {actor_alignment}'.lower()
    if 'antagonist' in lower:
        return 'antagonist'
    if 'support' in lower or 'ally' in lower:
        return 'ally'
    if 'threat' in lower:
        return 'antagonist'
    if any(token in lower for token in ('broker', 'fixer', 'witness', 'devotee', 'neutral')):
        return 'neutral'
    return 'uncertain'


def _infer_moral_color(*, role: str = '', actor_alignment: str = '') -> str:
    lower = f'{role} {actor_alignment}'.lower()
    if any(token in lower for token in ('protector', 'healer', 'doctor', 'ally', 'caretaker')):
        return 'good'
    if any(token in lower for token in ('assassin', 'predator', 'antagonist', 'warlord', 'enforcer')):
        return 'bad'
    if any(token in lower for token in ('threat', 'fixer', 'broker', 'pressure')):
        return 'ambiguous'
    return 'unknown'


def _infer_simulation_tier(*, actor_category: str = '', role: str = '') -> str:
    lower = f'{actor_category} {role}'.lower()
    if 'antagonist' in lower:
        return 'antagonist'
    if 'figure' in lower or any(token in lower for token in ('guard', 'courier', 'worker', 'servant', 'citizen', 'passerby')):
        return 'figure'
    if 'major' in lower or any(token in lower for token in ('witness', 'broker', 'fixer', 'guide', 'doctor', 'priest', 'detective', 'ally')):
        return 'major'
    return 'secondary'


def _infer_dramatic_functions(*, role: str = '', actor_category: str = '', tags: list[str] | None = None) -> list[str]:
    rows: list[str] = []
    lower_role = str(role or '').strip().lower()
    if lower_role in _TEMPLATE_FUNCTION_MAP:
        rows.extend(_TEMPLATE_FUNCTION_MAP[lower_role])
    lower = f'{lower_role} {actor_category}'.lower()
    if 'support' in lower and 'relay' not in rows:
        rows.append('relay')
    if 'threat' in lower and 'obstacle' not in rows:
        rows.append('obstacle')
    if 'antagonist' in lower and 'front_face' not in rows:
        rows.append('front_face')
    if 'guard' in lower and 'combat_threat' not in rows:
        rows.append('combat_threat')
    if 'surviv' in lower and 'survival_burden' not in rows:
        rows.append('survival_burden')
    for raw_tag in tags or []:
        tag = str(raw_tag or '').strip().lower()
        if tag in NPC_DRAMATIC_FUNCTIONS and tag not in rows:
            rows.append(tag)
    if not rows:
        rows.append('voice_of_world')
    return rows[:4]


def _default_voice_seed_for_role(*, role: str = '', simulation_tier: str = 'secondary') -> dict[str, Any]:
    lower = str(role or '').strip().lower()
    if 'guard' in lower or 'pressure' in lower:
        return {'register': 'brief', 'density': 'brief', 'frankness': 'guarded', 'evasiveness': 'medium', 'pressureResponse': 'hardens'}
    if 'witness' in lower or 'surviv' in lower:
        return {'register': 'shaken', 'density': 'measured', 'frankness': 'partial', 'evasiveness': 'medium', 'pressureResponse': 'frays'}
    if 'ally' in lower or 'doctor' in lower or 'guide' in lower:
        return {'register': 'steady', 'density': 'measured', 'frankness': 'plain', 'evasiveness': 'low', 'pressureResponse': 'focuses'}
    if 'broker' in lower or 'fixer' in lower:
        return {'register': 'controlled', 'density': 'layered' if simulation_tier in {'major', 'antagonist'} else 'measured', 'frankness': 'guarded', 'evasiveness': 'high', 'pressureResponse': 'reprices'}
    if 'devotee' in lower:
        return {'register': 'fervent', 'density': 'layered', 'frankness': 'partial', 'evasiveness': 'medium', 'pressureResponse': 'escalates'}
    return {'register': 'steady', 'density': 'brief' if simulation_tier == 'figure' else 'measured', 'frankness': 'plain', 'evasiveness': 'low', 'pressureResponse': 'shortens'}


def _default_posture_seed_for_role(*, role: str = '') -> dict[str, Any]:
    lower = str(role or '').strip().lower()
    if 'guard' in lower or 'pressure' in lower:
        return {'attitude': 'wary', 'pressureState': 'tense', 'dominantLeverage': 'position', 'stakeLevel': 'medium'}
    if 'witness' in lower or 'surviv' in lower:
        return {'attitude': 'shaken', 'pressureState': 'fearful', 'dominantLeverage': 'knowledge', 'stakeLevel': 'high'}
    if 'ally' in lower or 'doctor' in lower or 'guide' in lower:
        return {'attitude': 'guarded_helpful', 'pressureState': 'calm', 'dominantLeverage': 'access', 'stakeLevel': 'medium'}
    if 'broker' in lower or 'fixer' in lower:
        return {'attitude': 'measured', 'pressureState': 'tense', 'dominantLeverage': 'scarcity', 'stakeLevel': 'medium'}
    if 'devotee' in lower:
        return {'attitude': 'fervent', 'pressureState': 'tense', 'dominantLeverage': 'belief', 'stakeLevel': 'high'}
    return {'attitude': 'neutral', 'pressureState': 'calm', 'dominantLeverage': 'position', 'stakeLevel': 'medium'}


def _normalize_initiative_hooks(rows: Any, *, limit: int = 4) -> list[dict[str, Any]]:
    hooks: list[dict[str, Any]] = []
    for index, item in enumerate(rows or []):
        if not isinstance(item, dict):
            continue
        kind = str(item.get('kind') or '').strip()
        if kind not in NPC_INITIATIVE_HOOK_KINDS:
            continue
        defaults = NPC_HOOK_KIND_DEFAULTS.get(kind, {})
        label = str(item.get('label') or kind.replace('_', ' ')).strip() or kind.replace('_', ' ')
        hook_id = str(item.get('hookId') or item.get('id') or f'hook_{kind}_{index + 1}')
        hooks.append({
            'hookId': hook_id,
            'kind': kind,
            'label': label,
            'trigger': str(item.get('trigger') or item.get('prompt') or '').strip(),
            'gmUse': str(item.get('gmUse') or 'Let this NPC move the scene without replacing player initiative.').strip(),
            'tableUse': str(item.get('tableUse') or 'surface_as_incarnated_beat').strip(),
            'urgency': str(item.get('urgency') or defaults.get('urgency') or 'medium').strip(),
            'preferredBeatProfile': str(item.get('preferredBeatProfile') or defaults.get('beatProfile') or 'offer').strip(),
            'costHint': str(item.get('costHint') or '').strip(),
            'sceneUse': str(item.get('sceneUse') or '').strip(),
        })
        if len(hooks) >= limit:
            break
    return hooks


def _default_initiative_hooks(*, role: str = '', dramatic_functions: list[str] | None = None, relation_role: str = 'uncertain', need: str = '', fear: str = '') -> list[dict[str, Any]]:
    hooks: list[dict[str, Any]] = []
    lower_role = str(role or '').strip().lower()
    functions = set(dramatic_functions or [])

    def add(kind: str, label: str, trigger: str, gm_use: str, *, cost_hint: str = '', scene_use: str = '') -> None:
        if kind not in NPC_INITIATIVE_HOOK_KINDS or any(str(row.get('kind') or '') == kind for row in hooks):
            return
        defaults = NPC_HOOK_KIND_DEFAULTS.get(kind, {})
        hooks.append({
            'hookId': f'hook_{_slug(lower_role or label)}_{kind}',
            'kind': kind,
            'label': label,
            'trigger': trigger,
            'gmUse': gm_use,
            'tableUse': 'surface_as_incarnated_beat',
            'urgency': defaults.get('urgency') or 'medium',
            'preferredBeatProfile': defaults.get('beatProfile') or 'offer',
            'costHint': cost_hint,
            'sceneUse': scene_use,
        })

    if 'witness' in functions:
        add('revelation', 'Witness cracks', f"Reveal what this NPC knows about {fear or need or 'the incident'}.", 'Use this when the table needs a live witness rather than a lore dump.', cost_hint='truth attracts attention', scene_use='investigation')
    if 'obstacle' in functions or relation_role in {'antagonist', 'mixed'} or 'guard' in lower_role:
        add('warning', 'Barrier hardens', f"Warn the players away from {need or 'the restricted path'}.", 'Escalate resistance without turning instantly to violence.', cost_hint='delay or exposure', scene_use='gatekeeping')
    if 'relay' in functions or 'guide' in functions:
        add('offer', 'Costly handle', f"Offer access to {need or 'the next lead'} at a readable price.", 'Turn the NPC into an embodied way forward, not a passive info kiosk.', cost_hint='debt, favor, or time', scene_use='route opening')
    if 'protector' in functions or 'caretaker' in functions:
        add('request_help', 'Help now or lose them', f"Ask for help before {fear or 'the situation turns worse'}.", 'Make care or rescue scenes active and embodied.', cost_hint='time pressure', scene_use='survival')
    if 'broker' in functions or 'temptation' in functions or 'broker' in lower_role or 'fixer' in lower_role:
        add('trade', 'Exchange with a hidden margin', f"Trade access, silence, or goods around {need or fear or 'the present pressure'}.", 'Keep transactional NPCs legible without flattening them into merchants.', cost_hint='future leverage', scene_use='negotiation')
    if 'front_face' in functions or 'combat_threat' in functions or relation_role == 'antagonist':
        add('threat', 'Pressure becomes personal', f"Target the players directly around {fear or need or 'the current conflict'}.", 'Use when the NPC should carry scene pressure in person.', cost_hint='harm or hard consequence', scene_use='combat or coercion')
    if 'voice_of_world' in functions or 'survival_burden' in functions:
        add('summons', 'The world calls through them', f"Bring news, warning, or need tied to {fear or need or 'the current front'}.", 'Let a local figure carry a world movement in a grounded way.', cost_hint='new obligation', scene_use='world pressure')
    if 'false_lead' in functions:
        add('betrayal', 'The lead bends wrong', f"Send the players toward a costly misreading of {fear or 'the truth'}.", 'Use sparingly: the point is pressure, not arbitrary gotcha.', cost_hint='wasted trust', scene_use='misdirection')
    if not hooks:
        add('summons', 'A local face carries the next pressure', f"Bring a live development around {need or fear or 'the current scene'}.", 'Default embodied beat for lightweight NPCs.', scene_use='generic')
    return _normalize_initiative_hooks(hooks, limit=4)


def normalize_npc_template(raw: dict[str, Any] | None, *, index: int = 0, source_kind: str = 'structural') -> dict[str, Any]:
    row = deepcopy(raw) if isinstance(raw, dict) else {}
    role = str(row.get('role') or row.get('name') or 'npc').strip() or 'npc'
    actor_category_hint = str(row.get('actorCategoryHint') or row.get('actorCategory') or '').strip()
    actor_alignment_hint = str(row.get('actorAlignmentHint') or row.get('actorAlignment') or '').strip()
    normalized_source_kind = str(row.get('sourceKind') or source_kind or 'structural').strip() or 'structural'
    if normalized_source_kind not in NPC_SOURCE_KINDS:
        normalized_source_kind = 'structural'
    relation_role = str(row.get('relationRoleHint') or _infer_relation_role(role=role, actor_category=actor_category_hint, actor_alignment=actor_alignment_hint)).strip() or 'uncertain'
    if relation_role not in NPC_RELATION_ROLES:
        relation_role = 'uncertain'
    moral_color = str(row.get('moralColorHint') or _infer_moral_color(role=role, actor_alignment=actor_alignment_hint)).strip() or 'unknown'
    if moral_color not in NPC_MORAL_COLORS:
        moral_color = 'unknown'
    simulation_tier = str(row.get('simulationTierHint') or _infer_simulation_tier(actor_category=actor_category_hint, role=role)).strip() or 'secondary'
    if simulation_tier not in NPC_SIMULATION_TIERS:
        simulation_tier = 'secondary'
    dramatic_functions = _normalize_list(row.get('dramaticFunctions') or _infer_dramatic_functions(role=role, actor_category=actor_category_hint, tags=_normalize_list(row.get('tags') or [])), limit=4)
    dramatic_functions = [value for value in dramatic_functions if value in NPC_DRAMATIC_FUNCTIONS] or ['voice_of_world']
    template_id = str(row.get('templateId') or '').strip() or f"tpl_{_slug(str(row.get('name') or role))}_{index + 1:02d}"
    need = str(row.get('need') or 'be useful to the current scene').strip() or 'be useful to the current scene'
    fear = str(row.get('fear') or 'being exposed or discarded').strip() or 'being exposed or discarded'
    posture_seed = deepcopy(row.get('postureSeed') or {}) or _default_posture_seed_for_role(role=role)
    voice_seed = deepcopy(row.get('voiceSeed') or {}) or _default_voice_seed_for_role(role=role, simulation_tier=simulation_tier)
    initiative_hooks = _normalize_initiative_hooks(row.get('initiativeHooks') or [], limit=4) or _default_initiative_hooks(role=role, dramatic_functions=dramatic_functions, relation_role=relation_role, need=need, fear=fear)
    return {
        'templateId': template_id,
        'version': NPC_RUNTIME_VERSION,
        'name': str(row.get('name') or role.title()).strip() or role.title(),
        'sourceKind': normalized_source_kind,
        'dramaticFunctions': dramatic_functions,
        'relationRoleHint': relation_role,
        'moralColorHint': moral_color,
        'simulationTierHint': simulation_tier,
        'actorCategoryHint': actor_category_hint,
        'actorAlignmentHint': actor_alignment_hint,
        'role': role,
        'need': need,
        'fear': fear,
        'worldAnchors': _normalize_list(row.get('worldAnchors') or []),
        'intrigueAnchors': _normalize_list(row.get('intrigueAnchors') or []),
        'tableFit': deepcopy(row.get('tableFit') or {}),
        'postureSeed': posture_seed,
        'voiceSeed': voice_seed,
        'knowledgeSeed': deepcopy(row.get('knowledgeSeed') or {}),
        'investigationSeed': deepcopy(row.get('investigationSeed') or {}),
        'groupProfileSeed': deepcopy(row.get('groupProfileSeed') or row.get('groupSeed') or {}),
        'frontProfileSeed': deepcopy(row.get('frontProfileSeed') or row.get('factionSeed') or {}),
        'coalitionSeed': deepcopy(row.get('coalitionSeed') or {}),
        'rumorProfileSeed': deepcopy(row.get('rumorProfileSeed') or {}),
        'credibilitySeed': deepcopy(row.get('credibilitySeed') or {}),
        'gmDirectiveSeed': deepcopy(row.get('gmDirectiveSeed') or {}),
        'relationWebSeed': deepcopy(row.get('relationWebSeed') or {}),
        'initiativeHooks': initiative_hooks,
        'combatSeed': deepcopy(row.get('combatSeed') or {}),
        'survivalSeed': deepcopy(row.get('survivalSeed') or {}),
        'promotionPolicy': deepcopy(row.get('promotionPolicy') or {}),
        'tags': _normalize_list([*(row.get('tags') or []), 'legacy_normalized' if 'templateId' not in row else 'template_runtime_ready'], limit=10),
    }


def normalize_npc_templates(rows: list[dict[str, Any]] | None, *, source_kind: str = 'structural') -> list[dict[str, Any]]:
    return [normalize_npc_template(item if isinstance(item, dict) else {}, index=index, source_kind=source_kind) for index, item in enumerate(rows or [])]


def _match_template(actor: dict[str, Any], templates: list[dict[str, Any]]) -> dict[str, Any] | None:
    role = str(actor.get('role') or '').strip().lower()
    actor_category = str(actor.get('actorCategory') or '').strip().lower()
    for template in templates:
        if role and str(template.get('role') or '').strip().lower() == role:
            return template
    for template in templates:
        functions = {str(item).lower() for item in (template.get('dramaticFunctions') or [])}
        if role in functions:
            return template
    for template in templates:
        hint = str(template.get('actorCategoryHint') or '').strip().lower()
        if hint and hint == actor_category:
            return template
    return templates[0] if templates else None


def _voice_model(actor: dict[str, Any], *, simulation_tier: str, template: dict[str, Any] | None = None) -> dict[str, Any]:
    seed = template.get('voiceSeed') if isinstance(template, dict) and isinstance(template.get('voiceSeed'), dict) else {}
    voice = str(actor.get('voice') or seed.get('register') or 'steady').strip() or 'steady'
    temperament = str(actor.get('temperament') or '').strip().lower()
    density = str(seed.get('density') or ('brief' if simulation_tier == 'figure' else 'measured' if simulation_tier == 'secondary' else 'layered'))
    frankness = str(seed.get('frankness') or ('guarded' if any(token in temperament for token in ('shy', 'cold', 'guarded', 'wary')) else 'plain'))
    evasiveness = str(seed.get('evasiveness') or ('high' if simulation_tier in {'antagonist', 'major'} and frankness == 'guarded' else 'medium' if frankness == 'guarded' else 'low'))
    pressure_response = str(seed.get('pressureResponse') or ('tightens' if simulation_tier in {'major', 'antagonist'} else 'shortens'))
    return {
        'register': voice,
        'density': density,
        'frankness': frankness,
        'evasiveness': evasiveness,
        'pressureResponse': pressure_response,
        'tableUse': 'gm_mediated_voice',
    }


def _posture_model(actor: dict[str, Any], *, template: dict[str, Any] | None = None) -> dict[str, Any]:
    override = actor.get('socialPosture') if isinstance(actor.get('socialPosture'), dict) else {}
    seed = template.get('postureSeed') if isinstance(template, dict) and isinstance(template.get('postureSeed'), dict) else {}
    return {
        'attitude': str(override.get('attitude') or seed.get('attitude') or 'neutral'),
        'pressureState': str(override.get('pressureState') or seed.get('pressureState') or 'calm'),
        'dominantLeverage': str(override.get('dominantLeverage') or seed.get('dominantLeverage') or 'position'),
        'stakeLevel': str(override.get('stakeLevel') or seed.get('stakeLevel') or 'medium'),
    }


def _knowledge_pocket(actor: dict[str, Any], *, template: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = actor.get('biographyPayload') if isinstance(actor.get('biographyPayload'), dict) else {}
    seed = template.get('knowledgeSeed') if isinstance(template, dict) and isinstance(template.get('knowledgeSeed'), dict) else {}
    public_known = _normalize_list(seed.get('publicKnown') or [_first_sentence(actor.get('biography') or payload.get('summaryText') or actor.get('role') or '')], limit=3)
    hidden = _normalize_list(seed.get('hiddenBehind') or [str(payload.get('secret') or '')], limit=2)
    return {
        'publicKnown': public_known,
        'privatelyKnown': _normalize_list(seed.get('privatelyKnown') or [], limit=3),
        'hiddenBehind': hidden,
    }


def _investigation_profile(actor: dict[str, Any], *, template: dict[str, Any] | None = None, dramatic_functions: list[str] | None = None) -> dict[str, Any]:
    seed = template.get('investigationSeed') if isinstance(template, dict) and isinstance(template.get('investigationSeed'), dict) else {}
    if not seed and isinstance(actor.get('investigationSeed'), dict):
        seed = actor.get('investigationSeed')
    tags = ' '.join(str(item or '').lower() for item in (actor.get('tags') or []))
    functions = set(dramatic_functions or [])
    active = bool(seed) or bool(functions.intersection({'witness', 'false_lead', 'broker', 'relay'})) or 'clue' in tags or 'investig' in tags
    clue_vector = str(seed.get('clueVector') or ('eyewitness testimony' if 'witness' in functions else 'route rumor' if 'broker' in functions else 'partial lead')).strip()
    disclosure_mode = str(seed.get('disclosureMode') or ('partial' if 'witness' in functions or 'false_lead' in functions else 'priced')).strip()
    reveal_cost = str(seed.get('revealCost') or ('attention' if 'witness' in functions else 'debt' if 'broker' in functions else 'exposure')).strip()
    false_lead_risk = str(seed.get('falseLeadRisk') or ('medium' if ('false_lead' in functions or 'false_lead' in tags) else 'low')).strip()
    return {
        'active': active,
        'clueVector': clue_vector,
        'disclosureMode': disclosure_mode,
        'revealCost': reveal_cost,
        'falseLeadRisk': false_lead_risk,
        'gmUse': str(seed.get('gmUse') or 'Keep clues embodied: move the inquiry through a person, not a detached fact block.').strip(),
    }


def _group_profile(actor: dict[str, Any], *, template: dict[str, Any] | None = None, dramatic_functions: list[str] | None = None) -> dict[str, Any]:
    seed = template.get('groupProfileSeed') if isinstance(template, dict) and isinstance(template.get('groupProfileSeed'), dict) else {}
    if not seed and isinstance(actor.get('groupProfileSeed'), dict):
        seed = actor.get('groupProfileSeed')
    tags = ' '.join(str(item or '').lower() for item in (actor.get('tags') or []))
    role = str(actor.get('role') or '').lower()
    functions = set(dramatic_functions or [])
    active = bool(seed) or any(token in tags for token in ('group', 'squad', 'pack', 'swarm', 'cell', 'crowd')) or 'guard' in role or 'combat_support' in functions or 'combat_threat' in functions or 'survival_burden' in functions
    formation = str(seed.get('formation') or ('line' if 'guard' in role else 'swarm' if 'swarm' in tags else 'cluster')).strip()
    if formation not in NPC_GROUP_FORMATIONS:
        formation = 'cluster'
    count_estimate = int(seed.get('countEstimate') or (4 if 'guard' in role else 6 if 'crowd' in tags else 3 if active else 1))
    size_band = str(seed.get('sizeBand') or ('small' if count_estimate <= 4 else 'medium' if count_estimate <= 8 else 'large')).strip()
    if size_band not in NPC_GROUP_SIZE_BANDS:
        size_band = 'small'
    cohesion = str(seed.get('cohesion') or ('trained' if 'guard' in role else 'ragged' if 'surviv' in role else 'loose')).strip()
    pressure_mode = str(seed.get('pressureMode') or ('containment' if 'guard' in role else 'attrition' if 'surviv' in role else 'encirclement')).strip()
    primary_use = str(seed.get('primaryUse') or ('combat' if 'combat' in ' '.join(functions) or 'guard' in role else 'survival' if 'survival' in ' '.join(functions) else 'presence')).strip()
    return {
        'active': active,
        'formation': formation,
        'countEstimate': max(1, count_estimate),
        'sizeBand': size_band,
        'cohesion': cohesion,
        'pressureMode': pressure_mode,
        'primaryUse': primary_use,
        'gmUse': str(seed.get('gmUse') or 'Run them as one readable pressure source before splitting them into individuals.').strip(),
    }




def _front_profile(actor: dict[str, Any], *, template: dict[str, Any] | None = None, dramatic_functions: list[str] | None = None) -> dict[str, Any]:
    seed = template.get('frontProfileSeed') if isinstance(template, dict) and isinstance(template.get('frontProfileSeed'), dict) else {}
    if not seed and isinstance(actor.get('frontProfileSeed'), dict):
        seed = actor.get('frontProfileSeed')
    tags = ' '.join(str(item or '').lower() for item in (actor.get('tags') or []))
    functions = set(dramatic_functions or [])
    anchors = _normalize_list([*((template or {}).get('worldAnchors') or []), *(actor.get('locationAnchors') or [])], limit=4)
    intrigue = _normalize_list([*((template or {}).get('intrigueAnchors') or []), *(actor.get('intrigueAnchors') or [])], limit=4)
    faction_name = str(seed.get('factionName') or actor.get('actorAlignment') or (anchors[0] if anchors else '')).strip()
    front_name = str(seed.get('frontName') or (intrigue[0] if intrigue else actor.get('policy') or '')).strip()
    active = bool(seed) or 'front_face' in functions or 'faction' in tags or 'front' in tags or str(actor.get('actorCategory') or '').lower().endswith('threat')
    pressure_vector = str(seed.get('pressureVector') or ('contain access' if 'guard' in str(actor.get('role') or '').lower() else 'tighten leverage' if 'broker' in str(actor.get('role') or '').lower() else 'push the current front into the scene')).strip()
    loyalty_mode = str(seed.get('loyaltyMode') or ('institutional' if faction_name else 'situational')).strip()
    return {
        'active': active,
        'factionName': faction_name,
        'frontName': front_name,
        'pressureVector': pressure_vector,
        'loyaltyMode': loyalty_mode,
        'competingFactionName': str(seed.get('competingFactionName') or '').strip(),
        'competingFrontName': str(seed.get('competingFrontName') or '').strip(),
        'competitionMode': str(seed.get('competitionMode') or ('covert' if str(seed.get('competingFactionName') or '').strip() else '')).strip(),
        'gmUse': str(seed.get('gmUse') or 'Use this NPC as the local face of a front or faction instead of escalating through abstract exposition.').strip(),
    }


def _relation_web(actor: dict[str, Any], *, template: dict[str, Any] | None = None) -> dict[str, Any]:
    seed = template.get('relationWebSeed') if isinstance(template, dict) and isinstance(template.get('relationWebSeed'), dict) else {}
    if not seed and isinstance(actor.get('relationWebSeed'), dict):
        seed = actor.get('relationWebSeed')
    return {
        'active': bool(seed) or True,
        'propagationMode': str(seed.get('propagationMode') or 'rumor').strip(),
        'visibility': str(seed.get('visibility') or 'light').strip(),
        'publicitySensitivity': str(seed.get('publicitySensitivity') or 'balanced').strip(),
        'statusSpreadBias': str(seed.get('statusSpreadBias') or 'tiered').strip(),
        'linkedNpcIds': _normalize_list(seed.get('linkedNpcIds') or [], limit=6),
        'linkedNpcNames': _normalize_list(seed.get('linkedNpcNames') or [], limit=6),
        'sharedBasis': _normalize_list(seed.get('sharedBasis') or [], limit=6),
        'lastPropagationSceneNo': int(seed.get('lastPropagationSceneNo') or 0),
        'lastPropagationSummary': str(seed.get('lastPropagationSummary') or '').strip(),
    }


def _coalition_profile(actor: dict[str, Any], *, template: dict[str, Any] | None = None, dramatic_functions: list[str] | None = None) -> dict[str, Any]:
    seed = template.get('coalitionSeed') if isinstance(template, dict) and isinstance(template.get('coalitionSeed'), dict) else {}
    if not seed and isinstance(actor.get('coalitionSeed'), dict):
        seed = actor.get('coalitionSeed')
    role = str(actor.get('role') or '').lower()
    tags = ' '.join(str(item or '').lower() for item in (actor.get('tags') or []))
    functions = set(dramatic_functions or [])
    active = bool(seed) or bool(functions.intersection({'front_face', 'pressure', 'broker', 'obstacle'})) or 'front' in tags or 'faction' in tags or 'guard' in role
    return {
        'active': active,
        'coalitionStyle': str(seed.get('coalitionStyle') or ('institutional' if 'guard' in role or str(actor.get('actorAlignment') or '').strip() else 'expedient')).strip(),
        'preferredPartnerIds': _normalize_list(seed.get('preferredPartnerIds') or [], limit=4),
        'preferredPartnerNames': _normalize_list(seed.get('preferredPartnerNames') or [], limit=4),
        'coalitionBasis': str(seed.get('coalitionBasis') or ('shared chain of command' if 'guard' in role else 'temporary alignment under pressure')).strip(),
        'durationHint': str(seed.get('durationHint') or 'one scene unless pressure changes').strip(),
        'gmUse': str(seed.get('gmUse') or 'Let fronts close ranks briefly when pressure rises, instead of escalating every face separately.').strip(),
        'ruptureTriggers': _normalize_list(seed.get('ruptureTriggers') or ['public exposure', 'visible fear', 'competing orders'], limit=4),
        'secrecyTolerance': str(seed.get('secrecyTolerance') or 'medium').strip(),
    }


def _rumor_profile(actor: dict[str, Any], *, template: dict[str, Any] | None = None, dramatic_functions: list[str] | None = None) -> dict[str, Any]:
    seed = template.get('rumorProfileSeed') if isinstance(template, dict) and isinstance(template.get('rumorProfileSeed'), dict) else {}
    if not seed and isinstance(actor.get('rumorProfileSeed'), dict):
        seed = actor.get('rumorProfileSeed')
    role = str(actor.get('role') or '').lower()
    functions = set(dramatic_functions or [])
    anchors = _normalize_list([*((template or {}).get('worldAnchors') or []), *(actor.get('locationAnchors') or [])], limit=4)
    institution_name = str(seed.get('institutionName') or actor.get('actorAlignment') or '').strip()
    locality_name = str(seed.get('localityName') or (anchors[0] if anchors else '')).strip()
    default_scope = 'institutional' if institution_name and ('guard' in role or 'pressure' in ' '.join(functions) or 'front_face' in functions) else 'local'
    return {
        'active': bool(seed) or True,
        'defaultScope': str(seed.get('defaultScope') or default_scope).strip(),
        'institutionName': institution_name,
        'localityName': locality_name,
        'institutionalChannels': _normalize_list(seed.get('institutionalChannels') or ['guard posts', 'clerks', 'superiors' if institution_name else 'watch notice'], limit=4),
        'localChannels': _normalize_list(seed.get('localChannels') or ['market talk', 'dock whispers', 'street witnesses'], limit=4),
        'crossScopeContamination': str(seed.get('crossScopeContamination') or 'porous').strip(),
        'institutionalLeakChance': str(seed.get('institutionalLeakChance') or 'medium').strip(),
        'localEchoChance': str(seed.get('localEchoChance') or 'high').strip(),
        'gmUse': str(seed.get('gmUse') or 'Decide whether a rumor spreads through offices or through the street before narrating who reacts.').strip(),
    }


def _credibility_profile(actor: dict[str, Any], *, template: dict[str, Any] | None = None, dramatic_functions: list[str] | None = None) -> dict[str, Any]:
    seed = template.get('credibilitySeed') if isinstance(template, dict) and isinstance(template.get('credibilitySeed'), dict) else {}
    if not seed and isinstance(actor.get('credibilitySeed'), dict):
        seed = actor.get('credibilitySeed')
    role = str(actor.get('role') or '').lower()
    functions = set(dramatic_functions or [])
    investigation = template.get('investigationSeed') if isinstance(template, dict) and isinstance(template.get('investigationSeed'), dict) else {}
    active = bool(seed) or bool(functions.intersection({'witness', 'relay', 'guide', 'broker'})) or bool(investigation)
    band = str(seed.get('baseCredibility') or ('high' if 'witness' in functions else 'medium' if 'broker' in functions or 'guide' in functions else 'low')).strip()
    if band not in NPC_CREDIBILITY_BANDS:
        band = 'medium'
    reasons = _normalize_list(seed.get('reasons') or (['direct access'] if band == 'high' else ['partial access', 'social reputation'] if band == 'medium' else ['fear', 'distance', 'hearsay']), limit=4)
    return {
        'active': active,
        'baseCredibility': band,
        'reasons': reasons,
        'publicWeight': str(seed.get('publicWeight') or ('institutional standing' if str(actor.get('actorAlignment') or '').strip() else 'scene access')).strip(),
        'contradictionTolerance': str(seed.get('contradictionTolerance') or ('low' if band == 'high' else 'medium')).strip(),
        'exposureSensitivity': str(seed.get('exposureSensitivity') or 'medium').strip(),
        'fearSensitivity': str(seed.get('fearSensitivity') or 'medium').strip(),
        'pressureSensitivity': str(seed.get('pressureSensitivity') or 'medium').strip(),
        'gmUse': str(seed.get('gmUse') or 'Rank witnesses by access, motive, and stability before deciding which contradiction the table should trust.').strip(),
    }

def _identity_block(actor: dict[str, Any]) -> dict[str, Any]:
    biography = str(actor.get('biography') or '').strip()
    return {
        'name': str(actor.get('name') or '').strip(),
        'socialRole': str(actor.get('role') or '').strip(),
        'presenceDetail': _first_sentence(str(actor.get('look') or biography or '')),
        'mannerOfSpeech': str(actor.get('voice') or 'steady').strip() or 'steady',
        'presenceMode': str(actor.get('temperament') or actor.get('policy') or 'situated').strip() or 'situated',
    }


def _initial_relation_memory(*, scene_no: int) -> dict[str, Any]:
    return {
        'interactionCount': 0,
        'firstSeenSceneNo': scene_no,
        'lastSceneNo': 0,
        'linkedActorIds': [],
        'trustLabel': 'unknown',
        'relationCharge': 'neutral',
        'lastMeaningfulEvent': '',
        'recentSignals': [],
        'actorFocusCounts': {},
        'dominantActorId': '',
        'dominantActorName': '',
        'dominantActorCount': 0,
        'indirectAwarenessCount': 0,
        'lastIndirectSummary': '',
    }


def build_npc_frame(actor: dict[str, Any], *, templates: list[dict[str, Any]] | None = None, scene_no: int = 1) -> dict[str, Any]:
    template = _match_template(actor, templates or [])
    actor_category = str(actor.get('actorCategory') or '').strip()
    actor_alignment = str(actor.get('actorAlignment') or '').strip()
    simulation_tier = _infer_simulation_tier(actor_category=actor_category, role=str(actor.get('role') or ''))
    if isinstance(template, dict) and str(template.get('simulationTierHint') or '').strip() in NPC_SIMULATION_TIERS:
        simulation_tier = str(template.get('simulationTierHint') or simulation_tier)
    relation_role = _infer_relation_role(role=str(actor.get('role') or ''), actor_category=actor_category, actor_alignment=actor_alignment)
    if isinstance(template, dict) and str(template.get('relationRoleHint') or '').strip() in NPC_RELATION_ROLES:
        relation_role = str(template.get('relationRoleHint'))
    moral_color = _infer_moral_color(role=str(actor.get('role') or ''), actor_alignment=actor_alignment)
    if isinstance(template, dict) and str(template.get('moralColorHint') or '').strip() in NPC_MORAL_COLORS:
        moral_color = str(template.get('moralColorHint'))
    dramatic_functions = _infer_dramatic_functions(role=str(actor.get('role') or ''), actor_category=actor_category, tags=_normalize_list(actor.get('tags') or []))
    if isinstance(template, dict) and template.get('dramaticFunctions'):
        dramatic_functions = _normalize_list(template.get('dramaticFunctions'), limit=4)
    existing = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
    relation_memory = existing.get('relationMemory') if isinstance(existing.get('relationMemory'), dict) else _initial_relation_memory(scene_no=scene_no)
    promotion = existing.get('promotion') if isinstance(existing.get('promotion'), dict) else {
        'promoted': False,
        'originalSimulationTier': simulation_tier,
        'promotedFromActorCategory': actor_category,
        'promotionCount': 0,
    }
    existing_tier = str(existing.get('simulationTier') or '')
    if existing_tier in NPC_SIMULATION_TIERS:
        if bool(promotion.get('promoted')) or NPC_SIMULATION_TIER_ORDER.get(existing_tier, 0) >= NPC_SIMULATION_TIER_ORDER.get(simulation_tier, 0):
            simulation_tier = existing_tier
    return {
        'version': NPC_RUNTIME_VERSION,
        'actorId': str(actor.get('id') or ''),
        'actorCategory': actor_category,
        'actorAlignment': actor_alignment,
        'sourceKind': str((template or {}).get('sourceKind') or 'imported' if actor.get('id') else 'structural'),
        'templateId': str((template or {}).get('templateId') or ''),
        'relationRole': relation_role,
        'moralColor': moral_color,
        'simulationTier': simulation_tier,
        'dramaticFunctions': dramatic_functions,
        'identity': _identity_block(actor),
        'voiceModel': _voice_model(actor, simulation_tier=simulation_tier, template=template),
        'postureModel': _posture_model(actor, template=template),
        'knowledgePocket': _knowledge_pocket(actor, template=template),
        'investigationProfile': _investigation_profile(actor, template=template, dramatic_functions=dramatic_functions),
        'groupProfile': _group_profile(actor, template=template, dramatic_functions=dramatic_functions),
        'frontProfile': _front_profile(actor, template=template, dramatic_functions=dramatic_functions),
        'coalitionProfile': existing.get('coalitionProfile') if isinstance(existing.get('coalitionProfile'), dict) else _coalition_profile(actor, template=template, dramatic_functions=dramatic_functions),
        'rumorProfile': existing.get('rumorProfile') if isinstance(existing.get('rumorProfile'), dict) else _rumor_profile(actor, template=template, dramatic_functions=dramatic_functions),
        'credibilityProfile': existing.get('credibilityProfile') if isinstance(existing.get('credibilityProfile'), dict) else _credibility_profile(actor, template=template, dramatic_functions=dramatic_functions),
        'locationAnchors': _normalize_list([*((template or {}).get('worldAnchors') or []), *(actor.get('locationAnchors') or [])], limit=6),
        'initiativeHooks': _normalize_initiative_hooks(existing.get('initiativeHooks') or ((template or {}).get('initiativeHooks') or []), limit=4) or _default_initiative_hooks(role=str(actor.get('role') or ''), dramatic_functions=dramatic_functions, relation_role=relation_role, need=str((template or {}).get('need') or ''), fear=str((template or {}).get('fear') or '')),
        'relationMemory': relation_memory,
        'relationWeb': existing.get('relationWeb') if isinstance(existing.get('relationWeb'), dict) else _relation_web(actor, template=template),
        'promotion': promotion,
        'stateFlags': _normalize_list(actor.get('conditions') or [], limit=6),
    }


def sync_npc_frame(actor: dict[str, Any], *, templates: list[dict[str, Any]] | None = None, scene_no: int = 1) -> dict[str, Any]:
    frame = build_npc_frame(actor, templates=templates, scene_no=scene_no)
    actor['npcFrame'] = frame
    return frame




def _refresh_npc_relation_webs(state: dict[str, Any]) -> None:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    npcs = [row for row in (actors.get('npcs') or []) if isinstance(row, dict)]
    for actor in npcs:
        frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        web = frame.get('relationWeb') if isinstance(frame.get('relationWeb'), dict) else {}
        front = frame.get('frontProfile') if isinstance(frame.get('frontProfile'), dict) else {}
        anchors = {str(item).strip().lower() for item in (frame.get('locationAnchors') or []) if str(item).strip()}
        linked: list[tuple[int, dict[str, Any]]] = []
        for other in npcs:
            if other is actor:
                continue
            other_frame = other.get('npcFrame') if isinstance(other.get('npcFrame'), dict) else {}
            other_front = other_frame.get('frontProfile') if isinstance(other_frame.get('frontProfile'), dict) else {}
            other_anchors = {str(item).strip().lower() for item in (other_frame.get('locationAnchors') or []) if str(item).strip()}
            basis: list[str] = []
            if anchors.intersection(other_anchors):
                basis.append('shared_place')
            if str(front.get('factionName') or '').strip() and str(front.get('factionName') or '').strip().lower() == str(other_front.get('factionName') or '').strip().lower():
                basis.append('shared_faction')
            if str(front.get('frontName') or '').strip() and str(front.get('frontName') or '').strip().lower() == str(other_front.get('frontName') or '').strip().lower():
                basis.append('shared_front')
            if basis:
                linked.append((len(basis), {'id': str(other.get('id') or ''), 'name': str(other.get('name') or ''), 'basis': ', '.join(basis)}))
        linked.sort(key=lambda item: (-item[0], item[1]['name']))
        web['linkedNpcIds'] = _normalize_list([item[1]['id'] for item in linked], limit=4)
        web['linkedNpcNames'] = _normalize_list([item[1]['name'] for item in linked], limit=4)
        web['sharedBasis'] = _normalize_list([item[1]['basis'] for item in linked], limit=4)
        frame['relationWeb'] = web
        actor['npcFrame'] = frame

def ensure_npc_runtime_state(state: dict[str, Any]) -> dict[str, Any]:
    content = state.get('content') if isinstance(state.get('content'), dict) else {}
    scenario = content.get('scenario') if isinstance(content.get('scenario'), dict) else {}
    campaign_foundry = scenario.get('campaignFoundry') if isinstance(scenario.get('campaignFoundry'), dict) else {}
    templates = normalize_npc_templates(campaign_foundry.get('npcTemplates') if isinstance(campaign_foundry.get('npcTemplates'), list) else [])
    if not templates:
        actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
        fallback_rows = []
        for idx, actor in enumerate(actors.get('npcs') or []):
            if not isinstance(actor, dict):
                continue
            fallback_rows.append({
                'name': str(actor.get('name') or f'NPC {idx + 1}'),
                'role': str(actor.get('role') or 'npc'),
                'need': str(actor.get('policy') or 'stay useful to the current scene'),
                'fear': str(actor.get('temperament') or 'being exposed'),
                'actorCategoryHint': str(actor.get('actorCategory') or ''),
                'actorAlignmentHint': str(actor.get('actorAlignment') or ''),
                'sourceKind': 'imported',
            })
        templates = normalize_npc_templates(fallback_rows, source_kind='imported')
    state['npcTemplates'] = templates
    campaign_foundry['npcTemplatesNormalized'] = deepcopy(templates)
    scenario['campaignFoundry'] = campaign_foundry
    content['scenario'] = scenario
    state['content'] = content
    state.setdefault('npcPromotionLog', [])
    tracker = state.get('npcBeatTracker') if isinstance(state.get('npcBeatTracker'), dict) else {}
    tracker.setdefault('lastSceneByNpc', {})
    tracker.setdefault('lastKindByNpc', {})
    state['npcBeatTracker'] = tracker
    if state.get('lastNpcRevisitFrame') is not None and not isinstance(state.get('lastNpcRevisitFrame'), dict):
        state['lastNpcRevisitFrame'] = None
    if state.get('lastNpcBeatFrame') is not None and not isinstance(state.get('lastNpcBeatFrame'), dict):
        state['lastNpcBeatFrame'] = None
    if state.get('lastNpcInvestigationFrame') is not None and not isinstance(state.get('lastNpcInvestigationFrame'), dict):
        state['lastNpcInvestigationFrame'] = None
    if state.get('lastNpcGroupFrame') is not None and not isinstance(state.get('lastNpcGroupFrame'), dict):
        state['lastNpcGroupFrame'] = None
    if state.get('lastNpcFactionBeatFrame') is not None and not isinstance(state.get('lastNpcFactionBeatFrame'), dict):
        state['lastNpcFactionBeatFrame'] = None
    if state.get('lastNpcRelationPropagationFrame') is not None and not isinstance(state.get('lastNpcRelationPropagationFrame'), dict):
        state['lastNpcRelationPropagationFrame'] = None
    if state.get('lastNpcInvestigationSceneFrame') is not None and not isinstance(state.get('lastNpcInvestigationSceneFrame'), dict):
        state['lastNpcInvestigationSceneFrame'] = None
    if state.get('lastNpcFrontConflictFrame') is not None and not isinstance(state.get('lastNpcFrontConflictFrame'), dict):
        state['lastNpcFrontConflictFrame'] = None
    if state.get('lastNpcWitnessContradictionFrame') is not None and not isinstance(state.get('lastNpcWitnessContradictionFrame'), dict):
        state['lastNpcWitnessContradictionFrame'] = None
    if state.get('lastNpcCoalitionFrame') is not None and not isinstance(state.get('lastNpcCoalitionFrame'), dict):
        state['lastNpcCoalitionFrame'] = None
    if state.get('lastNpcRumorFrame') is not None and not isinstance(state.get('lastNpcRumorFrame'), dict):
        state['lastNpcRumorFrame'] = None
    if state.get('lastNpcCredibilityFrame') is not None and not isinstance(state.get('lastNpcCredibilityFrame'), dict):
        state['lastNpcCredibilityFrame'] = None
    if state.get('lastNpcCoalitionRuptureFrame') is not None and not isinstance(state.get('lastNpcCoalitionRuptureFrame'), dict):
        state['lastNpcCoalitionRuptureFrame'] = None
    if state.get('lastNpcRumorContaminationFrame') is not None and not isinstance(state.get('lastNpcRumorContaminationFrame'), dict):
        state['lastNpcRumorContaminationFrame'] = None
    if state.get('lastNpcDynamicCredibilityFrame') is not None and not isinstance(state.get('lastNpcDynamicCredibilityFrame'), dict):
        state['lastNpcDynamicCredibilityFrame'] = None
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    scene_no = _current_scene_no(state)
    for actor in actors.get('npcs') or []:
        if isinstance(actor, dict):
            sync_npc_frame(actor, templates=templates, scene_no=scene_no)
    _refresh_npc_relation_webs(state)
    return state


def _classify_signal(text: str) -> str:
    lower = str(text or '').lower()
    if any(token in lower for token in _HOSTILE_KEYWORDS):
        return 'hostile'
    if any(token in lower for token in _FRIENDLY_KEYWORDS):
        return 'friendly'
    if any(token in lower for token in _INQUIRY_KEYWORDS):
        return 'inquiry'
    return 'neutral'


def _next_trust_label(current: str, signal: str) -> str:
    current = str(current or 'unknown')
    if signal == 'hostile':
        return 'hostile' if current in {'wary', 'unknown', 'neutral'} else 'wary'
    if signal == 'friendly':
        return 'trusting' if current in {'working', 'trusting'} else 'working'
    if signal == 'inquiry':
        return 'watchful' if current in {'unknown', 'neutral'} else current
    return current if current not in {'unknown'} else 'neutral'


def _signal_summary(text: str, signal: str, other_actor_name: str = '') -> str:
    action = {
        'hostile': 'felt direct pressure',
        'friendly': 'received unexpected consideration',
        'inquiry': 'was questioned and had to respond',
        'neutral': 'was drawn back into the current situation',
    }.get(signal, 'was drawn back into the current situation')
    compact = _compact_text(text, limit=110)
    if other_actor_name:
        return f'{other_actor_name} {action}: {compact}'
    return compact or action


def build_npc_revisit_frame(state: dict[str, Any], *, npc_id: str, reason: str = '') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else {}
    if not relation or int(relation.get('interactionCount') or 0) <= 0:
        return None
    recent = [item for item in (relation.get('recentSignals') or []) if isinstance(item, dict)]
    trust = str(relation.get('trustLabel') or 'unknown')
    name = str(target.get('name') or 'NPC')
    if recent:
        summary = str(recent[-1].get('summary') or '').strip()
        kind = 'changed_return' if trust in {'wary', 'hostile', 'trusting', 'working'} else 'stable_return'
        text = f'{name} revient dans la scène avec une mémoire lisible : {summary}.' if summary else f'{name} revient dans la scène avec une mémoire lisible.'
    else:
        kind = 'stable_return'
        text = f'{name} revient dans la scène sans repartir de zéro.'
    revisit = {
        'id': f"npc_revisit_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'actorId': str(target.get('id') or ''),
        'actorName': name,
        'sceneNo': _current_scene_no(state),
        'kind': kind,
        'text': text,
        'reason': str(reason or ''),
        'trustLabel': trust,
        'interactionCount': int(relation.get('interactionCount') or 0),
        'lastSceneNo': int(relation.get('lastSceneNo') or 0),
    }
    state['lastNpcRevisitFrame'] = deepcopy(revisit)
    return revisit


def _promotion_target_tier(current_tier: str, interaction_count: int, reason: str) -> str | None:
    if reason == 'manual_gm_override':
        return 'major' if current_tier != 'antagonist' else None
    if reason == 'player_attachment':
        if current_tier == 'figure' and interaction_count >= 2:
            return 'secondary'
        if current_tier == 'secondary' and interaction_count >= 4:
            return 'major'
    if reason in {'investigation_dependency', 'combat_escalation', 'survival_dependency', 'plot_relevance'}:
        if current_tier == 'figure' and interaction_count >= 2:
            return 'secondary'
        if current_tier in {'figure', 'secondary'} and interaction_count >= 3:
            return 'major'
    if current_tier == 'figure' and interaction_count >= 2:
        return 'secondary'
    if current_tier in {'figure', 'secondary'} and interaction_count >= 3:
        return 'major'
    return None


def maybe_promote_npc(state: dict[str, Any], *, npc_id: str, reason: str = 'repeat_presence', source_actor_id: str = '', source_actor_name: str = '') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    if reason not in NPC_PROMOTION_REASONS:
        reason = 'repeat_presence'
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else sync_npc_frame(target, templates=state.get('npcTemplates') if isinstance(state.get('npcTemplates'), list) else [], scene_no=_current_scene_no(state))
    relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else {}
    current_tier = str(frame.get('simulationTier') or 'secondary')
    next_tier = _promotion_target_tier(current_tier, int(relation.get('interactionCount') or 0), reason)
    if not next_tier or next_tier == current_tier:
        return None
    frame['simulationTier'] = next_tier
    promotion = frame.get('promotion') if isinstance(frame.get('promotion'), dict) else {}
    promotion['promoted'] = True
    promotion['promotionCount'] = int(promotion.get('promotionCount') or 0) + 1
    promotion['lastReason'] = reason
    promotion['lastSceneNo'] = _current_scene_no(state)
    frame['promotion'] = promotion
    if next_tier in {'secondary', 'major'}:
        target['actorImportance'] = next_tier
    log_entry = {
        'id': f"npc_prom_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'actorId': str(target.get('id') or ''),
        'actorName': str(target.get('name') or ''),
        'fromTier': current_tier,
        'toTier': next_tier,
        'reason': reason,
        'sceneNo': _current_scene_no(state),
        'sourceActorId': str(source_actor_id or ''),
        'sourceActorName': str(source_actor_name or ''),
        'summary': f"{str(target.get('name') or 'NPC')} passe de {current_tier} à {next_tier}.",
    }
    state.setdefault('npcPromotionLog', []).append(log_entry)
    if len(state['npcPromotionLog']) > 24:
        del state['npcPromotionLog'][:-24]
    target['npcFrame'] = frame
    return log_entry


def _preferred_hook_kinds_for_signal(signal: str, *, relation_role: str = '') -> tuple[str, ...]:
    if signal == 'hostile' and relation_role == 'ally':
        return ('warning', 'request_help', 'threat', 'betrayal')
    return NPC_BEAT_SIGNAL_PRIORITY.get(signal, NPC_BEAT_SIGNAL_PRIORITY['neutral'])


def _select_initiative_hook(frame: dict[str, Any], *, signal: str = 'neutral', reason: str = '') -> dict[str, Any] | None:
    hooks = _normalize_initiative_hooks(frame.get('initiativeHooks') or [], limit=4)
    if not hooks:
        hooks = _default_initiative_hooks(
            role=str(((frame.get('identity') or {}).get('socialRole') or 'npc')),
            dramatic_functions=[str(item) for item in (frame.get('dramaticFunctions') or [])],
            relation_role=str(frame.get('relationRole') or 'uncertain'),
            need='',
            fear='',
        )
    preferred = list(_preferred_hook_kinds_for_signal(signal, relation_role=str(frame.get('relationRole') or '')))
    if 'return' in str(reason or ''):
        preferred = ['revelation', 'warning', *preferred]
    for kind in preferred:
        for hook in hooks:
            if str(hook.get('kind') or '') == kind:
                return hook
    return hooks[0] if hooks else None


def build_npc_beat_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else {}
    hook = _select_initiative_hook(frame, signal=signal, reason=reason)
    if not isinstance(hook, dict):
        return None
    summary = str(relation.get('lastMeaningfulEvent') or _compact_text(text, limit=96) or '').strip()
    scene_no = _current_scene_no(state)
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    name = str(target.get('name') or 'PNJ' if fr else 'NPC')
    label = str(hook.get('label') or str(hook.get('kind') or '').replace('_', ' ')).strip()
    trigger = str(hook.get('trigger') or '').strip()
    if fr:
        text_out = ' '.join(part for part in [
            f"{name} porte maintenant la scène : {label.lower()}.",
            f"Ce que cela met en jeu : {trigger}" if trigger else '',
            f"Ce que ce PNJ retient encore : {summary}" if summary else '',
        ] if part)
    else:
        text_out = ' '.join(part for part in [
            f"{name} now carries the scene: {label.lower()}.",
            f"What it puts in motion: {trigger}" if trigger else '',
            f"What this NPC still holds back: {summary}" if summary else '',
        ] if part)
    return {
        'id': f"npc_beat_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'actorId': str(target.get('id') or ''),
        'actorName': name,
        'sceneNo': scene_no,
        'kind': str(hook.get('kind') or ''),
        'label': label,
        'hookId': str(hook.get('hookId') or ''),
        'trigger': trigger,
        'beatProfile': str(hook.get('preferredBeatProfile') or ''),
        'urgency': str(hook.get('urgency') or ''),
        'costHint': str(hook.get('costHint') or ''),
        'gmUse': str(hook.get('gmUse') or ''),
        'sceneUse': str(hook.get('sceneUse') or ''),
        'signal': signal,
        'sourceActorId': str(source_actor_id or ''),
        'sourceActorName': str(source_actor_name or ''),
        'sourceText': _compact_text(text, limit=140),
        'text': text_out,
    }


def maybe_emit_npc_beat(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    tracker = state.get('npcBeatTracker') if isinstance(state.get('npcBeatTracker'), dict) else {'lastSceneByNpc': {}, 'lastKindByNpc': {}}
    scene_no = _current_scene_no(state)
    last_scene_by_npc = tracker.get('lastSceneByNpc') if isinstance(tracker.get('lastSceneByNpc'), dict) else {}
    last_kind_by_npc = tracker.get('lastKindByNpc') if isinstance(tracker.get('lastKindByNpc'), dict) else {}
    last_scene = int(last_scene_by_npc.get(npc_id) or 0)
    if last_scene == scene_no and signal != 'hostile':
        return None
    beat = build_npc_beat_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(beat, dict):
        return None
    if last_scene == scene_no and str(last_kind_by_npc.get(npc_id) or '') == str(beat.get('kind') or ''):
        return None
    last_scene_by_npc[npc_id] = scene_no
    last_kind_by_npc[npc_id] = str(beat.get('kind') or '')
    tracker['lastSceneByNpc'] = last_scene_by_npc
    tracker['lastKindByNpc'] = last_kind_by_npc
    state['npcBeatTracker'] = tracker
    state['lastNpcBeatFrame'] = deepcopy(beat)
    return beat


def build_npc_investigation_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    investigation = frame.get('investigationProfile') if isinstance(frame.get('investigationProfile'), dict) else {}
    if not bool(investigation.get('active')) and signal != 'inquiry':
        return None
    scene_no = _current_scene_no(state)
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    name = str(target.get('name') or ('PNJ' if fr else 'NPC'))
    clue_vector = str(investigation.get('clueVector') or 'partial lead')
    disclosure_mode = str(investigation.get('disclosureMode') or 'partial')
    reveal_cost = str(investigation.get('revealCost') or 'attention')
    false_lead_risk = str(investigation.get('falseLeadRisk') or 'low')
    if fr:
        text_out = f"{name} porte maintenant l'enquête : {clue_vector}. Il parle selon un mode {disclosure_mode}; le prix lisible est {reveal_cost}."
        if false_lead_risk not in {'', 'none', 'low'}:
            text_out += f" Risque de fausse piste : {false_lead_risk}."
    else:
        text_out = f"{name} now carries the inquiry: {clue_vector}. Their disclosure mode is {disclosure_mode}; visible cost={reveal_cost}."
        if false_lead_risk not in {'', 'none', 'low'}:
            text_out += f" False-lead risk: {false_lead_risk}."
    return {
        'id': f"npc_inquiry_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'actorId': str(target.get('id') or ''),
        'actorName': name,
        'sceneNo': scene_no,
        'clueVector': clue_vector,
        'disclosureMode': disclosure_mode,
        'revealCost': reveal_cost,
        'falseLeadRisk': false_lead_risk,
        'signal': signal,
        'reason': reason,
        'sourceActorId': str(source_actor_id or ''),
        'sourceActorName': str(source_actor_name or ''),
        'text': text_out,
        'gmUse': str(investigation.get('gmUse') or ''),
    }


def maybe_emit_npc_investigation(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    if signal not in {'inquiry', 'friendly'} and 'investig' not in str(reason or ''):
        return None
    frame = build_npc_investigation_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcInvestigationFrame'] = deepcopy(frame)
    return frame


def build_npc_group_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    group_profile = frame.get('groupProfile') if isinstance(frame.get('groupProfile'), dict) else {}
    if not bool(group_profile.get('active')):
        return None
    formation = str(group_profile.get('formation') or 'cluster')
    size_band = str(group_profile.get('sizeBand') or 'small')
    count_estimate = int(group_profile.get('countEstimate') or 1)
    cohesion = str(group_profile.get('cohesion') or 'loose')
    pressure_mode = str(group_profile.get('pressureMode') or 'encirclement')
    primary_use = str(group_profile.get('primaryUse') or 'presence')
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    name = str(target.get('name') or ('PNJ' if fr else 'NPC'))
    if fr:
        text_out = f"{name} agit désormais comme un groupe : formation={formation}, taille={size_band}, effectif≈{count_estimate}, cohésion={cohesion}. Pression dominante : {pressure_mode}."
    else:
        text_out = f"{name} now acts as a group: formation={formation}, size={size_band}, count≈{count_estimate}, cohesion={cohesion}. Pressure mode: {pressure_mode}."
    return {
        'id': f"npc_group_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'actorId': str(target.get('id') or ''),
        'actorName': name,
        'sceneNo': _current_scene_no(state),
        'formation': formation,
        'sizeBand': size_band,
        'countEstimate': count_estimate,
        'cohesion': cohesion,
        'pressureMode': pressure_mode,
        'primaryUse': primary_use,
        'signal': signal,
        'reason': reason,
        'sourceActorId': str(source_actor_id or ''),
        'sourceActorName': str(source_actor_name or ''),
        'text': text_out,
        'gmUse': str(group_profile.get('gmUse') or ''),
    }


def maybe_emit_npc_group_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    if signal not in {'hostile', 'neutral'} and 'action' not in str(reason or '') and 'survival' not in str(reason or ''):
        return None
    frame = build_npc_group_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcGroupFrame'] = deepcopy(frame)
    return frame




def build_npc_front_beat_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    front = frame.get('frontProfile') if isinstance(frame.get('frontProfile'), dict) else {}
    if not bool(front.get('active')):
        return None
    name = str(target.get('name') or 'NPC')
    faction_name = str(front.get('factionName') or '').strip()
    front_name = str(front.get('frontName') or '').strip()
    pressure_vector = str(front.get('pressureVector') or 'push the front into the scene').strip()
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    if fr:
        text_out = f"{name} incarne maintenant la poussée du front{f' {front_name}' if front_name else ''}{f' pour {faction_name}' if faction_name else ''} : {pressure_vector}."
    else:
        text_out = f"{name} now carries the pressure of the {front_name or 'current'} front{f' for {faction_name}' if faction_name else ''}: {pressure_vector}."
    return {
        'id': f"npc_front_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'actorId': str(target.get('id') or ''),
        'actorName': name,
        'sceneNo': _current_scene_no(state),
        'factionName': faction_name,
        'frontName': front_name,
        'pressureVector': pressure_vector,
        'signal': signal,
        'reason': reason,
        'sourceActorId': str(source_actor_id or ''),
        'sourceActorName': str(source_actor_name or ''),
        'text': text_out,
        'gmUse': str(front.get('gmUse') or ''),
    }


def maybe_emit_npc_front_beat(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    if signal == 'friendly' and 'front' not in str(reason or ''):
        return None
    frame = build_npc_front_beat_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcFactionBeatFrame'] = deepcopy(frame)
    return frame



def _interaction_publicity(text: str = '', reason: str = '') -> str:
    lower = f"{text} {reason}".lower()
    if 'private_exchange' in str(reason or '') or any(token in lower for token in ('à voix basse', 'a voix basse', 'en privé', 'en prive', 'privately', 'in secret', 'secretly', 'discreetly', 'discretement', 'discrètement')):
        return 'private'
    if any(token in lower for token in ('devant tout le monde', 'publiquement', 'openly', 'in public', 'before everyone', 'à haute voix', 'a haute voix')):
        return 'public'
    return 'unclear'


def _can_witness_local_exchange(state, target, observer):
    """Actual co-presence, not a shared home address or faction membership."""
    from branch_demo.table_round import _actor_locus
    if (observer.get('worldContinuity') or {}).get('lifeStatus') == 'dead':
        return False
    if 'dead' in {str(x).casefold() for x in observer.get('conditions') or []}:
        return False
    # Without a known current location, do not manufacture a witness.
    if not (observer.get('currentLocationId') or observer.get('currentLocation')):
        return False
    if not (target.get('currentLocationId') or target.get('currentLocation')):
        return False
    place = _actor_locus(state, target)
    return bool(place and place == _actor_locus(state, observer))


def _remember_personal_exchange(state, *, npc_id, counterpart_id, signal, summary, indirect=False, place_id=''):
    """Durable directional observations, not a second canonical trust ledger."""
    if not npc_id or not counterpart_id or npc_id == counterpart_id:
        return {}
    from branch_demo.world_campaign_layers import ensure_campaign_continuity
    continuity = ensure_campaign_continuity(state)
    overlay = continuity.setdefault('populationOverlays', {})
    observers = overlay.setdefault('socialObservationsByActor', {})
    record = observers.setdefault(npc_id, {}).setdefault(counterpart_id, {
        'actorId': counterpart_id, 'directCount': 0, 'indirectCount': 0,
        'directDisposition': 'unknown', 'places': {},
    })
    key = 'indirectCount' if indirect else 'directCount'
    record[key] = int(record.get(key) or 0) + 1
    if not indirect:
        record['directDisposition'] = _next_trust_label(record.get('directDisposition'), signal)
        record['lastDirectSummary'] = summary
    else:
        record['lastIndirectSummary'] = summary
    record['lastSceneNo'] = _current_scene_no(state)
    if place_id:
        place = record['places'].setdefault(place_id, {'friendly': 0, 'hostile': 0, 'inquiry': 0, 'neutral': 0})
        place[signal] = int(place.get(signal) or 0) + 1
    return deepcopy(record)


def _same_front_or_faction(frame: dict[str, Any], other_frame: dict[str, Any]) -> bool:
    front = frame.get('frontProfile') if isinstance(frame.get('frontProfile'), dict) else {}
    other_front = other_frame.get('frontProfile') if isinstance(other_frame.get('frontProfile'), dict) else {}
    if str(front.get('factionName') or '').strip() and str(front.get('factionName') or '').strip() == str(other_front.get('factionName') or '').strip():
        return True
    if str(front.get('frontName') or '').strip() and str(front.get('frontName') or '').strip() == str(other_front.get('frontName') or '').strip():
        return True
    return False


def _propagation_score(target_frame: dict[str, Any], other_frame: dict[str, Any], publicity: str, visibility_mode: str) -> int:
    score = 0
    if _same_front_or_faction(target_frame, other_frame):
        score += 2
    target_anchors = {str(item).strip().lower() for item in (target_frame.get('locationAnchors') or []) if str(item).strip()}
    other_anchors = {str(item).strip().lower() for item in (other_frame.get('locationAnchors') or []) if str(item).strip()}
    if target_anchors.intersection(other_anchors):
        score += 1
    tier = str(other_frame.get('simulationTier') or '')
    if tier in {'major', 'antagonist'}:
        score += 1
    if publicity == 'public':
        score += 2
    elif publicity == 'private':
        score -= 2
    if visibility_mode in {'public', 'alarm'}:
        score += 1
    elif visibility_mode in {'shadow', 'secret'}:
        score -= 1
    return score


def build_npc_front_conflict_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    front = frame.get('frontProfile') if isinstance(frame.get('frontProfile'), dict) else {}
    if not bool(front.get('active')):
        return None
    rivals: list[tuple[int, dict[str, Any], dict[str, Any]]] = []
    for actor in (actors.get('npcs') or []):
        if not isinstance(actor, dict) or str(actor.get('id') or '') == str(target.get('id') or ''):
            continue
        other_frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        other_front = other_frame.get('frontProfile') if isinstance(other_frame.get('frontProfile'), dict) else {}
        if not bool(other_front.get('active')):
            continue
        if _same_front_or_faction(frame, other_frame):
            continue
        score = 0
        if {str(item).strip().lower() for item in (frame.get('locationAnchors') or []) if str(item).strip()}.intersection({str(item).strip().lower() for item in (other_frame.get('locationAnchors') or []) if str(item).strip()}):
            score += 2
        if str(other_frame.get('simulationTier') or '') in {'major', 'antagonist'}:
            score += 1
        if signal in {'hostile', 'inquiry'}:
            score += 1
        rivals.append((score, actor, other_front))
    if not rivals:
        return None
    rivals.sort(key=lambda item: item[0], reverse=True)
    _, rival_actor, rival_front = rivals[0]
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    carrier_name = str(target.get('name') or 'PNJ')
    rival_name = str(rival_actor.get('name') or 'PNJ')
    carrier_front = str(front.get('frontName') or front.get('factionName') or '').strip()
    rival_front_name = str(rival_front.get('frontName') or rival_front.get('factionName') or '').strip()
    if fr:
        text_out = f"La scène porte maintenant deux fronts incarnés en concurrence : {carrier_name}{f' ({carrier_front})' if carrier_front else ''} contre {rival_name}{f' ({rival_front_name})' if rival_front_name else ''}."
    else:
        text_out = f"The scene now carries competing embodied fronts: {carrier_name}{f' ({carrier_front})' if carrier_front else ''} against {rival_name}{f' ({rival_front_name})' if rival_front_name else ''}."
    return {
        'id': f"npc_front_conflict_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': _current_scene_no(state),
        'actorId': str(target.get('id') or ''),
        'actorName': carrier_name,
        'actorFrontName': str(front.get('frontName') or ''),
        'actorFactionName': str(front.get('factionName') or ''),
        'rivalActorId': str(rival_actor.get('id') or ''),
        'rivalActorName': rival_name,
        'rivalFrontName': str(rival_front.get('frontName') or ''),
        'rivalFactionName': str(rival_front.get('factionName') or ''),
        'signal': signal,
        'reason': reason,
        'sourceActorId': str(source_actor_id or ''),
        'sourceActorName': str(source_actor_name or ''),
        'text': text_out,
    }


def maybe_emit_npc_front_conflict(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    if signal not in {'hostile', 'inquiry', 'neutral'}:
        return None
    frame = build_npc_front_conflict_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcFrontConflictFrame'] = deepcopy(frame)
    return frame


def build_npc_coalition_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    coalition = frame.get('coalitionProfile') if isinstance(frame.get('coalitionProfile'), dict) else {}
    front = frame.get('frontProfile') if isinstance(frame.get('frontProfile'), dict) else {}
    if not bool(coalition.get('active')) or not bool(front.get('active')):
        return None
    preferred_ids = {str(item) for item in (coalition.get('preferredPartnerIds') or []) if str(item)}
    preferred_names = {str(item).strip().lower() for item in (coalition.get('preferredPartnerNames') or []) if str(item).strip()}
    target_anchors = {str(item).strip().lower() for item in (frame.get('locationAnchors') or []) if str(item).strip()}
    candidates: list[tuple[int, dict[str, Any], dict[str, Any]]] = []
    for actor in (actors.get('npcs') or []):
        if not isinstance(actor, dict) or str(actor.get('id') or '') == str(target.get('id') or ''):
            continue
        other_frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        other_front = other_frame.get('frontProfile') if isinstance(other_frame.get('frontProfile'), dict) else {}
        if not bool(other_front.get('active')):
            continue
        other_anchors = {str(item).strip().lower() for item in (other_frame.get('locationAnchors') or []) if str(item).strip()}
        score = 0
        if str(actor.get('id') or '') in preferred_ids or str(actor.get('name') or '').strip().lower() in preferred_names:
            score += 4
        if str(front.get('factionName') or '').strip() and str(front.get('factionName') or '').strip().lower() == str(other_front.get('factionName') or '').strip().lower():
            score += 3
        elif target_anchors.intersection(other_anchors):
            score += 2
        if str(other_frame.get('simulationTier') or '') in {'major', 'antagonist'}:
            score += 1
        if signal in {'hostile', 'inquiry'}:
            score += 1
        if score > 0:
            candidates.append((score, actor, other_front))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0], reverse=True)
    _, partner, partner_front = candidates[0]
    mode = str(coalition.get('coalitionStyle') or 'expedient')
    if str(front.get('factionName') or '').strip() and str(front.get('factionName') or '').strip().lower() == str(partner_front.get('factionName') or '').strip().lower():
        mode = 'institutional_lockstep'
    elif str(front.get('competingFactionName') or '').strip() and str(front.get('competingFactionName') or '').strip().lower() == str(partner_front.get('factionName') or '').strip().lower():
        mode = 'temporary_truce'
    publicity = _interaction_publicity(text, reason)
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    carrier_name = str(target.get('name') or 'PNJ')
    partner_name = str(partner.get('name') or 'PNJ')
    if fr:
        text_out = f"{carrier_name} et {partner_name} forment une coalition temporaire ({mode}) autour de la scène."
    else:
        text_out = f"{carrier_name} and {partner_name} form a temporary coalition ({mode}) around the scene."
    return {
        'id': f"npc_coalition_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': _current_scene_no(state),
        'actorId': str(target.get('id') or ''),
        'actorName': carrier_name,
        'actorFrontName': str(front.get('frontName') or front.get('factionName') or ''),
        'partnerActorId': str(partner.get('id') or ''),
        'partnerActorName': partner_name,
        'partnerFrontName': str(partner_front.get('frontName') or partner_front.get('factionName') or ''),
        'coalitionMode': mode,
        'coalitionBasis': str(coalition.get('coalitionBasis') or ''),
        'durationHint': str(coalition.get('durationHint') or ''),
        'publicity': publicity,
        'signal': signal,
        'reason': reason,
        'sourceActorId': str(source_actor_id or ''),
        'sourceActorName': str(source_actor_name or ''),
        'text': text_out,
        'gmUse': str(coalition.get('gmUse') or ''),
    }


def maybe_emit_npc_coalition(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    if signal not in {'hostile', 'inquiry', 'neutral'}:
        return None
    frame = build_npc_coalition_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcCoalitionFrame'] = deepcopy(frame)
    return frame


def build_npc_coalition_rupture_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    coalition = state.get('lastNpcCoalitionFrame') if isinstance(state.get('lastNpcCoalitionFrame'), dict) else {}
    if not coalition:
        return None
    actor_ids = {str(coalition.get('actorId') or ''), str(coalition.get('partnerActorId') or '')}
    if str(npc_id or '') not in actor_ids:
        return None
    if signal not in {'hostile', 'inquiry'} and 'public' not in str(reason or '').lower() and 'expos' not in str(reason or '').lower():
        return None
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    publicity = _interaction_publicity(text, reason)
    rupture_mode = 'public_exposure' if publicity == 'public' else 'stress_fracture' if signal == 'hostile' else 'procedural_split'
    actor_name = str(coalition.get('actorName') or 'PNJ')
    partner_name = str(coalition.get('partnerActorName') or 'PNJ')
    if fr:
        text_out = f"La coalition entre {actor_name} et {partner_name} se fissure ({rupture_mode}) sous la pression visible de la scène."
    else:
        text_out = f"The coalition between {actor_name} and {partner_name} starts breaking ({rupture_mode}) under visible scene pressure."
    return {
        'id': f"npc_coalition_rupture_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': _current_scene_no(state),
        'actorId': str(coalition.get('actorId') or ''),
        'actorName': actor_name,
        'partnerActorId': str(coalition.get('partnerActorId') or ''),
        'partnerActorName': partner_name,
        'ruptureMode': rupture_mode,
        'publicity': publicity,
        'signal': signal,
        'reason': reason,
        'text': text_out,
    }


def maybe_emit_npc_coalition_rupture(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    frame = build_npc_coalition_rupture_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcCoalitionRuptureFrame'] = deepcopy(frame)
    return frame


def build_npc_witness_contradiction_frame(state: dict[str, Any]) -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    carriers: list[dict[str, Any]] = []
    scene_no = _current_scene_no(state)
    for actor in (actors.get('npcs') or []):
        if not isinstance(actor, dict):
            continue
        frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        investigation = frame.get('investigationProfile') if isinstance(frame.get('investigationProfile'), dict) else {}
        relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else {}
        if bool(investigation.get('active')) and int(relation.get('lastSceneNo') or 0) == scene_no and int(relation.get('interactionCount') or 0) > 0:
            carriers.append({
                'id': str(actor.get('id') or ''),
                'name': str(actor.get('name') or ''),
                'clueVector': str(investigation.get('clueVector') or ''),
                'disclosureMode': str(investigation.get('disclosureMode') or ''),
                'falseLeadRisk': str(investigation.get('falseLeadRisk') or ''),
            })
    if len(carriers) < 2:
        return None
    unique_vectors = {row['clueVector'] for row in carriers if row['clueVector']}
    unique_disclosures = {row['disclosureMode'] for row in carriers if row['disclosureMode']}
    false_leads = [row for row in carriers if str(row.get('falseLeadRisk') or '') in {'medium', 'high'}]
    contradiction_count = max(0, len(unique_vectors) - 1) + max(0, len(unique_disclosures) - 1)
    contradiction_count += 1 if len(false_leads) >= 1 else 0
    level = 'low'
    if contradiction_count >= 3:
        level = 'high'
    elif contradiction_count >= 2:
        level = 'medium'
    if level == 'low' and len(false_leads) >= 1 and len(carriers) >= 2:
        level = 'medium'
    names = [row['name'] for row in carriers[:4]]
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    if fr:
        text_out = f"Les témoignages commencent à se contredire par degrés entre {', '.join(names[:3])} ; niveau de contradiction : {level}."
    else:
        text_out = f"Witness testimony now diverges by degree between {', '.join(names[:3])}; contradiction level: {level}."
    return {
        'id': f"npc_witness_contradiction_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': scene_no,
        'carrierNames': names,
        'carrierCount': len(carriers),
        'contradictionCount': contradiction_count,
        'contradictionLevel': level,
        'falseLeadCount': len(false_leads),
        'text': text_out,
    }


def maybe_emit_npc_witness_contradiction(state: dict[str, Any], *, signal: str = 'neutral') -> dict[str, Any] | None:
    if signal != 'inquiry':
        return None
    frame = build_npc_witness_contradiction_frame(state)
    if not isinstance(frame, dict):
        return None
    state['lastNpcWitnessContradictionFrame'] = deepcopy(frame)
    return frame


def build_npc_relation_propagation_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    web = frame.get('relationWeb') if isinstance(frame.get('relationWeb'), dict) else {}
    linked_ids = [str(item) for item in (web.get('linkedNpcIds') or []) if str(item)]
    if not linked_ids:
        return None
    visibility_mode = str(web.get('visibility') or 'light').strip()
    publicity = _interaction_publicity(text, reason)
    if publicity == 'private':
        return None
    scored: list[tuple[int, dict[str, Any], dict[str, Any]]] = []
    for actor in (actors.get('npcs') or []):
        if not isinstance(actor, dict) or str(actor.get('id') or '') not in linked_ids:
            continue
        if not _can_witness_local_exchange(state, target, actor):
            continue
        other_frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        score = _propagation_score(frame, other_frame, publicity, visibility_mode)
        scored.append((score, actor, other_frame))
    if not scored:
        return None
    scored.sort(key=lambda item: item[0], reverse=True)
    threshold = 1 if publicity == 'public' else 0 if publicity == 'private' else 2
    limit = 4 if publicity == 'public' else 1 if publicity == 'private' else 2
    chosen = [(score, actor, other_frame) for score, actor, other_frame in scored if score >= threshold][:limit]
    if not chosen:
        return None
    affected_names: list[str] = []
    affected_ids: list[str] = []
    suppressed_names: list[str] = []
    summary = _signal_summary(text, signal, other_actor_name=source_actor_name)
    for score, actor, other_frame in scored:
        if (score, actor, other_frame) not in chosen:
            suppressed_names.append(str(actor.get('name') or ''))
            continue
        relation = other_frame.get('relationMemory') if isinstance(other_frame.get('relationMemory'), dict) else _initial_relation_memory(scene_no=_current_scene_no(state))
        relation['indirectAwarenessCount'] = int(relation.get('indirectAwarenessCount') or 0) + 1
        relation['lastIndirectSummary'] = summary
        recent = [item for item in (relation.get('recentSignals') or []) if isinstance(item, dict)]
        recent.append({'sceneNo': _current_scene_no(state), 'kind': f'indirect_{signal}', 'summary': f"Indirect via {str(target.get('name') or 'NPC')}: {summary}", 'sourceActorId': str(source_actor_id or ''), 'sourceActorName': str(source_actor_name or ''), 'publicity': publicity})
        relation['recentSignals'] = recent[-8:]
        other_frame['relationMemory'] = relation
        actor['npcFrame'] = other_frame
        from branch_demo.table_round import _actor_locus
        _remember_personal_exchange(state, npc_id=str(actor.get('id') or ''),
                                    counterpart_id=source_actor_id, signal=signal,
                                    summary=summary, indirect=True, place_id=_actor_locus(state, target))
        affected_ids.append(str(actor.get('id') or ''))
        affected_names.append(str(actor.get('name') or ''))
    web['lastPropagationSceneNo'] = _current_scene_no(state)
    web['lastPropagationSummary'] = summary
    frame['relationWeb'] = web
    target['npcFrame'] = frame
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    if fr:
        if publicity == 'private':
            text_out = f"Ce qui touche {str(target.get('name') or 'ce PNJ')} ne fuit que par quelques relais : {', '.join(affected_names[:3])}."
        elif publicity == 'public':
            text_out = f"Ce qui touche {str(target.get('name') or 'ce PNJ')} se propage publiquement vers {', '.join(affected_names[:3])}."
        else:
            text_out = f"Ce qui touche {str(target.get('name') or 'ce PNJ')} commence à circuler vers {', '.join(affected_names[:3])}."
    else:
        if publicity == 'private':
            text_out = f"What touches {str(target.get('name') or 'this NPC')} leaks only through a few relays: {', '.join(affected_names[:3])}."
        elif publicity == 'public':
            text_out = f"What touches {str(target.get('name') or 'this NPC')} now spreads publicly toward {', '.join(affected_names[:3])}."
        else:
            text_out = f"What touches {str(target.get('name') or 'this NPC')} starts spreading toward {', '.join(affected_names[:3])}."
    return {
        'id': f"npc_rel_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'actorId': str(target.get('id') or ''),
        'actorName': str(target.get('name') or ''),
        'sceneNo': _current_scene_no(state),
        'affectedNpcIds': affected_ids[:4],
        'affectedNpcNames': affected_names[:4],
        'suppressedNpcNames': suppressed_names[:4],
        'propagationMode': str(web.get('propagationMode') or 'rumor'),
        'sharedBasis': _normalize_list(web.get('sharedBasis') or [], limit=4),
        'signal': signal,
        'publicity': publicity,
        'visibilityMode': visibility_mode,
        'text': text_out,
    }


def maybe_emit_npc_relation_propagation(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    if signal not in {'hostile', 'inquiry', 'neutral'} and 'public' not in str(reason or ''):
        return None
    frame = build_npc_relation_propagation_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcRelationPropagationFrame'] = deepcopy(frame)
    return frame


def build_npc_rumor_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else {}
    rumor = frame.get('rumorProfile') if isinstance(frame.get('rumorProfile'), dict) else {}
    # Recompute recipients for this exchange; the preceding propagation frame
    # may belong to a different moment, location or audience.
    linked_names = []
    if not bool(rumor.get('active')):
        return None
    publicity = _interaction_publicity(text, reason)
    if publicity == 'private':
        return None
    lower = str(text or '').lower()
    scope = str(rumor.get('defaultScope') or 'local')
    if any(token in lower for token in ('garde', 'watch', 'rapport', 'official', 'officiel', 'institution', 'bureau', 'ordre', 'dossier')):
        scope = 'institutional'
    elif any(token in lower for token in ('marché', 'marche', 'street', 'rue', 'dock', 'auberge', 'market', 'whisper', 'voisin')):
        scope = 'local'
    channel_list = list(rumor.get('institutionalChannels') or []) if scope == 'institutional' else list(rumor.get('localChannels') or [])
    channel = str(channel_list[0] if channel_list else ('official chain' if scope == 'institutional' else 'street talk'))
    if not linked_names:
        for actor in (actors.get('npcs') or []):
            if not isinstance(actor, dict) or str(actor.get('id') or '') == str(npc_id):
                continue
            if not _can_witness_local_exchange(state, target, actor):
                continue
            other_frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
            if scope == 'institutional':
                if _same_front_or_faction(frame, other_frame):
                    linked_names.append(str(actor.get('name') or ''))
            else:
                if {str(item).strip().lower() for item in (frame.get('locationAnchors') or []) if str(item).strip()}.intersection({str(item).strip().lower() for item in (other_frame.get('locationAnchors') or []) if str(item).strip()}):
                    linked_names.append(str(actor.get('name') or ''))
            if len(linked_names) >= (4 if scope == 'institutional' else 2):
                break
    if not linked_names:
        return None
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    if fr:
        text_out = f"La rumeur quitte {str(target.get('name') or 'ce PNJ')} par un circuit {('institutionnel' if scope == 'institutional' else 'local')} ({channel}) vers {', '.join(linked_names[:3])}."
    else:
        text_out = f"What touches {str(target.get('name') or 'this NPC')} now travels through a {scope} rumor channel ({channel}) toward {', '.join(linked_names[:3])}."
    return {
        'id': f"npc_rumor_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': _current_scene_no(state),
        'actorId': str(target.get('id') or ''),
        'actorName': str(target.get('name') or ''),
        'rumorScope': scope,
        'channel': channel,
        'institutionName': str(rumor.get('institutionName') or ''),
        'localityName': str(rumor.get('localityName') or ''),
        'affectedNpcNames': linked_names[:4],
        'publicity': publicity,
        'signal': signal,
        'reason': reason,
        'text': text_out,
        'gmUse': str(rumor.get('gmUse') or ''),
    }


def maybe_emit_npc_rumor(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    if signal not in {'neutral', 'inquiry', 'hostile'}:
        return None
    frame = build_npc_rumor_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcRumorFrame'] = deepcopy(frame)
    return frame


def _credibility_numeric_score(carrier: dict[str, Any]) -> int:
    base_band = str(carrier.get('baseCredibility') or 'medium')
    score = {'low': 1, 'medium': 2, 'high': 3}.get(base_band, 2)
    clue_vector = str(carrier.get('clueVector') or '').lower()
    if 'eyewitness' in clue_vector or 'record' in clue_vector or 'direct' in clue_vector:
        score += 1
    false_lead = str(carrier.get('falseLeadRisk') or '')
    if false_lead == 'high':
        score -= 2
    elif false_lead == 'medium':
        score -= 1
    disclosure = str(carrier.get('disclosureMode') or '')
    if disclosure in {'partial', 'priced'}:
        score -= 0
    if str(carrier.get('publicWeight') or '').lower().startswith('institutional'):
        score += 1
    return score



def build_npc_rumor_contamination_frame(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    rumor = state.get('lastNpcRumorFrame') if isinstance(state.get('lastNpcRumorFrame'), dict) else {}
    if not rumor or str(rumor.get('actorId') or '') != str(npc_id or ''):
        return None
    scope = str(rumor.get('rumorScope') or 'local').strip()
    other_scope = 'institutional' if scope == 'local' else 'local'
    publicity = str(rumor.get('publicity') or _interaction_publicity(text, reason)).strip()
    if publicity == 'private' and signal not in {'hostile', 'inquiry'}:
        return None
    channel = str(rumor.get('channel') or '')
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    actor_name = str(rumor.get('actorName') or 'PNJ')
    mode = f"{scope}_to_{other_scope}"
    if fr:
        text_out = f"La rumeur portée par {actor_name} contamine maintenant le circuit {('institutionnel' if other_scope == 'institutional' else 'local')} ({mode})."
    else:
        text_out = f"The rumor carried by {actor_name} now contaminates the {other_scope} channel ({mode})."
    return {
        'id': f"npc_rumor_contam_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': _current_scene_no(state),
        'actorId': str(rumor.get('actorId') or ''),
        'actorName': actor_name,
        'fromScope': scope,
        'toScope': other_scope,
        'contaminationMode': mode,
        'channel': channel,
        'publicity': publicity,
        'signal': signal,
        'reason': reason,
        'text': text_out,
    }


def maybe_emit_npc_rumor_contamination(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    frame = build_npc_rumor_contamination_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    if not isinstance(frame, dict):
        return None
    state['lastNpcRumorContaminationFrame'] = deepcopy(frame)
    return frame


def _scene_pressure_marker(state: dict[str, Any]) -> str:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    threat = int(scene.get('threat') or 0)
    progress = int(scene.get('progress') or 0)
    if threat - progress >= 2:
        return 'high'
    if threat > progress:
        return 'rising'
    return 'steady'


def _dynamic_credibility_numeric_score(carrier: dict[str, Any], *, relation: dict[str, Any], state: dict[str, Any]) -> int:
    score = _credibility_numeric_score(carrier)
    recent = ' '.join(str((row or {}).get('summary') or '') for row in (relation.get('recentSignals') or []) if isinstance(row, dict)).lower()
    exposure = 0
    if any(token in recent for token in ('public', 'publi', 'devant tout le monde', 'everyone', 'crowd')):
        exposure = 1
    fear = 0
    if any(token in recent for token in ('fear', 'peur', 'terrified', 'terroris', 'tremble', 'panic', 'panique')):
        fear = 1
    pressure = _scene_pressure_marker(state)
    sensitivity = str(carrier.get('pressureSensitivity') or 'medium')
    if exposure:
        exposure_sens = str(carrier.get('exposureSensitivity') or 'medium')
        score += -1 if exposure_sens in {'medium', 'high'} else 0
        if str(carrier.get('publicWeight') or '').lower().startswith('institutional'):
            score += 1
    if fear:
        fear_sens = str(carrier.get('fearSensitivity') or 'medium')
        score += -2 if fear_sens == 'high' else -1 if fear_sens == 'medium' else 0
    if pressure == 'high':
        score += -2 if sensitivity == 'high' else -1 if sensitivity == 'medium' else 0
    elif pressure == 'rising':
        score += -1 if sensitivity in {'medium', 'high'} else 0
    return score


def build_npc_dynamic_credibility_frame(state: dict[str, Any]) -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    carriers: list[dict[str, Any]] = []
    scene_no = _current_scene_no(state)
    for actor in (actors.get('npcs') or []):
        if not isinstance(actor, dict):
            continue
        frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        investigation = frame.get('investigationProfile') if isinstance(frame.get('investigationProfile'), dict) else {}
        credibility = frame.get('credibilityProfile') if isinstance(frame.get('credibilityProfile'), dict) else {}
        relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else {}
        if bool(investigation.get('active')) and bool(credibility.get('active')) and int(relation.get('lastSceneNo') or 0) == scene_no and int(relation.get('interactionCount') or 0) > 0:
            row = {
                'actorId': str(actor.get('id') or ''),
                'actorName': str(actor.get('name') or ''),
                'baseCredibility': str(credibility.get('baseCredibility') or 'medium'),
                'reasons': _normalize_list(credibility.get('reasons') or [], limit=3),
                'publicWeight': str(credibility.get('publicWeight') or ''),
                'exposureSensitivity': str(credibility.get('exposureSensitivity') or 'medium'),
                'fearSensitivity': str(credibility.get('fearSensitivity') or 'medium'),
                'pressureSensitivity': str(credibility.get('pressureSensitivity') or 'medium'),
                'clueVector': str(investigation.get('clueVector') or ''),
                'disclosureMode': str(investigation.get('disclosureMode') or ''),
                'falseLeadRisk': str(investigation.get('falseLeadRisk') or ''),
            }
            row['score'] = _dynamic_credibility_numeric_score(row, relation=relation, state=state)
            row['relation'] = relation
            carriers.append(row)
    if len(carriers) < 2:
        return None
    carriers.sort(key=lambda item: (-int(item.get('score') or 0), str(item.get('actorName') or '')))
    top = carriers[0]
    runner = carriers[1]
    pressure = _scene_pressure_marker(state)
    arbitration_mode = 'dynamic_priority' if int(top.get('score') or 0) - int(runner.get('score') or 0) >= 1 else 'unstable_priority'
    recent = ' '.join(str((row or {}).get('summary') or '') for row in (top.get('relation') or {}).get('recentSignals', []) if isinstance(row, dict)).lower()
    drivers = []
    if any(token in recent for token in ('public', 'publi', 'devant tout le monde', 'everyone', 'crowd')):
        drivers.append('exposure')
    if any(token in recent for token in ('fear', 'peur', 'terrified', 'terroris', 'tremble', 'panic', 'panique')):
        drivers.append('fear')
    if pressure in {'high', 'rising'}:
        drivers.append('scene_pressure')
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    if fr:
        text_out = f"L’enquête doit maintenant arbitrer une crédibilité dynamique : {top['actorName']} tient encore la priorité, mais l’exposition, la peur et la pression de scène peuvent la faire bouger."
    else:
        text_out = f"The inquiry must now arbitrate dynamic credibility: {top['actorName']} still leads, but exposure, fear, and scene pressure can move that priority."
    return {
        'id': f"npc_dyn_cred_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': scene_no,
        'topWitnessId': str(top.get('actorId') or ''),
        'topWitnessName': str(top.get('actorName') or ''),
        'topWitnessBand': str(top.get('baseCredibility') or ''),
        'arbitrationMode': arbitration_mode,
        'pressureBand': pressure,
        'drivers': drivers or ['scene_pressure' if pressure != 'steady' else 'stability'],
        'rankedWitnesses': [
            {
                'actorId': str(row.get('actorId') or ''),
                'actorName': str(row.get('actorName') or ''),
                'credibilityBand': str(row.get('baseCredibility') or ''),
                'score': int(row.get('score') or 0),
                'reasons': _normalize_list(row.get('reasons') or [], limit=3),
            }
            for row in carriers[:4]
        ],
        'text': text_out,
    }


def maybe_emit_npc_dynamic_credibility(state: dict[str, Any], *, signal: str = 'neutral') -> dict[str, Any] | None:
    if signal != 'inquiry':
        return None
    frame = build_npc_dynamic_credibility_frame(state)
    if not isinstance(frame, dict):
        return None
    state['lastNpcDynamicCredibilityFrame'] = deepcopy(frame)
    return frame

def build_npc_credibility_frame(state: dict[str, Any]) -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    carriers: list[dict[str, Any]] = []
    scene_no = _current_scene_no(state)
    for actor in (actors.get('npcs') or []):
        if not isinstance(actor, dict):
            continue
        frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        investigation = frame.get('investigationProfile') if isinstance(frame.get('investigationProfile'), dict) else {}
        credibility = frame.get('credibilityProfile') if isinstance(frame.get('credibilityProfile'), dict) else {}
        relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else {}
        if bool(investigation.get('active')) and bool(credibility.get('active')) and int(relation.get('lastSceneNo') or 0) == scene_no and int(relation.get('interactionCount') or 0) > 0:
            row = {
                'actorId': str(actor.get('id') or ''),
                'actorName': str(actor.get('name') or ''),
                'baseCredibility': str(credibility.get('baseCredibility') or 'medium'),
                'reasons': _normalize_list(credibility.get('reasons') or [], limit=3),
                'publicWeight': str(credibility.get('publicWeight') or ''),
                'clueVector': str(investigation.get('clueVector') or ''),
                'disclosureMode': str(investigation.get('disclosureMode') or ''),
                'falseLeadRisk': str(investigation.get('falseLeadRisk') or ''),
            }
            row['score'] = _credibility_numeric_score(row)
            carriers.append(row)
    if len(carriers) < 2:
        return None
    carriers.sort(key=lambda item: (-int(item.get('score') or 0), str(item.get('actorName') or '')))
    top = carriers[0]
    contradiction = state.get('lastNpcWitnessContradictionFrame') if isinstance(state.get('lastNpcWitnessContradictionFrame'), dict) else build_npc_witness_contradiction_frame(state) or {}
    arbitration_mode = 'clear_priority' if int(top.get('score') or 0) - int(carriers[1].get('score') or 0) >= 2 else 'split_credit'
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    if fr:
        text_out = f"L’enquête peut maintenant arbitrer les voix : priorité à {str(top.get('actorName') or 'ce témoin')}, crédibilité {str(top.get('baseCredibility') or 'medium')}."
    else:
        text_out = f"The inquiry can now arbitrate its voices: prioritize {str(top.get('actorName') or 'this witness')}, credibility {str(top.get('baseCredibility') or 'medium')}."
    return {
        'id': f"npc_cred_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': scene_no,
        'topWitnessId': str(top.get('actorId') or ''),
        'topWitnessName': str(top.get('actorName') or ''),
        'topWitnessBand': str(top.get('baseCredibility') or ''),
        'arbitrationMode': arbitration_mode,
        'contradictionLevel': str(contradiction.get('contradictionLevel') or ''),
        'rankedWitnesses': [
            {
                'actorId': str(row.get('actorId') or ''),
                'actorName': str(row.get('actorName') or ''),
                'credibilityBand': str(row.get('baseCredibility') or ''),
                'score': int(row.get('score') or 0),
                'reasons': _normalize_list(row.get('reasons') or [], limit=3),
            }
            for row in carriers[:4]
        ],
        'text': text_out,
    }


def maybe_emit_npc_credibility(state: dict[str, Any], *, signal: str = 'neutral') -> dict[str, Any] | None:
    if signal != 'inquiry':
        return None
    frame = build_npc_credibility_frame(state)
    if not isinstance(frame, dict):
        return None
    state['lastNpcCredibilityFrame'] = deepcopy(frame)
    return frame


def build_npc_investigation_scene_frame(state: dict[str, Any]) -> dict[str, Any] | None:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    carriers: list[dict[str, Any]] = []
    for actor in (actors.get('npcs') or []):
        if not isinstance(actor, dict):
            continue
        frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        investigation = frame.get('investigationProfile') if isinstance(frame.get('investigationProfile'), dict) else {}
        relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else {}
        if bool(investigation.get('active')) and int(relation.get('lastSceneNo') or 0) == _current_scene_no(state) and int(relation.get('interactionCount') or 0) > 0:
            carriers.append({'name': str(actor.get('name') or ''), 'id': str(actor.get('id') or ''), 'clueVector': str(investigation.get('clueVector') or ''), 'falseLeadRisk': str(investigation.get('falseLeadRisk') or '')})
    if len(carriers) < 2:
        return None
    false_leads = [row for row in carriers if str(row.get('falseLeadRisk') or '') in {'medium', 'high'}]
    names = [str(row.get('name') or '') for row in carriers[:4]]
    fr = str((((state.get('config') or {}).get('language')) or 'fr')).lower().startswith('fr')
    if fr:
        text_out = f"La scène d’enquête se distribue maintenant entre plusieurs voix : {', '.join(names[:3])}. Certaines convergent, d’autres risquent la fausse piste."
    else:
        text_out = f"The investigation scene now spreads across several voices: {', '.join(names[:3])}. Some converge, others risk a false lead."
    return {
        'id': f"npc_inv_scene_{uuid.uuid4().hex[:10]}",
        'version': NPC_RUNTIME_VERSION,
        'sceneNo': _current_scene_no(state),
        'carrierNames': names,
        'carrierCount': len(carriers),
        'falseLeadCount': len(false_leads),
        'clueVectors': _normalize_list([str(row.get('clueVector') or '') for row in carriers], limit=6),
        'text': text_out,
    }


def maybe_emit_npc_investigation_scene(state: dict[str, Any], *, npc_id: str = '', source_actor_id: str = '', source_actor_name: str = '', text: str = '', signal: str = 'neutral', reason: str = 'interaction') -> dict[str, Any] | None:
    if signal != 'inquiry':
        return None
    frame = build_npc_investigation_scene_frame(state)
    if not isinstance(frame, dict):
        return None
    state['lastNpcInvestigationSceneFrame'] = deepcopy(frame)
    return frame

def note_npc_interaction(state: dict[str, Any], *, npc_id: str, source_actor_id: str = '', source_actor_name: str = '', text: str = '', reason: str = 'interaction') -> dict[str, Any]:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return {'revisitFrame': None, 'promotion': None}
    from branch_demo.table_round import _actor_locus
    publicity = _interaction_publicity(text, reason)
    situation = ((state.get('preparedScenario') or {}).get('openSituation') or
                 ((state.get('preparedScenario') or {}).get('providerScenarioPlan') or {}).get('openSituation') or {})
    ordinary_speech = str(reason or '').split(':', 1)[0] in {'utterance', 'conversation_response'}
    open_situation = situation.get('status') in {'structured_proposal', 'local_current_world'}
    if publicity == 'private' or (ordinary_speech and open_situation):
        # A witnessed utterance is an observation, not an accepted dramatic
        # event. Private observations cannot enter the public legacy digest.
        # In open situations, let the actual recipient answer rather than
        # trigger a cascade of stock plot beats, coalitions or investigations.
        signal = _classify_signal(text)
        summary = _signal_summary(text, signal, other_actor_name=source_actor_name)
        personal = _remember_personal_exchange(
            state, npc_id=npc_id, counterpart_id=source_actor_id, signal=signal,
            summary=summary, place_id=_actor_locus(state, target))
        propagation = None
        if publicity == 'public' and ordinary_speech and open_situation:
            # Explicitly public speech can be observed by established local
            # contacts. This is indirect evidence, never personal trust.
            propagation = maybe_emit_npc_relation_propagation(
                state, npc_id=npc_id, source_actor_id=source_actor_id,
                source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
        return {'signal': signal, 'personalObservation': personal,
                'propagationFrame': propagation, 'revisitFrame': None,
                'promotion': None, 'policy': 'observation_only'}
    scene_no = _current_scene_no(state)
    frame = target.get('npcFrame') if isinstance(target.get('npcFrame'), dict) else sync_npc_frame(target, templates=state.get('npcTemplates') if isinstance(state.get('npcTemplates'), list) else [], scene_no=scene_no)
    relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else _initial_relation_memory(scene_no=scene_no)
    revisit_frame = None
    if int(relation.get('interactionCount') or 0) > 0 and int(relation.get('lastSceneNo') or 0) and scene_no > int(relation.get('lastSceneNo') or 0):
        revisit_frame = build_npc_revisit_frame(state, npc_id=npc_id, reason=reason)
    signal = _classify_signal(text)
    relation['interactionCount'] = int(relation.get('interactionCount') or 0) + 1
    if not int(relation.get('firstSeenSceneNo') or 0):
        relation['firstSeenSceneNo'] = scene_no
    relation['lastSceneNo'] = scene_no
    linked = _normalize_list([*(relation.get('linkedActorIds') or []), str(source_actor_id or '')], limit=8)
    relation['linkedActorIds'] = linked
    # Compatibility digest only; decisions for individual people use their own observations.
    relation['trustLabel'] = _next_trust_label(str(relation.get('trustLabel') or 'unknown'), signal)
    relation['relationCharge'] = signal
    summary = _signal_summary(text, signal, other_actor_name=source_actor_name)
    relation['lastMeaningfulEvent'] = summary
    from branch_demo.table_round import _actor_locus
    personal = _remember_personal_exchange(state, npc_id=npc_id, counterpart_id=source_actor_id,
                                           signal=signal, summary=summary, place_id=_actor_locus(state, target))
    if personal:
        relation['trustLabel'] = personal['directDisposition']
    recent = [item for item in (relation.get('recentSignals') or []) if isinstance(item, dict)]
    recent.append({
        'sceneNo': scene_no,
        'kind': signal,
        'summary': summary,
        'sourceActorId': str(source_actor_id or ''),
        'sourceActorName': str(source_actor_name or ''),
    })
    if len(recent) > 8:
        recent = recent[-8:]
    relation['recentSignals'] = recent
    focus_counts = relation.get('actorFocusCounts') if isinstance(relation.get('actorFocusCounts'), dict) else {}
    focus_key = str(source_actor_id or 'table')
    focus_counts[focus_key] = int(focus_counts.get(focus_key) or 0) + 1
    relation['actorFocusCounts'] = {str(key): int(value) for key, value in list(focus_counts.items())[:8]}
    dominant_actor_id, dominant_actor_count = max(relation['actorFocusCounts'].items(), key=lambda item: int(item[1] or 0))
    relation['dominantActorId'] = str(dominant_actor_id)
    relation['dominantActorName'] = str(source_actor_name or '') if str(source_actor_id or '') == str(dominant_actor_id) else str(relation.get('dominantActorName') or '')
    relation['dominantActorCount'] = int(dominant_actor_count or 0)
    frame['relationMemory'] = relation
    if signal == 'friendly' and str(frame.get('relationRole') or '') in {'neutral', 'uncertain'}:
        frame['relationRole'] = 'mixed'
    elif signal == 'hostile' and str(frame.get('relationRole') or '') in {'ally', 'neutral', 'uncertain'}:
        frame['relationRole'] = 'mixed' if str(frame.get('relationRole') or '') == 'ally' else 'antagonist'
    target['npcFrame'] = frame
    investigation_profile = frame.get('investigationProfile') if isinstance(frame.get('investigationProfile'), dict) else {}
    group_profile = frame.get('groupProfile') if isinstance(frame.get('groupProfile'), dict) else {}
    promotion_reason = 'repeat_presence'
    if int(relation.get('dominantActorCount') or 0) >= 2:
        promotion_reason = 'player_attachment'
    if signal == 'inquiry' and bool(investigation_profile.get('active')):
        promotion_reason = 'investigation_dependency'
    elif signal == 'hostile' and bool(group_profile.get('active')):
        promotion_reason = 'combat_escalation'
    elif bool(group_profile.get('active')) and str(group_profile.get('primaryUse') or '') == 'survival' and signal in {'friendly', 'neutral', 'inquiry'}:
        promotion_reason = 'survival_dependency'
    promotion = maybe_promote_npc(state, npc_id=npc_id, reason=promotion_reason, source_actor_id=source_actor_id, source_actor_name=source_actor_name)
    beat_frame = maybe_emit_npc_beat(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    investigation_frame = maybe_emit_npc_investigation(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    group_frame = maybe_emit_npc_group_frame(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    front_frame = maybe_emit_npc_front_beat(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    propagation_frame = maybe_emit_npc_relation_propagation(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    rumor_frame = maybe_emit_npc_rumor(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    investigation_scene_frame = maybe_emit_npc_investigation_scene(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    front_conflict_frame = maybe_emit_npc_front_conflict(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    coalition_frame = maybe_emit_npc_coalition(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    coalition_rupture_frame = maybe_emit_npc_coalition_rupture(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    witness_contradiction_frame = maybe_emit_npc_witness_contradiction(state, signal=signal)
    credibility_frame = maybe_emit_npc_credibility(state, signal=signal)
    rumor_contamination_frame = maybe_emit_npc_rumor_contamination(state, npc_id=npc_id, source_actor_id=source_actor_id, source_actor_name=source_actor_name, text=text, signal=signal, reason=reason)
    dynamic_credibility_frame = maybe_emit_npc_dynamic_credibility(state, signal=signal)
    return {'revisitFrame': revisit_frame, 'promotion': promotion, 'beatFrame': beat_frame, 'investigationFrame': investigation_frame, 'groupFrame': group_frame, 'frontFrame': front_frame, 'propagationFrame': propagation_frame, 'rumorFrame': rumor_frame, 'investigationSceneFrame': investigation_scene_frame, 'frontConflictFrame': front_conflict_frame, 'coalitionFrame': coalition_frame, 'coalitionRuptureFrame': coalition_rupture_frame, 'witnessContradictionFrame': witness_contradiction_frame, 'credibilityFrame': credibility_frame, 'rumorContaminationFrame': rumor_contamination_frame, 'dynamicCredibilityFrame': dynamic_credibility_frame, 'signal': signal}


def npc_runtime_bundle(state: dict[str, Any]) -> dict[str, Any]:
    ensure_npc_runtime_state(state)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    rows: list[dict[str, Any]] = []
    for actor in actors.get('npcs') or []:
        if not isinstance(actor, dict):
            continue
        frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        relation = frame.get('relationMemory') if isinstance(frame.get('relationMemory'), dict) else {}
        group_profile = frame.get('groupProfile') if isinstance(frame.get('groupProfile'), dict) else {}
        investigation_profile = frame.get('investigationProfile') if isinstance(frame.get('investigationProfile'), dict) else {}
        rows.append({
            'actorId': str(actor.get('id') or ''),
            'name': str(actor.get('name') or ''),
            'simulationTier': str(frame.get('simulationTier') or ''),
            'relationRole': str(frame.get('relationRole') or ''),
            'templateId': str(frame.get('templateId') or ''),
            'interactionCount': int(relation.get('interactionCount') or 0),
            'trustLabel': str(relation.get('trustLabel') or ''),
            'dominantActorName': str(relation.get('dominantActorName') or ''),
            'investigationActive': bool(investigation_profile.get('active')),
            'groupActive': bool(group_profile.get('active')),
            'groupSizeBand': str(group_profile.get('sizeBand') or ''),
            'frontActive': bool((frame.get('frontProfile') or {}).get('active')) if isinstance(frame.get('frontProfile'), dict) else False,
            'coalitionActive': bool((frame.get('coalitionProfile') or {}).get('active')) if isinstance(frame.get('coalitionProfile'), dict) else False,
            'rumorScope': str((frame.get('rumorProfile') or {}).get('defaultScope') or '') if isinstance(frame.get('rumorProfile'), dict) else '',
            'credibilityBand': str((frame.get('credibilityProfile') or {}).get('baseCredibility') or '') if isinstance(frame.get('credibilityProfile'), dict) else '',
            'linkedNpcCount': len(list(((frame.get('relationWeb') or {}).get('linkedNpcIds') or []))) if isinstance(frame.get('relationWeb'), dict) else 0,
        })
    return {
        'version': NPC_RUNTIME_VERSION,
        'templateCount': len(state.get('npcTemplates') or []),
        'npcCount': len(rows),
        'lastNpcRevisitFrame': deepcopy(state.get('lastNpcRevisitFrame') or {}),
        'lastNpcBeatFrame': deepcopy(state.get('lastNpcBeatFrame') or {}),
        'lastNpcInvestigationFrame': deepcopy(state.get('lastNpcInvestigationFrame') or {}),
        'lastNpcGroupFrame': deepcopy(state.get('lastNpcGroupFrame') or {}),
        'lastNpcFactionBeatFrame': deepcopy(state.get('lastNpcFactionBeatFrame') or {}),
        'lastNpcRelationPropagationFrame': deepcopy(state.get('lastNpcRelationPropagationFrame') or {}),
        'lastNpcInvestigationSceneFrame': deepcopy(state.get('lastNpcInvestigationSceneFrame') or {}),
        'lastNpcFrontConflictFrame': deepcopy(state.get('lastNpcFrontConflictFrame') or {}),
        'lastNpcWitnessContradictionFrame': deepcopy(state.get('lastNpcWitnessContradictionFrame') or {}),
        'lastNpcCoalitionFrame': deepcopy(state.get('lastNpcCoalitionFrame') or {}),
        'lastNpcRumorFrame': deepcopy(state.get('lastNpcRumorFrame') or {}),
        'lastNpcCredibilityFrame': deepcopy(state.get('lastNpcCredibilityFrame') or {}),
        'lastNpcCoalitionRuptureFrame': deepcopy(state.get('lastNpcCoalitionRuptureFrame') or {}),
        'lastNpcRumorContaminationFrame': deepcopy(state.get('lastNpcRumorContaminationFrame') or {}),
        'lastNpcDynamicCredibilityFrame': deepcopy(state.get('lastNpcDynamicCredibilityFrame') or {}),
        'npcPromotionLog': deepcopy(state.get('npcPromotionLog') or []),
        'npcs': rows,
    }
