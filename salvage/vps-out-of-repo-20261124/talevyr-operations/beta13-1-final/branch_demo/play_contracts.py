"""Small contracts shared by preparation and the existing GM call. No extra calls."""
import json


def failure_harm(resolution):
    if resolution.action_kind not in {'attack', 'climb', 'resist', 'defend'}:
        return 0
    return {'failure': 1, 'mishap': 2}.get(resolution.outcome, 0)


def narrative_contract(state, resolution):
    actors = [a for rows in state.get('actors', {}).values() if isinstance(rows, list) for a in rows if isinstance(a, dict)]
    facts = {'resources': [{'actor':a.get('name'), 'tracks':a.get('resources', []), 'location':a.get('currentLocation',state.get('scene',{}).get('location'))} for a in actors], 'resourceReceipt':state.get('lastResourceReceipt',{}), 'possessions': [{'actor': a.get('name'), 'items': a.get('inventory', [])[:12]} for a in actors],
             'injuries': [{'actor': a.get('name'), 'harm': a.get('harm', 0), 'wounds': a.get('wounds', [])} for a in actors]}
    return (
        '\nTABLE RESPONSE CONTRACT (takes precedence over atmospheric pacing suggestions): '
        'Start by answering the attempted action or actual question. Success gives its concrete benefit now: '
        'an obtained clue, object, access or completed task. Do not turn success into another lock or demand '
        'the same check again. A partial success gives the benefit with the established cost. '
        'An ordinary question or observation gives readily available information without a new obstacle. '
        'Failure changes one relevant thing and leaves a feasible continuation; narrate only the scheduled harm below. '
        'Do not escalate merely because somebody spoke, waited or observed. NPCs may cooperate, misunderstand, '
        'disagree or pursue a practical goal; they do not all withhold information. '
        'Resource recovery is already applied in the receipt: never promise additional points or full recovery. '
        'Respect who holds each item and the last established location; a transfer needs an actual event. '
        'Never narrate an unchosen PC decision. Avoid generic table atmosphere, pressure recaps and option menus. '
        'Use 1-2 paragraphs, usually 70-140 words; stop after a useful change and leave the humans space. '
        'Write all public prose in the selected session language. '
        f'Committed resolution: {resolution.outcome}. Scheduled harm for the acting character: {failure_harm(resolution)}. Current concrete state before this harm: '
        + json.dumps(facts, ensure_ascii=False) + '\n'
    )


def character_brief_roster(state):
    """Only characters whose fiction is authored by preparation, not player text."""
    return [{'id': a['id'], 'name': a.get('name'), 'role': a.get('archetype') or a.get('role'),
             'biography': a.get('biography', ''), 'equipment': a.get('inventory', [])}
            for bucket in ('humans', 'aiPlayers', 'npcs')
            for a in state.get('actors', {}).get(bucket, [])
            if bucket != 'humans' or state.get('config', {}).get('imposedCharacters')]


def apply_character_briefs(state, rows):
    from branch_demo.language_policy import text_matches_language
    allowed = {a['id'] for a in character_brief_roster(state)}
    lang = state.get('config', {}).get('language', 'fr')
    applied = []
    actors = {a['id']: a for bucket in ('humans','aiPlayers','npcs') for a in state.get('actors', {}).get(bucket, [])}
    for row in (rows if isinstance(rows, list) else [])[:20]:
        if not isinstance(row, dict) or row.get('id') not in allowed:
            continue
        bio = row.get('biography')
        motive = row.get('motivation')
        if not isinstance(bio, str) or not 80 <= len(bio.strip()) <= 1600 or not text_matches_language(bio, lang):
            continue
        actor = actors[row['id']]
        changed = actor.get('biography') != bio.strip()
        actor['biography'] = bio.strip()
        actor['biographySource'] = 'scenario_preparation'
        if isinstance(motive, str) and motive.strip() and len(motive) <= 500 and text_matches_language(motive, lang):
            changed = changed or actor.get('privateObjective') != motive.strip()
            actor['privateObjective'] = motive.strip()
        if changed and actor.get('type') == 'human':
            for claim in state.get('tableSync', {}).get('seatClaims', []):
                if claim.get('actorId') == actor['id']:
                    state.setdefault('lobby', {}).setdefault('ready', {})[claim['seatId']] = False
            actor['preparationChanged'] = True
        applied.append(actor['id'])
    return applied


def rename_prepared_npc(state, actor, name):
    """Change a generated identity before launch, keeping stable actor IDs."""
    if state.get('lobby', {}).get('phase') == 'in_play':
        return
    old = actor.get('name', '')
    if not old or old == name:
        return
    def replace(value):
        if isinstance(value, str): return value.replace(old, name)
        if isinstance(value, list): return [replace(x) for x in value]
        if isinstance(value, dict): return {k:replace(v) for k,v in value.items()}
        return value
    actor.update(replace(actor)); actor['name'] = name
    for key in ('preparedScenario','openingSceneFrame','worldMemory','canonicalFacts','promptDossier'):
        if key in state: state[key] = replace(state[key])
