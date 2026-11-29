from __future__ import annotations

import hashlib
import json
import random
import secrets
from copy import deepcopy
from typing import Any

from branch_demo.content import PackRecord, get_pack, list_catalog
from branch_demo.rules_profiles import actor_category_catalog, actor_category_record, actor_kind_for_role_type, ancestry_family_options, canonical_role_type, canonical_rules_profile

DEFAULT_ARCHETYPES_BY_WORLD = {
    'emberfall_low_fantasy': ['Scout', 'Warden', 'Village Mage', 'Healer', 'Relic Bearer'],
    'sunfall_realms_high_fantasy': ['Fighter', 'Rogue', 'Wizard', 'Cleric', 'Ranger', 'Paladin'],
    'grimreach_old_world': ['Mercenary', 'Roadwarden', 'Chirurgeon', 'Witch-Hunter', 'Rat-Catcher'],
    'voidfront_transhuman': ['Firewall Sentinel', 'Mesh Ghost', 'Salvage Diver', 'Habitat Mediator', 'Forked Analyst'],
    'imperium_night_sector': ['Acolyte', 'Hive Scavenger', 'Storm Trooper', 'Void Adept', 'Penal Veteran'],
    'black_lodge_mythos': ['Professor', 'Reporter', 'Investigator', 'Occult Dilettante', 'Doctor'],
    'velvet_nocturne_court': ['Court Envoy', 'Street Predator', 'Occult Broker', 'Night Detective', 'Fledgling'],
}
DEFAULT_LOOKS_BY_WORLD = {
    'fantasy': ['scarred', 'travel-worn', 'cloak-wrapped', 'mud-stained', 'bright-eyed'],
    'grimdark': ['scarred', 'mud-stained', 'powder-burned', 'threadbare', 'stern'],
    'transhuman': ['augmented', 'vac-scarred', 'glass-eyed', 'chrome-threaded', 'restless'],
    'mythos': ['rain-soaked', 'bookish', 'formal', 'sleep-deprived', 'severe'],
    'urban_gothic': ['elegant', 'pale', 'predatory', 'tattooed', 'immaculate'],
}
ROLE_PRIORITY = {
    'Fighter': 'might',
    'Paladin': 'presence',
    'Rogue': 'agility',
    'Ranger': 'agility',
    'Wizard': 'wits',
    'Cleric': 'presence',
    'Scout': 'agility',
    'Warden': 'grit',
    'Village Mage': 'wits',
    'Healer': 'presence',
    'Relic Bearer': 'grit',
    'Mercenary': 'might',
    'Roadwarden': 'grit',
    'Chirurgeon': 'wits',
    'Witch-Hunter': 'presence',
    'Rat-Catcher': 'agility',
    'Firewall Sentinel': 'wits',
    'Mesh Ghost': 'agility',
    'Salvage Diver': 'grit',
    'Habitat Mediator': 'presence',
    'Forked Analyst': 'wits',
    'Acolyte': 'presence',
    'Hive Scavenger': 'agility',
    'Storm Trooper': 'might',
    'Void Adept': 'wits',
    'Penal Veteran': 'grit',
    'Professor': 'wits',
    'Reporter': 'presence',
    'Investigator': 'wits',
    'Occult Dilettante': 'presence',
    'Doctor': 'wits',
    'Court Envoy': 'presence',
    'Street Predator': 'agility',
    'Occult Broker': 'wits',
    'Night Detective': 'grit',
    'Fledgling': 'might',
}
NAME_BANK = {
    'fantasy': ['Lyra', 'Tor', 'Maelin', 'Caed', 'Edda', 'Soren', 'Mira', 'Bram'],
    'grimdark': ['Hester', 'Ulm', 'Rika', 'Varn', 'Greta', 'Mikkel', 'Alda', 'Bruno'],
    'transhuman': ['Ilex', 'Kite', 'Nova', 'Cinder', 'Ari', 'Juno', 'Vale', 'Morrow'],
    'mythos': ['Ada', 'Vale', 'Ruth', 'Jonah', 'Edith', 'Marcus', 'Clara', 'Eli'],
    'urban_gothic': ['Sabine', 'Luz', 'Rook', 'Jonah', 'Celeste', 'Mara', 'Victor', 'Iris'],
}
STAT_KEYS = ('might', 'agility', 'wits', 'presence', 'grit')

SOCIAL_POSITIONS = {
    'fantasy': ['village notable', 'road family retainer', 'shrine apprentice', 'merchant dependent', 'border household child'],
    'grimdark': ['guild drudge', 'levy veteran', 'poorhouse survivor', 'licensed fixer', 'debtor under tithe'],
    'transhuman': ['licensed habitat citizen', 'mesh subcontractor', 'salvage claimant', 'registry dependent', 'forked labor specialist'],
    'mythos': ['junior academic', 'municipal employee', 'family dependent', 'freelance investigator', 'respectable club member'],
    'urban_gothic': ['court dependent', 'night courier', 'protected asset', 'favored intermediary', 'territory renter'],
}
FORMATIVE_EVENTS = {
    'fantasy': ['survived a failed oath expedition', 'saw a pact break in public', 'carried the wrong relic across a border', 'lost a patron during a famine escort'],
    'grimdark': ['lived through a bread riot', 'watched a tribunal invent a culprit', 'buried kin after a tax purge', 'survived plague quarantine by compromising someone'],
    'transhuman': ['woke after an identity rollback', 'survived habitat decompression', 'lost a fork in a registry dispute', 'exposed a maintenance lie too early'],
    'mythos': ['read a file that should not exist', 'saw a ritual site before the police arrived', 'survived a disappearance everyone denied', 'kept the wrong witness alive'],
    'urban_gothic': ['broke etiquette during a feeding debt', 'watched an old truce fail', 'was presented to the wrong court', 'survived a cleansing night by accepting patronage'],
}
OBLIGATIONS = {
    'fantasy': ['owes an oath to a road office', 'must protect a shrine ledger', 'supports family through dangerous travel', 'is bound by an old promise'],
    'grimdark': ['must keep a sibling fed', 'owes money to a local broker', 'is blackmailed by a sanction court', 'must deliver medicine that cannot wait'],
    'transhuman': ['must meet an air-budget quota', 'owes a favor to the mesh trust', 'is responsible for someone else’s continuity', 'must keep a station section operational'],
    'mythos': ['must preserve an archive before it disappears', 'owes loyalty to a compromised colleague', 'must protect someone marked by the case', 'is financially trapped by a patron circle'],
    'urban_gothic': ['owes prestation to a court', 'must protect a mortal contact', 'must keep a district truce intact', 'is bound by an invitation they cannot ignore'],
}
FEAR_BANK = {
    'fantasy': ['public disgrace', 'failing the road under their watch', 'old pacts waking again', 'becoming useless to their people'],
    'grimdark': ['audit, purge, or seizure', 'being left without supplies', 'mob justice', 'becoming the next official culprit'],
    'transhuman': ['deletion, rollback, or registry loss', 'air failure', 'being forked without consent', 'becoming dependent on hostile infrastructure'],
    'mythos': ['seeing the pattern clearly', 'institutional denial', 'becoming the only believable witness', 'contaminating others with knowledge'],
    'urban_gothic': ['public humiliation', 'court reprisal', 'hunger revealed in public', 'being cut off from sanctuary'],
}
SECRET_BANK = {
    'fantasy': ['once carried a forbidden relic', 'protected the wrong fugitive', 'knows which oath is false', 'benefited from an old betrayal'],
    'grimdark': ['denounced someone innocent', 'smuggles ration records', 'profited from a sanctioned theft', 'survived by abandoning someone'],
    'transhuman': ['uses an illegal fork', 'altered maintenance records', 'helped erase a citizen', 'holds a private access shard'],
    'mythos': ['possesses copied pages from the sealed archive', 'recognizes the symbol before it appears', 'knows the first witness lied', 'already dreams the final site'],
    'urban_gothic': ['owes blood to a rival domain', 'served the hidden patron once', 'knows who broke the old truce', 'fed where they should not have'],
}
LEVERAGE_BANK = {
    'fantasy': ['route access', 'oath testimony', 'shrine key', 'family reputation'],
    'grimdark': ['ration vouchers', 'buried evidence', 'dock access', 'dirt on a tax collector'],
    'transhuman': ['mesh credential', 'maintenance override', 'fork registry copy', 'transit authorization'],
    'mythos': ['archive fragment', 'police contact', 'club invitation', 'witness testimony'],
    'urban_gothic': ['court favor', 'feeding map', 'night transit key', 'keeper of scandal'],
}
VOICE_BANK = {
    'fantasy': ['speaks in careful oath-language', 'uses practical road terms', 'measures people by duty before charm'],
    'grimdark': ['keeps sentences short and defensive', 'speaks like someone used to punishment', 'uses price and ration metaphors'],
    'transhuman': ['frames problems as systems and failures', 'uses clipped procedural speech', 'defaults to latency and access language'],
    'mythos': ['circles the truth before naming it', 'sounds educated but frayed', 'avoids direct certainty even when convinced'],
    'urban_gothic': ['speaks with controlled courtesy', 'hides threats inside politeness', 'measures every sentence for status'],
}
RELATIONSHIP_BANK = {
    'strangers': ['know each other only by rumor or professional silhouette'],
    'thin_acquaintance': ['have crossed paths before without becoming intimate'],
    'linked_histories': ['survived the same bad night', 'served the same patron under different names', 'shared a failed job that still matters'],
    'shared_history': ['grew up under the same pressure', 'worked the same institution before it fractured', 'already know each other’s worst visible compromise'],
    'imposed_ties': ['were assigned together by a superior who expects results', 'inherit the same obligation dossier', 'are bound by the same contract and cannot decline separately'],
}
HIDDEN_OBJECTIVES = {
    'investigation': ['protect one witness before the truth goes public', 'secure the file that names your patron', 'steer blame toward the institution you hate most'],
    'heist': ['leave with a second object no one else expects', 'test whether a supposed ally is leaking the plan', 'ensure one rival never leaves the site cleanly'],
    'frontier_expedition': ['map the route for a private backer', 'claim one discovery before the company can catalog it', 'protect someone on the trail even if the expedition fails'],
    'occult_descent': ['delay the final revelation until you understand your own link to it', 'recover the ritual fragment tied to your family', 'make sure one truth dies with you if needed'],
    'warband': ['keep a named person alive despite orders', 'prove the command sabotage before the retreat', 'save the route, not the banner'],
    'survival': ['reach refuge with one hidden dependent', 'conceal a contamination or curse until a safer moment', 'trade tomorrow’s route for tonight’s survival without admitting it'],
    'court_intrigue': ['destroy one ledger before the wrong court reads it', 'secure recognition from a rival patron', 'force a controlled scandal that weakens your old master'],
    'generic': ['secure leverage before the dust settles', 'protect one person the others underestimate', 'leave with a truth you can spend later'],
}


def _world_theme(world_pack: PackRecord) -> str:
    world_id = world_pack.id
    genre=str((world_pack.game.get('frame') or {}).get('genre') or '')
    if genre in {'science_fiction','hard_science','cyberpunk'}:return 'transhuman'
    if genre in {'realistic','historical','steampunk'}:return 'mythos'
    if any(token in world_id for token in ('voidfront', 'transhuman')):
        return 'transhuman'
    if any(token in world_id for token in ('night_sector',)):
        return 'grimdark'
    if any(token in world_id for token in ('black_lodge',)):
        return 'mythos'
    if any(token in world_id for token in ('velvet_nocturne',)):
        return 'urban_gothic'
    if any(token in world_id for token in ('grimreach',)):
        return 'grimdark'
    return 'fantasy'


def _character_options_payload(world_pack: PackRecord, ruleset_pack: PackRecord) -> dict[str, Any]:
    world_game = world_pack.game if isinstance(world_pack.game, dict) else {}
    char_opts = world_game.get('characterOptions') if isinstance(world_game.get('characterOptions'), dict) else {}
    theme = _world_theme(world_pack)
    rules_profile = canonical_rules_profile(ruleset_pack)
    archetypes = list(char_opts.get('archetypes') or DEFAULT_ARCHETYPES_BY_WORLD.get(world_pack.id) or ['Adventurer'])
    looks = list(char_opts.get('looks') or DEFAULT_LOOKS_BY_WORLD.get(theme) or ['travel-worn'])
    species = list(char_opts.get('species') or ancestry_family_options(world_theme=theme, rules_profile=rules_profile) or ['Human'])
    archetypes=[str(a.get('label') or a.get('name')) if isinstance(a,dict) else str(a) for a in (char_opts.get('professions') or archetypes)]
    species=[str(a.get('label') or a.get('name')) if isinstance(a,dict) else str(a) for a in species]
    return {
        'archetypes': archetypes,
        'looks': looks,
        'species': species,
        'rulesFamily': str(rules_profile.get('family') or 'd20'),
        'rulesProfile': rules_profile,
        'actorCategories': actor_category_catalog(),
        'notes': f'{world_pack.title} with {ruleset_pack.title}',
    }


def list_character_options(world_id: str | None = None, ruleset_id: str | None = None) -> dict[str, Any]:
    catalog = list_catalog()
    selected_world = get_pack('worlds', world_id) if world_id else get_pack('worlds', catalog['worlds'][0]['id'])
    selected_ruleset = get_pack('rulesets', ruleset_id) if ruleset_id else get_pack('rulesets', catalog['rulesets'][0]['id'])
    return {
        'worlds': catalog['worlds'],
        'rulesets': catalog['rulesets'],
        'selectedWorld': selected_world.catalog_row(),
        'selectedRuleset': selected_ruleset.catalog_row(),
        'actorCategories': actor_category_catalog(),
        'options': _character_options_payload(selected_world, selected_ruleset),
    }


def _base_stat_line(primary: str, secondary: str) -> dict[str, int]:
    stats = {key: 0 for key in STAT_KEYS}
    stats[primary] = 2
    stats[secondary] = 2
    for key in STAT_KEYS:
        if key not in {primary, secondary}:
            stats[key] = 1
            break
    return stats


def _rules_adjusted_stats(stats: dict[str, int], ruleset_pack: PackRecord) -> dict[str, int]:
    adjusted = {key: int(stats.get(key, 1)) for key in STAT_KEYS}
    if ruleset_pack.id in {'investigator_d100', 'graphwrite_investigation'}:
        adjusted['grit'] = max(0, adjusted['grit'])
    elif ruleset_pack.id == 'rapid_d6':
        adjusted['grit'] = min(3, adjusted['grit'] + 1)
    elif ruleset_pack.id in {'gothic_hunger_d10', 'graphwrite_gothic'}:
        adjusted['presence'] = min(5, adjusted['presence'] + 1)
    return adjusted


def _derived_rule_values(stats: dict[str, int], ruleset_pack: PackRecord) -> dict[str, Any]:
    if ruleset_pack.id in {'investigator_d100', 'graphwrite_investigation'}:
        return {key: 20 + value * 15 for key, value in stats.items()}
    if ruleset_pack.id == 'rapid_d6':
        return {key: max(1, value) for key, value in stats.items()}
    if ruleset_pack.id == 'gothic_hunger_d10':
        return {key: min(5, max(1, value + 1)) for key, value in stats.items()}
    return {key: value for key, value in stats.items()}


def _resource_tracks_from_profile(rules_profile: dict[str, Any]) -> list[dict[str, Any]]:
    tracks: list[dict[str, Any]] = []
    for row in (rules_profile.get('resourceTracks') or []):
        if not isinstance(row, dict):
            continue
        current_default = int(row.get('default') or 0)
        maximum = int(row.get('max') if row.get('max') is not None else current_default)
        current = current_default if row.get('id') in {'hunger', 'fallout', 'heat', 'trace'} else min(maximum, current_default)
        tracks.append({
            'id': str(row.get('id') or 'track'),
            'label': str(row.get('label') or row.get('id') or 'Track'),
            'kind': str(row.get('kind') or 'track'),
            'current': current,
            'max': maximum,
        })
    return tracks


_SKILL_BANK = {
    'heroic_d20': {
        'combat': [('Athletics', 'Strength'), ('Melee', 'Strength'), ('Marksmanship', 'Dexterity')],
        'utility': [('Stealth', 'Dexterity'), ('Insight', 'Wisdom'), ('Arcana', 'Intelligence'), ('Persuasion', 'Charisma')],
        'powers': ['Spellcasting', 'Channel Divinity', 'Hunter trick', 'Rage', 'Sacred oath'],
        'perks': ['Tough', 'Alert', 'Lucky', 'Sharpshooter', 'Ritual Adept'],
    },
    'investigator_percentile': {
        'combat': [('Brawl', 'Strength'), ('Firearms', 'Dexterity'), ('Dodge', 'Dexterity')],
        'utility': [('Library Use', 'Education'), ('Spot Hidden', 'Intelligence'), ('Psychology', 'Power'), ('Persuade', 'Appearance')],
        'powers': ['Occult rite', 'Forbidden formula', 'Protective charm'],
        'perks': ['Trusted contact', 'Professional license', 'Strong nerves', 'Field notebook'],
    },
    'gothic_hunger_pool': {
        'combat': [('Brawl', 'Strength'), ('Firearms', 'Dexterity'), ('Awareness', 'Wits')],
        'utility': [('Etiquette', 'Charisma'), ('Subterfuge', 'Manipulation'), ('Insight', 'Wits'), ('Streetwise', 'Wits')],
        'powers': ['Discipline trick', 'Predator edge', 'Blood surge'],
        'perks': ['Haven contact', 'Status', 'Mawla', 'Retainer'],
    },
    'quickplay_d6': {
        'combat': [('Attack', 'Might'), ('Defense', 'Agility')],
        'utility': [('Search', 'Wits'), ('Parley', 'Presence'), ('Resist', 'Grit')],
        'powers': ['Signature move'],
        'perks': ['Quick learner', 'Tough luck', 'Traveler'],
    },
    'momentum_2d6': {
        'combat': [('Strike', 'Might'), ('Under fire', 'Grit')],
        'utility': [('Read a situation', 'Wits'), ('Fast talk', 'Presence'), ('Act unseen', 'Agility')],
        'powers': ['Playbook move'],
        'perks': ['Crew edge', 'Contingency', 'Backup plan'],
    },
}


def _rules_profile_key(rules_profile: dict[str, Any]) -> str:
    key = str(rules_profile.get('id') or 'heroic_d20')
    return {
        'graphwrite_investigation': 'investigator_percentile',
        'graphwrite_gothic': 'gothic_hunger_pool',
        'graphwrite_edge': 'momentum_2d6',
        'graphwrite_adventure': 'heroic_d20',
        'graphwrite_freeform': 'momentum_2d6',
    }.get(key, key)


_ATTRIBUTE_MAP = {
    'd20': [('Strength', 'might', 4), ('Dexterity', 'agility', 4), ('Constitution', 'grit', 4), ('Intelligence', 'wits', 4), ('Wisdom', 'presence', 2), ('Charisma', 'presence', 4)],
    'd100': [('Strength', 'might', 15), ('Constitution', 'grit', 15), ('Power', 'presence', 15), ('Dexterity', 'agility', 15), ('Appearance', 'presence', 10), ('Size', 'might', 10), ('Intelligence', 'wits', 15), ('Education', 'wits', 10)],
    'd10_pool': [('Strength', 'might', 1), ('Dexterity', 'agility', 1), ('Stamina', 'grit', 1), ('Charisma', 'presence', 1), ('Manipulation', 'presence', 1), ('Composure', 'grit', 1), ('Intelligence', 'wits', 1), ('Wits', 'wits', 1), ('Resolve', 'grit', 1)],
    'd6': [('Might', 'might', 1), ('Agility', 'agility', 1), ('Wits', 'wits', 1), ('Presence', 'presence', 1), ('Grit', 'grit', 1)],
    '2d6': [('Might', 'might', 1), ('Agility', 'agility', 1), ('Wits', 'wits', 1), ('Presence', 'presence', 1), ('Grit', 'grit', 1)],
}


def _build_sheet_attributes(*, rules_profile: dict[str, Any], stats: dict[str, int], species: str, category: dict[str, Any], role_seed: int) -> list[dict[str, Any]]:
    family = str(rules_profile.get('family') or 'd20')
    cap = int(((rules_profile.get('attributes') or {}).get('cap') or 5))
    age_shift = 1 if role_seed % 3 == 0 else 0
    rows: list[dict[str, Any]] = []
    for label, stat_key, factor in _ATTRIBUTE_MAP.get(family, _ATTRIBUTE_MAP['d20']):
        base = int(stats.get(stat_key, 1))
        value = base * factor
        if label in {'Wisdom', 'Resolve', 'Education'}:
            value += age_shift
        if species in {'Elf', 'Fair Folk'} and label in {'Dexterity', 'Charisma'}:
            value += 1 if family != 'd100' else 5
        if species in {'Dwarf', 'Orc'} and label in {'Strength', 'Constitution', 'Stamina'}:
            value += 1 if family != 'd100' else 5
        if species in {'Synthetic', 'Hybrid'} and label in {'Intelligence', 'Wits', 'Education'}:
            value += 1 if family != 'd100' else 5
        if category.get('id') == 'antagonist' and label in {'Manipulation', 'Resolve', 'Wits', 'Charisma'}:
            value += 1 if family != 'd100' else 5
        if family == 'd100':
            value = max(5, min(cap, value + 35))
        else:
            value = max(1, min(cap, value))
        rows.append({'name': label, 'value': value, 'cap': cap})
    return rows


def _build_sheet_skills(*, rules_profile: dict[str, Any], category: dict[str, Any], archetype: str, stats: dict[str, int], rng: random.Random) -> list[dict[str, Any]]:
    key = _rules_profile_key(rules_profile)
    bank = _SKILL_BANK.get(key) or _SKILL_BANK['heroic_d20']
    cap = int(((rules_profile.get('skillScale') or {}).get('cap') or 5))
    mode = str((rules_profile.get('skillScale') or {}).get('mode') or 'dots')
    rows: list[dict[str, Any]] = []
    candidates = list(bank['combat']) + list(bank['utility'])
    rng.shuffle(candidates)
    for idx, (name, linked) in enumerate(candidates[: min(6, len(candidates))]):
        base = 1 + (1 if idx < 2 else 0)
        if category.get('importance') in {'major', 'player', 'antagonist'} and idx < 3:
            base += 1
        if mode == 'percentile':
            value = min(cap, 20 + base * 15)
        elif mode == 'bonus':
            value = min(cap, base + 1)
        else:
            value = min(cap, base)
        rows.append({'name': name, 'linkedAttribute': linked, 'value': value, 'cap': cap})
    return rows


def _build_sheet_perks(*, rules_profile: dict[str, Any], category: dict[str, Any], archetype: str, rng: random.Random) -> list[dict[str, Any]]:
    key = _rules_profile_key(rules_profile)
    bank = list((_SKILL_BANK.get(key) or _SKILL_BANK['heroic_d20']).get('perks') or [])
    rng.shuffle(bank)
    cap = int(((rules_profile.get('perkScale') or {}).get('cap') or 3))
    count = 2 if category.get('importance') in {'player', 'major', 'antagonist'} else 1
    rows: list[dict[str, Any]] = []
    for item in bank[:count]:
        rows.append({'name': item, 'rank': 1, 'cap': cap, 'source': 'history_or_role'})
    if archetype and count > 1:
        rows.append({'name': f'{archetype} training', 'rank': 1, 'cap': cap, 'source': 'archetype'})
    return rows[: max(1, count)]


_POWER_HINTS = {
    'Wizard': 'Arcane spell',
    'Village Mage': 'Charm or hex',
    'Void Adept': 'Warp rite',
    'Occult Broker': 'Occult favor',
    'Fledgling': 'Blood trick',
    'Court Envoy': 'Presence trick',
    'Street Predator': 'Predatory edge',
}


def _build_sheet_powers(*, rules_profile: dict[str, Any], category: dict[str, Any], archetype: str, theme: str, rng: random.Random) -> list[dict[str, Any]]:
    columns = [str(item) for item in (rules_profile.get('characterColumns') or []) if str(item)]
    if 'powers' not in columns:
        return []
    key = _rules_profile_key(rules_profile)
    bank = list((_SKILL_BANK.get(key) or _SKILL_BANK['heroic_d20']).get('powers') or [])
    hint = _POWER_HINTS.get(archetype) or (bank[0] if bank else '')
    cap = int(((rules_profile.get('powerScale') or {}).get('cap') or 3))
    if key == 'investigator_percentile' and theme != 'mythos':
        return []
    if key == 'gothic_hunger_pool' and category.get('tableRole') == 'player_character':
        return [{'name': hint or 'Discipline trick', 'rating': 1, 'cap': cap, 'kind': 'active'}]
    if archetype in _POWER_HINTS or theme in {'fantasy', 'urban_gothic'}:
        return [{'name': hint or (bank[0] if bank else 'Power'), 'rating': 1, 'cap': cap, 'kind': 'active'}]
    return []


_TAXONOMY_NOTES = {
    'player_human': 'Human-controlled protagonist slot. Safe to replace with AI without rewriting the sheet.',
    'player_ai': 'AI-controlled protagonist slot. Safe to hand over to a human player mid-campaign.',
    'npc_figure_support': 'Light support NPC used for color, witness logic, or minor help.',
    'npc_figure_threat': 'Light hostile NPC used for obstruction, pressure, or cannon-fodder style danger.',
    'npc_major_support': 'Major allied NPC with a stronger biography and longer campaign footprint.',
    'npc_major_threat': 'Major threatening NPC with room for recurring scenes or faction leverage.',
    'antagonist': 'Primary hostile pole or apex pressure-carrier.',
}


def _build_rules_sheet(*, rules_profile: dict[str, Any], stats: dict[str, int], species: str, category: dict[str, Any], archetype: str, theme: str, rng: random.Random) -> dict[str, Any]:
    attributes = _build_sheet_attributes(rules_profile=rules_profile, stats=stats, species=species, category=category, role_seed=rng.randint(0, 999))
    skills = _build_sheet_skills(rules_profile=rules_profile, category=category, archetype=archetype, stats=stats, rng=rng)
    perks = _build_sheet_perks(rules_profile=rules_profile, category=category, archetype=archetype, rng=rng)
    powers = _build_sheet_powers(rules_profile=rules_profile, category=category, archetype=archetype, theme=theme, rng=rng)
    return {
        'profileId': str(rules_profile.get('id') or ''),
        'profileLabel': str(rules_profile.get('label') or ''),
        'family': str(rules_profile.get('family') or ''),
        'resolutionModel': str(rules_profile.get('resolutionModel') or ''),
        'primaryDie': str(rules_profile.get('primaryDie') or ''),
        'supportDice': list(rules_profile.get('supportDice') or []),
        'columns': list(rules_profile.get('characterColumns') or []),
        'attributeLabel': str(rules_profile.get('attributeLabel') or 'Attributes'),
        'perkLabel': str(rules_profile.get('perkLabel') or 'Perks'),
        'skillLabel': str(rules_profile.get('skillLabel') or 'Skills'),
        'powerLabel': str(rules_profile.get('powerLabel') or 'Powers'),
        'attributes': attributes,
        'perks': perks,
        'skills': skills,
        'powers': powers,
        'resourceTracks': _resource_tracks_from_profile(rules_profile),
        'taxonomyNote': _TAXONOMY_NOTES.get(str(category.get('id') or ''), ''),
    }


def _portrait_svg(name: str, *, archetype: str, look: str, species: str, theme: str) -> str:
    palette = {
        'fantasy': ('#f7e6b5', '#3f2d1f', '#b36a2e', '#1f140c'),
        'grimdark': ('#d8c7b0', '#2f2b2a', '#6f4a32', '#140f0c'),
        'transhuman': ('#cfe7ff', '#173048', '#5dd3ff', '#0d1620'),
        'mythos': ('#d8d6cf', '#2b3440', '#6a7b7e', '#11161d'),
        'urban_gothic': ('#f1d9e9', '#2d1426', '#9a355f', '#120910'),
    }[theme]
    skin, line, accent, bg = palette
    initials = ''.join(part[:1] for part in name.split()[:2]).upper() or 'PC'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">
  <rect width="240" height="240" fill="{bg}" />
  <rect x="18" y="18" width="204" height="204" rx="10" fill="none" stroke="{accent}" stroke-width="2" stroke-dasharray="6 4" />
  <circle cx="120" cy="92" r="40" fill="{skin}" stroke="{line}" stroke-width="4" />
  <path d="M78 168 C95 145,145 145,162 168 L162 208 L78 208 Z" fill="{accent}" stroke="{line}" stroke-width="4" />
  <path d="M94 88 Q120 58 146 88" fill="none" stroke="{line}" stroke-width="4" />
  <circle cx="104" cy="96" r="4" fill="{line}" /><circle cx="136" cy="96" r="4" fill="{line}" />
  <path d="M108 116 Q120 126 132 116" fill="none" stroke="{line}" stroke-width="3" />
  <text x="120" y="34" font-family="monospace" font-size="16" text-anchor="middle" fill="{accent}">{archetype}</text>
  <text x="120" y="226" font-family="monospace" font-size="14" text-anchor="middle" fill="{skin}">{look} · {species}</text>
  <text x="120" y="152" font-family="monospace" font-size="22" text-anchor="middle" fill="{line}">{initials}</text>
</svg>'''


def _pack_culture(world_pack: PackRecord) -> dict[str, str]:
    game = world_pack.game if isinstance(getattr(world_pack, 'game', None), dict) else {}
    frame = game.get('frame') if isinstance(game.get('frame'), dict) else {}
    theme = _world_theme(world_pack)
    genre = {
        'fantasy': 'fantasy',
        'grimdark': 'grim_fantasy',
        'transhuman': 'transhuman_scifi',
        'mythos': 'mythos_horror',
        'urban_gothic': 'urban_gothic',
    }.get(theme, str(frame.get('genre') or theme or 'fantasy'))
    return {
        'language': str(frame.get('language') or game.get('language') or 'fr'),
        'genre': genre,
        'era': str(frame.get('era') or 'medieval'),
        'tone': str(frame.get('tone') or 'heroic'),
        'worldId': str(getattr(world_pack, 'id', None) or 'world'),
    }


def _choose_name(
    theme: str,
    rng: random.Random,
    used: set[str],
    fallback_prefix: str,
    *,
    language: str = 'fr',
    genre: str = 'fantasy',
    era: str = 'medieval',
    tone: str = 'heroic',
    world_id: str = 'world',
    identity: str = '',
    ledger: Any | None = None,
    reserved: set[str] | None = None,
) -> str:
    """Compose a person name from table language + local culture; never reuse reserved full names."""
    from branch_demo.world_naming import WorldNameLedger
    naming = ledger if ledger is not None else WorldNameLedger(
        seed=rng.randint(1, 10_000_000),
        language=language,
        genre=genre,
        era=era,
        tone=tone,
    )
    blocked = {str(u).casefold() for u in used}
    blocked |= {str(u).casefold() for u in (reserved or set()) if str(u).strip()}
    for prior in blocked:
        naming.used.add(prior)
    eid = identity or f'charstudio:{world_id}:{fallback_prefix}:{len(used)}:{rng.randint(1, 10_000_000)}'
    for attempt in range(48):
        name = naming.name(
            f'{eid}:try{attempt}', kind='person', role=fallback_prefix, function=fallback_prefix,
        )
        if name.casefold() not in blocked:
            used.add(name)
            return name
    value = naming.name(f'{eid}:fallback', kind='person', role=fallback_prefix)
    used.add(value)
    return value


def generate_characters(
    *,
    world_pack: PackRecord,
    ruleset_pack: PackRecord,
    count: int,
    role_type: str = 'player',
    archetype: str = '',
    seed: int | None = None,
    names: list[str] | None = None,
    language: str | None = None,
    naming_ledger: dict[str, Any] | None = None,
    reserved_names: list[str] | None = None,
    creation_nonce: str | None = None,
) -> list[dict[str, Any]]:
    """Draw each new inhabitant from their identity in this world.

    - ``seed`` set → deterministic for that world identity.
    - ``seed`` omitted → fresh draw (two successive creations differ).
    - ``reserved_names`` blocks reassigning full names of important NPCs already met
      when the same table starts an independent world.
    """
    culture = _pack_culture(world_pack)
    lang = str(language or culture['language'] or 'fr')
    # Never collapse "no seed" onto Random(0) — that made 2731/2732 share the same three NPCs.
    if seed is None:
        draw_seed = secrets.randbelow(2**31 - 1) + 1
        deterministic = False
    else:
        draw_seed = int(seed)
        deterministic = True
    nonce = str(creation_nonce or '')
    if not deterministic and not nonce:
        nonce = secrets.token_hex(4)
    options = _character_options_payload(world_pack, ruleset_pack)
    theme = _world_theme(world_pack)
    rules_profile = dict(options.get('rulesProfile') or canonical_rules_profile(ruleset_pack))
    category = actor_category_record(role_type)
    canonical_role = canonical_role_type(role_type)
    actor_kind = actor_kind_for_role_type(canonical_role)
    used_names: set[str] = set()
    reserved = {str(n).strip() for n in (reserved_names or []) if str(n).strip()}
    from branch_demo.world_naming import WorldNameLedger
    ledger = WorldNameLedger.from_snapshot(naming_ledger) if isinstance(naming_ledger, dict) and naming_ledger else WorldNameLedger(
        seed=draw_seed,
        language=lang,
        genre=culture['genre'],
        era=culture['era'],
        tone=culture['tone'],
    )
    rows: list[dict[str, Any]] = []
    archetypes = options['archetypes']
    looks = options['looks']
    species_rows = options['species']
    fallback_role = 'player character' if category.get('tableRole') == 'player_character' else ('antagonist' if category.get('tableRole') == 'antagonist' else 'npc')
    for idx in range(max(0, count)):
        person_rng = _derived_rng(draw_seed, 'person', culture['worldId'], role_type, archetype or '', idx, nonce)
        chosen_arch = archetype or archetypes[idx % len(archetypes)]
        primary = ROLE_PRIORITY.get(chosen_arch, 'wits')
        secondary = 'grit' if primary != 'grit' else 'presence'
        base = _base_stat_line(primary, secondary)
        stats = _rules_adjusted_stats(base, ruleset_pack)
        name = str((names or [None] * count)[idx] or '').strip() if names and idx < len(names) else ''
        if not name:
            prefix = 'Antagonist' if canonical_role == 'antagonist' else ('Companion' if canonical_role == 'player_ai' else 'Character')
            identity = f"charstudio:{culture['worldId']}:{canonical_role}:{chosen_arch}:{idx}:{nonce or draw_seed}"
            name = _choose_name(
                theme, person_rng, used_names, prefix,
                language=lang, genre=culture['genre'], era=culture['era'], tone=culture['tone'],
                world_id=culture['worldId'], identity=identity, ledger=ledger, reserved=reserved,
            )
        rng = person_rng  # looks/species still drawn per identity
        look = looks[idx % len(looks)]
        species = species_rows[idx % len(species_rows)]
        inventory = []
        world_items = list((world_pack.game or {}).get('startingInventory') or [])[:2]
        if chosen_arch in {'Wizard', 'Village Mage', 'Void Adept', 'Occult Broker'}:
            inventory.append('focus charm' if theme != 'transhuman' else 'cortical key')
        elif chosen_arch in {'Rogue', 'Mesh Ghost', 'Street Predator'}:
            inventory.append('lock picks')
        elif chosen_arch in {'Doctor', 'Healer', 'Chirurgeon'}:
            inventory.append('medical kit')
        elif chosen_arch in {'Court Envoy', 'Fledgling'}:
            inventory.append('sealed ledger')
        else:
            inventory.append('field kit')
        inventory.extend(item for item in world_items if item not in inventory)
        rules_sheet = _build_rules_sheet(rules_profile=rules_profile, stats=stats, species=species, category=category, archetype=chosen_arch, theme=theme, rng=rng)
        resources = deepcopy(rules_sheet.get('resourceTracks') or [])
        person_id = f'{canonical_role}_{culture["worldId"]}_{idx + 1}_{draw_seed & 0xffff:x}'
        rows.append({
            'id': person_id,
            'name': name,
            'role': fallback_role,
            'archetype': chosen_arch,
            'look': look,
            'species': species,
            'type': actor_kind,
            'actorCategory': canonical_role,
            'actorCategoryLabel': str(category.get('label') or canonical_role),
            'actorKind': actor_kind,
            'actorAlignment': str(category.get('alignment') or ''),
            'actorImportance': str(category.get('importance') or ''),
            'controlMode': str(category.get('controlMode') or actor_kind),
            'swapCompatibleWith': list(category.get('swapCompatibleWith') or []),
            'controlSwapReady': bool(category.get('tableRole') == 'player_character'),
            'stats': deepcopy(stats),
            'derivedStats': _derived_rule_values(stats, ruleset_pack),
            'rulesProfile': deepcopy(rules_profile),
            'rulesSheet': rules_sheet,
            'resources': resources,
            'inventory': inventory[:6],
            'portraitSvg': _portrait_svg(name, archetype=chosen_arch, look=look, species=species, theme=theme),
            'voice': 'steady',
            'policy': ROLE_PRIORITY.get(chosen_arch, 'wits').replace('presence', 'parley').replace('agility', 'sneak').replace('might', 'attack').replace('wits', 'search').replace('grit', 'resist'),
            'tags': [theme, chosen_arch.lower().replace(' ', '_'), canonical_role, lang],
            'worldId': culture['worldId'],
            'culture': {'language': lang, 'genre': culture['genre'], 'era': culture['era']},
            'drawSeed': draw_seed,
        })
    from branch_demo import character_rules as cr
    ctx=cr.catalog(world_pack)
    if archetype and not any(r['label']==archetype for r in ctx['roles']):raise ValueError('Métier indisponible dans ce monde.')
    bucket='humans' if actor_kind=='human' else 'aiPlayers' if actor_kind=='ai' else 'npcs'
    plan=cr.party_plan(ctx,len(rows) if bucket=='humans' else 0,len(rows) if bucket=='aiPlayers' else 0,False)
    cast_rows = cr.cast({bucket:rows},ruleset_pack,ctx,plan,{},int(draw_seed))[bucket]
    # Attach ledger snapshot so save/resume can restore assigned names.
    for row in cast_rows:
        if isinstance(row, dict):
            row['namingLedger'] = ledger.snapshot()
    return cast_rows


def _foundries(world_pack: PackRecord, scenario_pack: PackRecord | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    world_foundry = (world_pack.game or {}).get('worldFoundry') if isinstance((world_pack.game or {}).get('worldFoundry'), dict) else {}
    if scenario_pack is None:
        return world_foundry, {}
    campaign_foundry = (scenario_pack.game or {}).get('campaignFoundry') if isinstance((scenario_pack.game or {}).get('campaignFoundry'), dict) else {}
    return world_foundry, campaign_foundry


def _derived_rng(seed: int, *parts: Any) -> random.Random:
    material = ':'.join(str(part or '') for part in parts)
    digest = hashlib.sha256(material.encode('utf-8')).hexdigest()[:16]
    return random.Random(int(digest, 16) ^ int(seed or 0))


def _pick(rows: list[Any], rng: random.Random, default: Any) -> Any:
    clean = [row for row in rows if row not in (None, '')]
    return rng.choice(clean) if clean else default


def _theme_bank(theme: str, bank: dict[str, list[str]]) -> list[str]:
    return list(bank.get(theme) or bank['fantasy'])


def build_world_bound_npc_biography(*, world_pack: PackRecord, scenario_pack: PackRecord | None, actor: dict[str, Any], seed: int, index: int = 0) -> dict[str, Any]:
    theme = _world_theme(world_pack)
    world_foundry, campaign_foundry = _foundries(world_pack, scenario_pack)
    rng = _derived_rng(seed, 'npc_bio', world_pack.id, getattr(scenario_pack, 'id', ''), actor.get('id'), index)
    regions = [row for row in (world_foundry.get('regions') or []) if isinstance(row, dict)]
    factions = [row for row in (world_foundry.get('factions') or []) if isinstance(row, dict)]
    fronts = [row for row in (campaign_foundry.get('fronts') or []) if isinstance(row, dict)]
    entry_frames = [row for row in (campaign_foundry.get('entryFrames') or []) if isinstance(row, dict)]
    lead_web = [row for row in (campaign_foundry.get('leadWeb') or []) if isinstance(row, dict)]
    world_institutions = list(world_foundry.get('institutions') or [])
    origin = _pick([str((row or {}).get('name') or '') for row in regions], rng, 'the current district')
    social_position = _pick(_theme_bank(theme, SOCIAL_POSITIONS), rng, 'local dependent')
    institutional_tie = _pick(world_institutions + [str((row or {}).get('name') or '') for row in factions], rng, 'local institution')
    formative_event = _pick(_theme_bank(theme, FORMATIVE_EVENTS), rng, 'survived a structural collapse they still do not fully explain')
    present_obligation = _pick(_theme_bank(theme, OBLIGATIONS), rng, 'must keep a fragile obligation intact')
    fear = _pick(_theme_bank(theme, FEAR_BANK), rng, 'exposure')
    secret = _pick(_theme_bank(theme, SECRET_BANK), rng, 'knows more than they have admitted')
    leverage = _pick(_theme_bank(theme, LEVERAGE_BANK), rng, 'a practical key someone else needs')
    faction_row = _pick(factions, rng, {'name': institutional_tie, 'agenda': 'retain leverage'})
    front_row = _pick(fronts, rng, {'name': 'Local pressure', 'drive': 'hold leverage'})
    lead = _pick(lead_web, rng, {'playerView': 'the wrong witness appears again', 'hiddenMeaning': 'the pressure is connected'})
    entry = _pick(entry_frames, rng, {'site': 'shared location'})
    scenario_reason = f"They intersect the scenario now because {str(lead.get('playerView') or 'the visible trouble touched their obligations')} around {str(entry.get('site') or origin)}."
    wants_from_pcs = _pick([
        'protection long enough to survive first contact',
        'deniable help that keeps their name out of the record',
        'a proof the institution cannot erase',
        'someone willing to carry the practical risk instead of them',
    ], rng, 'someone willing to believe them before the pressure closes')
    hides_from_pcs = _pick([
        f"They hide that they are tied to {str(faction_row.get('name') or institutional_tie)}.",
        f"They hide that {secret}.",
        f"They hide how directly {str(front_row.get('name') or 'the front')} profits from their silence.",
    ], rng, 'They hide that they have already compromised once.')
    voice_cues = _pick(_theme_bank(theme, VOICE_BANK), rng, 'speaks carefully and avoids direct certainty')
    payload = {
        'origin': origin,
        'socialPosition': social_position,
        'institutionalTie': institutional_tie,
        'formativeEvent': formative_event,
        'presentObligation': present_obligation,
        'fear': fear,
        'secret': secret,
        'leverage': leverage,
        'relationToFaction': str(faction_row.get('name') or institutional_tie),
        'relationToFront': str(front_row.get('name') or 'Local pressure'),
        'scenarioIntersection': scenario_reason,
        'wantsFromPCs': wants_from_pcs,
        'hidesFromPCs': hides_from_pcs,
        'voiceCues': voice_cues,
        'worldTheme': theme,
        'worldDependence': f"{origin}; {institutional_tie}; {str(front_row.get('name') or 'Local pressure')}.",
    }
    payload['summaryText'] = summarize_npc_biography(payload, actor_name=str(actor.get('name') or 'This NPC'))
    return payload


def summarize_npc_biography(payload: dict[str, Any], *, actor_name: str = 'This NPC') -> str:
    return ' '.join(part for part in [
        f"{actor_name} comes from {payload.get('origin')} as a {payload.get('socialPosition')} tied to {payload.get('institutionalTie')}.",
        f"They were shaped when they {payload.get('formativeEvent')} and now {payload.get('presentObligation')}.",
        f"They fear {payload.get('fear')}, conceal that they {payload.get('secret')}, and keep leverage through {payload.get('leverage')}.",
        f"Right now they need the PCs because {payload.get('scenarioIntersection')}.",
        f"They want {payload.get('wantsFromPCs')} but hide this: {payload.get('hidesFromPCs')}.",
        f"Voice cues: {payload.get('voiceCues')}."
    ] if str(part).strip())


def enrich_npc_rows_with_histories(*, world_pack: PackRecord, scenario_pack: PackRecord | None, rows: list[dict[str, Any]], seed: int) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for idx, actor in enumerate(rows):
        row = deepcopy(actor)
        payload = build_world_bound_npc_biography(world_pack=world_pack, scenario_pack=scenario_pack, actor=row, seed=seed, index=idx)
        row['biographyPayload'] = payload
        existing = str(row.get('biography') or '').strip()
        row['biography'] = existing or str(payload.get('summaryText') or '')
        row['voice'] = str(row.get('voice') or payload.get('voiceCues') or 'steady')
        row['tags'] = list(dict.fromkeys([*(row.get('tags') or []), 'world_bound_npc']))
        enriched.append(row)
    return enriched


def _pc_component_prompts(payload: dict[str, Any]) -> list[str]:
    return [
        f"Origin: {payload.get('origin')}",
        f"Previous role: {payload.get('previousOccupation')}",
        f"Tie: {payload.get('personalTie')}",
        f"Debt or duty: {payload.get('debtDutyOath')}",
        f"Wound or absence: {payload.get('woundOrAbsence')}",
        f"Visible motive: {payload.get('visibleMotive')}",
        f"Reason to stay: {payload.get('reasonToRemain')}",
        f"Possible rumor: {payload.get('rumor')}",
    ]


def build_player_biography_payload(
    *,
    world_pack: PackRecord,
    scenario_pack: PackRecord | None,
    actor: dict[str, Any],
    seed: int,
    index: int,
    authorship_mode: str,
    provision_mode: str,
    relationship_mode: str,
    secret_objective_mode: str,
    secret_reveal_mode: str,
    private_briefing_mode: str,
    relationship_drama_mode: str,
    simple_character_profile: str,
    personal_history_mode: str,
    personal_history_intensity: str,
    adversity_mode: str,
    adversity_intensity: str,
    adversity_scope: str,
    player_biography_submission_mode: str,
) -> dict[str, Any]:
    theme = _world_theme(world_pack)
    world_foundry, campaign_foundry = _foundries(world_pack, scenario_pack)
    scenario_axes = campaign_foundry.get('scenarioAxes') if isinstance(campaign_foundry.get('scenarioAxes'), dict) else {}
    skeleton = str((scenario_axes.get('skeletonType') or 'generic')).strip() or 'generic'
    rng = _derived_rng(seed, 'pc_bio', world_pack.id, getattr(scenario_pack, 'id', ''), actor.get('id'), index, authorship_mode, provision_mode, relationship_mode, secret_objective_mode, secret_reveal_mode, private_briefing_mode, relationship_drama_mode, simple_character_profile, personal_history_mode, personal_history_intensity, adversity_mode, adversity_intensity, adversity_scope, player_biography_submission_mode)
    regions = [row for row in (world_foundry.get('regions') or []) if isinstance(row, dict)]
    factions = [row for row in (world_foundry.get('factions') or []) if isinstance(row, dict)]
    entry_frames = [row for row in (campaign_foundry.get('entryFrames') or []) if isinstance(row, dict)]
    lead_web = [row for row in (campaign_foundry.get('leadWeb') or []) if isinstance(row, dict)]
    retention = campaign_foundry.get('partyRetentionModel') if isinstance(campaign_foundry.get('partyRetentionModel'), dict) else {}
    adversity_model = campaign_foundry.get('partyAdversityModel') if isinstance(campaign_foundry.get('partyAdversityModel'), dict) else {}
    front = _pick([row for row in (campaign_foundry.get('fronts') or []) if isinstance(row, dict)], rng, {'name': 'Local pressure', 'drive': 'hold leverage'})
    faction = _pick(factions, rng, {'name': 'local patron'})
    region = _pick(regions, rng, {'name': 'the current district'})
    entry = _pick(entry_frames, rng, {'site': 'shared location'})
    lead = _pick(lead_web, rng, {'playerView': 'the first pressure breaks containment'})
    hidden_objective_bank = HIDDEN_OBJECTIVES.get(skeleton) or HIDDEN_OBJECTIVES['generic']
    history_enabled = personal_history_mode != 'disabled'
    intensity = personal_history_intensity or ('light' if personal_history_mode == 'optional' else 'standard')
    adversity_vectors = {
        'isolated': ['small conflict of interest', 'private grudge that may stay containable'],
        'crossed': ['crossed loyalties inside the party', 'competing obligations that may cut against each other'],
        'factional': ['separate sponsors quietly pushing incompatible outcomes', 'different disclosure costs for different PCs'],
        'last_one_standing': ['the endgame may reward being the last survivor', 'another PC may become the final obstacle'],
    }
    payload = {
        'origin': str(region.get('name') or 'the current district') if history_enabled else '',
        'previousOccupation': _pick(_theme_bank(theme, SOCIAL_POSITIONS), rng, 'practical survivor') if history_enabled else '',
        'personalTie': f"someone linked to {str(faction.get('name') or 'the local pressure')}" if history_enabled else '',
        'debtDutyOath': _pick(_theme_bank(theme, OBLIGATIONS), rng, 'owes a duty they cannot shrug off') if history_enabled else '',
        'woundOrAbsence': _pick(_theme_bank(theme, FORMATIVE_EVENTS), rng, 'lost something important in a previous failure') if history_enabled else '',
        'privateMotive': f"understand why {str(lead.get('playerView') or 'the crisis')} touches them personally",
        'visibleMotive': f"help resolve the problem around {str(entry.get('site') or 'the opening site')}",
        'adventureConstraint': _pick(list(retention.get('initialTriggers') or []) + [f"cannot ignore what begins around {str(entry.get('site') or 'the opening site')}"] , rng, 'the opening pressure touches something they cannot ignore'),
        'reasonToRemain': _pick(list(retention.get('stayDrivers') or []) + [f"walking away leaves {str(front.get('name') or 'the pressure')} free to define the outcome"] , rng, 'leaving now would worsen the damage'),
        'rumor': (f"People have heard they once {str(_pick(_theme_bank(theme, SECRET_BANK), rng, 'survived the wrong bargain'))}." if history_enabled else ''),
        'secret': _pick(_theme_bank(theme, SECRET_BANK), rng, 'already knows more than they admit'),
        'openingRelationshipSeed': f"They already have a usable tie through {str(entry.get('site') or 'the opening site')} or {str(faction.get('name') or 'a local faction')}.",
        'statsIndependent': True,
        'authorshipMode': authorship_mode,
        'provisionMode': provision_mode,
        'relationshipMode': relationship_mode,
        'secretObjectiveMode': secret_objective_mode,
        'secretRevealMode': secret_reveal_mode,
        'privateBriefingMode': private_briefing_mode,
        'relationshipDramaMode': relationship_drama_mode,
        'simpleCharacterProfile': simple_character_profile,
        'personalHistoryMode': personal_history_mode,
        'personalHistoryIntensity': intensity,
        'adversityMode': adversity_mode,
        'adversityIntensity': adversity_intensity,
        'adversityScope': adversity_scope,
        'playerBiographySubmissionMode': player_biography_submission_mode,
        'personalHistoryEnabled': history_enabled,
        'adversityEnabled': adversity_mode != 'disabled',
        'adversityPrompt': _pick(adversity_vectors.get(adversity_scope) or adversity_vectors['isolated'], rng, 'small conflict of interest') if adversity_mode != 'disabled' else '',
        'adversityPrinciple': str(adversity_model.get('principle') or ''),
    }
    if secret_objective_mode != 'none':
        if adversity_mode == 'always' and adversity_scope == 'last_one_standing':
            payload['hiddenObjective'] = 'survive the final reckoning even if another PC becomes the last obstacle'
        else:
            payload['hiddenObjective'] = _pick(hidden_objective_bank, rng, hidden_objective_bank[0])
    else:
        payload['hiddenObjective'] = ''
    prompts = _pc_component_prompts(payload)
    if not history_enabled:
        prompts = [
            f"Choose why {actor.get('name') or 'this character'} gets involved now.",
            f"Choose why they do not simply leave once pressure rises.",
            f"Choose what they hide from the others, if anything.",
        ]
    elif intensity == 'light':
        prompts = prompts[:5]
    elif intensity == 'deep':
        prompts.extend([
            'What past mistake still defines how they judge allies?',
            'What private threshold would make them betray, abandon, or sacrifice someone?',
        ])
    payload['prompts'] = prompts
    return payload


def summarize_player_biography(payload: dict[str, Any], *, actor_name: str, style: str = 'full') -> str:
    if not payload.get('personalHistoryEnabled', True):
        lines = [
            f"{actor_name} enters the adventure because {payload.get('adventureConstraint')}.",
            f"Visible motive: {payload.get('visibleMotive')}.",
            f"Reason to remain: {payload.get('reasonToRemain')}.",
        ]
        if payload.get('hiddenObjective'):
            lines.append(f"Hidden objective: {payload.get('hiddenObjective')}.")
        if payload.get('adversityPrompt'):
            lines.append(f"Possible internal fault line: {payload.get('adversityPrompt')}.")
        return ' '.join(lines)
    if style == 'background_only':
        return ' '.join([
            f"{actor_name} comes from {payload.get('origin')} and previously lived as a {payload.get('previousOccupation')}.",
            f"They were marked when they {payload.get('woundOrAbsence')} and now {payload.get('debtDutyOath')}.",
        ])
    if style == 'prompted':
        return '\n'.join([f"{actor_name} — complete or revise these prompts:", *[f"- {row}" for row in (payload.get('prompts') or [])]])
    if style == 'partial':
        return ' '.join([
            f"Suggested frame for {actor_name}: origin={payload.get('origin')}; role={payload.get('previousOccupation')}; tie={payload.get('personalTie')}.",
            f"Suggested pressure={payload.get('debtDutyOath')}; visible motive={payload.get('visibleMotive')}; stay reason={payload.get('reasonToRemain')}.",
        ])
    bits = [
        f"{actor_name} comes from {payload.get('origin')} and previously lived as a {payload.get('previousOccupation')}.",
        f"They remain tied to {payload.get('personalTie')} and {payload.get('debtDutyOath')}.",
        f"A defining wound or absence: they {payload.get('woundOrAbsence')}.",
        f"They say they want to {payload.get('visibleMotive')}, but privately they want to {payload.get('privateMotive')}.",
        f"They enter the adventure because {payload.get('adventureConstraint')} and stay because {payload.get('reasonToRemain')}.",
    ]
    if payload.get('hiddenObjective'):
        bits.append(f"Hidden objective: {payload.get('hiddenObjective')}.")
    if payload.get('adversityPrompt'):
        bits.append(f"Internal fault line: {payload.get('adversityPrompt')}.")
    if payload.get('rumor'):
        bits.append(f"Rumor: {payload.get('rumor')}")
    return ' '.join(bits)




def _campaign_table_style_profile(campaign_foundry: dict[str, Any]) -> dict[str, Any]:
    return campaign_foundry.get('tableStyleProfile') if isinstance(campaign_foundry.get('tableStyleProfile'), dict) else {}


def _build_relationship_arcs(*, actors: list[dict[str, Any]], relations: list[dict[str, Any]], world_pack: PackRecord, scenario_pack: PackRecord | None, seed: int, relationship_drama_mode: str) -> list[dict[str, Any]]:
    mode = relationship_drama_mode or 'standard'
    _, campaign_foundry = _foundries(world_pack, scenario_pack)
    table_style_profile = _campaign_table_style_profile(campaign_foundry)
    beats = [row for row in (campaign_foundry.get('narrativeBeats') or []) if isinstance(row, dict)]
    fronts = [row for row in (campaign_foundry.get('fronts') or []) if isinstance(row, dict)]
    front_name = str((fronts[0] or {}).get('name') or 'the main pressure') if fronts else 'the main pressure'
    arcs: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for relation in relations:
        a = str(relation.get('fromActorId') or '')
        b = str(relation.get('toActorId') or '')
        if not a or not b:
            continue
        pair = tuple(sorted((a, b)))
        if pair in seen:
            continue
        seen.add(pair)
        rng = _derived_rng(seed, 'rel_arc', a, b, mode)
        phases = [
            {'phase': 'initial_balance', 'question': 'What do they trust each other to do right now?', 'sceneHook': str((beats[0] or {}).get('name') or 'Opening pressure') if beats else 'Opening pressure'},
            {'phase': 'stress_test', 'question': f'How does {front_name} turn this tie into a liability or proof of loyalty?', 'sceneHook': str((beats[2] or {}).get('name') or 'Midpoint turn') if len(beats) > 2 else 'Midpoint turn'},
            {'phase': 'reckoning', 'question': 'What truth must be spoken, forgiven, weaponized, or refused?', 'sceneHook': str((beats[-1] or {}).get('name') or 'Final choice') if beats else 'Final choice'},
        ]
        if mode == 'light':
            phases = phases[:2]
        elif mode == 'none':
            phases = phases[:1]
        style_mode = str(table_style_profile.get('mode') or 'heroic_adventure')
        extra_stressors = {
            'heroic_adventure': ['conflicting ideals under quest pressure'],
            'mystery_pressure': ['withheld evidence and disputed interpretation'],
            'mythic_horror': ['fear of speaking the full truth'],
            'intrigue_web': ['status leverage and weaponized disclosure'],
            'survival_pressure': ['scarcity forcing ugly triage'],
            'mission_ensemble': ['command friction and procedural failure'],
        }
        extra_turns = {
            'heroic_adventure': ['oath renewed after hardship'],
            'mystery_pressure': ['proof offered instead of trust'],
            'mythic_horror': ['confession after contamination'],
            'intrigue_web': ['alliance re-priced under scrutiny'],
            'survival_pressure': ['sacrifice reinterpreted'],
            'mission_ensemble': ['mission success at relational cost'],
        }
        arcs.append({
            'pair': list(pair),
            'mode': mode,
            'styleMode': style_mode,
            'baseline': str(relation.get('relation') or 'working tie'),
            'stressors': ([
                str(relation.get('pressure') or 'shared pressure'),
                'mismatched disclosure timing',
                'competing duties under public pressure',
            ] + list(extra_stressors.get(style_mode) or []))[: (4 if mode == 'loaded' else 3 if mode in {'standard'} else 2)],
            'phases': phases,
            'possibleTurns': ([
                'confession under pressure',
                'protective lie',
                'reversal of trust',
                'costly recommitment',
            ] + list(extra_turns.get(style_mode) or []))[: (5 if mode == 'loaded' else 4 if mode == 'standard' else 2)],
            'dramaQuestion': _pick([
                'Will honesty repair or destroy the alliance?',
                'Can duty survive once hidden motives become visible?',
                'Does shared history still matter when survival starts to cost too much?',
            ], rng, 'Will honesty repair or destroy the alliance?'),
        })
    return arcs


def _build_secret_revelation_plan(*, actor: dict[str, Any], payload: dict[str, Any], campaign_foundry: dict[str, Any], relationship_seed: dict[str, Any], seed: int) -> dict[str, Any]:
    model = campaign_foundry.get('secretRevelationModel') if isinstance(campaign_foundry.get('secretRevelationModel'), dict) else {}
    table_style_profile = _campaign_table_style_profile(campaign_foundry)
    style_mode = str(table_style_profile.get('mode') or model.get('styleMode') or 'heroic_adventure')
    windows = [row for row in (model.get('revealWindows') or []) if isinstance(row, dict)]
    rng = _derived_rng(seed, 'secret_plan', actor.get('id'), payload.get('secret'), payload.get('hiddenObjective'))
    masked_truth_bank = {
        'heroic_adventure': ['hold back the full story until trust is earned in action', 'offer the mission-facing truth first and the personal truth later'],
        'mystery_pressure': ['frame it as a clue problem rather than a confession', 'reveal the useful fragment before the intimate reason'],
        'mythic_horror': ['deflect with a half-truth anchored in dread', 'let others misread the symptom until pressure sharpens'],
        'intrigue_web': ['mask intent behind etiquette or obligation', 'trade a safe truth while protecting the leverage-bearing one'],
        'survival_pressure': ['speak in terms of necessity before vulnerability', 'hide the fear behind practical triage'],
        'mission_ensemble': ['translate motive into operational caution', 'delay confession until the team can still act'],
    }
    masked_truth = _pick(masked_truth_bank.get(style_mode) or [
        'deflect with a half-truth anchored in duty',
        'frame it as practical caution rather than confession',
        'let others misread the motive until pressure sharpens',
    ], rng, 'deflect with a half-truth anchored in duty')
    return {
        'mode': str(model.get('mode') or payload.get('secretRevealMode') or 'staged'),
        'startingMask': masked_truth,
        'revealWindows': windows[:3],
        'bestFirstConfidant': str((relationship_seed or {}).get('toActorId') or ''),
        'prematureRevealCost': _pick(list(model.get('prematureRevealCosts') or []), rng, 'speaking too early can collapse trust before leverage exists'),
        'lateRevealCost': _pick(list(model.get('lateRevealRisks') or []), rng, 'waiting too long turns a playable secret into bitterness or collateral damage'),
        'styleMode': style_mode,
        'dramaticQuestion': _pick({
            'heroic_adventure': ['When does sharing this truth make the party stronger rather than slower?', 'What truth is worth speaking before the next danger?'],
            'mystery_pressure': ['Who needs this clue-fragment first?', 'What changes if the wrong investigator hears it first?'],
            'mythic_horror': ['Who can hear this truth without immediately breaking or weaponizing it?', 'Is confession an act of trust, dread, or contamination control?'],
            'intrigue_web': ['Which disclosure creates leverage and which one destroys it?', 'Who profits if this secret becomes a rumor before a confession?'],
            'survival_pressure': ['What secret matters once resources start failing?', 'Does this truth help the group survive or merely wound it?'],
            'mission_ensemble': ['When does disclosure improve the mission instead of fracturing discipline?', 'Who needs the operational truth before the personal one?'],
        }.get(style_mode) or [
            'Who can hear this truth without immediately weaponizing it?',
            'What changes if the wrong person hears the secret first?',
            'Is confession an act of trust, desperation, or manipulation?',
        ], rng, 'Who can hear this truth without immediately weaponizing it?'),
    }


def _build_private_briefing(*, actor: dict[str, Any], payload: dict[str, Any], relationship_seeds: list[dict[str, Any]], relationship_arcs: list[dict[str, Any]], campaign_foundry: dict[str, Any], seed: int, private_briefing_mode: str) -> dict[str, Any]:
    mode = private_briefing_mode or 'standard'
    rng = _derived_rng(seed, 'private_briefing', actor.get('id'), payload.get('origin'), mode)
    table_style_profile = _campaign_table_style_profile(campaign_foundry)
    style_mode = str(table_style_profile.get('mode') or 'heroic_adventure')
    first_relation = relationship_seeds[0] if relationship_seeds else {}
    matching_arc = relationship_arcs[0] if relationship_arcs else {}
    retention = campaign_foundry.get('partyRetentionModel') if isinstance(campaign_foundry.get('partyRetentionModel'), dict) else {}
    adversity_model = campaign_foundry.get('partyAdversityModel') if isinstance(campaign_foundry.get('partyAdversityModel'), dict) else {}
    style_opening = {
        'heroic_adventure': 'Play toward cooperation first; let personal depth emerge during the quest.',
        'mystery_pressure': 'Play toward useful questions first; let personal disclosure follow evidence and suspicion.',
        'mythic_horror': 'Play as someone who cannot yet tell the full truth but still needs allies.',
        'intrigue_web': 'Play your public mask carefully; reveal needs in layers, not all at once.',
        'survival_pressure': 'Play the immediate problem first; let private strain leak through tough decisions.',
        'mission_ensemble': 'Play competence and mission pressure first; let trust questions emerge under friction.',
    }.get(style_mode, 'Seek utility before confession; let pressure justify closeness.')
    lines = [
        f"Public anchor: you visibly want to {payload.get('visibleMotive')}.",
        f"Private pressure: {payload.get('privateMotive')}.",
        f"You must hide: {payload.get('secret')}.",
        f"You stay because: {payload.get('reasonToRemain')}.",
        f"Table style fit: {style_mode}.",
    ]
    if payload.get('personalHistoryEnabled'):
        lines.append(f"Backstory depth: {payload.get('personalHistoryMode')} / {payload.get('personalHistoryIntensity')}.")
    if first_relation:
        lines.append(f"First relationship pressure: {first_relation.get('relation')} / {first_relation.get('pressure')}.")
    if payload.get('hiddenObjective'):
        lines.append(f"Hidden objective: {payload.get('hiddenObjective')}.")
    if payload.get('adversityPrompt'):
        lines.append(f"Adversity vector: {payload.get('adversityPrompt')}.")
    if mode in {'standard', 'dense'}:
        lines.append(f"If you walk away, expect: {str((retention.get('walkAwayConsequences') or ['the pressure follows'])[0])}.")
    if matching_arc:
        lines.append(f"Long arc question: {matching_arc.get('dramaQuestion')}.")
    if adversity_model.get('enabled'):
        lines.append(f"Adversity frame: {adversity_model.get('mode')} / {adversity_model.get('intensity')} / {adversity_model.get('scope')}.")
    if mode == 'dense':
        lines.extend([
            f"Reveal discipline: {payload.get('secretRevealMode')}.",
            f"Opening cue: {style_opening}",
            f"Submission rule: {payload.get('playerBiographySubmissionMode')}.",
            f"If cornered: trade a smaller truth before the central one.",
        ])
    return {
        'mode': mode,
        'styleMode': style_mode,
        'summaryText': ' '.join(lines),
        'handoutText': '\n'.join(lines),
        'firstSceneCue': style_opening,
        'trustedVector': str(first_relation.get('toActorId') or ''),
        'relationshipArcQuestion': str(matching_arc.get('dramaQuestion') or ''),
    }


def _relationship_mode_value(relationship_mode: str, provision_mode: str) -> str:
    if relationship_mode and relationship_mode != 'auto':
        return relationship_mode
    if provision_mode in {'pregenerated_imposed', 'gm_curated'}:
        return 'imposed_ties'
    if provision_mode == 'pregenerated_optional':
        return 'linked_histories'
    return 'thin_acquaintance'


def _build_relationships(actors: list[dict[str, Any]], *, world_pack: PackRecord, scenario_pack: PackRecord | None, seed: int, relationship_mode: str) -> list[dict[str, Any]]:
    mode = _relationship_mode_value(relationship_mode, 'player_selected')
    theme = _world_theme(world_pack)
    _, campaign_foundry = _foundries(world_pack, scenario_pack)
    entry = _pick([row for row in (campaign_foundry.get('entryFrames') or []) if isinstance(row, dict)], _derived_rng(seed, 'entry', mode), {'site': 'the opening site'})
    base_pool = RELATIONSHIP_BANK.get(mode) or RELATIONSHIP_BANK['thin_acquaintance']
    relations: list[dict[str, Any]] = []
    for idx, actor in enumerate(actors):
        nxt = actors[(idx + 1) % len(actors)] if len(actors) > 1 else None
        if not nxt:
            continue
        rng = _derived_rng(seed, 'relation', actor.get('id'), nxt.get('id'), mode)
        relation = _pick(base_pool, rng, base_pool[0])
        pressure = _pick(_theme_bank(theme, OBLIGATIONS), rng, 'share a practical pressure')
        relations.append({
            'fromActorId': str(actor.get('id') or ''),
            'toActorId': str(nxt.get('id') or ''),
            'mode': mode,
            'relation': relation,
            'openingUse': f"This matters as play opens around {str(entry.get('site') or 'the opening site')}.",
            'pressure': pressure,
            'trust': _pick(['low', 'working', 'strained', 'high'], rng, 'working'),
        })
    return relations


BOOTSTRAP_PRIVATE_FIELDS = ('biographyPayload', 'biographyPrompts', 'biographyFrame', 'privateObjective', 'secretRevelationPlan', 'privateBriefing', 'privateHandout', 'relationshipSeeds', 'relationshipArcSeeds', 'playerFacingSummary')


def private_frame_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def invalidate_bootstrap_private_frames(state):
    """Discard only attested, untouched provisional derivatives before play.

    This does not author a replacement past or alter acquired knowledge. Missing
    provenance is never guessed for legacy drafts or historical campaigns.
    """
    if state.get('config', {}).get('scenarioMode') != 'generate' or state.get('lobby', {}).get('phase') == 'in_play' or int(state.get('turn') or 0) > 0:
        return []
    changed = []
    for actor in state.get('actors', {}).get('humans', []):
        marker = actor.get('bootstrapPrivateFrame') or {}
        if marker.get('source') != 'bootstrap_player_frame_v1' or marker.get('status') != 'provisional' or marker.get('confirmed'):
            continue
        if actor.get('characterBuild', {}).get('slot', {}).get('privateHook'):
            continue
        archived = {}
        for field, fingerprint in marker.get('fields', {}).items():
            if field in BOOTSTRAP_PRIVATE_FIELDS and field in actor and private_frame_hash(actor[field]) == fingerprint:
                archived[field] = deepcopy(actor[field])
                actor[field] = {} if isinstance(actor[field], dict) else [] if isinstance(actor[field], list) else ''
        if not archived:
            continue
        text = 'Aucun élément privé validé pour ce scénario.' if state.get('config', {}).get('language', 'fr') == 'fr' else 'No private material has been validated for this scenario.'
        if 'privateBriefing' in archived:
            actor['privateBriefing'] = {'mode': 'none', 'status': 'not_prepared', 'summaryText': text, 'handoutText': text}
        if 'privateHandout' in archived:
            actor['privateHandout'] = text
        actor['bootstrapPrivateFrame'] = {**marker, 'status': 'invalidated_by_accepted_plan', 'fields': {}}
        state.setdefault('preparationArtifacts', {}).setdefault('events', []).append({'kind': 'bootstrap_private_frame_invalidated', 'actorId': actor['id'], 'source': deepcopy(marker), 'archived': archived, 'reason': 'Le plan accepté remplace le scénario provisoire; aucun nouveau passé privé n’a été inventé.'})
        changed.append(actor['id'])
    return changed


def apply_player_character_frame(
    *,
    players: list[dict[str, Any]],
    world_pack: PackRecord,
    scenario_pack: PackRecord | None,
    seed: int,
    authorship_mode: str,
    provision_mode: str,
    relationship_mode: str,
    secret_objective_mode: str,
    secret_reveal_mode: str = 'staged',
    private_briefing_mode: str = 'standard',
    relationship_drama_mode: str = 'standard',
    simple_character_profile: str = 'custom',
    personal_history_mode: str = 'optional',
    personal_history_intensity: str = 'standard',
    adversity_mode: str = 'disabled',
    adversity_intensity: str = 'light',
    adversity_scope: str = 'isolated',
    player_biography_submission_mode: str = 'full_biography',
    preserve_existing_bios: bool = True,
    provisional_scenario: bool = False,
) -> dict[str, Any]:
    rows = [deepcopy(row) for row in players]
    effective_relationship_mode = _relationship_mode_value(relationship_mode, provision_mode)
    relations = _build_relationships(rows, world_pack=world_pack, scenario_pack=scenario_pack, seed=seed, relationship_mode=effective_relationship_mode)
    relationship_arcs = _build_relationship_arcs(actors=rows, relations=relations, world_pack=world_pack, scenario_pack=scenario_pack, seed=seed, relationship_drama_mode=relationship_drama_mode)
    arcs_by_actor: dict[str, list[dict[str, Any]]] = {}
    for arc in relationship_arcs:
        pair = [str(item or '') for item in (arc.get('pair') or [])]
        for actor_id in pair:
            arcs_by_actor.setdefault(actor_id, []).append(arc)
    relations_by_actor: dict[str, list[dict[str, Any]]] = {}
    for relation in relations:
        relations_by_actor.setdefault(str(relation.get('fromActorId') or ''), []).append(relation)
        mirror = dict(relation)
        mirror['fromActorId'] = str(relation.get('toActorId') or '')
        mirror['toActorId'] = str(relation.get('fromActorId') or '')
        relations_by_actor.setdefault(str(mirror.get('fromActorId') or ''), []).append(mirror)

    frame_summary: list[str] = []
    for idx, actor in enumerate(rows):
        original_private = {key: deepcopy(actor[key]) for key in BOOTSTRAP_PRIVATE_FIELDS if key in actor}
        previous_frame = deepcopy(actor.get('bootstrapPrivateFrame') or {})
        payload = build_player_biography_payload(
            world_pack=world_pack,
            scenario_pack=scenario_pack,
            actor=actor,
            seed=seed,
            index=idx,
            authorship_mode=authorship_mode,
            provision_mode=provision_mode,
            relationship_mode=effective_relationship_mode,
            secret_objective_mode=secret_objective_mode,
            secret_reveal_mode=secret_reveal_mode,
            private_briefing_mode=private_briefing_mode,
            relationship_drama_mode=relationship_drama_mode,
            simple_character_profile=simple_character_profile,
            personal_history_mode=personal_history_mode,
            personal_history_intensity=personal_history_intensity,
            adversity_mode=adversity_mode,
            adversity_intensity=adversity_intensity,
            adversity_scope=adversity_scope,
            player_biography_submission_mode=player_biography_submission_mode,
        )
        style = 'full'
        if authorship_mode == 'player_authored_only':
            style = 'prompted'
        elif authorship_mode == 'hybrid_prompted':
            style = 'prompted'
        elif authorship_mode == 'ai_assisted_partial':
            style = 'partial'
        elif authorship_mode == 'ai_assisted_background_only':
            style = 'background_only'
        biography_text = summarize_player_biography(payload, actor_name=str(actor.get('name') or 'Character'), style=style)
        actor['biographyPayload'] = payload
        actor['biographyPrompts'] = list(payload.get('prompts') or [])
        actor['relationshipSeeds'] = relations_by_actor.get(str(actor.get('id') or ''), [])[:3]
        secret_plan = _build_secret_revelation_plan(actor=actor, payload=payload, campaign_foundry=(_foundries(world_pack, scenario_pack)[1] if scenario_pack else {}), relationship_seed=(relations_by_actor.get(str(actor.get('id') or ''), []) or [{}])[0], seed=seed + idx)
        private_briefing = _build_private_briefing(actor=actor, payload=payload, relationship_seeds=relations_by_actor.get(str(actor.get('id') or ''), []), relationship_arcs=arcs_by_actor.get(str(actor.get('id') or ''), []), campaign_foundry=(_foundries(world_pack, scenario_pack)[1] if scenario_pack else {}), seed=seed + idx, private_briefing_mode=private_briefing_mode)
        actor['sheetPolicy'] = {
            'tableStyleMode': str(((_foundries(world_pack, scenario_pack)[1] if scenario_pack else {}).get('tableStyleProfile') or {}).get('mode') or ''),
            'authorshipMode': authorship_mode,
            'provisionMode': provision_mode,
            'relationshipMode': effective_relationship_mode,
            'secretObjectiveMode': secret_objective_mode,
            'secretRevealMode': secret_reveal_mode,
            'privateBriefingMode': private_briefing_mode,
            'relationshipDramaMode': relationship_drama_mode,
            'simpleCharacterProfile': simple_character_profile,
            'personalHistoryMode': personal_history_mode,
            'personalHistoryIntensity': personal_history_intensity,
            'adversityMode': adversity_mode,
            'adversityIntensity': adversity_intensity,
            'adversityScope': adversity_scope,
            'playerBiographySubmissionMode': player_biography_submission_mode,
            'biographySubmissionPolicy': {
                'mode': player_biography_submission_mode,
                'validatedBeforeWrite': True,
                'allowed': player_biography_submission_mode != 'disabled',
                'maxChars': 0 if player_biography_submission_mode == 'disabled' else 280 if player_biography_submission_mode == 'notes_only' else 1200 if player_biography_submission_mode == 'partial_background' else 4000,
            },
            'sheetLocked': provision_mode in {'pregenerated_imposed', 'gm_curated'},
            'supportsPlayerStatsChoice': True,
        }
        actor['privateObjective'] = str(payload.get('hiddenObjective') or '')
        actor['secretRevelationPlan'] = secret_plan
        actor['privateBriefing'] = private_briefing
        actor['privateHandout'] = str(private_briefing.get('handoutText') or '')
        actor['relationshipArcSeeds'] = arcs_by_actor.get(str(actor.get('id') or ''), [])[:3]
        summary_origin = f"{payload.get('origin')} · {payload.get('previousOccupation')}" if payload.get('personalHistoryEnabled') else 'Present-pressure character frame'
        actor['playerFacingSummary'] = ' '.join(part for part in [
            summary_origin,
            f"Visible motive: {payload.get('visibleMotive')}",
            f"Stay reason: {payload.get('reasonToRemain')}",
            f"Adversity: {payload.get('adversityMode')} / {payload.get('adversityScope')}" if payload.get('adversityEnabled') else '',
        ] if str(part).strip())
        existing = str(actor.get('biography') or '').strip()
        if personal_history_mode == 'disabled' and authorship_mode in {'player_authored_only', 'hybrid_prompted', 'ai_assisted_partial'}:
            actor['biographyFrame'] = biography_text
            if existing and preserve_existing_bios:
                actor['biography'] = existing
        elif provision_mode in {'pregenerated_imposed', 'gm_curated', 'pregenerated_optional'} or authorship_mode in {'ai_full_biography', 'ai_assisted_background_only'}:
            actor['biography'] = '\n'.join(part for part in [existing if (existing and preserve_existing_bios and provision_mode not in {'pregenerated_imposed', 'gm_curated'}) else '', biography_text] if part).strip()
        elif authorship_mode in {'player_authored_only', 'hybrid_prompted', 'ai_assisted_partial'}:
            actor['biographyFrame'] = biography_text
            if existing and preserve_existing_bios:
                actor['biography'] = existing
        if provisional_scenario:
            if previous_frame.get('status') == 'invalidated_by_accepted_plan' or previous_frame.get('confirmed'):
                # A later biography/character edit must not resurrect the old
                # bootstrap story after the actual plan was accepted.
                for key in BOOTSTRAP_PRIVATE_FIELDS:
                    if key in original_private:actor[key] = original_private[key]
                    else:actor.pop(key, None)
                actor['bootstrapPrivateFrame'] = previous_frame
            else:
                hashes = {}
                for key in BOOTSTRAP_PRIVATE_FIELDS:
                    old = original_private.get(key)
                    generated = previous_frame.get('source') == 'bootstrap_player_frame_v1' and previous_frame.get('fields', {}).get(key) == private_frame_hash(old)
                    if old and not generated:
                        # Explicitly supplied/edited private content is not an
                        # unconfirmed bootstrap derivative.
                        actor[key] = old
                    elif key in actor:
                        hashes[key] = private_frame_hash(actor[key])
                actor['bootstrapPrivateFrame'] = {'source': 'bootstrap_player_frame_v1', 'status': 'provisional', 'scenarioId': str(getattr(scenario_pack, 'id', '') or ''), 'fields': hashes}
        frame_summary.append(f"{actor.get('name')}: {actor.get('playerFacingSummary')}")

    return {
        'players': rows,
        'relationshipMap': relations,
        'relationshipArcs': relationship_arcs,
        'summaryLines': frame_summary,
        'characterMode': {
            'authorshipMode': authorship_mode,
            'provisionMode': provision_mode,
            'relationshipMode': effective_relationship_mode,
            'secretObjectiveMode': secret_objective_mode,
            'secretRevealMode': secret_reveal_mode,
            'privateBriefingMode': private_briefing_mode,
            'relationshipDramaMode': relationship_drama_mode,
            'simpleCharacterProfile': simple_character_profile,
            'personalHistoryMode': personal_history_mode,
            'personalHistoryIntensity': personal_history_intensity,
            'adversityMode': adversity_mode,
            'adversityIntensity': adversity_intensity,
            'adversityScope': adversity_scope,
            'playerBiographySubmissionMode': player_biography_submission_mode,
        },
    }
