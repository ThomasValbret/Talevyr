from __future__ import annotations

import random
import re
from copy import deepcopy
from typing import Any

from branch_demo.content import build_inline_pack
from branch_demo.world_naming import ledger_from_payload

SAFE_RE = re.compile(r'[^a-z0-9_\-]+')

WORLD_OPTIONS = {
    'era': ['ancient', 'medieval', 'early_modern', 'industrial', 'near_future', 'far_future'],
    'genre': ['realistic', 'fantasy', 'cyberpunk', 'steampunk', 'hard_science', 'science_fiction', 'grim_fantasy', 'transhuman_scifi', 'grim_scifi', 'mythos_horror', 'urban_gothic'],
    'magicLevel': ['none', 'low', 'medium', 'high'],
    'physicalEnvironment': ['terrestrial', 'terrestrial_breathable', 'orbital_habitat'],
    'techLevel': ['stone', 'iron', 'powder', 'modern', 'hard_science', 'posthuman'],
    'tone': ['heroic', 'grim', 'mystic', 'paranoid', 'decadent', 'survival'],
    'horrorMode': ['none', 'uncanny', 'body', 'cosmic', 'psychological'],
    'secrecy': ['open', 'hidden_orders', 'occult_underworld', 'state_secrets'],
    'detailDepth': ['light', 'table_ready', 'deep'],
    'surpriseMode': ['declared', 'hidden_to_players', 'ai_curated'],
    'coherenceBias': ['strict', 'balanced', 'wild_but_bounded'],
    'complexityLevel': ['minimal', 'basic', 'medium', 'major', 'extended'],
}

COMPLEXITY_BLUEPRINTS: dict[str, dict[str, int | str]] = {
    'minimal': {'regions': 2, 'factions': 2, 'seeds': 2, 'engines': 2, 'tests': 2, 'lanes': 2, 'timeline': 2, 'timeline_depth': 'brief'},
    'basic': {'regions': 3, 'factions': 3, 'seeds': 3, 'engines': 3, 'tests': 3, 'lanes': 3, 'timeline': 3, 'timeline_depth': 'focused'},
    'medium': {'regions': 4, 'factions': 4, 'seeds': 4, 'engines': 4, 'tests': 4, 'lanes': 4, 'timeline': 4, 'timeline_depth': 'table_ready'},
    'major': {'regions': 5, 'factions': 5, 'seeds': 5, 'engines': 5, 'tests': 5, 'lanes': 5, 'timeline': 5, 'timeline_depth': 'deep'},
    'extended': {'regions': 6, 'factions': 6, 'seeds': 6, 'engines': 6, 'tests': 6, 'lanes': 6, 'timeline': 6, 'timeline_depth': 'expansive'},
}

GENRE_BLUEPRINTS: dict[str, dict[str, Any]] = {
    'fantasy': {
        'locations': ['Border keep', 'Weathered tavern', 'Pilgrim road', 'Old shrine', 'River market'],
        'hooks': ['A relic changes hands.', 'A local pact begins to rot.', 'A caravan never arrives.', 'The dead will not stay negotiated.'],
        'archetypes': ['Fighter', 'Rogue', 'Wizard', 'Cleric', 'Ranger'],
        'species': ['Human', 'Elf', 'Dwarf', 'Halfling'],
        'institutions': ['Crown road office', 'Monastic archive', 'Merchant league', 'River guild'],
        'faction_bases': ['March Wardens', 'Amber Chapel', 'Glass Caravan', 'Ashen Court'],
        'region_bases': ['Northmarch', 'Pilgrim Vale', 'Cinderford', 'Mirror Fen'],
        'landmarks': ['Sunken watchtower', 'Moonwell', 'Bridge of oaths', 'Glass orchard'],
        'tags': ['fantasy'],
        'world_pillar_templates': [
            'Magic is a real leverage system, but it always leaves social or bodily residue.',
            'Travel matters because geography still decides alliances and scarcity.',
            'Old pacts are often more binding than current law.',
        ],
        'forbidden_templates': {
            'none': ['Do not introduce overt spellcasting or supernatural healing as normal table tools.'],
            'low': ['Keep miracles and high ritual rare, costly, and politically loaded.'],
            'medium': ['Magic is present, but institutions still fear uncontrolled practitioners.'],
            'high': ['Magic is common enough to shape infrastructure, but never without factions policing it.'],
        },
    },
    'grim_fantasy': {
        'locations': ['Mud-choked village', 'Burnt chapel', 'Forest gallows', 'Rat market', 'Black ferry'],
        'hooks': ['A witch-trial hides a disease vector.', 'Mercenaries vanish by the road.', 'A noble tax convoy bleeds the region.', 'The bread riot knows your names.'],
        'archetypes': ['Mercenary', 'Roadwarden', 'Chirurgeon', 'Witch-Hunter', 'Rat-Catcher'],
        'species': ['Human', 'Mutant', 'Outcast'],
        'institutions': ['Tithe office', 'Mercenary lodge', 'Sanction court', 'Poorhouse'],
        'faction_bases': ['Salt Tax Syndic', 'Ash Procession', 'Cairn Guard', 'Rag Broker Ring'],
        'region_bases': ['Rotted March', 'Bleak Ford', 'Ash Mile', 'Saintless Downs'],
        'landmarks': ['Execution hill', 'Salt chapel', 'Flooded cemetery', 'Burn pit'],
        'tags': ['grimdark', 'fantasy'],
        'world_pillar_templates': [
            'Institutions are brittle and often cannibalize the people they claim to protect.',
            'Scarcity is political before it is natural.',
            'Faith and superstition coexist because neither has won.',
        ],
        'forbidden_templates': {
            'none': ['Do not suddenly solve pressure with hidden sorcery. The misery must stay material.'],
            'low': ['Treat occult events as dangerous exceptions rather than common utilities.'],
            'medium': ['Magic exists, but every use should worsen reputation, debt, mutation, or panic.'],
            'high': ['Even when powerful, magic should feel filthy, coercive, or institutionally violent.'],
        },
    },
    'transhuman_scifi': {
        'locations': ['Orbital dock', 'Cycler habitat', 'Research spindle', 'Cryonic spillway', 'Mesh monastery'],
        'hooks': ['A forked mind goes missing.', 'An air-budget crisis hides sabotage.', 'A dead station begins replying.', 'Someone edits a citizen out of the habitat mesh.'],
        'archetypes': ['Firewall Sentinel', 'Mesh Ghost', 'Salvage Diver', 'Habitat Mediator'],
        'species': ['Baseline', 'Uplift', 'Fork', 'Synthetic'],
        'institutions': ['Air authority', 'Mesh trust', 'Fork registry', 'Salvage union'],
        'faction_bases': ['Continuity Office', 'Black Clinic', 'Relic Divers', 'Vacuum Communion'],
        'region_bases': ['Periapse Ring', 'Cycler Spine', 'Blue Habitat', 'Fallback Array'],
        'landmarks': ['Signal reef', 'Spin garden', 'Archive spindle', 'Cold reservoir'],
        'tags': ['transhuman', 'scifi'],
        'world_pillar_templates': [
            'Identity is negotiable in law and technology, but not emotionally free.',
            'Infrastructure failure is as dramatic as combat.',
            'Information asymmetry is often more lethal than weapons fire.',
        ],
        'forbidden_templates': {
            'none': ['No supernatural force should quietly replace science or engineering constraints.'],
            'low': ['Speculative phenomena may exist, but they must still read as scientific unknowns.'],
            'medium': ['Treat exotic tech as bounded by habitat budgets, trust, and latency.'],
            'high': ['Even extreme posthuman capabilities should stay grounded in systems, cost, and failure.'],
        },
    },
    'grim_scifi': {
        'locations': ['Hive district', 'Shrine ship', 'Void bastion', 'Factory necropolis', 'Penal transit'],
        'hooks': ['A relic engine wakes.', 'A heresy cell buys ammunition.', 'The tithe convoy never docked.', 'The dead vox channel starts naming the living.'],
        'archetypes': ['Acolyte', 'Hive Scavenger', 'Storm Trooper', 'Void Adept'],
        'species': ['Human', 'Abhuman', 'Penal Legionnaire'],
        'institutions': ['Tithe office', 'Confessor tribunal', 'Dock militia', 'Machine cult enclave'],
        'faction_bases': ['Night Tithe', 'Shrine Logistics', 'Ordnance Sisters', 'Pit Saint Network'],
        'region_bases': ['Ash Hive', 'Pilgrim Dock', 'Saint Chain', 'Gunmetal Wastes'],
        'landmarks': ['Mass grave elevator', 'Reliquary crane', 'Gun chapel', 'Procession trench'],
        'tags': ['grim_scifi', 'war'],
        'world_pillar_templates': [
            'Scale is crushing: bureaucracy and devotion can kill as efficiently as armies.',
            'Technology is partly understood, mostly ritualized, and always political.',
            'Violence is cheap; logistics, doctrine, and obedience are the real choke points.',
        ],
        'forbidden_templates': {
            'none': ['Do not introduce casual fantasy magic as a clean solution.'],
            'low': ['Mysticism exists, but every miracle should deepen dread, zealotry, or fallout.'],
            'medium': ['Psyker-scale effects should stay rare, feared, and structurally costly.'],
            'high': ['Even extreme powers must worsen scrutiny, corruption, or doctrinal pressure.'],
        },
    },
    'mythos_horror': {
        'locations': ['Rain-cut campus', 'Sealed archive', 'Harbor district', 'Remote manor', 'Transit chapel'],
        'hooks': ['A ledger lists impossible deaths.', 'A professor vanishes with a key.', 'Dreams spread faster than disease.', 'An apartment plan includes a room no one has seen.'],
        'archetypes': ['Professor', 'Reporter', 'Investigator', 'Doctor'],
        'species': ['Human'],
        'institutions': ['Municipal archive', 'University clinic', 'Harbor authority', 'Private lodge'],
        'faction_bases': ['Ledger Society', 'Quiet Faculty', 'Tide Brokers', 'Morrow Circle'],
        'region_bases': ['Old quay', 'Faculty Hill', 'Grey ward', 'North causeway'],
        'landmarks': ['Sealed staircase', 'Tidal vault', 'Mirror dormitory', 'Storm observatory'],
        'tags': ['mythos'],
        'world_pillar_templates': [
            'The unknown should remain larger than any single clue or institution.',
            'Social respectability is often the mask for unacceptable knowledge.',
            'Revelation is costly because it changes the revealer, not just the audience.',
        ],
        'forbidden_templates': {
            'none': ['Do not allow comforting overt magic systems that make the unknown manageable.'],
            'low': ['Keep the uncanny explainable until it can no longer be contained.'],
            'medium': ['Supernatural contact should corrode certainty faster than it grants power.'],
            'high': ['Cosmic manifestations must remain destabilizing rather than empowering.'],
        },
    },
    'urban_gothic': {
        'locations': ['Neon court', 'Velvet club', 'Old cemetery', 'Penthouse chapel', 'Night tram depot'],
        'hooks': ['A court debt comes due.', 'A witness saw too much.', 'A ritual market opens tonight.', 'A bloodless murder threatens an old truce.'],
        'archetypes': ['Court Envoy', 'Street Predator', 'Occult Broker', 'Night Detective'],
        'species': ['Human', 'Kindred', 'Ghoul'],
        'institutions': ['Elysium board', 'Night clinic', 'Transit syndicate', 'Chapel archive'],
        'faction_bases': ['Velvet Court', 'Ash Maw Crew', 'Noctis Archive', 'Sable Parish'],
        'region_bases': ['Cinder Quarter', 'Velvet Heights', 'Saint Row', 'Old Platform'],
        'landmarks': ['Glass mausoleum', 'Moonlit tramline', 'Velvet market', 'Disused belfry'],
        'tags': ['urban_gothic'],
        'world_pillar_templates': [
            'Power flows through invitation, debt, territory, and humiliation as much as force.',
            'The night has its own civic order hidden inside the visible city.',
            'Predation is social before it is physical.',
        ],
        'forbidden_templates': {
            'none': ['Do not flatten the setting into open fantasy adventuring without social concealment.'],
            'low': ['The occult should stay local, intimate, and leverage-driven.'],
            'medium': ['Supernatural abilities should deepen debt, breach secrecy, or invite reprisals.'],
            'high': ['Even when powerful, supernatural actors remain trapped in courts, hunger, and territory.'],
        },
    },
}


def _sid(text: str) -> str:
    cleaned = SAFE_RE.sub('_', str(text or '').lower()).strip('_')
    return cleaned[:64] or 'world_frame'


def world_options() -> dict[str, Any]:
    return {'options': WORLD_OPTIONS, 'complexityBlueprints': COMPLEXITY_BLUEPRINTS}


def _complexity_profile(level: str) -> dict[str, Any]:
    return dict(COMPLEXITY_BLUEPRINTS.get(level) or COMPLEXITY_BLUEPRINTS['medium'])


def _pick_unique(rng: random.Random, values: list[str], count: int) -> list[str]:
    pool = list(values)
    rng.shuffle(pool)
    chosen = pool[: max(1, min(len(pool), count))]
    if len(chosen) < count and pool:
        while len(chosen) < count:
            chosen.append(pool[len(chosen) % len(pool)])
    return chosen



# v292: minimal launch intent genres.  These are deliberately compact horizon
# blueprints; the world foundry expands them to regions/factions/seeds.
GENRE_BLUEPRINTS.update({
    'realistic': {
        'locations': ['Municipal archive', 'Regional hospital', 'Rail station', 'Industrial estate', 'Old residential quarter'],
        'hooks': ['A witness disappears before a hearing.', 'A routine accident exposes an impossible accounting gap.', 'A local institution quietly changes its story.', 'A family asks why the official timeline cannot be true.'],
        'archetypes': ['Investigator', 'Physician', 'Journalist', 'Technician', 'Local official'],
        'species': ['Human'],
        'institutions': ['Municipality', 'Hospital network', 'Police service', 'Local press', 'Regional company'],
        'faction_bases': ['Civic coalition', 'Private contractor', 'Union network', 'Old families'],
        'region_bases': ['Central district', 'Industrial belt', 'Outer communes', 'River corridor'],
        'landmarks': ['County archives', 'Disused factory', 'Transit hub', 'Hilltop clinic'],
        'tags': ['realistic', 'contemporary'],
        'world_pillar_templates': ['Institutions have procedures, budgets, and reputations rather than magical omnipotence.', 'Travel, law, money, and evidence constrain what actors can plausibly do.', 'Coincidence may start a story but should not repeatedly solve it.'],
        'forbidden_templates': {'none': ['Do not introduce supernatural causes unless the selected game type explicitly requests horror with the uncanny.'], 'low': ['Keep uncanny events ambiguous and exceptional.'], 'medium': ['Any supernatural element must have stable limits and consequences.'], 'high': ['Even overt supernatural events must preserve causal continuity.']},
    },
    'cyberpunk': {
        'locations': ['Transit megablock', 'Clinic alley', 'Corporate concourse', 'Data bazaar', 'Flooded utility level'],
        'hooks': ['A stolen identity keeps making purchases.', 'A dead contractor still has active credentials.', 'A neighborhood mesh is being quietly rewritten.', 'A courier arrives with memory they did not leave with.'],
        'archetypes': ['Runner', 'Broker', 'Tech', 'Medic', 'Investigator'],
        'species': ['Human', 'Augmented human', 'Synthetic citizen'],
        'institutions': ['Municipal mesh', 'Security contractor', 'Clinic chain', 'Data exchange'],
        'faction_bases': ['Night Transit Union', 'Helix Security', 'Ghost Market', 'Civic Mesh Collective'],
        'region_bases': ['Lower Arcology', 'Harbor Stack', 'Civic Core', 'Floodline'],
        'landmarks': ['Cooling cathedral', 'Black clinic', 'Transit spine', 'Mirror datacenter'],
        'tags': ['cyberpunk', 'scifi'],
        'world_pillar_templates': ['Information access is power, but infrastructure and bodies still impose costs.', 'Corporate authority competes with local networks rather than replacing society.', 'Every shortcut can create trace, heat, debt, or dependency.'],
        'forbidden_templates': {'none': ['No supernatural explanation should replace technological or social causality.'], 'low': ['Treat strange phenomena as uncertain technology first.'], 'medium': ['Exotic systems stay bounded by hardware, trust, access, and trace.'], 'high': ['Even radical tech must create concrete dependencies and failure modes.']},
    },
    'steampunk': {
        'locations': ['Soot railway terminus', 'Royal patent office', 'Pressure works', 'Airship quay', 'Workers district'],
        'hooks': ['A prototype engine returns without its crew.', 'A patent war turns lethal.', 'Boilers across one district fail in the same impossible pattern.', 'A survey expedition sends a map that cannot be geographically correct.'],
        'archetypes': ['Engineer', 'Explorer', 'Detective', 'Mechanist', 'Agitator'],
        'species': ['Human'],
        'institutions': ['Patent ministry', 'Rail combine', 'Royal society', 'Workers league'],
        'faction_bases': ['Brass Syndicate', 'Free Engineers', 'Crown Survey', 'Dock Workers League'],
        'region_bases': ['Iron Borough', 'Royal Quarter', 'Canal Belt', 'Outer Manufactories'],
        'landmarks': ['Aether tower', 'Grand engine hall', 'Suspension station', 'Glass conservatory'],
        'tags': ['steampunk', 'industrial'],
        'world_pillar_templates': ['Machines are impressive but maintenance, fuel, pressure, and labor remain decisive.', 'Class and ownership shape access to technology.', 'Innovation changes institutions unevenly rather than instantly.'],
        'forbidden_templates': {'none': ['Keep extraordinary devices mechanical and materially constrained.'], 'low': ['If aetheric effects exist, make them rare and instrument-bound.'], 'medium': ['Speculative technology must have fuel, failure, and institutional consequences.'], 'high': ['Even spectacular inventions need infrastructure and social costs.']},
    },
    'hard_science': {
        'locations': ['Orbital transfer node', 'Research habitat', 'Lunar logistics yard', 'Deep-space telescope array', 'Radiation shelter'],
        'hooks': ['Telemetry proves a vehicle performed an impossible burn.', 'A life-support discrepancy points to deliberate intervention.', 'A sample chain breaks during quarantine.', 'A crew receives a message with impossible timing.'],
        'archetypes': ['Flight engineer', 'Scientist', 'Physician', 'Mission specialist', 'Systems investigator'],
        'species': ['Human'],
        'institutions': ['Mission authority', 'Research consortium', 'Habitat cooperative', 'Launch provider'],
        'faction_bases': ['Mission Control', 'Independent Science Board', 'Habitat Council', 'Commercial Logistics'],
        'region_bases': ['Low orbit', 'Cislunar corridor', 'Lunar south', 'Mars transfer'],
        'landmarks': ['Cycler node', 'Polar depot', 'Radiation vault', 'Array hub'],
        'tags': ['hard_science', 'scifi'],
        'world_pillar_templates': ['Energy, mass, latency, radiation, and life support constrain action.', 'Unknown phenomena are not exempt from measurement and competing hypotheses.', 'Institutions and human error matter as much as hardware.'],
        'forbidden_templates': {'none': ['Do not solve problems with magic, reactionless drives, or unexplained omnipotent AI.'], 'low': ['Speculation must be framed as uncertain science.'], 'medium': ['Any exotic effect needs measurable limits.'], 'high': ['Even extreme discoveries must remain causally testable.']},
    },
    'science_fiction': {
        'locations': ['Orbital city', 'Colony port', 'Survey vessel', 'Frontier habitat', 'Alien research zone'],
        'hooks': ['A colony changes allegiance without sending a declaration.', 'A survey team returns with one member nobody remembers launching with.', 'An autonomous station begins rationing access.', 'A trade route closes after a single unexplained transmission.'],
        'archetypes': ['Pilot', 'Scientist', 'Diplomat', 'Security officer', 'Engineer'],
        'species': ['Human', 'Synthetic', 'Uplift'],
        'institutions': ['Colonial authority', 'Research network', 'Transit guild', 'Security compact'],
        'faction_bases': ['Outer Systems League', 'Transit Combine', 'Survey Directorate', 'Habitat Assembly'],
        'region_bases': ['Core orbit', 'Frontier cluster', 'Relay corridor', 'Survey zone'],
        'landmarks': ['Ring station', 'Relay spine', 'Terraforming basin', 'Derelict ark'],
        'tags': ['science_fiction', 'scifi'],
        'world_pillar_templates': ['Technology changes options but does not erase politics, scarcity, or distance.', 'New worlds develop local interests instead of remaining scenery.', 'Discovery should create consequences rather than only lore.'],
        'forbidden_templates': {'none': ['Avoid unexplained fantasy solutions.'], 'low': ['Keep exotic phenomena bounded and investigable.'], 'medium': ['Advanced technology must have ownership, access, and failure modes.'], 'high': ['Even post-scarcity tools should leave political and informational constraints.']},
    },
})

# Neutral frame when genre is unspecified — no tavern/shrine/feudal cast defaults.
_NEUTRAL_BLUEPRINT: dict[str, Any] = {
    'locations': ['Shared crossing', 'Habitation cluster', 'Work yard', 'Archive room', 'Transit node'],
    'hooks': ['A constraint changed a routine', 'Two groups disagree about access', 'A resource stock is uncertain'],
    'archetypes': ['Resident', 'Steward', 'Traveller', 'Technician', 'Witness'],
    'species': ['Human'],
    'institutions': ['Local assembly', 'Work crew', 'Household network'],
    'faction_bases': ['Caretakers', 'Passers', 'Keepers of records'],
    'region_bases': ['Approach', 'Settlement core', 'Hinter link'],
    'landmarks': ['Marker stone', 'Supply cache', 'Observation point'],
    'tags': ['unspecified', 'neutral'],
    'world_pillar_templates': [
        'Physical constraints outrank narrative convenience.',
        'Communities may be informal; no state is assumed.',
    ],
    'forbidden_templates': {
        'none': ['Do not invent a monarchy, war, or crisis to make the region interesting.'],
        'low': ['Do not invent a monarchy, war, or crisis to make the region interesting.'],
        'medium': ['Do not invent a monarchy, war, or crisis to make the region interesting.'],
        'high': ['Do not invent a monarchy, war, or crisis to make the region interesting.'],
    },
}


def _genre_data(genre: str) -> dict[str, Any]:
    key = str(genre or '').strip()
    if not key or key in {'unspecified', 'none', 'unknown'}:
        return deepcopy(_NEUTRAL_BLUEPRINT)
    return GENRE_BLUEPRINTS.get(key) or deepcopy(_NEUTRAL_BLUEPRINT)


def _scenario_affinities(*, genre: str, tone: str, horror_mode: str, magic_level: str, tech_level: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    def add(key: str, fit: str, why: str) -> None:
        rows.append({'scenario': key, 'fit': fit, 'why': why})
    if genre in {'fantasy', 'grim_fantasy'}:
        add('frontier_expedition', 'high', 'Geography, scarcity, and old pacts naturally support journeys and border pressures.')
        add('warband', 'medium' if tone in {'grim', 'survival'} else 'low', 'Martial institutions and local collapse can escalate toward armed conflict.')
    if genre in {'transhuman_scifi', 'grim_scifi'}:
        add('investigation', 'high', 'Infrastructure, secrecy, and information asymmetry support layered inquiries.')
        add('heist', 'medium', 'Access control, networks, and logistics create natural breach scenarios.')
    if horror_mode in {'cosmic', 'psychological', 'body'} or genre in {'mythos_horror', 'urban_gothic'}:
        add('occult_descent', 'high', 'Revelation pressure and destabilizing truths support an occult or paranoid descent.')
        add('survival', 'medium', 'Escalating dread and attrition can become the real antagonist.')
    if tone in {'paranoid', 'decadent'} or genre in {'urban_gothic'}:
        add('court_intrigue', 'high', 'Debt, invitation, shame, and masked power support social pressure campaigns.')
    if tech_level in {'hard_science', 'posthuman'} and magic_level == 'none':
        add('investigation', 'high', 'A low-magic systems world rewards procedural discovery and bounded anomaly logic.')
    if not rows:
        add('investigation', 'medium', 'This frame can still sustain a clue-driven campaign with bounded secrets.')
    dedup: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if row['scenario'] in seen:
            continue
        seen.add(row['scenario'])
        dedup.append(row)
    return dedup[:6]


def _story_engines(*, genre: str, tone: str, secrecy: str, horror_mode: str) -> list[dict[str, Any]]:
    engines = [
        {'name': 'Pressure engine', 'use': 'Escalate time, scarcity, scrutiny, or exposure whenever momentum stalls.', 'fuel': secrecy.replace('_', ' ')},
        {'name': 'Revelation engine', 'use': 'Convert contradictions, witness fallout, and broken assumptions into scene pivots.', 'fuel': horror_mode.replace('_', ' ') if horror_mode != 'none' else 'social contradiction'},
        {'name': 'Faction engine', 'use': 'Route off-path play through agendas, debt, leverage, or reprisal.', 'fuel': tone},
    ]
    if genre in {'transhuman_scifi', 'grim_scifi'}:
        engines.append({'name': 'Infrastructure engine', 'use': 'Turn systems failure, access, latency, and logistics into drama.', 'fuel': 'systems strain'})
    elif genre in {'fantasy', 'grim_fantasy'}:
        engines.append({'name': 'Travel and pact engine', 'use': 'Make distance, oath, and old authority structures matter before combat.', 'fuel': 'geography and obligation'})
    else:
        engines.append({'name': 'Social mask engine', 'use': 'Keep polite surfaces and hidden appetites in tension.', 'fuel': 'reputation and secrecy'})
    return engines[:4]




def _world_timeline(*, rng: random.Random, era: str, genre: str, secrecy: str, count: int) -> list[dict[str, Any]]:
    anchors = [
        ('founding', 'A founding compromise still shapes the present order.'),
        ('crisis', 'A crisis changed what the population accepts as normal.'),
        ('suppression', 'Something important was deliberately buried from public memory.'),
        ('schism', 'An ideological split created rival truths that still compete.'),
        ('innovation', 'A technical or ritual breakthrough redistributed power.'),
        ('near_future', 'A near-future pressure is already visible to attentive actors.'),
    ]
    rows: list[dict[str, Any]] = []
    for idx, (kind, text) in enumerate(anchors[:max(2, count)]):
        age = ['distant past', 'old era', 'recent memory', 'current generation', 'immediate present', 'near future'][idx % 6]
        rows.append({
            'kind': kind,
            'age': age,
            'text': f"{text} Era={era.replace('_', ' ')}; genre={genre.replace('_', ' ')}; secrecy={secrecy.replace('_', ' ')}.",
            'impact': rng.choice(['culture', 'law', 'transport', 'faith', 'memory', 'infrastructure']),
        })
    return rows[:max(2, count)]


def _world_clockworks(*, regions: list[dict[str, Any]], factions: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    clocks: list[dict[str, Any]] = []
    for idx, region in enumerate(regions[:max(1, min(len(regions), count))]):
        clocks.append({'name': f"{region.get('name')} pressure", 'scope': 'region', 'stakes': region.get('pressure'), 'ticks': 0, 'target': 4 + (idx % 3)})
    for idx, faction in enumerate(factions[:max(1, min(len(factions), count))]):
        clocks.append({'name': f"{faction.get('name')} agenda", 'scope': 'faction', 'stakes': faction.get('agenda'), 'ticks': 0, 'target': 4 + (idx % 4)})
    return clocks[:max(2, count)]

def _coherence_tests(*, frame: dict[str, Any], factions: list[dict[str, Any]], regions: list[dict[str, Any]], forbidden_elements: list[str]) -> list[dict[str, str]]:
    tests = [
        {'name': 'Constraint continuity', 'question': f"Does every new scene still obey magic={frame['magicLevel']} / tech={frame['techLevel']} / secrecy={frame['secrecy']}?", 'failureMode': 'The world drifts into a different genre without paying the cost.'},
        {'name': 'Institution pressure', 'question': 'Can at least one institution, faction, or local authority react to what the players are doing?', 'failureMode': 'The world feels empty and consequence-free.'},
        {'name': 'Region specificity', 'question': 'Does the current scene express a local pressure, landmark, or route instead of generic filler?', 'failureMode': 'Every district feels interchangeable.'},
    ]
    if factions:
        tests.append({'name': 'Faction agenda check', 'question': f"Do active powers still behave like {factions[0].get('name')}, {factions[1].get('name') if len(factions) > 1 else 'the local rival'}, or their peers would?", 'failureMode': 'Power blocs lose identity and collapse into arbitrary plot motion.'})
    if regions:
        tests.append({'name': 'Pressure expression', 'question': f"Is the scene pressure visible in {regions[0].get('name')} or {regions[1].get('name') if len(regions) > 1 else 'the current district'}?", 'failureMode': 'The world no longer pushes back.'})
    if forbidden_elements:
        tests.append({'name': 'Forbidden element guard', 'question': forbidden_elements[0], 'failureMode': 'The scenario silently breaks the world contract.'})
    return tests[:6]


def _improv_lanes(*, regions: list[dict[str, Any]], factions: list[dict[str, Any]], seeds: list[dict[str, Any]], engines: list[dict[str, Any]]) -> list[dict[str, str]]:
    lanes: list[dict[str, str]] = []
    if regions:
        lanes.append({'lane': 'Region pressure lane', 'guidance': f"If players go sideways, route through {regions[0].get('name')} pressure before inventing a new subsystem."})
    if factions:
        lanes.append({'lane': 'Faction leverage lane', 'guidance': f"Escalate with {factions[0].get('name')} or a rival demand, debt, or reprisal."})
    if seeds:
        lanes.append({'lane': 'Seed recombination lane', 'guidance': f"Rephrase or recombine the hidden truth behind '{seeds[0].get('title')}' instead of replacing the scenario wholesale."})
    if engines:
        lanes.append({'lane': 'Story engine lane', 'guidance': f"Use the {engines[0].get('name')} whenever pacing drops or players break the expected route."})
    lanes.append({'lane': 'Consequence lane', 'guidance': 'When nothing obvious fits, advance a cost, witness reaction, logistical complication, or clock instead of freezing play.'})
    return lanes[:5]


def _meeting_affordances(*, genre: str, era: str, secrecy: str, tone: str, regions: list[dict[str, Any]], institutions: list[str], landmarks: list[str], count: int) -> list[dict[str, Any]]:
    templates = [
        ('public_house', 'A shared food or drink space where strangers can remain plausibly unconnected until a rupture forces choices.'),
        ('transit_overlap', 'A station, gate, convoy, shuttle, tramline, or checkpoint where movement delays create accidental co-presence.'),
        ('official_contact', 'A mysterious or bureaucratic summons that gathers people who did not choose each other in advance.'),
        ('contract_queue', 'A queue, hiring desk, salvage board, or mission docket where private motives hide behind practical need.'),
        ('contained_crisis', 'A localized emergency traps or delays otherwise unrelated actors long enough for first impressions to matter.'),
        ('shared_witness', 'Different strangers become linked because they all saw, heard, or touched the same impossible thing.'),
    ]
    if genre in {'fantasy', 'grim_fantasy'}:
        templates.extend([
            ('roadside_hospitality', 'An inn, shrine, market hall, or ferry crossing offers neutral ground before obligation hardens.'),
            ('pilgrim_or_mercenary_muster', 'Travelers gather under a banner, contract, tithe, or escort roster but remain strangers at first.'),
        ])
    elif genre in {'transhuman_scifi', 'grim_scifi'}:
        templates.extend([
            ('mess_hall', 'A mess, canteen, recycler line, or habitat commons lets strangers observe one another before the breach.'),
            ('dockside_hold', 'A dock delay or transport lock places unrelated actors inside the same pressure chamber.'),
        ])
    elif genre in {'mythos_horror', 'urban_gothic'}:
        templates.extend([
            ('private_reading_room', 'A reading room, archive annex, or velvet back room introduces strangers through etiquette before dread breaks it.'),
            ('night_contact', 'A contact or invitation asks several people to arrive separately and trust no one yet.'),
        ])
    rows: list[dict[str, Any]] = []
    for idx, (kind, rationale) in enumerate(templates[:max(3, count + 1)], start=1):
        region = regions[(idx - 1) % len(regions)] if regions else {'name': 'neutral ground', 'landmark': landmarks[0] if landmarks else 'common hall'}
        institution = institutions[(idx - 1) % len(institutions)] if institutions else 'local institution'
        site = region.get('landmark') or landmarks[(idx - 1) % len(landmarks)] if landmarks else 'shared hall'
        rows.append({
            'kind': kind,
            'site': site,
            'region': region.get('name') or 'neutral district',
            'institution': institution,
            'playerFacingUse': rationale,
            'gmUse': f"Use {institution} or the pressure in {region.get('name') or 'the district'} to justify strangers staying in the same scene after the first disruption.",
            'knowledgeDefault': 'strangers' if kind not in {'shared_witness', 'night_contact'} else 'partial_overlap',
            'toneFit': tone,
            'secrecyFit': secrecy,
            'eraFit': era,
        })
    return rows[:max(3, count)]


def _world_state_vectors(*, frame: dict[str, Any], pressure_tracks: list[dict[str, Any]], world_clockworks: list[dict[str, Any]], timeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
    tone = str(frame.get('tone') or 'balanced')
    secrecy = str(frame.get('secrecy') or 'open')
    horror = str(frame.get('horrorMode') or 'none')
    labels = [
        ('institutional_stability', 'How reliable systems feel to ordinary people.'),
        ('civil_temperature', 'How much social strain or panic is already normalized.'),
        ('myth_pressure', 'How much rumor, dread, or belief shapes decisions.'),
        ('mobility_friction', 'How hard it is to move bodies, goods, or information.'),
    ]
    vectors = []
    for idx, (name, meaning) in enumerate(labels, start=1):
        source = (pressure_tracks[idx - 1].get('name') if idx - 1 < len(pressure_tracks) else '') or (world_clockworks[idx - 1].get('name') if idx - 1 < len(world_clockworks) else '')
        bias = 'rising' if tone in {'grim', 'paranoid', 'survival'} or horror != 'none' else 'stable'
        if name == 'institutional_stability' and secrecy in {'state_secrets', 'occult_underworld'}:
            bias = 'fragile'
        vectors.append({
            'name': name,
            'meaning': meaning,
            'bias': bias,
            'source': source,
        })
    return vectors


def _world_critique_lane(*, frame: dict[str, Any], factions: list[dict[str, Any]], regions: list[dict[str, Any]], scenario_affinities: list[dict[str, Any]], story_engines: list[dict[str, Any]], coherence_tests: list[dict[str, Any]], improv_lanes: list[dict[str, Any]], world_clockworks: list[dict[str, Any]], complexity_level: str) -> dict[str, Any]:
    strengths = [
        f"Genre spine holds because the world keeps {frame.get('genre')} aligned with {frame.get('tone')} tone.",
        f"The setting already offers {len(scenario_affinities)} scenario fits before improvisation begins.",
        f"{len(world_clockworks)} clockworks give the GM pressure that can move even when players go sideways.",
    ]
    risks = [
        'Too many late revelations can flatten regional identity if scenes stop expressing local pressure.',
        'A light model may overuse one faction if the table does not rotate leverage and geography.',
        'Surprise can become noise if new truths bypass the existing world clocks or coherence tests.',
    ]
    contradiction_risks = [
        f"Magic={frame.get('magicLevel')} must remain compatible with tech={frame.get('techLevel')} in every major reveal.",
        f"Secrecy={frame.get('secrecy')} should change who knows things, not randomly rewrite what is true.",
        'If a new scene has no faction, region, institution, or pressure attached, it probably does not belong yet.',
    ]
    salvage_moves = [
        f"Re-anchor drift through {regions[0].get('name')} pressure or {factions[0].get('name')} leverage before inventing a new subsystem." if regions and factions else 'Re-anchor drift through a region or faction pressure before inventing a new subsystem.',
        f"Use the {story_engines[0].get('name')} as the first recovery lane when pacing collapses." if story_engines else 'Recover pacing by escalating an existing engine instead of adding unrelated spectacle.',
        f"Run coherence test: {coherence_tests[0].get('name')} before allowing a setting-breaking reveal." if coherence_tests else 'Run a coherence check before allowing a setting-breaking reveal.',
    ]
    review_questions = [
        'What is the cheapest way this world pushes back today?',
        'Which institution or faction can still react if the players refuse the obvious path?',
        'What truth is currently hidden from players but stable for the GM stack?',
    ]
    return {
        'strengths': strengths[: max(2, min(4, len(strengths)))],
        'risks': risks[: max(2, min(4, len(risks)))],
        'contradictionRisks': contradiction_risks[:3],
        'salvageMoves': salvage_moves[:3],
        'reviewQuestions': review_questions[:3],
        'confidence': 'high' if complexity_level in {'major', 'extended'} else ('medium' if complexity_level == 'medium' else 'bounded'),
        'worldLoadAdvice': 'Use medium-or-better models for richer hidden architecture, otherwise lean harder on the guardrails and clocks.',
    }


def _world_documents(*, title: str, premise: str, player_facing_brief: str, pillars: list[str], invariants: list[str], factions: list[dict[str, Any]], regions: list[dict[str, Any]], gm_truths: list[str], guardrails: list[str], scenario_affinities: list[dict[str, Any]], story_engines: list[dict[str, Any]], critique_lane: dict[str, Any], state_vectors: list[dict[str, Any]], world_clockworks: list[dict[str, Any]], meeting_affordances: list[dict[str, Any]]) -> dict[str, Any]:
    public_atlas = {
        'elevatorPitch': premise,
        'knownTruths': pillars[:2] + invariants[:1],
        'regionPostcards': [f"{row.get('name')}: {row.get('function')}" for row in regions[:3]],
        'factionFaces': [f"{row.get('name')}: {row.get('signature') or row.get('method') or row.get('agenda')}" for row in factions[:3]],
    }
    hidden_atlas = {
        'gmTruths': gm_truths[:4],
        'privateFactionLeverage': [f"{row.get('name')}: {row.get('weakness')} / {row.get('agenda')}" for row in factions[:3]],
        'regionalPressure': [f"{row.get('name')}: {row.get('pressure')}" for row in regions[:3]],
    }
    contradiction_sheet = "\n".join([f"Risk: {row}" for row in (critique_lane.get('contradictionRisks') or [])] + [f"Guardrail: {row}" for row in guardrails[:2]])
    assembly_sheet = "\n".join([f"Entry affordance: {row.get('kind')} @ {row.get('site')} — {row.get('playerFacingUse')}" for row in meeting_affordances[:4]])
    return {
        'playerGuide': "\n".join([title, player_facing_brief, f"Likely campaign fits: {', '.join(row['scenario'] for row in scenario_affinities[:3])}"] + [f"• {row}" for row in pillars[:3]]),
        'tableAtlas': "\n".join([premise] + [f"Region: {row.get('name')} — {row.get('function')} / {row.get('pressure')}" for row in regions[:3]]),
        'gmDossier': "\n".join([premise] + [f"Truth: {row}" for row in gm_truths[:3]] + [f"Guardrail: {row}" for row in guardrails[:3]] + [f"Engine: {row.get('name')} — {row.get('use')}" for row in story_engines[:3]]),
        'tableSituation': "\n".join([f"Vector: {row.get('name')} = {row.get('bias')} ({row.get('source')})" for row in state_vectors[:4]] + [f"Clock: {row.get('name')} [{row.get('ticks')}/{row.get('target')}]" for row in world_clockworks[:3]]),
        'contradictionSheet': contradiction_sheet,
        'gmEscalationSheet': "\n".join([f"Salvage: {row}" for row in (critique_lane.get('salvageMoves') or [])] + [f"Question: {row}" for row in (critique_lane.get('reviewQuestions') or [])]),
        'assemblyAtlas': assembly_sheet,
        'publicAtlas': public_atlas,
        'hiddenAtlas': hidden_atlas,
    }


def generate_world_frame(payload: dict[str, Any] | None) -> dict[str, Any]:
    payload = payload if isinstance(payload, dict) else {}
    from branch_demo.historical_dossier import requested, documented_studio_frame
    physical = str(payload.get('physicalEnvironment') or '').strip()
    if physical and physical not in WORLD_OPTIONS['physicalEnvironment']:
        raise ValueError('Milieu physique du Studio non reconnu.')
    if requested(payload):
        if physical:
            raise ValueError('Le dossier historique fait autorité sur le milieu physique.')
        return documented_studio_frame(payload)
    raw_seed = payload.get('seed')
    if raw_seed is None or str(raw_seed).strip() == '':
        seed = random.randint(1, 2_147_483_647)
    else:
        seed = int(raw_seed)
    rng = random.Random(seed)
    complexity_level = str(payload.get('complexityLevel') or 'medium')
    complexity = _complexity_profile(complexity_level)
    # WF1: do not silently fill fantasy/medieval/iron when the caller omitted fields.
    from branch_demo.generation_params import params_from_payload, UNSPECIFIED, attach_generation_params
    gen_params = params_from_payload(payload)
    genre = str(gen_params['genre']['value'] or UNSPECIFIED)
    era = str(gen_params['era']['value'] or UNSPECIFIED)
    tone = str(gen_params['tone']['value'] or UNSPECIFIED)
    magic_level = str(gen_params['magicLevel']['value'] or UNSPECIFIED)
    tech_level = str(gen_params['techLevel']['value'] or UNSPECIFIED)
    # Soft operational defaults that are not genre identity (still provenance-stamped below).
    horror_mode = str(payload.get('horrorMode') or 'none')
    secrecy = str(payload.get('secrecy') or 'open')
    detail_depth = str(payload.get('detailDepth') or 'table_ready')
    surprise_mode = str(payload.get('surpriseMode') or 'declared')
    coherence_bias = str(payload.get('coherenceBias') or 'balanced')
    language = str(payload.get('language') or gen_params['language']['value'] or 'fr')
    data = _genre_data(genre)

    naming = ledger_from_payload({
        'seed': seed, 'language': language, 'genre': genre, 'era': era,
        'tone': tone, 'societyHint': secrecy,
    })
    requested_title = str(payload.get('title') or '').strip()
    if requested_title:
        title = naming.register_canon('world:title', requested_title, kind='title', reason='table_or_pack_title')
    else:
        title = naming.name('world:title', kind='title', function=f'{tone}:{genre}')

    locations = list(data['locations'])
    hooks = list(data['hooks'])
    archetypes = list(data['archetypes'])
    species = list(data['species'])
    institutions = list(data['institutions'])
    faction_cues = list(data['faction_bases'])
    region_cues = list(data['region_bases'])
    landmark_cues = list(data['landmarks'])
    tags = list(dict.fromkeys(data['tags'] + [tone, magic_level, horror_mode if horror_mode != 'none' else secrecy]))

    chosen_region_cues = _pick_unique(rng, region_cues, int(complexity['regions']))
    chosen_faction_cues = _pick_unique(rng, faction_cues, int(complexity['factions']))
    chosen_landmark_cues = _pick_unique(rng, landmark_cues, max(3, int(complexity['regions'])))
    chosen_hooks = _pick_unique(rng, hooks, int(complexity['seeds']))
    shared_event = f'event:founding:{seed % 97}'

    premise = (
        f"{title} is a {tone} {genre.replace('_', ' ')} frame in a {era.replace('_', ' ')} context. "
        f"Technology resolves at {tech_level}; magic resolves at {magic_level}; secrecy runs {secrecy}."
    )
    pillars = list(dict.fromkeys([
        *data['world_pillar_templates'],
        f"The table should feel {tone}, not tonally neutral.",
        f"The world treats secrecy as {secrecy.replace('_', ' ')} rather than universally transparent.",
    ]))[:4]
    invariants = [
        f"Era constraint: {era.replace('_', ' ')} social assumptions remain visible in law, transport, and everyday leverage.",
        f"Technology constraint: problems must be solvable through {tech_level.replace('_', ' ')} means unless a scene explicitly breaks that boundary.",
        data['forbidden_templates'].get(magic_level, data['forbidden_templates']['medium']),
        f"Horror mode: {horror_mode.replace('_', ' ')}. Escalation should match this pressure instead of jumping genres mid-session.",
    ]
    forbidden_elements = [
        'Do not introduce setting-changing revelations without anchoring them to an institution, a cost, or a known pressure track.',
        'Do not let the scenario invalidate the world pillars just to create surprise.',
        data['forbidden_templates'].get(magic_level, data['forbidden_templates']['medium']),
    ]
    chosen_landmarks = []
    for idx, cue in enumerate(chosen_landmark_cues, start=1):
        chosen_landmarks.append(naming.name(
            f'landmark:{idx}:{cue}', kind='landmark', function=str(cue),
            event_id=shared_event if idx <= 2 else '',
        ))
    regions = []
    for idx, cue in enumerate(chosen_region_cues, start=1):
        region_name = naming.name(
            f'region:{idx}:{cue}', kind='region', function=str(cue),
            event_id=shared_event if idx <= 2 else '',
        )
        regions.append({
            'id': f'region:{idx}',
            'name': region_name,
            'function': rng.choice(['frontier choke-point', 'political hinge', 'trade artery', 'occult sink', 'military buffer']),
            'pressure': rng.choice(['scarcity', 'debt', 'heresy', 'weather', 'disease', 'surveillance']),
            'landmark': chosen_landmarks[(idx - 1) % len(chosen_landmarks)],
            'functionCue': str(cue),
        })
    faction_rows = []
    for idx, cue in enumerate(chosen_faction_cues, start=1):
        faction_name = naming.name(f'faction:{idx}:{cue}', kind='faction', function=str(cue))
        faction_rows.append({
            'id': f'faction:{idx}',
            'name': faction_name,
            'agenda': rng.choice(['consolidate leverage', 'recover a secret', 'weaponize fear', 'control transport', 'monetize the crisis']),
            'method': rng.choice(['soft blackmail', 'ritual secrecy', 'bureaucratic capture', 'mercenary force', 'information asymmetry']),
            'weakness': rng.choice(['internal schism', 'public scandal risk', 'resource dependency', 'ritual bottleneck', 'overstretched logistics']),
            'signature': institutions[(idx - 1) % len(institutions)],
            'functionCue': str(cue),
        })
    pressure_tracks = [
        {'name': 'Institutional pressure', 'stakes': f"How far local institutions bend {title} before they break."},
        {'name': 'Hidden pressure', 'stakes': f"What the {secrecy.replace('_', ' ')} layer costs ordinary people."},
        {'name': 'World bleed', 'stakes': f"How {horror_mode.replace('_', ' ')} fallout contaminates ordinary decisions." if horror_mode != 'none' else 'How accumulated choices destabilize normal life.'},
        {'name': 'Logistics drag', 'stakes': 'Travel, supply, or maintenance pressure accumulates even when no one is watching.'},
        {'name': 'Myth pressure', 'stakes': 'Belief, rumor, and half-known truth shape what actors dare to do.'},
        {'name': 'Civil fracture', 'stakes': 'What ordinary people will tolerate before norms fracture in public.'},
    ][:max(3, int(complexity['timeline']))]
    world_questions = [
        f"Which institution actually benefits from the current order in {title}?",
        f"What does everyone pretend is normal even though the table can tell it is not?",
        f"What would collapse first if transport, ritual, or information stopped for three days?",
    ]
    adventure_seeds = []
    for idx, hook in enumerate(chosen_hooks, start=1):
        adventure_seeds.append({
            'title': f"Seed {idx}",
            'hook': hook,
            'hiddenTruth': rng.choice([
                'The apparent culprit is downstream of the real leverage holder.',
                'A trusted institution is quietly routing the crisis for profit.',
                'The visible event is a symptom of a much older unresolved pact.',
                'A logistical failure is masking a political purge.',
            ]),
            'stakes': rng.choice(['reputation', 'supply', 'sanity', 'territory', 'faith', 'continuity']),
        })
    player_facing_brief = (
        f"{title} asks players to engage a {tone} world where {genre.replace('_', ' ')} assumptions are real, "
        f"but bounded by {era.replace('_', ' ')} institutions, {tech_level.replace('_', ' ')} tools, and {secrecy.replace('_', ' ')} power." 
    )
    gm_truths = [
        f"Keep the world coherent: {pillars[0]}",
        f"Use at least one faction and one region pressure in the first hour of play.",
        f"When players leave the obvious lane, route them through region pressure, faction agenda, or an adventure seed instead of inventing a disconnected subplot.",
    ]
    guardrails = [
        f"Coherence bias: {coherence_bias.replace('_', ' ')}.",
        f"Detail depth: {detail_depth.replace('_', ' ')}. Expand only when the table leans into it.",
        f"Surprise mode: {surprise_mode.replace('_', ' ')}. World truth may remain partially hidden from players, but must remain stable to the GM stack.",
    ]

    summary = premise
    description = str(payload.get('description') or f"A procedurally-prepared world frame built for the LangSuite JDR branch. Horror mode: {horror_mode}; secrecy: {secrecy}.")
    frame = {
        'era': era,
        'genre': genre,
        'magicLevel': magic_level,
        'techLevel': tech_level,
        'tone': tone,
        'horrorMode': horror_mode,
        'secrecy': secrecy,
        'detailDepth': detail_depth,
        'surpriseMode': surprise_mode,
        'coherenceBias': coherence_bias,
        'complexityLevel': complexity_level,
        'complexityProfile': complexity,
    }
    scenario_affinities = _scenario_affinities(genre=genre, tone=tone, horror_mode=horror_mode, magic_level=magic_level, tech_level=tech_level)[:max(2, int(complexity['engines']))]
    story_engines = _story_engines(genre=genre, tone=tone, secrecy=secrecy, horror_mode=horror_mode)[:max(2, int(complexity['engines']))]
    coherence_tests = _coherence_tests(frame=frame, factions=faction_rows, regions=regions, forbidden_elements=forbidden_elements)[:max(2, int(complexity['tests']))]
    improv_lanes = _improv_lanes(regions=regions, factions=faction_rows, seeds=adventure_seeds, engines=story_engines)[:max(2, int(complexity['lanes']))]
    meeting_affordances = _meeting_affordances(genre=genre, era=era, secrecy=secrecy, tone=tone, regions=regions, institutions=institutions, landmarks=chosen_landmarks, count=max(3, int(complexity['lanes'])))
    world_timeline = _world_timeline(rng=rng, era=era, genre=genre, secrecy=secrecy, count=int(complexity['timeline']))
    world_clockworks = _world_clockworks(regions=regions, factions=faction_rows, count=int(complexity['timeline']))
    world_state_vectors = _world_state_vectors(frame=frame, pressure_tracks=pressure_tracks, world_clockworks=world_clockworks, timeline=world_timeline)
    world_critique = _world_critique_lane(frame=frame, factions=faction_rows, regions=regions, scenario_affinities=scenario_affinities, story_engines=story_engines, coherence_tests=coherence_tests, improv_lanes=improv_lanes, world_clockworks=world_clockworks, complexity_level=complexity_level)
    document_bundle = _world_documents(
        title=title,
        premise=premise,
        player_facing_brief=player_facing_brief,
        pillars=pillars,
        invariants=invariants,
        factions=faction_rows,
        regions=regions,
        gm_truths=gm_truths,
        guardrails=guardrails,
        scenario_affinities=scenario_affinities,
        story_engines=story_engines,
        critique_lane=world_critique,
        state_vectors=world_state_vectors,
        world_clockworks=world_clockworks,
        meeting_affordances=meeting_affordances,
    )
    world_foundry = {
        'premise': premise,
        'pillars': pillars,
        'invariants': invariants,
        'forbiddenElements': forbidden_elements,
        'regions': regions,
        'factions': faction_rows,
        'pressureTracks': pressure_tracks,
        'worldQuestions': world_questions,
        'adventureSeeds': adventure_seeds,
        'playerFacingBrief': player_facing_brief,
        'gmTruths': gm_truths,
        'guardrails': guardrails,
        'worldTimeline': world_timeline,
        'worldClockworks': world_clockworks,
        'meetingAffordances': meeting_affordances,
        'institutions': institutions,
        'landmarks': chosen_landmarks,
        'scenarioAffinities': scenario_affinities,
        'storyEngines': story_engines,
        'coherenceTests': coherence_tests,
        'improvLanes': improv_lanes,
        'worldStateVectors': world_state_vectors,
        'worldCritique': world_critique,
        'documentBundle': document_bundle,
        'complexityLevel': complexity_level,
        'publicAtlas': document_bundle['publicAtlas'],
        'hiddenAtlas': document_bundle['hiddenAtlas'],
    }
    # Starter locals from place-name / landmark facts — genre/era alone never force orbital.
    from branch_demo.inhabited_region import localize_occupation
    from branch_demo.milieu_sketch import bank_for_physical_environment, build_milieu_sketch
    _milieu_stub = {
        'title': title,
        'description': description,
        'constraints': {'genre': genre, 'era': era, 'tags': list(tags)},
        'places': [
            {
                'id': str(r.get('id') or f'region:{idx}'),
                'name': str(r.get('name') or ''),
                'tags': list(r.get('tags') or []),
                'summary': str(r.get('summary') or r.get('pressure') or ''),
                'landmark': str((chosen_landmarks[idx] if idx < len(chosen_landmarks) else '') or ''),
            }
            for idx, r in enumerate(regions[:6])
        ],
    }
    if physical:
        _milieu_stub['milieuFacts'] = {'physicalEnvironment': physical, 'authorProvided': True,
            'source':'author','fieldProvenance':{'physicalEnvironment':{'tier':'author','source':'author'}}}
    _milieu_sketch = build_milieu_sketch(_milieu_stub, seed=seed, language=language)
    milieu_bank = bank_for_physical_environment(
        str(_milieu_sketch.get('physicalEnvironment') or _milieu_sketch.get('kind') or '')
    )
    occ_pool = [o for o in (milieu_bank.get('occupations') or ('habitant',)) if str(o).strip()] or ['habitant']
    occ_a = occ_pool[seed % len(occ_pool)]
    occ_b = occ_pool[(seed + 3) % len(occ_pool)]
    if occ_b == occ_a:
        occ_b = occ_pool[(seed + 5) % len(occ_pool)]
    local_a_name = naming.name(
        'npc:local:a', kind='person', role=occ_a, function=occ_a,
        related_place=regions[0]['name'],
    )
    local_b_name = naming.name(
        'npc:local:b', kind='person', role=occ_b, function=occ_b,
        related_place=regions[1]['name'] if len(regions) > 1 else regions[0]['name'],
    )
    world_foundry['namingLedger'] = naming.snapshot()
    def _bank_pick(key: str, offset: int = 0) -> str:
        rows = [str(x) for x in (milieu_bank.get(key) or ()) if str(x).strip()]
        return rows[(seed + offset) % len(rows)] if rows else ''
    world_foundry['milieuHints'] = {
        'physicalEnvironment': _milieu_sketch.get('physicalEnvironment'),
        'settlementReason': _bank_pick('settlementReasons'),
        'livelihood': _bank_pick('livelihoods'),
        'exchange': _bank_pick('exchanges'),
        'resourceControl': _bank_pick('resourceControls') if _milieu_sketch.get('requiresResourceController') else '',
        'pastEvent': _bank_pick('pastEvents', 1),
        'requiresResourceController': bool(_milieu_sketch.get('requiresResourceController')),
        'version': _milieu_sketch.get('version'),
        # Provisional studio defaults — accepted foundry / author facts must win.
        'fieldProvenance': {
            'physicalEnvironment': {'tier': 'provisional_studio', 'source': 'world_studio_milieu_hints'},
            'requiresResourceController': {'tier': 'provisional_studio', 'source': 'world_studio_milieu_hints'},
        },
    }
    game = {
        'summary': summary,
        'startingLocations': [regions[0]['name'], regions[1]['name'], chosen_landmarks[0]],
        'hooks': [seed['hook'] for seed in adventure_seeds],
        'sceneTags': list(dict.fromkeys(tags)),
        'npcs': [
            {
                'id': 'npc:local:a', 'name': local_a_name,
                'role': localize_occupation(occ_a, language=language),
                'temperament': tone, 'species': species[0],
                'agenda': faction_rows[0]['agenda'],
                'placeHint': regions[0]['name'],
                'observed': _bank_pick('pastEvents'),
            },
            {
                'id': 'npc:local:b', 'name': local_b_name,
                'role': localize_occupation(occ_b, language=language),
                'temperament': secrecy, 'species': species[0],
                'agenda': faction_rows[1]['agenda'] if len(faction_rows) > 1 else faction_rows[0]['agenda'],
                'placeHint': regions[1]['name'] if len(regions) > 1 else regions[0]['name'],
                'observed': _bank_pick('pastEvents', 1),
            },
        ],
        'characterOptions': {'archetypes': archetypes, 'species': species},
        'frame': frame,
        'worldFoundry': world_foundry,
        'namingLedger': naming.snapshot(),
    }
    if physical:
        # The choice is a game fact, not a genre hint. Preserve it in the
        # exact preview, draft and accepted world preparation.
        game['milieuFacts'] = deepcopy(_milieu_stub['milieuFacts'])
    record = build_inline_pack('world', {
        'id': str(payload.get('id') or f'user_world_{_sid(title)}'),
        'title': title,
        'description': description,
        'game': game,
        'module': {
            # themeHints must be Python identifiers (ModuleLibraryEntry). Free-text
            # era values like "cité contemporaine voilée" previously 422'd bootstrap
            # and left parties stuck in status=creating (lot20).
            'themeHints': [h for h in (_sid(genre), _sid(tone), _sid(era), _sid(horror_mode), _sid(secrecy), _sid(detail_depth)) if h],
            'compatibilityNotes': f'Generated world frame for {genre} / {era} with {coherence_bias} coherence bias.',
            'runtimeContext': [
                {'key': 'world_frame', 'value': summary},
                {'key': 'world_premise', 'value': premise},
                {'key': 'world_guardrails', 'value': '; '.join(guardrails)},
            ],
        },
    }, fallback_id=f'user_world_{_sid(title)}', fallback_title=title)
    assert record is not None
    result = {
        'record': record.raw,
        'catalogRow': record.catalog_row(),
        'generationParams': gen_params,
        'preview': {
            'title': title,
            'complexityLevel': complexity_level,
            'complexityProfile': complexity,
            'premise': premise,
            'pillars': pillars,
            'invariants': invariants,
            'regions': regions,
            'factions': faction_rows,
            'adventureSeeds': adventure_seeds,
            'guardrails': guardrails,
            'playerFacingBrief': player_facing_brief,
            'scenarioAffinities': scenario_affinities,
            'storyEngines': story_engines,
            'coherenceTests': coherence_tests,
            'improvLanes': improv_lanes,
            'worldTimeline': world_timeline,
            'worldClockworks': world_clockworks,
            'meetingAffordances': meeting_affordances,
            'worldStateVectors': world_state_vectors,
            'worldCritique': world_critique,
            'publicAtlas': document_bundle['publicAtlas'],
            'hiddenAtlas': document_bundle['hiddenAtlas'],
            'documentBundle': document_bundle,
            'generationParams': gen_params,
        },
    }
    game['generationParams'] = gen_params
    world_foundry['generationParams'] = gen_params
    return result
