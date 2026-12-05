from __future__ import annotations

from copy import deepcopy
from typing import Any

RULE_SYSTEM_CONTRACT_VERSION = 'rule_system_contract_v2'

# First-party reference systems.  They intentionally prove two different uses
# of the same kernel before the project attempts a more universal rules API.
_REFERENCE_SYSTEMS: dict[str, dict[str, Any]] = {
    'graphwrite_adventure': {
        'id': 'graphwrite_adventure',
        'label': 'Graphwrite Adventure',
        'mode': 'structured',
        'family': 'd20',
        'resolutionModel': 'roll_high_vs_dc',
        'primaryDie': 'd20',
        'initiative': 'structured',
        'turnEconomy': 'single_action_plus_reaction',
        'actionCatalog': True,
        'freeformIntent': 'fallback',
        'opposedChecks': True,
        'gmAuthority': {
            'mayWaiveRoll': True,
            'mayModifyDifficulty': True,
            'mayModifyOutcome': True,
            'defaultRulingAuthority': 'adaptive',
        },
        'situationalModifier': {'min': -5, 'max': 5, 'default': 0},
        'difficultyScale': {'trivial': 0, 'easy': 8, 'routine': 10, 'standard': 12, 'hard': 15, 'severe': 18, 'extreme': 22},
        'modifierDoctrine': 'sheet_modifier_plus_bounded_situational_modifier; GM may add/remove situational bonus or waive the check when fiction settles it',
        'cooperation': {
            'model': 'temporary_edges',
            'edgeScale': {'minor': 1, 'major': 2, 'stackCap': 3},
            'assist': 'grant +2 to the target next relevant check',
            'protect': 'grant +2 to the target next defend/resist check on a clean success; +1 on mixed',
            'position': 'maneuver/sneak may create a short-lived favorable or exposed position',
            'advantageDoctrine': 'edges are bounded situational modifiers under GM ruling, not automatic fiction overrides',
        },
        'actions': {
            'move': {'label': 'Move', 'stat': 'agility', 'skill': 'athletics', 'dc': 0, 'targetPolicy': 'none', 'roll': False, 'costs': {'movement': 1}},
            'attack': {'label': 'Attack', 'stat': 'might', 'skill': 'combat', 'dc': 12, 'targetPolicy': 'other_actor', 'roll': True, 'costs': {'actions': 1}},
            'defend': {'label': 'Defend', 'stat': 'grit', 'skill': 'resistance', 'dc': 11, 'targetPolicy': 'self_or_other', 'roll': True, 'costs': {'actions': 1}},
            'maneuver': {'label': 'Maneuver', 'stat': 'agility', 'skill': 'athletics', 'dc': 12, 'targetPolicy': 'optional', 'roll': True, 'costs': {'actions': 1, 'movement': 1}},
            'assist': {'label': 'Assist', 'stat': 'presence', 'skill': 'support', 'dc': 10, 'targetPolicy': 'other_actor', 'roll': False, 'costs': {'actions': 1}},
            'interact': {'label': 'Interact', 'stat': 'wits', 'skill': 'general', 'dc': 10, 'targetPolicy': 'optional', 'roll': False, 'costs': {'actions': 1}},
            'observe': {'label': 'Observe', 'stat': 'wits', 'skill': 'perception', 'dc': 10, 'targetPolicy': 'none', 'roll': False, 'costs': {'actions': 1}},
            'search': {'label': 'Search', 'stat': 'wits', 'skill': 'investigation', 'dc': 12, 'targetPolicy': 'optional', 'roll': True, 'semanticOutcome': True, 'costs': {'actions': 1}},
            'study': {'label': 'Study', 'stat': 'wits', 'skill': 'investigation', 'dc': 12, 'targetPolicy': 'optional', 'roll': True, 'semanticOutcome': True, 'costs': {'actions': 1}},
            'sneak': {'label': 'Sneak', 'stat': 'agility', 'skill': 'stealth', 'dc': 13, 'targetPolicy': 'optional', 'roll': True, 'costs': {'actions': 1, 'movement': 1}},
            'parley': {'label': 'Parley', 'stat': 'presence', 'skill': 'social', 'dc': 11, 'targetPolicy': 'other_actor', 'roll': True, 'semanticOutcome': True, 'costs': {'actions': 1}},
            'resist': {'label': 'Resist', 'stat': 'grit', 'skill': 'resistance', 'dc': 12, 'targetPolicy': 'none', 'roll': True, 'costs': {'reactions': 1}},
            'recover': {'label': 'Recover', 'stat': 'grit', 'skill': 'survival', 'dc': 10, 'targetPolicy': 'self_or_none', 'roll': True, 'costs': {'actions': 1}},
            'protect': {'label': 'Protect', 'stat': 'grit', 'skill': 'combat', 'dc': 11, 'targetPolicy': 'other_actor', 'roll': True, 'costs': {'actions': 1}},
            'cast_power': {'label': 'Use power', 'stat': 'wits', 'skill': 'occult', 'dc': 13, 'targetPolicy': 'any_actor_or_scene', 'roll': True, 'semanticOutcome': True, 'costs': {'actions': 1}},
            'freeform': {'label': 'Freeform', 'stat': 'wits', 'skill': 'general', 'dc': 12, 'targetPolicy': 'optional', 'roll': 'gm_decides', 'costs': {'actions': 1}},
        },
        'outcomes': {
            'critical': {'progress': 2, 'threat': 0},
            'success': {'progress': 1, 'threat': 0},
            'mixed': {'progress': 1, 'threat': 1},
            'failure': {'progress': 0, 'threat': 1},
            'mishap': {'progress': 0, 'threat': 2},
        },
    },
    'graphwrite_freeform': {
        'id': 'graphwrite_freeform',
        'label': 'Graphwrite Freeform',
        'mode': 'freeform',
        'family': '2d6',
        'resolutionModel': 'banded_success',
        'primaryDie': '2d6',
        'initiative': 'optional',
        'turnEconomy': 'loose',
        'actionCatalog': False,
        'freeformIntent': 'primary',
        'opposedChecks': True,
        'gmAuthority': {
            'mayWaiveRoll': True,
            'mayModifyDifficulty': True,
            'mayModifyOutcome': True,
            'defaultRulingAuthority': 'table_fiat',
        },
        'situationalModifier': {'min': -3, 'max': 3, 'default': 0},
        'difficultyScale': {'strong_success': '10+', 'mixed_success': '7-9', 'failure': '6-'},
        'modifierDoctrine': 'fiction_first; use one relevant sheet modifier only when a roll adds uncertainty; GM may waive or frame the cost instead',
        'cooperation': {
            'model': 'fiction_first',
            'advantageDoctrine': 'cooperation is described in the fiction; the GM may grant situational advantage when a roll becomes useful',
        },
        'actions': {
            # Semantic hints only: these are not a menu the player must use.
            'attack': {'stat': 'might', 'skill': 'combat', 'roll': 'gm_decides', 'costs': {'actions': 1}},
            'search': {'stat': 'wits', 'skill': 'investigation', 'roll': 'gm_decides', 'semanticOutcome': True, 'costs': {'actions': 1}},
            'sneak': {'stat': 'agility', 'skill': 'stealth', 'roll': 'gm_decides', 'costs': {'actions': 1}},
            'parley': {'stat': 'presence', 'skill': 'social', 'roll': 'gm_decides', 'semanticOutcome': True, 'costs': {'actions': 1}},
            'resist': {'stat': 'grit', 'skill': 'resistance', 'roll': 'gm_decides', 'costs': {'reactions': 1}},
            'freeform': {'stat': 'wits', 'skill': 'general', 'roll': 'gm_decides', 'costs': {'actions': 1}},
        },
        'outcomes': {
            'strong': {'progress': 2, 'threat': 0},
            'mixed': {'progress': 1, 'threat': 1},
            'failure': {'progress': 0, 'threat': 2},
        },
    },
}


# v290 promotes three mature historical families into first-party genre systems.
# They inherit mechanisms already exercised by the project, while making the
# genre-specific GM doctrine explicit instead of pretending that changing dice
# alone changes the game.
_REFERENCE_SYSTEMS.update({
    'graphwrite_investigation': {
        'id': 'graphwrite_investigation',
        'label': 'Graphwrite Investigation',
        'mode': 'freeform',
        'family': 'd100',
        'resolutionModel': 'roll_under_percentile',
        'primaryDie': 'd100',
        'initiative': 'optional',
        'turnEconomy': 'loose',
        'actionCatalog': False,
        'freeformIntent': 'primary',
        'opposedChecks': True,
        'gmAuthority': {'mayWaiveRoll': True, 'mayModifyDifficulty': True, 'mayModifyOutcome': True, 'defaultRulingAuthority': 'table_fiat'},
        'situationalModifier': {'min': -20, 'max': 20, 'default': 0},
        'difficultyScale': {'routine': '+20', 'standard': '+0', 'hard': '-20'},
        'modifierDoctrine': 'roll under a sheet-grounded percentile target; situation shifts the target, but the GM decides when uncertainty is worth a roll',
        'cooperation': {'model': 'fiction_first', 'advantageDoctrine': 'help improves access, method, certainty, or safety before it becomes a numeric bonus'},
        'gmDoctrine': {
            'id': 'investigation_horror',
            'centralQuestion': 'What do they learn, how certain is it, and what does learning it cost?',
            'failureDoctrine': 'Never block the whole investigation on one failed roll. Preserve a viable lead; failure spends time, safety, certainty, position, trust, or introduces a misleading-but-correctable interpretation.',
            'informationDoctrine': 'Core clues remain reachable. Rolls change clarity, speed, corroboration, interpretation, exposure, and bonus information; distinguish known facts, hypotheses, and disproved leads.',
            'conflictDoctrine': 'Violence is dangerous and usually changes the investigation rather than becoming the default solution.',
            'resourcePressure': ['time', 'exposure', 'stress', 'health', 'luck', 'witness_access'],
            'gmPriorities': ['preserve mystery without withholding all handles', 'make evidence actionable', 'let player deductions breathe', 'escalate consequences instead of deleting content'],
            'avoid': ['single-roll dead ends', 'omniscient clue dumps', 'treating fear as automatic permanent pathology'],
            'generationEconomy': 'Spend narration on clues, witnesses, atmosphere, and interpretation; routine movement/procedure can stay local and compact.',
        },
        'actions': {
            'observe': {'label': 'Observe', 'stat': 'intelligence', 'skill': 'perception', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'optional', 'costs': {'actions': 1}},
            'search': {'label': 'Search', 'stat': 'intelligence', 'skill': 'investigation', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'optional', 'costs': {'actions': 1}},
            'study': {'label': 'Study evidence', 'stat': 'education', 'skill': 'investigation', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'optional', 'costs': {'actions': 1}},
            'parley': {'label': 'Interview / persuade', 'stat': 'appearance', 'skill': 'social', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'sneak': {'label': 'Move unseen', 'stat': 'dexterity', 'skill': 'stealth', 'roll': 'gm_decides', 'targetPolicy': 'optional', 'costs': {'actions': 1}},
            'resist': {'label': 'Resist pressure', 'stat': 'power', 'skill': 'resistance', 'roll': 'gm_decides', 'targetPolicy': 'none', 'costs': {'reactions': 1}},
            'attack': {'label': 'Fight', 'stat': 'strength', 'skill': 'combat', 'roll': 'gm_decides', 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'freeform': {'label': 'Freeform', 'stat': 'intelligence', 'skill': 'general', 'roll': 'gm_decides', 'targetPolicy': 'optional', 'costs': {'actions': 1}},
        },
        'outcomes': {'critical': {'progress': 2, 'threat': 0}, 'success': {'progress': 1, 'threat': 0}, 'mixed': {'progress': 1, 'threat': 1}, 'failure': {'progress': 0, 'threat': 1}, 'mishap': {'progress': 0, 'threat': 2}},
    },
    'graphwrite_gothic': {
        'id': 'graphwrite_gothic',
        'label': 'Graphwrite Gothic',
        'mode': 'freeform',
        'family': 'd10_pool',
        'resolutionModel': 'dice_pool_successes',
        'primaryDie': 'd10_pool',
        'initiative': 'optional',
        'turnEconomy': 'loose',
        'actionCatalog': False,
        'freeformIntent': 'primary',
        'opposedChecks': True,
        'gmAuthority': {'mayWaiveRoll': True, 'mayModifyDifficulty': True, 'mayModifyOutcome': True, 'defaultRulingAuthority': 'table_fiat'},
        'situationalModifier': {'min': -2, 'max': 2, 'default': 0},
        'difficultyScale': {'routine': 1, 'hard': 2, 'decisive': 3},
        'modifierDoctrine': 'attribute + skill forms a d10 pool; situation adds/removes at most two dice; the GM may trade clean success for stain, debt, hunger, exposure, or relational cost when fiction warrants it',
        'cooperation': {'model': 'fiction_first', 'advantageDoctrine': 'alliances and debts matter more than floating tactical bonuses; cooperation should leave a relational trace when costly'},
        'gmDoctrine': {
            'id': 'gothic_personal_political_horror',
            'centralQuestion': 'What does the character get, and what hunger, stain, debt, secret, fear, or hierarchy does that success leave behind?',
            'failureDoctrine': 'Failure should expose appetite, weakness, status, debt, or danger rather than merely deny the action.',
            'informationDoctrine': 'Secrets are social leverage. Reveal them through people, debts, intimacy, surveillance, and faction pressure; who knows matters as much as what is true.',
            'conflictDoctrine': 'Violence is dramatic and consequential, but political and relational outcomes can be more binding than harm.',
            'resourcePressure': ['hunger', 'willpower', 'humanity', 'status', 'favors', 'secrets', 'trust'],
            'gmPriorities': ['keep desire and cost coupled', 'let victories leave stains', 'make factions remember', 'turn debts into later playable demands'],
            'avoid': ['clean consequence-free victories', 'reducing politics to one persuasion roll', 'forcing every scene into supernatural mechanics'],
            'generationEconomy': 'Narration is expensive and central in dialogue, intrigue, temptation, and faction play; compress routine mechanics rather than social meaning.',
        },
        'actions': {
            'parley': {'label': 'Negotiate', 'stat': 'charisma', 'skill': 'social', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'mislead': {'label': 'Mislead', 'stat': 'manipulation', 'skill': 'social', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'command': {'label': 'Command', 'stat': 'charisma', 'skill': 'social', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'observe': {'label': 'Read the room', 'stat': 'wits', 'skill': 'perception', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'optional', 'costs': {'actions': 1}},
            'feed': {'label': 'Feed', 'stat': 'dexterity', 'skill': 'stealth', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'cast_power': {'label': 'Use supernatural power', 'stat': 'resolve', 'skill': 'occult', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'any_actor_or_scene', 'costs': {'actions': 1}},
            'attack': {'label': 'Attack', 'stat': 'strength', 'skill': 'combat', 'roll': 'gm_decides', 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'resist': {'label': 'Resist', 'stat': 'resolve', 'skill': 'resistance', 'roll': 'gm_decides', 'targetPolicy': 'none', 'costs': {'reactions': 1}},
            'freeform': {'label': 'Freeform', 'stat': 'wits', 'skill': 'general', 'roll': 'gm_decides', 'targetPolicy': 'optional', 'costs': {'actions': 1}},
        },
        'outcomes': {'strong': {'progress': 2, 'threat': 0}, 'success': {'progress': 1, 'threat': 0}, 'stained': {'progress': 1, 'threat': 1}, 'failure': {'progress': 0, 'threat': 2}},
    },
    'graphwrite_edge': {
        'id': 'graphwrite_edge',
        'label': 'Graphwrite Edge',
        'mode': 'structured_light',
        'family': '2d6',
        'resolutionModel': 'banded_success',
        'primaryDie': '2d6',
        'initiative': 'structured_optional',
        'turnEconomy': 'single_action_plus_reaction',
        'actionCatalog': True,
        'freeformIntent': 'fallback',
        'opposedChecks': True,
        'gmAuthority': {'mayWaiveRoll': True, 'mayModifyDifficulty': True, 'mayModifyOutcome': True, 'defaultRulingAuthority': 'adaptive'},
        'situationalModifier': {'min': -2, 'max': 2, 'default': 0},
        'difficultyScale': {'strong_success': '10+', 'mixed_success': '7-9', 'failure': '6-'},
        'modifierDoctrine': '2d6 + one sheet-grounded modifier + bounded situation; mixed success is the normal pressure valve, not a weak failure',
        'cooperation': {'model': 'temporary_edges', 'edgeScale': {'minor': 1, 'major': 2, 'stackCap': 2}, 'advantageDoctrine': 'position, gear, contacts, and teamwork create short-lived leverage; costs should stay visible'},
        'gmDoctrine': {
            'id': 'edge_pressure_and_resources',
            'centralQuestion': 'What do they achieve, and which pressure, trace, resource, exposure, or obligation moves because of it?',
            'failureDoctrine': 'On failure, advance the world: raise heat, trace, damage, scarcity, separation, or hostile initiative rather than freezing the attempt.',
            'informationDoctrine': 'Operational information should change options. Mixed success may yield data that is partial, traced, delayed, costly, or actionable only under pressure.',
            'conflictDoctrine': 'Action is fast and costly. Position, equipment, cover, systems, and escape routes matter more than exhaustive simulation.',
            'resourcePressure': ['heat', 'trace', 'gear', 'ammo_or_charges', 'health', 'time', 'contacts', 'supply'],
            'gmPriorities': ['make mixed success productive', 'make gear and position matter', 'advance clocks instead of repeating checks', 'show the cost before the next choice'],
            'avoid': ['flat no-progress failures', 'minute equipment bookkeeping without stakes', 'turning cyber/industrial scenes into generic fantasy combat'],
            'generationEconomy': 'Structured infiltration, combat, travel, and hacking can batch mechanics; spend narration on consequences, contacts, discoveries, and major pressure shifts.',
            'genreVariants': {
                'cyberpunk_scifi': {'signals': ['cyberpunk', 'scifi', 'transhuman', 'mesh', 'neon'], 'pressure': ['heat', 'trace', 'gear', 'contacts', 'time']},
                'dark_industrial_steampunk': {'signals': ['industrial', 'steampunk', 'powder'], 'pressure': ['fuel', 'machinery', 'class', 'pollution', 'supply']},
                'grim_medieval': {'signals': ['grimdark', 'old_world', 'medieval'], 'pressure': ['wounds', 'fatigue', 'morale', 'disease', 'oaths', 'supply']},
            },
        },
        'actions': {
            'move': {'label': 'Move', 'stat': 'agility', 'skill': 'athletics', 'roll': False, 'targetPolicy': 'none', 'costs': {'movement': 1}},
            'attack': {'label': 'Attack', 'stat': 'might', 'skill': 'combat', 'roll': True, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'sneak': {'label': 'Infiltrate', 'stat': 'agility', 'skill': 'stealth', 'roll': True, 'targetPolicy': 'optional', 'costs': {'actions': 1, 'movement': 1}},
            'study': {'label': 'Hack / analyze', 'stat': 'wits', 'skill': 'investigation', 'roll': True, 'semanticOutcome': True, 'targetPolicy': 'optional', 'costs': {'actions': 1}},
            'observe': {'label': 'Scan', 'stat': 'wits', 'skill': 'perception', 'roll': 'gm_decides', 'semanticOutcome': True, 'targetPolicy': 'optional', 'costs': {'actions': 1}},
            'parley': {'label': 'Contact / negotiate', 'stat': 'presence', 'skill': 'social', 'roll': True, 'semanticOutcome': True, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'assist': {'label': 'Assist', 'stat': 'presence', 'skill': 'support', 'roll': False, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'protect': {'label': 'Cover / protect', 'stat': 'grit', 'skill': 'combat', 'roll': True, 'targetPolicy': 'other_actor', 'costs': {'actions': 1}},
            'resist': {'label': 'Resist', 'stat': 'grit', 'skill': 'resistance', 'roll': True, 'targetPolicy': 'none', 'costs': {'reactions': 1}},
            'interact': {'label': 'Use gear', 'stat': 'wits', 'skill': 'general', 'roll': 'gm_decides', 'targetPolicy': 'optional', 'costs': {'actions': 1}},
            'freeform': {'label': 'Freeform', 'stat': 'wits', 'skill': 'general', 'roll': 'gm_decides', 'targetPolicy': 'optional', 'costs': {'actions': 1}},
        },
        'outcomes': {'strong': {'progress': 2, 'threat': 0}, 'mixed': {'progress': 1, 'threat': 1}, 'failure': {'progress': 0, 'threat': 2}},
    },
})

# Compatibility descriptions for established rulesets.  These are deliberately
# not promoted to first-party reference systems: v287 stabilizes the contract
# without pretending all historical packs were redesigned in this pass.
_LEGACY_MODE_HINTS = {
    'd20_light': ('structured_light', 'd20', True, 'fallback'),
    'rapid_d6': ('structured_light', 'd6', True, 'fallback'),
    'investigator_d100': ('freeform', 'd100', False, 'primary'),
    'gothic_hunger_d10': ('freeform', 'd10_pool', False, 'primary'),
    'edge_2d6': ('freeform', '2d6', False, 'primary'),
}


def reference_rule_system_ids() -> list[str]:
    return list(_REFERENCE_SYSTEMS)


def rule_system_contract(ruleset_id: str, game: dict[str, Any] | None = None) -> dict[str, Any]:
    rid = str(ruleset_id or '').strip() or 'd20_light'
    if rid in _REFERENCE_SYSTEMS:
        row = deepcopy(_REFERENCE_SYSTEMS[rid])
    else:
        mode, family, catalog, freeform = _LEGACY_MODE_HINTS.get(rid, ('custom', 'd20', False, 'primary'))
        raw_game = game if isinstance(game, dict) else {}
        declared = raw_game.get('ruleContract') if isinstance(raw_game.get('ruleContract'), dict) else {}
        row = {
            'id': rid,
            'label': str(declared.get('label') or rid.replace('_', ' ').title()),
            'mode': str(declared.get('mode') or mode),
            'family': str(declared.get('family') or family),
            'resolutionModel': str(declared.get('resolutionModel') or ''),
            'primaryDie': str(declared.get('primaryDie') or raw_game.get('dice') or ''),
            'initiative': str(declared.get('initiative') or ('structured' if catalog else 'optional')),
            'turnEconomy': str(declared.get('turnEconomy') or ('single_action_plus_reaction' if catalog else 'loose')),
            'actionCatalog': bool(declared.get('actionCatalog', catalog)),
            'freeformIntent': str(declared.get('freeformIntent') or freeform),
            'opposedChecks': bool(declared.get('opposedChecks', True)),
            'gmAuthority': deepcopy(declared.get('gmAuthority') or {
                'mayWaiveRoll': True,
                'mayModifyDifficulty': True,
                'mayModifyOutcome': True,
                'defaultRulingAuthority': 'adaptive',
            }),
            'situationalModifier': deepcopy(declared.get('situationalModifier') or {'min': -3, 'max': 3, 'default': 0}),
            'difficultyScale': deepcopy(declared.get('difficultyScale') or {}),
            'modifierDoctrine': str(declared.get('modifierDoctrine') or 'GM may adapt a proposed check to the fiction.'),
            'cooperation': deepcopy(declared.get('cooperation') or {'model': 'fiction_first'}),
            'actions': deepcopy(declared.get('actions') or {}),
            'outcomes': deepcopy(declared.get('outcomes') or {}),
        }
    row['version'] = RULE_SYSTEM_CONTRACT_VERSION
    row['referenceSystem'] = rid in _REFERENCE_SYSTEMS
    return row


def action_definition(ruleset_id: str, action_id: str, game: dict[str, Any] | None = None) -> dict[str, Any]:
    contract = rule_system_contract(ruleset_id, game)
    action_id = str(action_id or 'freeform').strip() or 'freeform'
    actions = contract.get('actions') if isinstance(contract.get('actions'), dict) else {}
    row = deepcopy(actions.get(action_id) or actions.get('freeform') or {})
    row['id'] = action_id
    row.setdefault('label', action_id.replace('_', ' ').title())
    row.setdefault('stat', 'wits')
    row.setdefault('skill', 'general')
    mapped = (game or {}).get('characterActionSkills') or {}
    if action_id in mapped:
        row['skill'] = mapped[action_id]
    row.setdefault('roll', 'gm_decides' if contract.get('mode') == 'freeform' else True)
    return row



_SKILL_ALIASES = {
    'combat': ('melee', 'marksmanship', 'brawl', 'firearms', 'strike', 'attack'),
    'resistance': ('under fire', 'resistance', 'endurance', 'resolve'),
    'athletics': ('athletics', 'climb', 'mobility'),
    'support': ('medicine', 'leadership', 'persuasion', 'insight'),
    'general': (),
    'perception': ('awareness', 'spot hidden', 'read a situation', 'insight'),
    'investigation': ('investigation', 'library use', 'spot hidden', 'read a situation', 'insight'),
    'stealth': ('stealth', 'act unseen', 'subterfuge'),
    'social': ('persuasion', 'fast talk', 'etiquette', 'subterfuge', 'streetwise'),
    'survival': ('survival', 'endurance', 'under fire'),
    'occult': ('arcana', 'occult', 'ritual'),
}


def actor_action_modifier(actor: dict[str, Any] | None, ruleset_id: str, action_id: str, game: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a sheet-grounded modifier without inventing situational bonuses.

    The sheet skill value is treated as the already-compiled proficiency value
    when present; otherwise the canonical actor stat is used.  Situational
    bonuses remain a separate GM-ruling concern.
    """
    from branch_demo.character_rules import modifier
    result=modifier(actor or {},action_id)
    if result is not None:return result
    actor = actor if isinstance(actor, dict) else {}
    action = action_definition(ruleset_id, action_id, game)
    stat = str(action.get('stat') or 'wits')
    skill = str(action.get('skill') or 'general')
    stats = actor.get('stats') if isinstance(actor.get('stats'), dict) else {}
    try:
        stat_value = int(stats.get(stat) or 0)
    except Exception:
        stat_value = 0
    sheet = actor.get('rulesSheet') if isinstance(actor.get('rulesSheet'), dict) else {}
    skills = [row for row in (sheet.get('skills') or []) if isinstance(row, dict)]
    attributes = [row for row in (sheet.get('attributes') or []) if isinstance(row, dict)]
    contract = rule_system_contract(ruleset_id, game)
    family = str(contract.get('family') or 'd20')
    aliases = {name.lower() for name in _SKILL_ALIASES.get(skill, ())}
    chosen = None
    for row in skills:
        name = str(row.get('name') or '').strip().lower()
        if name and name in aliases:
            chosen = row
            break
    if chosen is not None:
        try:
            skill_value = int(chosen.get('value') or 0)
        except Exception:
            skill_value = stat_value
    else:
        skill_value = stat_value
    source = f"skill:{str(chosen.get('name') or skill)}" if chosen is not None else f'stat:{stat}'

    if ruleset_id == 'graphwrite_investigation':
        # Percentile sheets already encode the meaningful target. Do not crush
        # them into a tiny generic modifier.
        modifier = skill_value if chosen is not None else max(5, min(95, stat_value))
    elif ruleset_id == 'graphwrite_gothic':
        attr_aliases = {stat.lower()}
        gothic_alias = {
            'might': 'strength', 'agility': 'dexterity', 'grit': 'stamina',
            'presence': 'charisma', 'wits': 'wits',
        }.get(stat.lower())
        if gothic_alias:
            attr_aliases.add(gothic_alias)
        attr_value = 0
        for row in attributes:
            if str(row.get('name') or '').strip().lower() in attr_aliases:
                try: attr_value = int(row.get('value') or 0)
                except Exception: attr_value = 0
                break
        modifier = max(1, min(10, attr_value + max(0, skill_value)))
        source = f"pool:{stat}+{str(chosen.get('name') or skill) if chosen is not None else skill}"
    else:
        modifier = skill_value if chosen is not None else stat_value
    # Keep modifiers bounded per family so generated sheets cannot accidentally
    # turn a reference ruleset into automatic success.
    if ruleset_id == 'graphwrite_investigation':
        modifier = max(5, min(95, modifier))
    elif ruleset_id == 'graphwrite_gothic':
        modifier = max(1, min(10, modifier))
    elif family == '2d6':
        modifier = max(-3, min(3, modifier))
    elif family == 'd100':
        modifier = max(-5, min(5, modifier))
    else:
        modifier = max(-5, min(10, modifier))
    return {
        'modifier': modifier,
        'source': source,
        'stat': stat,
        'skill': skill,
        'sheetGrounded': True,
    }

def clamp_situational_modifier(ruleset_id: str, value: Any, game: dict[str, Any] | None = None) -> int:
    contract = rule_system_contract(ruleset_id, game)
    bounds = contract.get('situationalModifier') if isinstance(contract.get('situationalModifier'), dict) else {}
    minimum = int(bounds.get('min') if bounds.get('min') is not None else -3)
    maximum = int(bounds.get('max') if bounds.get('max') is not None else 3)
    try:
        number = int(value or 0)
    except Exception:
        number = 0
    return max(minimum, min(maximum, number))


def modular_bands(game: dict[str, Any] | None, family: str) -> dict[str, int] | None:
    """Optional data-only bands; only implemented for the actual 2d6 resolver."""
    if not isinstance(game, dict) or 'modularResolution' not in game:
        return None
    row = game['modularResolution']
    if (family != '2d6' or not isinstance(row, dict) or set(row) != {'strong','mixed'}
            or any(type(v) is not int for v in row.values())
            or not 3 <= row['mixed'] < row['strong'] <= 14):
        raise ValueError('Bandes de résolution 2d6 invalides.')
    return deepcopy(row)


def build_check_proposal(
    ruleset_id: str,
    *,
    action_id: str,
    actor_modifier: int = 0,
    situational_modifier: int = 0,
    game: dict[str, Any] | None = None,
) -> dict[str, Any]:
    contract = rule_system_contract(ruleset_id, game)
    action = action_definition(ruleset_id, action_id, game)
    roll_policy = action.get('roll')
    situation = clamp_situational_modifier(ruleset_id, situational_modifier, game)
    base_modifier = int(actor_modifier or 0)
    total_modifier = base_modifier + situation
    family = str(contract.get('family') or 'd20')
    target_number = None
    success_threshold = None
    required_successes = None
    if roll_policy is False:
        formula = ''
        difficulty = 'no roll'
    elif family == 'd100':
        target_number = max(5, min(95, base_modifier + situation))
        formula = '1d100'
        difficulty = f'target {target_number}'
    elif family == 'd10_pool':
        pool = max(1, min(12, base_modifier + situation))
        success_threshold = 6
        required_successes = int(action.get('requiredSuccesses') or 1)
        formula = f'{pool}d10'
        difficulty = f'{required_successes}+ successes at {success_threshold}+'
    elif family == '2d6':
        formula = f'2d6{total_modifier:+d}' if total_modifier else '2d6'
        bands = modular_bands(game, family) or {'strong':10,'mixed':7}
        difficulty = f"{bands['strong']}+ strong · {bands['mixed']}-{bands['strong']-1} mixed · {bands['mixed']-1}- failure"
    elif family == 'd6':
        formula = f'1d6{total_modifier:+d}' if total_modifier else '1d6'
        difficulty = str(action.get('dc') or 6)
    else:
        formula = f'1d20{total_modifier:+d}' if total_modifier else '1d20'
        difficulty = str(action.get('dc') if action.get('dc') is not None else 12)
    return {
        'version': 'rule_check_proposal_v1',
        'rulesetId': ruleset_id,
        'ruleSystemId': str(contract.get('id') or ruleset_id),
        'mode': str(contract.get('mode') or ''),
        'actionId': str(action.get('id') or action_id),
        'actionLabel': str(action.get('label') or action_id),
        'stat': str(action.get('stat') or 'wits'),
        'skill': str(action.get('skill') or 'general'),
        'formula': formula,
        'difficulty': difficulty,
        'baseModifier': base_modifier,
        'situationalModifier': situation,
        'totalModifier': total_modifier,
        'rollPolicy': roll_policy,
        'targetPolicy': str(action.get('targetPolicy') or 'optional'),
        'semanticOutcome': bool(action.get('semanticOutcome')),
        'targetNumber': target_number,
        'successThreshold': success_threshold,
        'requiredSuccesses': required_successes,
        'gmMayWaiveRoll': bool((contract.get('gmAuthority') or {}).get('mayWaiveRoll', True)),
        'gmMayModifyDifficulty': bool((contract.get('gmAuthority') or {}).get('mayModifyDifficulty', True)),
        'gmMayModifyOutcome': bool((contract.get('gmAuthority') or {}).get('mayModifyOutcome', True)),
        'truth': 'rules_proposal_not_canon_until_gm_ruling_and_resolution',
    }


def resolve_reference_roll(ruleset_id: str, *, action_id: str, roll: dict[str, Any] | None, difficulty: Any = None, game: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Resolve first-party reference systems; legacy packs keep historical paths."""
    rid = str(ruleset_id or '')
    if rid not in _REFERENCE_SYSTEMS:
        return None
    action = action_definition(rid, action_id)
    if not isinstance(roll, dict):
        if rid == 'graphwrite_adventure' and action.get('roll') is False:
            return {
                'actionKind': action_id,
                'roll': None,
                'progressDelta': 0,
                'threatDelta': 0,
                'outcome': 'automatic action',
                'guidance': 'No roll is needed. Resolve the declared movement/support/interaction directly in the fiction; only add a new check if the GM identifies a real uncertainty or cost.',
            }
        return {
            'actionKind': action_id,
            'roll': None,
            'progressDelta': 0,
            'threatDelta': 0,
            'outcome': 'freeform',
            'guidance': 'No roll is binding here. The GM may continue from the fiction or request a check.',
        }
    total = int(roll.get('total') or 0)
    if rid == 'graphwrite_investigation':
        target = int(roll.get('target') or roll.get('targetNumber') or 50)
        roll['target'] = target
        if total <= max(1, target // 5):
            band, outcome, p, t = 'critical', 'critical success', 2, 0
            guidance = 'Reveal decisive evidence, corroboration, or a strong interpretive edge; preserve future mystery rather than dumping the whole answer.'
        elif total <= target:
            band, outcome, p, t = 'success', 'success', 1, 0
            guidance = 'Give the core clue or procedural gain. Extra margin improves certainty, speed, safety, or context.'
        elif total <= min(100, target + 15):
            band, outcome, p, t = 'mixed', 'mixed success', 1, 1
            guidance = 'Keep the investigation moving: deliver a usable lead with time, exposure, uncertainty, stress, or compromised access.'
        elif total >= 96:
            band, outcome, p, t = 'mishap', 'mishap', 0, 2
            guidance = 'Escalate danger or interpretation cost, but leave a viable route toward the truth.'
        else:
            band, outcome, p, t = 'failure', 'failure', 0, 1
            guidance = 'Do not erase the investigation. Preserve a narrower handle and spend time, safety, certainty, trust, or access.'
        roll['band'] = band
        return {'actionKind': action_id, 'roll': roll, 'progressDelta': p, 'threatDelta': t, 'outcome': outcome, 'guidance': guidance}

    if rid == 'graphwrite_gothic':
        rolls = [int(v) for v in (roll.get('rolls') or [])]
        threshold = int(roll.get('successThreshold') or 6)
        required = int(roll.get('requiredSuccesses') or 1)
        successes = sum(1 for v in rolls if v >= threshold)
        roll['successes'] = successes
        roll['successThreshold'] = threshold
        roll['requiredSuccesses'] = required
        if successes >= max(3, required + 2):
            band, outcome, p, t = 'strong', 'strong success', 2, 0
            guidance = 'Grant the desire strongly, then ask whether status, hunger, exposure, intimacy, or debt still leaves a stain worth carrying.'
        elif successes >= required:
            band, outcome, p, t = 'success', 'success', 1, 0
            guidance = 'Grant the intent; keep relational memory, appetite, hierarchy, or favors audible when fiction makes them relevant.'
        else:
            band, outcome, p, t = 'failure', 'failure', 0, 2
            guidance = 'Expose weakness, appetite, status, debt, or danger. Failure should create a social or personal problem, not empty refusal.'
        roll['band'] = band
        return {'actionKind': action_id, 'roll': roll, 'progressDelta': p, 'threatDelta': t, 'outcome': outcome, 'guidance': guidance}

    if rid in {'graphwrite_freeform', 'graphwrite_edge'}:
        bands=modular_bands(game,'2d6') or {'strong':10,'mixed':7}
        if total >= bands['strong']:
            band, outcome, p, t = 'strong', 'strong success', 2, 0
            guidance = 'Grant the intent strongly and move the fiction forward.' if rid == 'graphwrite_freeform' else 'Grant strong momentum; preserve visible pressure only when the fiction already established it.'
        elif total >= bands['mixed']:
            band, outcome, p, t = 'mixed', 'mixed success', 1, 1
            guidance = 'Grant meaningful progress with a visible cost, complication, or hard choice.' if rid == 'graphwrite_freeform' else 'Advance the objective and move one concrete pressure: heat, trace, gear, time, exposure, or position.'
        else:
            band, outcome, p, t = 'failure', 'failure', 0, 2
            guidance = 'Do not merely stop play: change the situation, reveal pressure, or offer a consequential choice.' if rid == 'graphwrite_freeform' else 'Advance hostile pressure, heat, trace, damage, scarcity, separation, or time; do not repeat the same check unchanged.'
        roll['band'] = band
        return {'actionKind': action_id, 'roll': roll, 'progressDelta': p, 'threatDelta': t, 'outcome': outcome, 'guidance': guidance}

    try:
        dc = int(difficulty if difficulty not in (None, '') else action.get('dc') or 12)
    except Exception:
        dc = int(action.get('dc') or 12)
    natural = roll.get('natural')
    roll['dc'] = dc
    if natural == 20:
        band, outcome, p, t = 'critical', 'critical success', 2, 0
        guidance = 'Reward the action decisively; the GM may convert excess margin into position, information, or tempo.'
    elif natural == 1:
        band, outcome, p, t = 'mishap', 'mishap', 0, 2
        guidance = 'The attempt creates a concrete complication, but the GM decides its fictional shape.'
    elif total >= dc:
        band, outcome, p, t = 'success', 'success', 1, 0
        guidance = 'The declared intent succeeds unless the GM has a fiction-first reason to adapt the ruling.'
    elif total >= dc - 2:
        band, outcome, p, t = 'mixed', 'mixed success', 1, 1
        guidance = 'Give progress with a visible price or constrained position.'
    else:
        band, outcome, p, t = 'failure', 'failure', 0, 1
        guidance = 'The intent does not land cleanly; change the situation rather than merely saying no.'
    roll['band'] = band
    return {'actionKind': action_id, 'roll': roll, 'progressDelta': p, 'threatDelta': t, 'outcome': outcome, 'guidance': guidance}
