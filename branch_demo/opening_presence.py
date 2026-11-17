"""Validated pre-play positions and bounded local material-effect checks.

Presence is accepted as structured preparation, never inferred from prose or
from the scene's location. Existing movement remains the authority after play.
This module does not invent remote tools, range rules or communication channels.
"""
from copy import deepcopy

from branch_demo.temporal_memory import append_canonical_event
from branch_demo.world_continuity import location_id

PROTOCOL = 'initial_positions_v1'
SOURCE = 'validated_opening_presence'


def _actors(state):
    return {a['id']: a for bucket in ('humans', 'aiPlayers', 'npcs')
            for a in (state.get('actors') or {}).get(bucket, [])
            if isinstance(a, dict) and isinstance(a.get('id'), str)}


def _text(value):
    return ' '.join(value.split()).casefold() if isinstance(value, str) else ''


def _places(state):
    """Use existing place identities, preserving their explicit aliases."""
    result = []
    for place in (state.get('campaignFrame') or {}).get('locations', []):
        if not isinstance(place, dict) or not place.get('id') or not place.get('name'):
            continue
        result.append({'id': str(place['id']), 'label': str(place['name']),
                       'aliases': [a for a in place.get('aliases', []) if isinstance(a, str)]})
    for key in ('worldMemory', 'worldContinuityRuntime'):
        for ident, place in ((state.get(key) or {}).get('locations') or {}).items():
            if not isinstance(place, dict):
                continue
            ident = str(place.get('locationId') or place.get('id') or ident)
            label = str(place.get('locationName') or place.get('name') or place.get('label') or '')
            if ident and label and not any(p['id'] == ident for p in result):
                result.append({'id': ident, 'label': label, 'aliases': []})
    # Legacy fixtures/states can carry an explicit scene identity/name pair.
    # This resolves a place identity only; it never supplies an actor position.
    scene = state.get('scene') or {}
    if not result and scene.get('locationId') and scene.get('location'):
        result.append({'id': str(scene['locationId']), 'label': str(scene['location']), 'aliases': []})
    return result


def _resolve(state, value):
    places = _places(state)
    if isinstance(value, dict):
        if set(value) - {'id', 'label'} or not isinstance(value.get('id'), str):
            return None
        matches = [p for p in places if p['id'] == value['id']]
        if not matches:
            return None
        label = value.get('label')
        if label is not None and (not isinstance(label, str) or _text(label) not in
                                  {_text(matches[0]['label']), *(_text(a) for a in matches[0]['aliases'])}):
            return None
    elif isinstance(value, str) and value.strip():
        matches = [p for p in places if _text(value) in
                   {_text(p['id']), _text(p['label']), *(_text(a) for a in p['aliases'])}]
    else:
        return None
    ids = {p['id'] for p in matches}
    if len(ids) != 1:
        return None
    return {'id': matches[0]['id'], 'label': matches[0]['label']}


def actor_place_ref(state, actor_id):
    """Read a canonical character position, with no scene/default fallback."""
    if not isinstance(actor_id, str):
        return None
    value = (_actors(state).get(actor_id) or {}).get('currentLocation')
    if not isinstance(value, str) or not value.strip():
        return None
    known = _resolve(state, value)
    if known:
        return known
    if any(_text(value) in {_text(p['id']), _text(p['label']), *(_text(a) for a in p['aliases'])}
           for p in _places(state)):
        return None  # An ambiguous accepted alias is not a new place.
    # A validated movement can establish a new place not in the original frame.
    # Its existing canonical currentLocation remains usable; no position is set.
    return {'id': location_id(value), 'label': value.strip()}


def validate_initial_positions(state, provider_opening):
    """Validate the complete proposal before applying any opening mutation.

    New protocol requires every PJ (human/AI). Legacy openings may omit this
    field, keeping unknown positions unknown. Already-established positions may
    be repeated, but preparation cannot silently relocate them.
    """
    raw = provider_opening.get('raw', provider_opening)
    if not isinstance(raw, dict):
        raise ValueError('Présences initiales invalides : proposition d’ouverture attendue.')
    fresh = (state.get('meta') or {}).get('openingPresenceProtocol') == PROTOCOL
    if 'initialPositions' not in raw:
        if fresh:
            raise ValueError('Présences initiales manquantes : précisez le lieu accepté de chaque personnage joueur.')
        return []
    positions = raw['initialPositions']
    actors = _actors(state)
    if not isinstance(positions, list) or len(positions) > len(actors):
        raise ValueError('Présences initiales invalides : liste bornée au groupe accepté requise.')
    if (state.get('lobby') or {}).get('phase') == 'in_play' or int(state.get('turn') or 0) > 0:
        raise ValueError('Les présences d’ouverture ne peuvent plus être modifiées après le début du jeu.')
    accepted = {p['id']: p for p in (state.get('campaignFrame') or {}).get('locations', [])
                if isinstance(p, dict) and isinstance(p.get('id'), str)}
    seen = set()
    normalized = []
    for row in positions:
        if not isinstance(row, dict) or set(row) != {'actorId', 'locationRef'}:
            raise ValueError('Présence initiale invalide : personnage et référence de lieu uniquement.')
        aid, ref = row['actorId'], row['locationRef']
        if not isinstance(aid, str) or aid not in actors or aid in seen:
            raise ValueError('Présence initiale invalide : personnage accepté unique requis.')
        if not isinstance(ref, dict) or set(ref) - {'id', 'label'} or not isinstance(ref.get('id'), str) or ref['id'] not in accepted:
            raise ValueError('Présence initiale invalide : référence de lieu hors du cadre accepté.')
        resolved = _resolve(state, ref)
        if resolved is None:
            raise ValueError('Présence initiale invalide : nom ou alias de lieu non accepté.')
        previous = actor_place_ref(state, aid)
        if previous is not None and previous['id'] != resolved['id']:
            raise ValueError('Présence initiale contradictoire : conservez la position déjà établie du personnage.')
        seen.add(aid)
        normalized.append({'actorId': aid, 'locationRef': resolved})
    required = {a['id'] for bucket in ('humans', 'aiPlayers')
                for a in (state.get('actors') or {}).get(bucket, []) if isinstance(a, dict) and a.get('id')}
    if fresh and not required.issubset(seen):
        raise ValueError('Présences initiales incomplètes : chaque personnage joueur doit avoir un lieu accepté.')
    return normalized


def apply_initial_positions(state, validated):
    """Apply an already-valid opening atomically, using existing facts/events.

    Positions are private to the positioned actor. Technical delivery does not
    teach another character where a separated participant is located.
    """
    if not validated:
        return {'appliedActorIds': [], 'eventIds': []}
    # Revalidation prevents a validation/use gap and guarantees no partial batch.
    rows = validate_initial_positions(state, {'initialPositions': deepcopy(validated)})
    actors = _actors(state)
    applied, events = [], []
    for row in rows:
        aid, ref = row['actorId'], row['locationRef']
        key = f'actor.{aid}.location'
        fact = (((state.get('canonicalFacts') or {}).get('facts') or {}).get(key) or {})
        if actors[aid].get('currentLocation') == ref['label'] and fact.get('value') == ref['label']:
            continue
        actors[aid]['currentLocation'] = ref['label']
        event = append_canonical_event(
            state, kind='opening_presence_established', source=SOURCE,
            canonicality='state_checkpoint', actor_id=aid, visibility='actors',
            visible_actor_ids=[aid], summary='La position initiale de ce personnage est établie par l’ouverture validée.',
            facts=[{'key': key, 'value': ref['label'], 'label': 'Position du personnage',
                    'visibility': 'actors', 'visibleActorIds': [aid]}],
            details={'actorId': aid, 'locationRef': deepcopy(ref), 'protocol': PROTOCOL})
        applied.append(aid)
        events.append(event['id'])
    return {'appliedActorIds': applied, 'eventIds': events}


def local_effect_allowed(state, actor_id, target_location_ref):
    """Physical repairs require established local presence; no remote exception."""
    actor = actor_place_ref(state, actor_id)
    if actor is None:
        return False, 'material_actor_position_unknown'
    target = _resolve(state, target_location_ref)
    if target is None:
        # Existing movement facts can identify a place added after preparation.
        value = target_location_ref
        if isinstance(value, str) and _text(value) in {_text(actor['id']), _text(actor['label'])}:
            target = actor
        elif isinstance(value, dict) and set(value) <= {'id', 'label'} and value.get('id') == actor['id'] and value.get('label', actor['label']) == actor['label']:
            target = actor
        else:
            return False, 'material_target_location_unestablished'
    if actor['id'] != target['id']:
        return False, 'material_actor_not_at_location'
    return True, ''
