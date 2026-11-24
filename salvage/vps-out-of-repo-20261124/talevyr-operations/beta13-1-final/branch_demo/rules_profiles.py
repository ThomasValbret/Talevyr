from __future__ import annotations

from copy import deepcopy
from typing import Any

from branch_demo.content import PackRecord

ACTOR_CATEGORY_DEFINITIONS: dict[str, dict[str, Any]] = {
    'player_human': {
        'id': 'player_human',
        'label': 'Human PC',
        'actorKind': 'human',
        'bucket': 'playerCharacters',
        'tableRole': 'player_character',
        'importance': 'player',
        'alignment': 'party',
        'controlMode': 'human',
        'swapCompatibleWith': ['player_ai'],
        'description': 'A player-facing protagonist controlled by a human seat. Its sheet stays compatible with AI substitution.',
    },
    'player_ai': {
        'id': 'player_ai',
        'label': 'AI PC',
        'actorKind': 'ai',
        'bucket': 'aiCharacters',
        'tableRole': 'player_character',
        'importance': 'player',
        'alignment': 'party',
        'controlMode': 'ai',
        'swapCompatibleWith': ['player_human'],
        'description': 'A full party member controlled by AI, designed to be replaceable by a human seat without rebuilding the campaign.',
    },
    'npc_figure_support': {
        'id': 'npc_figure_support',
        'label': 'Figure NPC · support',
        'actorKind': 'npc',
        'bucket': 'npcCharacters',
        'tableRole': 'npc',
        'importance': 'figure',
        'alignment': 'support',
        'controlMode': 'backend',
        'swapCompatibleWith': [],
        'description': 'A lightweight, usually supportive figurant. It can color a scene without requiring heavy runtime depth.',
    },
    'npc_figure_threat': {
        'id': 'npc_figure_threat',
        'label': 'Figure NPC · threat',
        'actorKind': 'npc',
        'bucket': 'npcCharacters',
        'tableRole': 'npc',
        'importance': 'figure',
        'alignment': 'threat',
        'controlMode': 'backend',
        'swapCompatibleWith': [],
        'description': 'A minor hostile or obstructive figurant used to create pressure, noise, or witness-level conflict.',
    },
    'npc_major_support': {
        'id': 'npc_major_support',
        'label': 'Major NPC · support',
        'actorKind': 'npc',
        'bucket': 'npcCharacters',
        'tableRole': 'npc',
        'importance': 'major',
        'alignment': 'support',
        'controlMode': 'backend',
        'swapCompatibleWith': [],
        'description': 'A major allied or sympathetic NPC with stronger biography and scenario entanglement.',
    },
    'npc_major_threat': {
        'id': 'npc_major_threat',
        'label': 'Major NPC · threat',
        'actorKind': 'npc',
        'bucket': 'npcCharacters',
        'tableRole': 'npc',
        'importance': 'major',
        'alignment': 'threat',
        'controlMode': 'backend',
        'swapCompatibleWith': [],
        'description': 'A major hostile or pressure-carrying NPC whose choices can reframe a scene or route.',
    },
    'antagonist': {
        'id': 'antagonist',
        'label': 'Antagonist',
        'actorKind': 'npc',
        'bucket': 'npcCharacters',
        'tableRole': 'antagonist',
        'importance': 'antagonist',
        'alignment': 'threat',
        'controlMode': 'backend',
        'swapCompatibleWith': [],
        'description': 'A structurally adversarial actor: mastermind, apex rival, monster intelligence, or faction spearhead.',
    },
}

ROLE_TYPE_ALIASES: dict[str, str] = {
    'player': 'player_human',
    'ai': 'player_ai',
    'npc': 'npc_major_support',
}

ROLE_TYPE_ORDER = [
    'player_human',
    'player_ai',
    'npc_figure_support',
    'npc_figure_threat',
    'npc_major_support',
    'npc_major_threat',
    'antagonist',
]

RULESET_PROFILE_LIBRARY: dict[str, dict[str, Any]] = {
    'd20_light': {
        'id': 'heroic_d20',
        'label': 'Heroic D20',
        'family': 'd20',
        'resolutionModel': 'roll_high_vs_dc',
        'targetNumberStyle': 'dc_or_ac',
        'primaryDie': 'd20',
        'supportDice': ['d2', 'd4', 'd6', 'd8', 'd10', 'd12'],
        'initiativeFormula': '1d20+0',
        'advancementModel': 'level_based',
        'genreFit': ['heroic_fantasy', 'dungeon_expedition', 'adventure_quest'],
        'characterColumns': ['attributes', 'perks', 'skills', 'powers'],
        'attributeLabel': 'Attributes',
        'attributes': {
            'scale': 'score_1_20',
            'cap': 20,
            'labels': ['Strength', 'Dexterity', 'Constitution', 'Intelligence', 'Wisdom', 'Charisma'],
            'derivedRule': 'modifier = floor((score-10)/2)',
            'influencedBy': ['species', 'background', 'age'],
        },
        'perkLabel': 'Perks / feats',
        'perkScale': {'cap': 3, 'advancement': 'choice_every_4_levels'},
        'skillLabel': 'Skills',
        'skillScale': {'mode': 'bonus', 'cap': 10, 'linkedAttributeMultiplier': 2},
        'powerLabel': 'Spells / class powers',
        'powerScale': {'mode': 'active_features', 'cap': 5},
        'resourceTracks': [
            {'id': 'health', 'label': 'Health', 'kind': 'harm_track', 'default': 12},
            {'id': 'survival', 'label': 'Supply / survival', 'kind': 'pressure_track', 'default': 3},
        ],
        'ancestryFamilies': ['fantasy'],
        'defaultSpecies': ['Human', 'Elf', 'Dwarf', 'Halfling', 'Half-Elf', 'Orc', 'Fair Folk'],
        'sheetPrinciple': 'Heroic adventurers rely on six broad attributes, trained skills, and class-like active powers.',
    },
    'investigator_d100': {
        'id': 'investigator_percentile',
        'label': 'Investigator D100',
        'family': 'd100',
        'resolutionModel': 'roll_under_percentile',
        'targetNumberStyle': 'skill_or_characteristic',
        'primaryDie': 'd100',
        'supportDice': ['d2', 'd4', 'd6', 'd8', 'd10', 'd12'],
        'initiativeFormula': '1d10+0',
        'advancementModel': 'skill_growth',
        'genreFit': ['investigative_horror', 'fragile_occult', 'procedural_mystery'],
        'characterColumns': ['characteristics', 'perks', 'skills', 'powers'],
        'attributeLabel': 'Characteristics',
        'attributes': {
            'scale': 'percentile',
            'cap': 100,
            'labels': ['Strength', 'Constitution', 'Power', 'Dexterity', 'Appearance', 'Size', 'Intelligence', 'Education'],
            'derivedRule': 'roll under characteristic or trained skill',
            'influencedBy': ['background', 'occupation', 'age'],
        },
        'perkLabel': 'Edges / background perks',
        'perkScale': {'cap': 3, 'advancement': 'rare_story_or_improvement'},
        'skillLabel': 'Skills',
        'skillScale': {'mode': 'percentile', 'cap': 100, 'linkedAttributeMultiplier': 5},
        'powerLabel': 'Occult powers',
        'powerScale': {'mode': 'rare_occult', 'cap': 3},
        'resourceTracks': [
            {'id': 'health', 'label': 'Health', 'kind': 'harm_track', 'default': 10},
            {'id': 'sanity', 'label': 'Sanity', 'kind': 'sanity_track', 'default': 55},
            {'id': 'luck', 'label': 'Luck', 'kind': 'fortune_track', 'default': 50},
        ],
        'ancestryFamilies': ['human_realist'],
        'defaultSpecies': ['Human'],
        'sheetPrinciple': 'Investigators are ordinary people made distinctive by occupation, key relationships, meaningful items, and an explicit sanity economy.',
    },
    'gothic_hunger_d10': {
        'id': 'gothic_hunger_pool',
        'label': 'Gothic Hunger D10 Pool',
        'family': 'd10_pool',
        'resolutionModel': 'dice_pool_successes',
        'targetNumberStyle': 'success_count',
        'primaryDie': 'd10',
        'supportDice': ['d2', 'd4', 'd6', 'd8', 'd10', 'd12'],
        'initiativeFormula': '1d10+0',
        'advancementModel': 'xp_and_chronicle_growth',
        'genreFit': ['personal_horror', 'political_intrigue', 'urban_gothic'],
        'characterColumns': ['attributes', 'perks', 'skills', 'powers'],
        'attributeLabel': 'Attributes',
        'attributes': {
            'scale': 'dots_1_5',
            'cap': 5,
            'labels': ['Strength', 'Dexterity', 'Stamina', 'Charisma', 'Manipulation', 'Composure', 'Intelligence', 'Wits', 'Resolve'],
            'derivedRule': 'attribute + skill forms the basic pool',
            'influencedBy': ['clan_or_lineage', 'predator_type', 'age'],
        },
        'perkLabel': 'Advantages / merits',
        'perkScale': {'cap': 3, 'advancement': 'xp_or_story'},
        'skillLabel': 'Skills',
        'skillScale': {'mode': 'dots', 'cap': 5, 'linkedAttributeMultiplier': 2},
        'powerLabel': 'Disciplines / supernatural powers',
        'powerScale': {'mode': 'dots', 'cap': 5},
        'resourceTracks': [
            {'id': 'health', 'label': 'Health', 'kind': 'harm_track', 'default': 7},
            {'id': 'willpower', 'label': 'Willpower', 'kind': 'willpower_track', 'default': 5},
            {'id': 'hunger', 'label': 'Hunger', 'kind': 'hunger_track', 'default': 1},
            {'id': 'humanity', 'label': 'Humanity', 'kind': 'moral_track', 'default': 7},
        ],
        'ancestryFamilies': ['urban_gothic'],
        'defaultSpecies': ['Vampire', 'Dhampir', 'Mortal retainer'],
        'sheetPrinciple': 'The core loop is personal and political horror, with hunger pressure, humanity cost, and coterie identity shaping play.',
    },
    'rapid_d6': {
        'id': 'quickplay_d6',
        'label': 'Rapid D6',
        'family': 'd6',
        'resolutionModel': 'roll_high_vs_target',
        'targetNumberStyle': 'target_number',
        'primaryDie': 'd6',
        'supportDice': ['d2', 'd4', 'd6', 'd8', 'd10', 'd12'],
        'initiativeFormula': '1d6+0',
        'advancementModel': 'light_levels',
        'genreFit': ['quickplay', 'one_shot', 'fallback_rules'],
        'characterColumns': ['attributes', 'perks', 'skills'],
        'attributeLabel': 'Attributes',
        'attributes': {
            'scale': 'dots_1_5',
            'cap': 5,
            'labels': ['Might', 'Agility', 'Wits', 'Presence', 'Grit'],
            'derivedRule': 'simple additive modifier',
            'influencedBy': ['species', 'background', 'age'],
        },
        'perkLabel': 'Perks',
        'perkScale': {'cap': 3, 'advancement': 'choice_every_5_levels'},
        'skillLabel': 'Skills',
        'skillScale': {'mode': 'steps', 'cap': 6, 'linkedAttributeMultiplier': 2},
        'powerLabel': 'Powers',
        'powerScale': {'mode': 'optional', 'cap': 3},
        'resourceTracks': [
            {'id': 'health', 'label': 'Health', 'kind': 'harm_track', 'default': 8},
            {'id': 'survival', 'label': 'Survival pressure', 'kind': 'pressure_track', 'default': 3},
        ],
        'ancestryFamilies': ['fantasy', 'urban_gothic', 'tech'],
        'defaultSpecies': ['Human'],
        'sheetPrinciple': 'A compact fallback family for quick tables that still keeps attributes, perks, and active abilities distinct.',
    },
    'edge_2d6': {
        'id': 'momentum_2d6',
        'label': 'Momentum 2D6',
        'family': '2d6',
        'resolutionModel': 'banded_success',
        'targetNumberStyle': '6_minus_7_to_9_10_plus',
        'primaryDie': '2d6',
        'supportDice': ['d2', 'd4', 'd6', 'd8', 'd10', 'd12'],
        'initiativeFormula': '2d6+0',
        'advancementModel': 'playbook_or_story',
        'genreFit': ['fallout', 'consequences', 'fiction_first'],
        'characterColumns': ['attributes', 'perks', 'skills'],
        'attributeLabel': 'Attributes',
        'attributes': {
            'scale': 'small_modifiers',
            'cap': 4,
            'labels': ['Might', 'Agility', 'Wits', 'Presence', 'Grit'],
            'derivedRule': 'attribute shifts mixed/strong outcomes',
            'influencedBy': ['history', 'role'],
        },
        'perkLabel': 'Perks / moves',
        'perkScale': {'cap': 3, 'advancement': 'playbook_or_milestone'},
        'skillLabel': 'Skills / move focus',
        'skillScale': {'mode': 'tags', 'cap': 3, 'linkedAttributeMultiplier': 1},
        'powerLabel': 'Powers',
        'powerScale': {'mode': 'optional', 'cap': 3},
        'resourceTracks': [
            {'id': 'health', 'label': 'Health', 'kind': 'harm_track', 'default': 8},
            {'id': 'fallout', 'label': 'Fallout', 'kind': 'pressure_track', 'default': 0},
        ],
        'ancestryFamilies': ['fantasy', 'tech', 'urban_gothic'],
        'defaultSpecies': ['Human'],
        'sheetPrinciple': 'Consequences matter as much as success, so the sheet stays legible and lightweight.',
    },
}


# v287 first-party reference rulesets intentionally inherit established sheet
# shapes.  This proves the rules contract on real playable systems before a
# larger abstraction effort and preserves compatibility with generated actors.
RULESET_PROFILE_LIBRARY['graphwrite_adventure'] = {
    **deepcopy(RULESET_PROFILE_LIBRARY['d20_light']),
    'id': 'graphwrite_adventure',
    'label': 'Graphwrite Adventure',
    'family': 'd20',
    'resolutionModel': 'roll_high_vs_dc',
    'targetNumberStyle': 'gm_adjustable_dc',
    'initiativeFormula': '1d20+0',
    'advancementModel': 'light_milestones',
    'genreFit': ['adventure', 'dungeon_expedition', 'structured_play'],
    'sheetPrinciple': 'A compact structured action sheet whose modifiers and targets remain subject to the GM ruling for the current fiction.',
}
RULESET_PROFILE_LIBRARY['graphwrite_freeform'] = {
    **deepcopy(RULESET_PROFILE_LIBRARY['edge_2d6']),
    'id': 'graphwrite_freeform',
    'label': 'Graphwrite Freeform',
    'family': '2d6',
    'resolutionModel': 'banded_success',
    'targetNumberStyle': 'fiction_first_optional_check',
    'initiativeFormula': '2d6+0',
    'advancementModel': 'story_milestones',
    'genreFit': ['fiction_first', 'investigation', 'social_play', 'narrative_campaign'],
    'sheetPrinciple': 'Free declaration comes first; attributes and skills are cues for optional checks, not a menu that constrains possible actions.',
}


RULESET_PROFILE_LIBRARY['graphwrite_investigation'] = {
    **deepcopy(RULESET_PROFILE_LIBRARY['investigator_d100']),
    'id': 'graphwrite_investigation',
    'label': 'Graphwrite Investigation',
    'genreFit': ['investigation', 'investigative_horror', 'procedural_mystery'],
    'resourceTracks': [
        {'id': 'health', 'label': 'Health', 'kind': 'harm_track', 'default': 10, 'max': 10},
        {'id': 'sanity', 'label': 'Stress / stability', 'kind': 'sanity_track', 'default': 55, 'max': 100},
        {'id': 'luck', 'label': 'Luck', 'kind': 'fortune_track', 'default': 50, 'max': 100},
    ],
    'sheetPrinciple': 'Evidence, uncertainty, time, stress, and access drive play; core clues remain reachable while rolls shape cost and certainty.',
}
RULESET_PROFILE_LIBRARY['graphwrite_gothic'] = {
    **deepcopy(RULESET_PROFILE_LIBRARY['gothic_hunger_d10']),
    'id': 'graphwrite_gothic',
    'label': 'Graphwrite Gothic',
    'genreFit': ['personal_horror', 'political_intrigue', 'urban_gothic', 'world_of_darkness_like'],
    'resourceTracks': [
        {'id': 'health', 'label': 'Health', 'kind': 'harm_track', 'default': 7, 'max': 7},
        {'id': 'willpower', 'label': 'Willpower', 'kind': 'willpower_track', 'default': 5, 'max': 5},
        {'id': 'hunger', 'label': 'Hunger', 'kind': 'hunger_track', 'default': 1, 'max': 5},
        {'id': 'humanity', 'label': 'Humanity', 'kind': 'moral_track', 'default': 7, 'max': 10},
    ],
    'sheetPrinciple': 'Desire, hunger, status, debts, secrets, and relationships drive a personal-political horror chronicle.',
}
RULESET_PROFILE_LIBRARY['graphwrite_edge'] = {
    **deepcopy(RULESET_PROFILE_LIBRARY['edge_2d6']),
    'id': 'graphwrite_edge',
    'label': 'Graphwrite Edge',
    'genreFit': ['cyberpunk', 'science_fiction', 'dark_industrial', 'steampunk', 'grim_medieval'],
    'resourceTracks': [
        {'id': 'health', 'label': 'Health', 'kind': 'harm_track', 'default': 8, 'max': 8},
        {'id': 'fallout', 'label': 'Fallout', 'kind': 'pressure_track', 'default': 0, 'max': 6},
        {'id': 'heat', 'label': 'Heat / alert', 'kind': 'pressure_track', 'default': 0, 'max': 6},
        {'id': 'survival', 'label': 'Supply / charges', 'kind': 'pressure_track', 'default': 4, 'max': 6},
    ],
    'sheetPrinciple': 'Mixed success, equipment, position, heat, trace, scarcity, and time pressure drive fast consequence-forward play.',
}


DEFAULT_RULESET_PROFILE = deepcopy(RULESET_PROFILE_LIBRARY['d20_light'])


FANTASY_ANCESTRIES = ['Human', 'Elf', 'Dwarf', 'Halfling', 'Half-Elf', 'Orc', 'Fair Folk']
URBAN_GOTHIC_LINEAGES = ['Vampire', 'Dhampir', 'Mortal retainer']
TECH_LINEAGES = ['Human', 'Synthetic', 'Hybrid', 'Infomorph']
EXTRATERRESTRIAL_LINEAGES = ['Human', 'Alien-origin', 'Hybrid envoy']


def canonical_role_type(role_type: str | None) -> str:
    key = str(role_type or '').strip() or 'player_human'
    key = ROLE_TYPE_ALIASES.get(key, key)
    return key if key in ACTOR_CATEGORY_DEFINITIONS else 'player_human'


def actor_category_record(role_type: str | None) -> dict[str, Any]:
    return deepcopy(ACTOR_CATEGORY_DEFINITIONS[canonical_role_type(role_type)])


def actor_category_catalog() -> list[dict[str, Any]]:
    return [deepcopy(ACTOR_CATEGORY_DEFINITIONS[key]) for key in ROLE_TYPE_ORDER]


def actor_kind_for_role_type(role_type: str | None) -> str:
    return str(actor_category_record(role_type).get('actorKind') or 'human')


def actor_bucket_for_role_type(role_type: str | None) -> str:
    return str(actor_category_record(role_type).get('bucket') or 'playerCharacters')


def canonical_rules_profile(ruleset_pack: PackRecord) -> dict[str, Any]:
    profile = deepcopy(RULESET_PROFILE_LIBRARY.get(ruleset_pack.id) or DEFAULT_RULESET_PROFILE)
    game = ruleset_pack.game if isinstance(ruleset_pack.game, dict) else {}
    family=(game.get('ruleContract') or {}).get('family')
    if ruleset_pack.id not in RULESET_PROFILE_LIBRARY and family:
        candidate=next((p for p in RULESET_PROFILE_LIBRARY.values() if p['family']==family),None)
        if candidate is None:raise ValueError('Famille de règles personnalisée inconnue.')
        profile=deepcopy(candidate)
    if isinstance(game.get('initiative'), dict) and game['initiative'].get('formula'):
        profile['initiativeFormula'] = str(game['initiative']['formula']) + '+0' if '+' not in str(game['initiative']['formula']) and '-' not in str(game['initiative']['formula']) else str(game['initiative']['formula'])
    if isinstance(game.get('harm'), dict) and game['harm'].get('maxHarm'):
        tracks = []
        for track in profile.get('resourceTracks') or []:
            copy = dict(track)
            if copy.get('id') == 'health':
                copy['default'] = int(game['harm'].get('maxHarm') or copy.get('default') or 0) * (2 if profile.get('family') == 'd20' else 1)
            tracks.append(copy)
        profile['resourceTracks'] = tracks
    profile['rulesetId'] = ruleset_pack.id
    profile['rulesetTitle'] = ruleset_pack.title
    profile['sceneTags'] = list(game.get('sceneTags') or [])
    profile['diceExpression'] = str(game.get('dice') or profile.get('primaryDie') or '')
    return profile


def rules_family_for_ruleset(ruleset_pack: PackRecord) -> str:
    return str(canonical_rules_profile(ruleset_pack).get('family') or 'd20')


def initiative_formula_for_ruleset(ruleset_pack: PackRecord) -> str:
    return str(canonical_rules_profile(ruleset_pack).get('initiativeFormula') or '1d20+0')


def ancestry_family_options(*, world_theme: str, rules_profile: dict[str, Any]) -> list[str]:
    requested = [str(item) for item in (rules_profile.get('ancestryFamilies') or []) if str(item)]
    rows: list[str] = []
    for family in requested or [world_theme]:
        if family == 'fantasy':
            rows.extend(FANTASY_ANCESTRIES)
        elif family == 'urban_gothic':
            rows.extend(URBAN_GOTHIC_LINEAGES)
        elif family in {'tech', 'transhuman'}:
            rows.extend(TECH_LINEAGES)
        elif family == 'extraterrestrial':
            rows.extend(EXTRATERRESTRIAL_LINEAGES)
        elif family == 'human_realist':
            rows.extend(['Human'])
        else:
            rows.extend([str(item) for item in (rules_profile.get('defaultSpecies') or ['Human']) if str(item)])
    if world_theme == 'transhuman' and 'Synthetic' not in rows:
        rows.extend(['Synthetic', 'Hybrid'])
    if world_theme == 'urban_gothic' and 'Vampire' not in rows:
        rows.append('Vampire')
    if world_theme == 'mythos':
        rows = ['Human'] + [item for item in rows if item != 'Human']
    unique: list[str] = []
    for row in rows:
        if row not in unique:
            unique.append(row)
    return unique or ['Human']
