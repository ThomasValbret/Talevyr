from __future__ import annotations

from copy import deepcopy
from typing import Any

from branch_demo.content import PackRecord
from branch_demo.rules_profiles import canonical_rules_profile
from branch_demo.rule_systems import actor_action_modifier, build_check_proposal, rule_system_contract

_CANONICAL_RUNTIME_FIELDS = [
    'initiative',
    'budgets',
    'tracks',
    'statuses',
    'modifiers',
    'availableActions',
    'declaredEffects',
]

_EFFECT_SCHEMA = [
    {
        'kind': 'modify_budget',
        'label': 'Modify budget',
        'fields': ['budget', 'delta', 'duration'],
        'description': 'Changes action, reaction, or movement budgets without changing the core runtime shape.',
    },
    {
        'kind': 'modify_track',
        'label': 'Modify track',
        'fields': ['trackId', 'delta', 'floor', 'ceiling'],
        'description': 'Adjusts a canonical resource or pressure track such as health, sanity, hunger, or supply.',
    },
    {
        'kind': 'apply_status',
        'label': 'Apply status',
        'fields': ['statusId', 'label', 'duration'],
        'description': 'Adds a bounded status token the runtime can reason about without ruleset-specific Python branches.',
    },
    {
        'kind': 'clear_status',
        'label': 'Clear status',
        'fields': ['statusId'],
        'description': 'Removes a previously applied canonical status.',
    },
    {
        'kind': 'grant_action',
        'label': 'Grant action',
        'fields': ['actionId', 'label'],
        'description': 'Unlocks a canonical action tag such as dash, cast_power, feed, or inspect occult trace.',
    },
    {
        'kind': 'revoke_action',
        'label': 'Revoke action',
        'fields': ['actionId'],
        'description': 'Temporarily blocks an action tag without changing the actor sheet.',
    },
    {
        'kind': 'modify_roll',
        'label': 'Modify roll',
        'fields': ['scope', 'bonus', 'advantageStyle'],
        'description': 'Applies a bounded modifier to initiative or a tagged action family.',
    },
    {
        'kind': 'deal_harm',
        'label': 'Deal harm',
        'fields': ['amount', 'damageType'],
        'description': 'Expresses direct harm in canonical runtime terms rather than ruleset-specific branches.',
    },
    {
        'kind': 'heal_harm',
        'label': 'Heal harm',
        'fields': ['amount'],
        'description': 'Restores harm on the canonical health track.',
    },
]

_DEFAULT_MOVEMENT = {
    'd20': 6,
    'd100': 4,
    'd10_pool': 5,
    'd6': 5,
    '2d6': 5,
}

_DEFAULT_ACTION_TAGS = {
    'base': ['move', 'assist', 'interact', 'observe', 'recover'],
    'party': ['attack', 'defend', 'maneuver', 'protect'],
    'investigation': ['search', 'study', 'stabilize'],
    'social': ['parley', 'command', 'mislead'],
    'occult': ['cast_power'],
    'predator': ['feed'],
    'survival': ['forage'],
}

_RESOURCE_ALIAS_TO_MODULE = {
    'health': 'wounds_module',
    'sanity': 'mental_stability_module',
    'willpower': 'resolve_module',
    'luck': 'luck_module',
    'survival': 'survival_module',
    'hunger': 'hunger_module',
    'humanity': 'humanity_module',
}

_RESOURCE_ALIAS_TO_CANONICAL = {
    'health': 'health',
    'sanity': 'stress',
    'willpower': 'resolve',
    'luck': 'luck',
    'survival': 'supply',
    'hunger': 'hunger',
    'humanity': 'humanity',
}

_ACTION_RULES = {
    'freeform': {'label': 'Freeform action', 'costs': {'actions': 1}, 'targetPolicy': 'optional', 'requiresText': True},
    'move': {'label': 'Move', 'costs': {'movement': 1}, 'targetPolicy': 'none'},
    'assist': {'label': 'Assist', 'costs': {'actions': 1}, 'targetPolicy': 'other_actor'},
    'interact': {'label': 'Interact', 'costs': {'actions': 1}, 'targetPolicy': 'optional'},
    'observe': {'label': 'Observe', 'costs': {'actions': 1}, 'targetPolicy': 'none'},
    'recover': {'label': 'Recover', 'costs': {'actions': 1}, 'targetPolicy': 'self_or_none'},
    'attack': {'label': 'Attack', 'costs': {'actions': 1, 'movement': 1}, 'targetPolicy': 'other_actor'},
    'defend': {'label': 'Defend', 'costs': {'actions': 1}, 'targetPolicy': 'self_or_other'},
    'maneuver': {'label': 'Maneuver', 'costs': {'actions': 1, 'movement': 1}, 'targetPolicy': 'other_actor'},
    'protect': {'label': 'Protect', 'costs': {'actions': 1}, 'targetPolicy': 'other_actor'},
    'search': {'label': 'Search', 'costs': {'actions': 1}, 'targetPolicy': 'optional'},
    'sneak': {'label': 'Sneak', 'costs': {'actions': 1, 'movement': 1}, 'targetPolicy': 'optional'},
    'study': {'label': 'Study', 'costs': {'actions': 1}, 'targetPolicy': 'optional'},
    'stabilize': {'label': 'Stabilize', 'costs': {'actions': 1}, 'targetPolicy': 'self_or_other'},
    'parley': {'label': 'Parley', 'costs': {'actions': 1}, 'targetPolicy': 'other_actor'},
    'command': {'label': 'Command', 'costs': {'actions': 1}, 'targetPolicy': 'other_actor'},
    'mislead': {'label': 'Mislead', 'costs': {'actions': 1}, 'targetPolicy': 'other_actor'},
    'use_technique': {'label': 'Utiliser une technique', 'costs': {'actions': 1}, 'targetPolicy': 'optional'},
    'cast_power': {'label': 'Use power', 'costs': {'actions': 1}, 'targetPolicy': 'any_actor_or_scene'},
    'feed': {'label': 'Feed', 'costs': {'actions': 1}, 'targetPolicy': 'other_actor'},
    'forage': {'label': 'Forage', 'costs': {'actions': 1}, 'targetPolicy': 'none'},
    'resist': {'label': 'Resist', 'costs': {'reactions': 1}, 'targetPolicy': 'none'},
}

_ACTION_STATUS_BLOCKS = {
    'incapacitated': {'all': 'This actor is incapacitated and cannot act.'},
    'stunned': {'all': 'This actor is stunned and cannot act right now.'},
    'immobilized': {
        'move': 'This actor is immobilized and cannot spend movement on a move action.',
        'maneuver': 'This actor is immobilized and cannot maneuver right now.',
    },
    'silenced': {
        'parley': 'This actor cannot speak clearly enough to parley.',
        'command': 'This actor cannot speak clearly enough to command.',
        'mislead': 'This actor cannot speak clearly enough to mislead.',
    },
}

_TARGET_POLICY_LABELS = {
    'none': 'No target',
    'optional': 'Optional target',
    'other_actor': 'Another actor',
    'self_or_none': 'Self or none',
    'self_or_other': 'Self or another actor',
    'any_actor_or_scene': 'Any actor or scene',
}


def _rules_profile(ruleset_pack: PackRecord, actor: dict[str, Any] | None = None) -> dict[str, Any]:
    actor = actor if isinstance(actor, dict) else {}
    profile = deepcopy(actor.get('rulesProfile') or {}) if isinstance(actor.get('rulesProfile'), dict) else {}
    if profile:
        return profile
    return canonical_rules_profile(ruleset_pack)


def _resource_rows(actor: dict[str, Any]) -> list[dict[str, Any]]:
    return [deepcopy(row) for row in (actor.get('resources') or []) if isinstance(row, dict)]


def _optional_modules_for_profile(rules_profile: dict[str, Any]) -> list[str]:
    modules: list[str] = []
    for row in (rules_profile.get('resourceTracks') or []):
        if not isinstance(row, dict):
            continue
        module = _RESOURCE_ALIAS_TO_MODULE.get(str(row.get('id') or '').strip())
        if module and module not in modules:
            modules.append(module)
    family = str(rules_profile.get('family') or 'd20')
    if family == 'd20' and 'survival_module' not in modules:
        modules.append('survival_module')
    return modules


def canonical_runtime_kernel(ruleset_pack: PackRecord, *, actor_profile: dict[str, Any] | None = None) -> dict[str, Any]:
    rules_profile = deepcopy(actor_profile or canonical_rules_profile(ruleset_pack))
    family = str(rules_profile.get('family') or 'd20')
    rule_contract = rule_system_contract(ruleset_pack.id, ruleset_pack.game)
    return {
        'version': 'runtime_kernel_v1',
        'rulesProfileId': str(rules_profile.get('id') or ''),
        'rulesProfileLabel': str(rules_profile.get('label') or ''),
        'family': family,
        'ruleSystemContract': deepcopy(rule_contract),
        'playRegime': str(rule_contract.get('mode') or 'custom'),
        'resolutionModel': str(rules_profile.get('resolutionModel') or ''),
        'initiativeFormula': str(rules_profile.get('initiativeFormula') or '1d20+0'),
        'primaryDie': str(rules_profile.get('primaryDie') or ''),
        'supportDice': [str(item) for item in (rules_profile.get('supportDice') or []) if str(item)],
        'canonicalRuntimeFields': list(_CANONICAL_RUNTIME_FIELDS),
        'defaultBudgets': {
            'actions': 1,
            'reactions': 1,
            'movement': int(_DEFAULT_MOVEMENT.get(family, 5)),
        },
        'resourceAliasMap': deepcopy(_RESOURCE_ALIAS_TO_CANONICAL),
        'optionalRulesModules': _optional_modules_for_profile(rules_profile),
        'effectSchema': deepcopy(_EFFECT_SCHEMA),
        'compilerNote': 'Rulesets may stay rich, but the live runtime only consumes a canonical projection compiled from sheets, resources, statuses, and declared effects.',
    }


def _find_attribute_value(sheet: dict[str, Any], *names: str) -> int:
    wanted = {name.lower() for name in names if str(name).strip()}
    for row in (sheet.get('attributes') or []):
        if not isinstance(row, dict):
            continue
        if str(row.get('name') or '').lower() in wanted:
            try:
                return int(row.get('value') or 0)
            except Exception:
                return 0
    return 0


def _base_movement_budget(rules_profile: dict[str, Any], actor: dict[str, Any]) -> int:
    family = str(rules_profile.get('family') or 'd20')
    base = int(_DEFAULT_MOVEMENT.get(family, 5))
    derived = actor.get('derivedStats') if isinstance(actor.get('derivedStats'), dict) else {}
    if 'speed' in derived:
        try:
            return max(0, int(derived.get('speed') or base))
        except Exception:
            return base
    sheet = actor.get('rulesSheet') if isinstance(actor.get('rulesSheet'), dict) else {}
    if family == 'd20':
        dexterity = _find_attribute_value(sheet, 'Dexterity')
        return max(0, base + (1 if dexterity >= 14 else 0) + (1 if dexterity >= 18 else 0))
    if family == 'd10_pool':
        dexterity = _find_attribute_value(sheet, 'Dexterity', 'Wits')
        return max(0, base + (1 if dexterity >= 4 else 0))
    if family == 'd100':
        dexterity = _find_attribute_value(sheet, 'Dexterity')
        return max(0, base + (1 if dexterity >= 70 else 0))
    return base


def _base_action_tags(rules_profile: dict[str, Any], actor: dict[str, Any]) -> list[str]:
    contract = rule_system_contract(str(rules_profile.get('id') or ''))
    if bool(contract.get('referenceSystem')):
        if bool(contract.get('actionCatalog')):
            actions = contract.get('actions') if isinstance(contract.get('actions'), dict) else {}
            # Structured play exposes the sheet-level action vocabulary, while
            # freeform remains an escape hatch for exceptional declarations.
            return sorted({str(key) for key in actions if str(key)})
        # Freeform reference play must not accidentally turn the inferred sheet
        # skills into a mandatory menu. Resist remains available for explicit
        # reaction windows; everything else is expressed as freeform intent.
        return ['freeform', 'resist']
    tags = list(_DEFAULT_ACTION_TAGS['base'])
    sheet = actor.get('rulesSheet') if isinstance(actor.get('rulesSheet'), dict) else {}
    skills = [row for row in (sheet.get('skills') or []) if isinstance(row, dict)]
    # Canonical IDs, never the translated display label, own capabilities.
    ids = {str(row.get('id') or '') for row in skills}
    if ids:
        from branch_demo.character_rules import ACTIONS
        tags.extend(action for action, skill in ACTIONS.items()
                    if skill in ids and action not in {'cast_power','use_technique'})
    skill_names = set() if ids else {str(row.get('name') or '').lower() for row in skills}
    if {'athletics', 'melee', 'marksmanship', 'brawl', 'firearms', 'attack', 'strike'} & skill_names:
        tags.extend(_DEFAULT_ACTION_TAGS['party'])
    if {'library use', 'spot hidden', 'search', 'study', 'awareness', 'insight'} & skill_names:
        tags.extend(_DEFAULT_ACTION_TAGS['investigation'])
    if {'persuasion', 'persuade', 'subterfuge', 'etiquette', 'streetwise', 'parley', 'fast talk'} & skill_names:
        tags.extend(_DEFAULT_ACTION_TAGS['social'])
    powers = [row for row in (sheet.get('powers') or []) if isinstance(row, dict)]
    if any(row.get('kind') == 'magic' for row in powers) or (powers and not ids):
        tags.extend(_DEFAULT_ACTION_TAGS['occult'])
    if any(row.get('kind') == 'technique' for row in powers):
        tags.append('use_technique')
    track_ids = {str(row.get('id') or '') for row in _resource_rows(actor)}
    if 'hunger' in track_ids:
        tags.extend(_DEFAULT_ACTION_TAGS['predator'])
    if 'survival' in track_ids:
        tags.extend(_DEFAULT_ACTION_TAGS['survival'])
    equipment = [row for row in (actor.get('equipment') or []) if isinstance(row, dict)]
    if any(str(row.get('category') or '').lower() in {'weapon', 'sidearm'} for row in equipment):
        tags.append('attack')
    return sorted({tag for tag in tags if tag})


def normalize_runtime_effects(rows: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        kind = str(row.get('kind') or '').strip()
        if kind not in {item['kind'] for item in _EFFECT_SCHEMA}:
            continue
        payload = {'kind': kind}
        for key in ('budget', 'delta', 'duration', 'trackId', 'floor', 'ceiling', 'statusId', 'label', 'actionId', 'scope', 'bonus', 'advantageStyle', 'amount', 'damageType', 'source'):
            if key in row and row.get(key) not in (None, ''):
                payload[key] = deepcopy(row.get(key))
        normalized.append(payload)
    return normalized


def _declared_runtime_effects(actor: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for key in ('runtimeEffects', 'effects'):
        if isinstance(actor.get(key), list):
            rows.extend([row for row in actor.get(key) if isinstance(row, dict)])
    sheet = actor.get('rulesSheet') if isinstance(actor.get('rulesSheet'), dict) else {}
    for bucket_name in ('perks', 'powers'):
        for row in (sheet.get(bucket_name) or []):
            if isinstance(row, dict) and isinstance(row.get('runtimeEffects'), list):
                rows.extend([item for item in row.get('runtimeEffects') or [] if isinstance(item, dict)])
    return normalize_runtime_effects(rows)


def _canonical_tracks(actor: dict[str, Any]) -> dict[str, dict[str, Any]]:
    tracks: dict[str, dict[str, Any]] = {}
    for row in _resource_rows(actor):
        track_id = str(row.get('id') or '').strip()
        if not track_id:
            continue
        canonical = _RESOURCE_ALIAS_TO_CANONICAL.get(track_id, track_id)
        try:
            current = int(row.get('current') or 0)
        except Exception:
            current = 0
        try:
            maximum = int(row.get('max') or current)
        except Exception:
            maximum = current
        tracks[canonical] = {
            'id': canonical,
            'sourceId': track_id,
            'label': str(row.get('label') or track_id.title()),
            'kind': str(row.get('kind') or 'track'),
            'current': current,
            'max': maximum,
        }
    if 'health' not in tracks:
        harm = int(actor.get('harm') or 0)
        maximum = max(1, int(actor.get('maxHarm') or 1))
        tracks['health'] = {
            'id': 'health',
            'sourceId': 'harm',
            'label': 'Health',
            'kind': 'harm_track',
            'current': max(0, maximum - harm),
            'max': maximum,
        }
    return tracks


def apply_canonical_effects(runtime_state: dict[str, Any], effects: list[dict[str, Any]] | None) -> dict[str, Any]:
    state = deepcopy(runtime_state)
    budgets = state.get('budgets') if isinstance(state.get('budgets'), dict) else {}
    tracks = state.get('tracks') if isinstance(state.get('tracks'), dict) else {}
    statuses = set(str(item) for item in (state.get('statuses') or []) if str(item))
    actions = set(str(item) for item in (state.get('availableActions') or []) if str(item))
    roll_mods = state.get('modifiers') if isinstance(state.get('modifiers'), dict) else {}
    audit: list[dict[str, Any]] = []
    for row in normalize_runtime_effects(effects):
        kind = str(row.get('kind') or '')
        if kind == 'modify_budget':
            budget = str(row.get('budget') or '').strip()
            if budget in budgets:
                budgets[budget] = max(0, int(budgets.get(budget) or 0) + int(row.get('delta') or 0))
                audit.append({'kind': kind, 'budget': budget, 'delta': int(row.get('delta') or 0)})
        elif kind == 'modify_track':
            track_id = str(row.get('trackId') or '').strip()
            if track_id and track_id in tracks:
                current = int(tracks[track_id].get('current') or 0) + int(row.get('delta') or 0)
                floor = int(row.get('floor') or 0)
                ceiling = int(row.get('ceiling') or tracks[track_id].get('max') or current)
                tracks[track_id]['current'] = max(floor, min(ceiling, current))
                audit.append({'kind': kind, 'trackId': track_id, 'delta': int(row.get('delta') or 0)})
        elif kind == 'deal_harm':
            if 'health' in tracks:
                tracks['health']['current'] = max(0, int(tracks['health'].get('current') or 0) - int(row.get('amount') or 0))
                audit.append({'kind': kind, 'amount': int(row.get('amount') or 0)})
        elif kind == 'heal_harm':
            if 'health' in tracks:
                ceiling = int(tracks['health'].get('max') or tracks['health'].get('current') or 0)
                tracks['health']['current'] = min(ceiling, int(tracks['health'].get('current') or 0) + int(row.get('amount') or 0))
                audit.append({'kind': kind, 'amount': int(row.get('amount') or 0)})
        elif kind == 'apply_status':
            status_id = str(row.get('statusId') or '').strip()
            if status_id:
                statuses.add(status_id)
                audit.append({'kind': kind, 'statusId': status_id})
        elif kind == 'clear_status':
            status_id = str(row.get('statusId') or '').strip()
            if status_id:
                statuses.discard(status_id)
                audit.append({'kind': kind, 'statusId': status_id})
        elif kind == 'grant_action':
            action_id = str(row.get('actionId') or '').strip()
            if action_id:
                actions.add(action_id)
                audit.append({'kind': kind, 'actionId': action_id})
        elif kind == 'revoke_action':
            action_id = str(row.get('actionId') or '').strip()
            if action_id:
                actions.discard(action_id)
                audit.append({'kind': kind, 'actionId': action_id})
        elif kind == 'modify_roll':
            scope = str(row.get('scope') or 'all').strip() or 'all'
            bucket = roll_mods.get(scope) if isinstance(roll_mods.get(scope), dict) else {'bonus': 0}
            bucket['bonus'] = int(bucket.get('bonus') or 0) + int(row.get('bonus') or 0)
            if row.get('advantageStyle') not in (None, ''):
                bucket['advantageStyle'] = str(row.get('advantageStyle') or '')
            roll_mods[scope] = bucket
            audit.append({'kind': kind, 'scope': scope, 'bonus': int(row.get('bonus') or 0)})
    state['budgets'] = budgets
    state['tracks'] = tracks
    state['statuses'] = sorted(statuses)
    state['availableActions'] = sorted(actions)
    state['modifiers'] = roll_mods
    state['effectAudit'] = audit
    return state


def compile_actor_runtime_state(*, actor: dict[str, Any], ruleset_pack: PackRecord, scene: dict[str, Any] | None = None) -> dict[str, Any]:
    scene = scene if isinstance(scene, dict) else {}
    rules_profile = _rules_profile(ruleset_pack, actor)
    kernel = canonical_runtime_kernel(ruleset_pack, actor_profile=rules_profile)
    declared_effects = _declared_runtime_effects(actor)
    available_actions = _base_action_tags(rules_profile, actor)
    rule_action_hints: dict[str, dict[str, Any]] = {}
    rule_contract = kernel.get('ruleSystemContract') if isinstance(kernel.get('ruleSystemContract'), dict) else {}
    if bool(rule_contract.get('referenceSystem')):
        for action_id in available_actions:
            grounded = actor_action_modifier(actor, ruleset_pack.id, action_id, ruleset_pack.game)
            proposal = build_check_proposal(ruleset_pack.id, action_id=action_id, actor_modifier=int(grounded.get('modifier') or 0), game=ruleset_pack.game)
            rule_action_hints[action_id] = {
                'actionId': action_id,
                'stat': str(proposal.get('stat') or ''),
                'skill': str(proposal.get('skill') or ''),
                'baseModifier': int(proposal.get('baseModifier') or 0),
                'modifierSource': str(grounded.get('source') or ''),
                'formula': str(proposal.get('formula') or ''),
                'difficulty': str(proposal.get('difficulty') or ''),
                'rollPolicy': deepcopy(proposal.get('rollPolicy')),
                'semanticOutcome': bool(proposal.get('semanticOutcome')),
            }
    base_state = {
        'actorId': str(actor.get('id') or ''),
        'name': str(actor.get('name') or ''),
        'kind': str(actor.get('type') or ''),
        'actorCategory': str(actor.get('actorCategory') or ''),
        'rulesProfileId': str(rules_profile.get('id') or ''),
        'ruleSystemContract': deepcopy(kernel.get('ruleSystemContract') or {}),
        'playRegime': str(kernel.get('playRegime') or 'custom'),
        'initiative': {
            'formula': str(kernel.get('initiativeFormula') or '1d20+0'),
            'bonus': int(actor.get('initiativeBonus') or 0),
        },
        'budgets': {
            'actions': int((kernel.get('defaultBudgets') or {}).get('actions') or 1),
            'reactions': int((kernel.get('defaultBudgets') or {}).get('reactions') or 1),
            'movement': _base_movement_budget(rules_profile, actor),
        },
        'tracks': _canonical_tracks(actor),
        'statuses': sorted({str(item) for item in (actor.get('conditions') or []) if str(item)} | {f"wound:{str(item.get('label') or item.get('slot') or '').strip()}" for item in (actor.get('wounds') or []) if isinstance(item, dict) and str(item.get('label') or item.get('slot') or '').strip()}),
        'modifiers': {'initiative': {'bonus': int(actor.get('initiativeBonus') or 0)}},
        'availableActions': available_actions,
        'ruleActionHints': rule_action_hints,
        'declaredEffects': declared_effects,
        'sceneLink': {
            'round': int(scene.get('round') or 1),
            'turnCursor': int(scene.get('turnCursor') or 0),
            'objective': str(scene.get('objective') or ''),
        },
        'resourceModules': list(kernel.get('optionalRulesModules') or []),
    }
    return apply_canonical_effects(base_state, declared_effects)




def _copy_runtime_row_for_turn_state(row: dict[str, Any]) -> dict[str, Any]:
    budgets = deepcopy(row.get('budgets') or {}) if isinstance(row.get('budgets'), dict) else {}
    tracks = deepcopy(row.get('tracks') or {}) if isinstance(row.get('tracks'), dict) else {}
    statuses = list(row.get('statuses') or []) if isinstance(row.get('statuses'), list) else []
    actions = list(row.get('availableActions') or []) if isinstance(row.get('availableActions'), list) else []
    modifiers = deepcopy(row.get('modifiers') or {}) if isinstance(row.get('modifiers'), dict) else {}
    return {
        'actorId': str(row.get('actorId') or ''),
        'name': str(row.get('name') or ''),
        'kind': str(row.get('kind') or ''),
        'actorCategory': str(row.get('actorCategory') or ''),
        'rulesProfileId': str(row.get('rulesProfileId') or ''),
        'ruleSystemContract': deepcopy(row.get('ruleSystemContract') or {}),
        'playRegime': str(row.get('playRegime') or 'custom'),
        'ruleActionHints': deepcopy(row.get('ruleActionHints') or {}),
        'initiative': deepcopy(row.get('initiative') or {}),
        'baseBudgets': deepcopy(budgets),
        'currentBudgets': deepcopy(budgets),
        'tracks': tracks,
        'statuses': statuses,
        'modifiers': modifiers,
        'availableActions': actions,
        'declaredEffects': deepcopy(row.get('declaredEffects') or []),
        'phaseHints': {'isActive': False, 'canAct': False, 'canReact': False},
        'lastActionRound': None,
        'lastReactionRound': None,
        'lastBudgetSpend': [],
        'lastRuntimeEffects': [],
    }


def _turn_order_ids(scene: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for row in (scene.get('turnOrder') or []):
        if not isinstance(row, dict):
            continue
        actor_id = str(row.get('actorId') or '').strip()
        if actor_id:
            ids.append(actor_id)
    return ids


def _active_actor_id_from_scene(scene: dict[str, Any]) -> str:
    order_ids = _turn_order_ids(scene)
    if not order_ids:
        return ''
    cursor = int(scene.get('turnCursor') or 0) % len(order_ids)
    return order_ids[cursor]


def _normalized_action_rule(action_id: str, contract: dict[str, Any] | None = None) -> dict[str, Any]:
    action_id = str(action_id or 'freeform').strip() or 'freeform'
    rule = deepcopy(_ACTION_RULES.get(action_id) or _ACTION_RULES['freeform'])
    contract = contract if isinstance(contract, dict) else {}
    actions = contract.get('actions') if isinstance(contract.get('actions'), dict) else {}
    declared = actions.get(action_id) if isinstance(actions.get(action_id), dict) else {}
    if bool(contract.get('referenceSystem')) and declared:
        for key in ('label', 'costs', 'targetPolicy', 'requiresText'):
            if key in declared:
                rule[key] = deepcopy(declared.get(key))
    rule['id'] = action_id
    rule.setdefault('label', action_id.replace('_', ' ').title())
    rule.setdefault('costs', {'actions': 1})
    rule.setdefault('targetPolicy', 'optional')
    rule.setdefault('requiresText', action_id == 'freeform')
    return rule


def _actor_rule_contract(turn_state: dict[str, Any], actor_id: str) -> dict[str, Any]:
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    actor = actors.get(actor_id) if isinstance(actors.get(actor_id), dict) else {}
    return deepcopy(actor.get('ruleSystemContract') or {}) if isinstance(actor.get('ruleSystemContract'), dict) else {}


def _allowed_target_ids(turn_state: dict[str, Any], *, actor_id: str, action_id: str) -> list[str]:
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    rule = _normalized_action_rule(action_id, _actor_rule_contract(turn_state, actor_id))
    policy = str(rule.get('targetPolicy') or 'optional')
    ids = [candidate_id for candidate_id, row in actors.items() if isinstance(row, dict)]
    if policy == 'other_actor':
        return [candidate_id for candidate_id in ids if candidate_id != actor_id]
    if policy == 'self_or_none':
        return [actor_id] if actor_id in ids else []
    if policy == 'self_or_other':
        return list(ids)
    if policy == 'any_actor_or_scene':
        return list(ids)
    return []


def evaluate_action_legality(turn_state: dict[str, Any], *, actor_id: str, action_id: str, target_actor_id: str = '', text: str = '', validate_target_presence: bool = True, validate_text_presence: bool = True, validate_phase: bool = True) -> dict[str, Any]:
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    actor = actors.get(actor_id) if isinstance(actors.get(actor_id), dict) else None
    rule = _normalized_action_rule(action_id, _actor_rule_contract(turn_state, actor_id))
    policy = str(rule.get('targetPolicy') or 'optional')
    reasons: list[str] = []
    if actor is None:
        reasons.append('Unknown actor.')
        return {
            'actionId': rule['id'],
            'label': rule['label'],
            'legal': False,
            'reasons': reasons,
            'costs': deepcopy(rule.get('costs') or {}),
            'targetPolicy': policy,
            'targetPolicyLabel': _TARGET_POLICY_LABELS.get(policy, policy.replace('_', ' ')),
            'allowedTargetIds': [],
            'requiresTarget': policy == 'other_actor',
            'requiresText': bool(rule.get('requiresText')),
            'checkHint': {},
        }
    available = {str(item) for item in (actor.get('availableActions') or []) if str(item)}
    if rule['id'] != 'freeform' and rule['id'] not in available:
        reasons.append('This action is not currently available to the actor.')
    statuses = {str(item) for item in (actor.get('statuses') or []) if str(item)}
    for status_id in statuses:
        block_map = _ACTION_STATUS_BLOCKS.get(status_id) or {}
        if 'all' in block_map:
            reasons.append(str(block_map['all']))
        elif rule['id'] in block_map:
            reasons.append(str(block_map[rule['id']]))
    phase_hints = actor.get('phaseHints') if isinstance(actor.get('phaseHints'), dict) else {}
    if validate_phase:
        if rule['id'] == 'resist':
            if not bool(phase_hints.get('canReact')):
                reasons.append('This actor cannot react right now.')
        else:
            if not bool(phase_hints.get('canAct')):
                reasons.append('This actor cannot act right now.')
    budgets = actor.get('currentBudgets') if isinstance(actor.get('currentBudgets'), dict) else {}
    for budget_name, amount in (rule.get('costs') or {}).items():
        try:
            needed = max(0, int(amount or 0))
        except Exception:
            needed = 0
        if needed and int(budgets.get(budget_name) or 0) < needed:
            reasons.append(f'Not enough {budget_name} budget remaining.')
    allowed_targets = _allowed_target_ids(turn_state, actor_id=actor_id, action_id=rule['id'])
    requires_target = policy == 'other_actor'
    if target_actor_id:
        if target_actor_id not in allowed_targets:
            reasons.append('Target is not legal for this action.')
    elif requires_target and validate_target_presence:
        reasons.append('A target actor is required for this action.')
    if bool(rule.get('requiresText')) and validate_text_presence and not str(text or '').strip():
        reasons.append('Describe the action in text or use a more specific action tag.')
    return {
        'actionId': rule['id'],
        'label': rule['label'],
        'legal': not reasons,
        'reasons': reasons,
        'costs': deepcopy(rule.get('costs') or {}),
        'targetPolicy': policy,
        'targetPolicyLabel': _TARGET_POLICY_LABELS.get(policy, policy.replace('_', ' ')),
        'allowedTargetIds': allowed_targets,
        'requiresTarget': requires_target,
        'requiresText': bool(rule.get('requiresText')),
        'checkHint': deepcopy(((actor.get('ruleActionHints') or {}).get(rule['id']) or {})) if isinstance(actor.get('ruleActionHints'), dict) else {},
    }


def actor_action_catalog(turn_state: dict[str, Any], actor_id: str) -> list[dict[str, Any]]:
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    actor = actors.get(actor_id) if isinstance(actors.get(actor_id), dict) else None
    if actor is None:
        return []
    action_ids = sorted({str(item) for item in (actor.get('availableActions') or []) if str(item)} | {'freeform'})
    if bool((actor.get('phaseHints') or {}).get('canReact')):
        action_ids = ['resist', *[item for item in action_ids if item != 'resist']]
    return [evaluate_action_legality(turn_state, actor_id=actor_id, action_id=action_id, validate_target_presence=False, validate_text_presence=False) for action_id in action_ids]


def spend_declared_action_costs(turn_state: dict[str, Any], actor_id: str, *, action_id: str) -> tuple[dict[str, Any], dict[str, bool], dict[str, int]]:
    plan = deepcopy((_normalized_action_rule(action_id, _actor_rule_contract(turn_state, actor_id)).get('costs') or {}))
    results: dict[str, bool] = {}
    updated = deepcopy(turn_state)
    for budget_name, amount in plan.items():
        try:
            needed = max(0, int(amount or 0))
        except Exception:
            needed = 0
        if needed <= 0:
            continue
        updated, ok = spend_actor_budget(updated, actor_id, budget=budget_name, amount=needed)
        results[budget_name] = ok
    return updated, results, {key: int(value or 0) for key, value in plan.items() if int(value or 0) > 0}


def _mark_turn_phase_hints(turn_state: dict[str, Any]) -> dict[str, Any]:
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    active_actor_id = str(turn_state.get('activeActorId') or '')
    phase = str(turn_state.get('phase') or 'awaiting_action')
    reaction = turn_state.get('reactionWindow') if isinstance(turn_state.get('reactionWindow'), dict) else {}
    eligible = {str(item) for item in (reaction.get('eligibleActorIds') or []) if str(item)}
    for actor_id, row in actors.items():
        if not isinstance(row, dict):
            continue
        budgets = row.get('currentBudgets') if isinstance(row.get('currentBudgets'), dict) else {}
        row['phaseHints'] = {
            'isActive': actor_id == active_actor_id,
            'canAct': actor_id == active_actor_id and phase == 'awaiting_action' and int(budgets.get('actions') or 0) > 0,
            'canReact': bool(reaction.get('open')) and actor_id in eligible and int(budgets.get('reactions') or 0) > 0,
        }
    for actor_id, row in actors.items():
        if not isinstance(row, dict):
            continue
        catalog = actor_action_catalog(turn_state, actor_id)
        row['actionCatalog'] = catalog
        row['currentLegalActionIds'] = [str(item.get('actionId') or '') for item in catalog if isinstance(item, dict) and item.get('legal')]
    return turn_state


def bootstrap_runtime_turn_state(projection: dict[str, Any], scene: dict[str, Any] | None = None) -> dict[str, Any]:
    scene = scene if isinstance(scene, dict) else {}
    runtime_rows = projection.get('actors') if isinstance(projection.get('actors'), dict) else {}
    actors = {actor_id: _copy_runtime_row_for_turn_state(row) for actor_id, row in runtime_rows.items() if isinstance(row, dict)}
    active_actor_id = _active_actor_id_from_scene(scene)
    if active_actor_id and active_actor_id in actors:
        active_name = str(actors[active_actor_id].get('name') or '')
    else:
        active_name = ''
    turn_state = {
        'version': 'runtime_turn_state_v1',
        'phase': 'awaiting_action',
        'round': int(scene.get('round') or 1),
        'turnCursor': int(scene.get('turnCursor') or 0),
        'turnOrder': _turn_order_ids(scene),
        'activeActorId': active_actor_id,
        'activeActorName': active_name,
        'actors': actors,
        'reactionWindow': {
            'open': False,
            'trigger': '',
            'sourceActorId': '',
            'eligibleActorIds': [],
            'consumedByActorId': '',
            'reason': '',
            'maxReactions': 1,
        },
        'eventLog': [],
    }
    return _mark_turn_phase_hints(turn_state)


def reconcile_runtime_turn_state(turn_state: dict[str, Any] | None, projection: dict[str, Any], scene: dict[str, Any] | None = None) -> dict[str, Any]:
    scene = scene if isinstance(scene, dict) else {}
    if not isinstance(turn_state, dict) or str(turn_state.get('version') or '') != 'runtime_turn_state_v1':
        return bootstrap_runtime_turn_state(projection, scene)
    runtime_rows = projection.get('actors') if isinstance(projection.get('actors'), dict) else {}
    merged_actors: dict[str, dict[str, Any]] = {}
    for actor_id, row in runtime_rows.items():
        if not isinstance(row, dict):
            continue
        existing = turn_state.get('actors', {}).get(actor_id) if isinstance(turn_state.get('actors'), dict) else {}
        base = _copy_runtime_row_for_turn_state(row)
        if isinstance(existing, dict):
            current_budgets = deepcopy(existing.get('currentBudgets') or base.get('baseBudgets') or {})
            for key, value in (base.get('baseBudgets') or {}).items():
                if key not in current_budgets:
                    current_budgets[key] = value
                else:
                    try:
                        current_budgets[key] = max(0, int(current_budgets.get(key) or 0))
                    except Exception:
                        current_budgets[key] = value
            tracks = deepcopy(base.get('tracks') or {})
            existing_tracks = existing.get('tracks') if isinstance(existing.get('tracks'), dict) else {}
            for track_id, track in tracks.items():
                current = ((existing_tracks.get(track_id) or {}) if isinstance(existing_tracks.get(track_id), dict) else {}).get('current')
                if current is not None:
                    try:
                        track['current'] = max(0, min(int(track.get('max') or current), int(current)))
                    except Exception:
                        pass
            statuses = sorted({str(item) for item in (base.get('statuses') or []) if str(item)} | {str(item) for item in (existing.get('statuses') or []) if str(item)})
            available_actions = sorted({str(item) for item in (base.get('availableActions') or []) if str(item)} | {str(item) for item in (existing.get('availableActions') or []) if str(item)})
            modifiers = deepcopy(base.get('modifiers') or {})
            if isinstance(existing.get('modifiers'), dict):
                for scope, payload in existing.get('modifiers').items():
                    if isinstance(payload, dict):
                        bucket = modifiers.get(scope) if isinstance(modifiers.get(scope), dict) else {}
                        bucket.update(deepcopy(payload))
                        modifiers[scope] = bucket
            base['currentBudgets'] = current_budgets
            base['tracks'] = tracks
            base['statuses'] = statuses
            base['availableActions'] = available_actions
            base['modifiers'] = modifiers
            base['lastActionRound'] = existing.get('lastActionRound')
            base['lastReactionRound'] = existing.get('lastReactionRound')
            base['lastBudgetSpend'] = deepcopy(existing.get('lastBudgetSpend') or [])
            base['lastRuntimeEffects'] = deepcopy(existing.get('lastRuntimeEffects') or [])
        merged_actors[actor_id] = base
    turn_state = deepcopy(turn_state)
    turn_state['actors'] = merged_actors
    turn_state['turnOrder'] = _turn_order_ids(scene)
    turn_state['round'] = int(scene.get('round') or turn_state.get('round') or 1)
    # Cursor zero is a valid value: it means that initiative wrapped to the
    # first actor.  Using ``or`` here resurrected the previous non-zero cursor
    # and could let the last actor play forever while the round counter kept
    # increasing.
    turn_state['turnCursor'] = (
        int(scene.get('turnCursor') or 0)
        if 'turnCursor' in scene
        else int(turn_state.get('turnCursor') or 0)
    )
    active_actor_id = _active_actor_id_from_scene(scene)
    turn_state['activeActorId'] = active_actor_id
    turn_state['activeActorName'] = str((merged_actors.get(active_actor_id) or {}).get('name') or '')
    reaction = turn_state.get('reactionWindow') if isinstance(turn_state.get('reactionWindow'), dict) else {}
    reaction['eligibleActorIds'] = [actor_id for actor_id in (reaction.get('eligibleActorIds') or []) if actor_id in merged_actors]
    if not reaction.get('eligibleActorIds'):
        reaction['open'] = False
    turn_state['reactionWindow'] = reaction
    return _mark_turn_phase_hints(turn_state)


def record_runtime_event(turn_state: dict[str, Any], event: dict[str, Any]) -> dict[str, Any]:
    log = turn_state.get('eventLog') if isinstance(turn_state.get('eventLog'), list) else []
    if isinstance(event, dict) and event:
        log.append(deepcopy(event))
    turn_state['eventLog'] = log[-32:]
    return turn_state


def spend_actor_budget(turn_state: dict[str, Any], actor_id: str, *, budget: str, amount: int = 1) -> tuple[dict[str, Any], bool]:
    turn_state = deepcopy(turn_state)
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    actor = actors.get(actor_id) if isinstance(actors.get(actor_id), dict) else None
    if actor is None:
        return turn_state, False
    budgets = actor.get('currentBudgets') if isinstance(actor.get('currentBudgets'), dict) else {}
    if budget not in budgets:
        return turn_state, False
    remaining = int(budgets.get(budget) or 0)
    if remaining < amount:
        return turn_state, False
    budgets[budget] = max(0, remaining - amount)
    actor['currentBudgets'] = budgets
    spends = actor.get('lastBudgetSpend') if isinstance(actor.get('lastBudgetSpend'), list) else []
    spends.append({'budget': budget, 'amount': int(amount)})
    actor['lastBudgetSpend'] = spends[-8:]
    actors[actor_id] = actor
    turn_state['actors'] = actors
    return _mark_turn_phase_hints(turn_state), True


def apply_runtime_effects_to_actor(turn_state: dict[str, Any], actor_id: str, effects: list[dict[str, Any]] | None, *, event_label: str = '') -> dict[str, Any]:
    turn_state = deepcopy(turn_state)
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    actor = actors.get(actor_id) if isinstance(actors.get(actor_id), dict) else None
    if actor is None:
        return turn_state
    payload = {
        'budgets': deepcopy(actor.get('currentBudgets') or {}),
        'tracks': deepcopy(actor.get('tracks') or {}),
        'statuses': list(actor.get('statuses') or []),
        'availableActions': list(actor.get('availableActions') or []),
        'modifiers': deepcopy(actor.get('modifiers') or {}),
    }
    updated = apply_canonical_effects(payload, effects)
    actor['currentBudgets'] = deepcopy(updated.get('budgets') or {})
    actor['tracks'] = deepcopy(updated.get('tracks') or {})
    actor['statuses'] = list(updated.get('statuses') or [])
    actor['availableActions'] = list(updated.get('availableActions') or [])
    actor['modifiers'] = deepcopy(updated.get('modifiers') or {})
    actor['lastRuntimeEffects'] = list(updated.get('effectAudit') or [])[-12:]
    actors[actor_id] = actor
    turn_state['actors'] = actors
    if actor.get('lastRuntimeEffects'):
        turn_state = record_runtime_event(turn_state, {'kind': 'effects', 'actorId': actor_id, 'label': event_label or 'runtime_effects', 'effects': deepcopy(actor.get('lastRuntimeEffects') or [])})
    return _mark_turn_phase_hints(turn_state)


def open_reaction_window(turn_state: dict[str, Any], *, source_actor_id: str, eligible_actor_ids: list[str], trigger: str, reason: str = '', max_reactions: int = 1) -> dict[str, Any]:
    turn_state = deepcopy(turn_state)
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    eligible = [actor_id for actor_id in eligible_actor_ids if actor_id in actors and actor_id != source_actor_id and int((((actors.get(actor_id) or {}).get('currentBudgets') or {}).get('reactions') or 0)) > 0]
    turn_state['phase'] = 'awaiting_reaction' if eligible else 'awaiting_action'
    turn_state['reactionWindow'] = {
        'open': bool(eligible),
        'trigger': str(trigger or ''),
        'sourceActorId': str(source_actor_id or ''),
        'eligibleActorIds': eligible,
        'consumedByActorId': '',
        'reason': str(reason or ''),
        'maxReactions': max(1, int(max_reactions or 1)),
    }
    if eligible:
        turn_state = record_runtime_event(turn_state, {'kind': 'reaction_window', 'sourceActorId': source_actor_id, 'eligibleActorIds': list(eligible), 'trigger': str(trigger or ''), 'reason': str(reason or '')})
    return _mark_turn_phase_hints(turn_state)


def close_reaction_window(turn_state: dict[str, Any], *, consumed_by_actor_id: str = '', reason: str = '') -> dict[str, Any]:
    turn_state = deepcopy(turn_state)
    reaction = turn_state.get('reactionWindow') if isinstance(turn_state.get('reactionWindow'), dict) else {}
    was_open = bool(reaction.get('open'))
    if was_open:
        reaction['open'] = False
        reaction['consumedByActorId'] = str(consumed_by_actor_id or '')
        reaction['reason'] = str(reason or reaction.get('reason') or '')
        reaction['eligibleActorIds'] = []
        turn_state['reactionWindow'] = reaction
        turn_state = record_runtime_event(turn_state, {'kind': 'reaction_closed', 'consumedByActorId': str(consumed_by_actor_id or ''), 'reason': str(reason or '')})
    turn_state['phase'] = 'awaiting_action'
    return _mark_turn_phase_hints(turn_state)


def advance_runtime_turn(turn_state: dict[str, Any], scene: dict[str, Any] | None = None) -> dict[str, Any]:
    scene = scene if isinstance(scene, dict) else {}
    turn_state = deepcopy(turn_state)
    actors = turn_state.get('actors') if isinstance(turn_state.get('actors'), dict) else {}
    order = _turn_order_ids(scene) or [actor_id for actor_id in (turn_state.get('turnOrder') or []) if actor_id in actors]
    if not order:
        turn_state['turnOrder'] = []
        turn_state['activeActorId'] = ''
        turn_state['activeActorName'] = ''
        return _mark_turn_phase_hints(turn_state)
    current_cursor = int(scene.get('turnCursor') if isinstance(scene, dict) and 'turnCursor' in scene else turn_state.get('turnCursor') or 0)
    next_cursor = (current_cursor + 1) % len(order)
    wrapped = next_cursor == 0 and len(order) > 0
    if wrapped:
        turn_state['round'] = int(turn_state.get('round') or 1) + 1
        for row in actors.values():
            if not isinstance(row, dict):
                continue
            base = row.get('baseBudgets') if isinstance(row.get('baseBudgets'), dict) else {}
            current = row.get('currentBudgets') if isinstance(row.get('currentBudgets'), dict) else {}
            if 'reactions' in base:
                current['reactions'] = int(base.get('reactions') or 0)
            if 'actions' in base:
                current['actions'] = int(base.get('actions') or 0)
            if 'movement' in base:
                current['movement'] = int(base.get('movement') or 0)
            row['currentBudgets'] = current
    active_actor_id = order[next_cursor]
    active = actors.get(active_actor_id) if isinstance(actors.get(active_actor_id), dict) else None
    if active is not None:
        base = active.get('baseBudgets') if isinstance(active.get('baseBudgets'), dict) else {}
        current = active.get('currentBudgets') if isinstance(active.get('currentBudgets'), dict) else {}
        if 'actions' in base:
            current['actions'] = int(base.get('actions') or 0)
        if 'movement' in base:
            current['movement'] = int(base.get('movement') or 0)
        active['currentBudgets'] = current
        actors[active_actor_id] = active
    turn_state['actors'] = actors
    turn_state['turnOrder'] = order
    turn_state['turnCursor'] = next_cursor
    turn_state['activeActorId'] = active_actor_id
    turn_state['activeActorName'] = str((actors.get(active_actor_id) or {}).get('name') or '')
    turn_state['phase'] = 'awaiting_action'
    turn_state['reactionWindow'] = {'open': False, 'trigger': '', 'sourceActorId': '', 'eligibleActorIds': [], 'consumedByActorId': '', 'reason': '', 'maxReactions': 1}
    turn_state = record_runtime_event(turn_state, {'kind': 'turn_advanced', 'round': int(turn_state.get('round') or 1), 'turnCursor': next_cursor, 'activeActorId': active_actor_id})
    return _mark_turn_phase_hints(turn_state)
def compile_actor_runtime_projection(*, actors: dict[str, list[dict[str, Any]]], ruleset_pack: PackRecord, scene: dict[str, Any] | None = None) -> dict[str, Any]:
    scene = scene if isinstance(scene, dict) else {}
    rows: dict[str, dict[str, Any]] = {}
    by_bucket: dict[str, list[str]] = {}
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        actor_ids: list[str] = []
        for actor in actors.get(bucket) or []:
            if not isinstance(actor, dict):
                continue
            runtime_state = compile_actor_runtime_state(actor=actor, ruleset_pack=ruleset_pack, scene=scene)
            actor_id = str(runtime_state.get('actorId') or actor.get('id') or '')
            if not actor_id:
                continue
            rows[actor_id] = runtime_state
            actor_ids.append(actor_id)
        by_bucket[bucket] = actor_ids
    return {
        'version': 'actor_runtime_projection_v1',
        'kernel': canonical_runtime_kernel(ruleset_pack),
        'actors': rows,
        'buckets': by_bucket,
    }
