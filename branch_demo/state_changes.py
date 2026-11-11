"""Bounded same-call world mutations. The model proposes; the kernel applies.

No generated field can change statistics, grant XP, spend another human's turn,
or grant a power. Updates are validated on a copy before any are committed.
"""
from copy import deepcopy
import json
import re
from branch_demo.table_intents import asserted_text, normalized, intent_kind


def actors(state):
    return {a['id']: a for group in state.get('actors', {}).values()
            if isinstance(group, list) for a in group if isinstance(a, dict) and a.get('id')}


def requested_change(text):
    value = asserted_text(text)
    if intent_kind(text) == 'move':
        return 'move'
    if re.search(r'\b(?:je (?:ramasse|prends|donne|remets|depose|jette)|je te donne|je lui donne|i (?:take|give|drop|pick up)|faire venir)\b', value):
        if not re.search(r'\b(?:prends le temps|prends la parole|donne un coup)\b', value):
            return 'possession'
    return ''


def _name_is_unambiguous_in_declaration(actor, roster, action_text):
    name = normalized(actor.get('name', '')).strip()
    if not name:
        return False
    declaration = normalized(asserted_text(action_text))
    aliases = [name]
    parts = name.split()
    if len(parts) > 1:
        first = parts[0]
        matches = [row for row in roster.values()
                   if normalized(row.get('name', '')).strip().split()[:1] == [first]]
        if len(matches) == 1:
            aliases.append(first)
    return any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', declaration)
               for alias in aliases)


def split_changes(text):
    match = re.search(r'<state_changes>(.*?)</state_changes>', text, re.S)
    if not match:
        return text, None
    try:
        rows = json.loads(match.group(1))
    except (ValueError, TypeError):
        raise ValueError('state_changes doit être une liste JSON.')
    if not isinstance(rows, list) or len(rows) > 8 or any(not isinstance(r, dict) for r in rows):
        raise ValueError('Liste de changements invalide.')
    return (text[:match.start()] + text[match.end():]).strip(), rows


def instruction(state, actor_id, action_text):
    roster = [{'id': a['id'], 'name': a.get('name'), 'location': a.get('currentLocation', state.get('scene', {}).get('location', '')),
               'inventory': a.get('inventory', [])} for a in actors(state).values()]
    return ('\nSTATE MUTATION CONTRACT: if an object is acquired, transferred or dropped, or a character moves to a different place, '
            'append <state_changes>[...]</state_changes> in this same answer. Otherwise append <state_changes>[]</state_changes>, never a bare array in the public prose. '
            'Each row: {"op":"acquire|transfer|drop|move","actorId":"id","evidence":"exact short phrase in your public prose",'
            'Evidence must quote your own public answer, never the player declaration or a fact outside that answer. '
            '"item":"object label","targetActorId":"recipient id","location":"short destination name"}. '
            'For acquire, transfer or drop, the exact item label must also appear in your public prose; do not substitute a synonym or abbreviation. '
            'Only use fields relevant to the operation. Transfer/drop requires an item the actor actually carries. '
            'A move may include a co-located AI companion or NPC explicitly named in the declaration, voluntarily accompanying or guiding the acting character to the SAME destination. Include the acting character move too. Never move another human without their own action. '
            'Narrate only confirmed outcomes. Possessions and moves must match this block; '
            'injury and recovery must match the authoritative resolution and resource receipt, not this block. '
            'Use inventory labels exactly. Keep destination names short. Do not turn an attempted action into success against its roll. '
            f'Acting ID: {actor_id}. Requested change: {requested_change(action_text) or "none required"}. Current state: '
            + json.dumps(roster, ensure_ascii=False))


def validate_power(state, actor, text, action_id=''):
    value = asserted_text(text)
    magical = bool(re.search(r'\b(?:sort|sorts|magie|magique|telekinesie|incantation|spell|magic|telekinesis)\b', value))
    powers = actor.get('rulesSheet', {}).get('powers', [])
    attempts_magic = magical and bool(re.search(r'\b(?:utilise|lance|invoque|telekinesie|telekinesis|cast|channel)\b', value))
    if (attempts_magic or action_id == 'cast_power' or intent_kind(text) == 'cast_power') and actor.get('characterBuild'):
        if not state.get('characterCatalog', {}).get('magic') or not any(p.get('kind') == 'magic' for p in powers):
            raise ValueError('Votre personnage ne possède pas ce pouvoir magique. Décrivez une tentative utilisant ses compétences ou son matériel.')


def apply_changes(state, rows, *, actor_id, action_text, public_text, outcome='freeform'):
    from branch_demo.canonical_consequences import apply_canonical_consequence
    from branch_demo.temporal_memory import append_canonical_event
    if rows is None and requested_change(action_text):
        raise ValueError('Le MJ doit confirmer les changements, ou une liste vide si la tentative échoue.')
    rows = rows or []
    if rows and outcome in {'failure', 'mishap'}:
        raise ValueError('Un échec ne peut pas accorder le déplacement ou l’objet tenté.')
    trial = deepcopy(state); roster = actors(trial)
    if actor_id not in roster:
        raise ValueError('Acteur du changement introuvable.')
    origin = roster[actor_id].get('currentLocation') or trial.get('scene', {}).get('location', '')
    for actor in roster.values():
        if not actor.get('currentLocation'): actor['currentLocation'] = origin
    acting_moves = [r for r in rows if r.get('op') == 'move' and r.get('actorId') == actor_id]
    moved_ids = [r.get('actorId') for r in rows if r.get('op') == 'move']
    if len(moved_ids) != len(set(moved_ids)):
        raise ValueError('Un personnage ne peut avoir qu’une destination par déplacement.')
    for row in rows:
        aid = row.get('actorId'); op = row.get('op'); actor = roster.get(aid)
        evidence = normalized(row.get('evidence', '')).strip()
        compact_evidence = ' '.join(evidence.split())
        compact_public = ' '.join(normalized(public_text).split())
        if not actor or len(compact_evidence) < 8 or compact_evidence not in compact_public:
            raise ValueError('Changement sans acteur ou preuve narrative valide.')
        if aid != actor_id:
            if (op != 'move' or actor.get('type') not in {'ai', 'npc'} or not normalized(actor.get('name', '')).strip()
                    or not _name_is_unambiguous_in_declaration(actor, roster, action_text)
                    or actor['currentLocation'] != origin or len(acting_moves) != 1
                    or normalized(row.get('location', '')) != normalized(acting_moves[0].get('location', ''))):
                raise ValueError('Le changement appartient à un autre personnage.')
        if op == 'move':
            if requested_change(action_text) != 'move':
                raise ValueError('Déplacement non demandé.')
            destination = str(row.get('location') or '').strip()
            if not 2 <= len(destination) <= 120 or normalized(destination) not in normalized(public_text):
                raise ValueError('Destination absente ou imprécise.')
            actor['currentLocation'] = destination
            facts = [{'key': f'actor.{aid}.location', 'value': destination, 'visibility':'actors', 'visibleActorIds':[aid]}]
            if aid == actor_id:
                trial['scene']['location'] = destination
                facts.append({'key':'scene.location', 'value':destination, 'visibility':'actors', 'visibleActorIds':[aid]})
            append_canonical_event(trial, kind='movement', summary=row['evidence'], actor_id=aid, visibility='actors', visible_actor_ids=[aid], facts=facts)
        elif op in {'acquire', 'transfer', 'drop'}:
            item = str(row.get('item') or '').strip()
            if not 2 <= len(item) <= 120 or normalized(item) not in normalized(public_text):
                raise ValueError('Objet absent ou imprécis.')
            inventory = actor.get('inventory', [])
            if op in {'transfer', 'drop'} and item not in inventory:
                raise ValueError('Le personnage ne possède pas cet objet.')
            target = roster.get(row.get('targetActorId')) if op == 'transfer' else actor
            if not target or (op == 'transfer' and target['currentLocation'] != actor['currentLocation']):
                raise ValueError('Le destinataire est hors de portée.')
            records = trial.get('canonicalConsequenceLedger', {}).get('records', {}).values()
            previous = next((r for r in records if r.get('family') == 'possession' and r.get('value', {}).get('itemLabel') == item and 'items' not in r.get('value', {})), {})
            cid = previous.get('consequenceId') or 'item-' + re.sub('[^a-z0-9]+', '-', normalized(item)).strip('-')
            audience = [a['id'] for a in roster.values() if a['currentLocation'] == actor['currentLocation']]
            apply_canonical_consequence(trial, family='possession', consequence_id=cid, actor_id=aid, visibility='actors', visible_actor_ids=audience,
                data={'itemLabel':item, 'holderActorId': target['id'] if op != 'drop' else '',
                      'ownerActorId':target['id'] if op != 'drop' else '', 'previousHolderActorId':aid if op != 'acquire' else '',
                      'status':'held' if op != 'drop' else 'dropped', 'quantity':1}, summary=row['evidence'])
        else:
            raise ValueError('Type de changement non autorisé.')
    if any(r.get('op') == 'move' and r.get('actorId') == actor_id for r in rows):
        from branch_demo.world_continuity import advance_world_time
        advance_world_time(trial, minutes=5, reason='déplacement entre lieux', source='player_action')
    # An empty list explicitly confirms a refusal or an impossible action. The
    # contract must never force the model to invent success to satisfy a schema.
    # Preserve references held by the ongoing turn resolver.
    for aid, updated in roster.items():
        original = actors(state)[aid]; original.clear(); original.update(updated)
    state['scene'].clear(); state['scene'].update(trial['scene'])
    for key in ('canonicalTimeline','canonicalFacts','actorBeliefRuntime','canonicalConsequenceLedger','worldContinuityRuntime'):
        if key in trial: state[key] = trial[key]
    return rows


def project_possession(state, row, previous):
    """Project individual possessions; aggregate inventory snapshots are receipts."""
    if 'items' in row:
        return
    roster = actors(state); item = row.get('itemLabel')
    old = previous.get('holderActorId') or row.get('previousHolderActorId')
    holder = row.get('holderActorId') if row.get('status') == 'held' else ''
    if holder and holder not in roster:
        raise ValueError('Détenteur inconnu.')
    for aid in {old, holder} - {None, ''}:
        actor = roster.get(aid)
        if not actor: continue
        inventory = actor.setdefault('inventory', [])
        equipment = actor.get('equipment')
        if not isinstance(equipment, dict):
            equipment = {'equipped':[], 'bag':list(inventory), 'capacity':max(6,len(inventory))}; actor['equipment'] = equipment
        if aid == holder:
            if item not in inventory: inventory.append(item)
            if item not in equipment.get('equipped', []) and item not in equipment.setdefault('bag', []): equipment['bag'].append(item)
        else:
            actor['inventory'] = [x for x in inventory if x != item]
            for slot in ('equipped','bag'): equipment[slot] = [x for x in equipment.get(slot, []) if x != item]


def xp_for_resolution(state, actor, resolution, target_id):
    """Reward one resolved challenge per scene/action/target, never command count."""
    if not resolution.roll or resolution.outcome in {'failure','mishap'} or resolution.action_kind in {'freeform','move','recover'}:
        return 0
    key = '|'.join(str(x) for x in (state.get('scene',{}).get('id'), state.get('worldMemory',{}).get('currentSceneNo',1), resolution.action_kind, target_id))
    seen = actor.setdefault('progressionChallenges', [])
    if key in seen: return 0
    seen.append(key); del seen[:-200]
    return 1
