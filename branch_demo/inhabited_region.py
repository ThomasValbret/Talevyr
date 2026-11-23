"""Inhabited region from milieu — before any scenario is chosen.

Watershed → settlement → livelihood → exchange → resource control → past event
→ places, institutions, households, occupations → informed inhabitants (the
« pêcheur informé » who can observe from their own activity).
Same circuit for terrestrial milieux and space habitats.
"""
from __future__ import annotations

import random
from copy import deepcopy
from typing import Any

from branch_demo.world_naming import WorldNameLedger


def _stable_id(prefix: str, *parts: str, digest: str = '') -> str:
    import hashlib
    material = ':'.join(str(p or '') for p in parts) + (f'#{digest}' if digest else '')
    digest_hex = hashlib.sha1(material.encode('utf-8')).hexdigest()[:10]
    slug = '-'.join(
        ''.join(ch if ch.isalnum() else '-' for ch in str(p).casefold()).strip('-')[:24]
        for p in parts if str(p).strip()
    ) or 'x'
    return f'{prefix}.{slug}.{digest_hex}'


_SPACE_GENRES = {
    'hard_science', 'science_fiction', 'transhuman_scifi', 'grim_scifi', 'cyberpunk',
}

_MILIEU = {
    'space': {
        'settlementReasons': (
            'un nœud de transfert où la latence et le ravitaillement forcent une halte durable',
            'un abri radiatif devenu habitat après une panne de cycleur',
            'une coopérative de maintenance ouverte sur un quai encore rentable',
        ),
        'livelihoods': (
            'relèves de cycle d’air et de pression',
            'réparation de modules et échange de pièces détachées',
            'jardin hydroponique et rationnement d’eau',
            'tenue de registres de transit et d’audiences',
        ),
        'exchanges': (
            'fenêtres de sas contre pièces et faveurs de créneau',
            'rations et tours de jardin contre main-d’œuvre',
            'crédits de registre et accès au conseil d’habitat',
        ),
        'resourceControls': (
            'le conseil d’habitat tient la liste des invitations et des créneaux',
            'la direction des docks ouvre ou ferme le cycle d’air',
            'la commune des jardins alloue l’eau et les tours de culture',
        ),
        'pastEvents': (
            'une panne de pression encore citée quand on négocie un créneau',
            'un déficit de rations qui a forcé des échanges de corvées entre modules',
            'une audience de conseil qui a scellé qui parle encore pour le quai',
        ),
        'occupations': (
            'technicien de sas', 'clerc du conseil', 'steward des rations',
            'mécanicien de modules', 'hôte du réfectoire', 'tenue de registre',
        ),
    },
    'terrestrial': {
        'settlementReasons': (
            'un gué et un marché où les convois doivent s’arrêter',
            'une source et des terres labourables à l’abri du vent',
            'un carrefour de routes où la taxe et l’échange se croisent',
        ),
        'livelihoods': (
            'passage du gué et garde des approches',
            'marché, portage et tenue de comptes',
            'cultures, allotissements et échanges de corvées',
            'atelier, réparation et pièces pour les convois',
        ),
        'exchanges': (
            'droit de passage contre service ou monnaie',
            'récoltes et tours de jardin contre main-d’œuvre',
            'pièces, outils et dettes inscrites au registre',
        ),
        'resourceControls': (
            'la guilde du gué tient qui passe et quand',
            'le bureau des comptes ouvre la fenêtre de paiement',
            'la commune alloue l’eau et les lots',
        ),
        'pastEvents': (
            'une crue qui a déplacé le gué et les dettes',
            'une disette qui a imposé les échanges de corvées',
            'un jugement de marché encore cité pour les litiges',
        ),
        'occupations': (
            'gardien du gué', 'clerc du marché', 'jardinier alloti',
            'porteur', 'hôte de l’auberge', 'tenue de registre',
        ),
    },
}

_OCCUPATION_FR = {
    'gatekeeper': 'gardien de passage',
    'broker': 'courtier local',
    'Flight engineer': 'ingénieur de vol',
    'Scientist': 'scientifique',
    'Physician': 'médecin',
    'Mission specialist': 'spécialiste de mission',
    'Systems investigator': 'enquêteur systèmes',
    'Pilot': 'pilote',
    'Diplomat': 'diplomate',
    'Security officer': 'officier de sécurité',
    'Engineer': 'ingénieur',
    'Fighter': 'combattant',
    'Rogue': 'rôdeur',
    'Wizard': 'mage',
    'Cleric': 'clerc',
    'Ranger': 'éclaireur',
    'Witness': 'témoin local',
    'Guide': 'guide',
    'Rival': 'rival local',
    'Keeper': 'gardien',
    'Firewall Sentinel': 'sentinelle de pare-feu',
    'Mesh Ghost': 'fantôme de maille',
    'Salvage Diver': 'plongeur de récupération',
    'Habitat Mediator': 'médiateur d’habitat',
}


def _milieu_kind(genre: str, era: str = '') -> str:
    g = str(genre or '').casefold()
    e = str(era or '').casefold()
    if g in _SPACE_GENRES or e in {'near_future', 'far_future'}:
        return 'space'
    return 'terrestrial'


def localize_occupation(label: str, *, language: str = 'fr') -> str:
    raw = str(label or '').strip()
    if not raw:
        return 'habitant'
    if str(language or 'fr').lower().startswith('fr'):
        return _OCCUPATION_FR.get(raw, raw)
    return raw


def _pick(rng: random.Random, rows: tuple[str, ...] | list[str]) -> str:
    return str(rng.choice(list(rows)))


def build_milieu_sketch(
    world_doc: dict[str, Any],
    *,
    seed: int,
    language: str = 'fr',
) -> dict[str, Any]:
    """Explain why people settled, what they live on, what they exchange, who controls, what past matters."""
    constraints = world_doc.get('constraints') if isinstance(world_doc.get('constraints'), dict) else {}
    genre = str(constraints.get('genre') or world_doc.get('genre') or 'fantasy')
    era = str(constraints.get('era') or '')
    kind = _milieu_kind(genre, era)
    bank = _MILIEU[kind]
    rng = random.Random(int(seed) ^ 0x4D494C49)
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    place_a = places[0] if places else {}
    place_name = str(place_a.get('name') or 'le site local')
    # Prefer authored pressures when present.
    pressure_bits = []
    for p in places[:3]:
        pressure_bits.extend(str(t) for t in (p.get('tags') or []) if str(t).strip())
        if p.get('summary'):
            pressure_bits.append(str(p.get('summary')))
    history = (world_doc.get('categories') or {}).get('history') if isinstance(world_doc.get('categories'), dict) else {}
    for row in list((history or {}).get('entries') or [])[:3]:
        if isinstance(row, dict):
            pressure_bits.append(str(row.get('text') or row.get('summary') or row.get('pressure') or ''))
        else:
            pressure_bits.append(str(row or ''))
    blob = ' '.join(pressure_bits).casefold()

    settlement = _pick(rng, bank['settlementReasons'])
    livelihood = _pick(rng, bank['livelihoods'])
    exchange = _pick(rng, bank['exchanges'])
    control = _pick(rng, bank['resourceControls'])
    past = _pick(rng, bank['pastEvents'])
    # Soft-bind to local place name for player-facing clarity.
    if language.startswith('fr'):
        settlement = f'Les gens se sont établis à {place_name} parce que {settlement}.'
        livelihood = f'Ils vivent surtout de : {livelihood}.'
        exchange = f'Ils échangent : {exchange}.'
        control = f'Ressource tenue : {control}.'
        past = f'Événement encore cité : {past}.'
    return {
        'kind': kind,
        'language': language,
        'settlementReason': settlement,
        'livelihood': livelihood,
        'exchange': exchange,
        'resourceControl': control,
        'pastEvent': past,
        'pressureHints': [b for b in pressure_bits if str(b).strip()][:6],
        'occupationPool': list(bank['occupations']),
        'anchorPlaceId': str(place_a.get('id') or ''),
        'anchorPlaceName': place_name,
        'signalBlob': blob[:400],
    }


def _household_id(world_id: str, place_id: str, index: int, *, shared: bool) -> str:
    if shared:
        return _stable_id('household', world_id, place_id or 'local', digest=f'h{index:x}')
    return _stable_id('household', world_id, place_id or 'local', 'solo', digest=f'h{index:x}')


def build_inhabited_region(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    language: str = 'fr',
    naming: WorldNameLedger | None = None,
) -> dict[str, Any]:
    """Populate a small playable inhabited region from milieu facts (pre-scenario)."""
    doc = world_doc if isinstance(world_doc, dict) else {}
    world_id = str(doc.get('worldId') or 'world')
    constraints = doc.get('constraints') if isinstance(doc.get('constraints'), dict) else {}
    genre = str(constraints.get('genre') or doc.get('genre') or 'fantasy')
    era = str(constraints.get('era') or 'medieval')
    tone = str(constraints.get('tone') or 'heroic')
    lang = 'fr' if str(language or 'fr').lower().startswith('fr') else 'en'
    milieu = build_milieu_sketch(doc, seed=seed, language=lang)

    places = [p for p in (doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    if len(places) < 1:
        return {'version': 'inhabited_region_v1', 'ready': False, 'missing': ['need_place'], 'milieu': milieu}

    institutions = [i for i in (doc.get('institutions') or []) if isinstance(i, dict) and i.get('id')]
    characters = [c for c in (doc.get('characters') or []) if isinstance(c, dict) and c.get('id')]

    if naming is None:
        raw = doc.get('namingLedger') if isinstance(doc.get('namingLedger'), dict) else {}
        naming = WorldNameLedger.from_snapshot(raw) if raw else WorldNameLedger(
            seed=seed, language=lang, genre=genre, era=era, tone=tone,
        )

    rng = random.Random(int(seed) ^ 0x504F5055)
    occupied_places = places[: min(4, len(places))]
    occ_pool = list(milieu.get('occupationPool') or ['habitant'])

    # Institutions answer resource control / livelihood when possible.
    bound_institutions: list[dict[str, Any]] = []
    for idx, inst in enumerate(institutions[:4] or []):
        bound_institutions.append({
            'id': str(inst.get('id') or ''),
            'name': str(inst.get('name') or ''),
            'role': localize_occupation(str(inst.get('role') or 'institution'), language=lang),
            'summary': str(inst.get('summary') or '')[:400],
            'placeId': str(inst.get('placeId') or occupied_places[idx % len(occupied_places)].get('id') or ''),
            'controls': milieu['resourceControl'] if idx == 0 else milieu['exchange'],
        })

    households: list[dict[str, Any]] = []
    inhabitants: list[dict[str, Any]] = []
    # Prefer enriching existing cast; otherwise compose new locals.
    source_rows = list(characters) if characters else []
    target = max(6, min(12, len(occupied_places) * 3))
    while len(source_rows) < target:
        i = len(source_rows)
        place = occupied_places[i % len(occupied_places)]
        occupation = occ_pool[i % len(occ_pool)]
        # Occasional shared household (same place, related activity) — not a fixed gatekeeper/broker pair.
        shared = (i % 7 == 0) and (i + 1 < target)
        hid = _household_id(world_id, str(place.get('id') or ''), i // 2 if shared else i, shared=shared)
        eid = _stable_id('char', world_id, 'local', occupation, digest=f'{seed + 200 + i:x}')
        person = naming.name(
            eid, kind='person', role=occupation, function=occupation,
            family_id=hid if shared or (i % 7 == 1) else '',
            related_place=str(place.get('name') or ''),
        )
        source_rows.append({
            'id': eid,
            'name': person,
            'role': occupation,
            'placeId': str(place.get('id') or ''),
            'familyId': hid if shared or (i % 7 == 1) else '',
            'summary': '',
            'generatedLocal': True,
        })

    used_households: dict[str, dict[str, Any]] = {}
    for idx, row in enumerate(source_rows[:target]):
        place = next((p for p in occupied_places if str(p.get('id')) == str(row.get('placeId') or '')), None)
        if place is None:
            place = occupied_places[idx % len(occupied_places)]
        occupation = localize_occupation(str(row.get('role') or occ_pool[idx % len(occ_pool)]), language=lang)
        hid = str(row.get('familyId') or '') or _household_id(world_id, str(place.get('id') or ''), idx, shared=False)
        if hid not in used_households:
            used_households[hid] = {
                'id': hid,
                'placeId': str(place.get('id') or ''),
                'placeName': str(place.get('name') or ''),
                'livelihood': milieu['livelihood'],
                'memberIds': [],
            }
            households.append(used_households[hid])
        interest = (
            f"Veut préserver {milieu['exchange'].split(':', 1)[-1].strip()[:80]}"
            if lang == 'fr'
            else f"Wants to keep {milieu['exchange'][:80]}"
        )
        observed = (
            f"A personnellement vu : {milieu['pastEvent'].split(':', 1)[-1].strip()[:120]}"
            if lang == 'fr'
            else f"Personally observed: {milieu['pastEvent'][:120]}"
        )
        # Tie to another local when possible.
        ties: list[dict[str, str]] = []
        if idx > 0:
            other = inhabitants[idx - 1] if inhabitants else None
            if other:
                ties.append({
                    'characterId': str(other.get('id') or ''),
                    'characterName': str(other.get('name') or ''),
                    'kind': 'voisin' if lang == 'fr' else 'neighbour',
                    'reason': (
                        f"Même lieu ({place.get('name')}) et activité liée à {occupation}"
                        if lang == 'fr'
                        else f"Same place ({place.get('name')}) and linked work"
                    ),
                })
        if bound_institutions:
            inst = bound_institutions[idx % len(bound_institutions)]
            ties.append({
                'institutionId': str(inst.get('id') or ''),
                'institutionName': str(inst.get('name') or ''),
                'kind': 'institution',
                'reason': str(inst.get('controls') or milieu['resourceControl'])[:160],
            })
        person = {
            'id': str(row.get('id') or ''),
            'name': str(row.get('name') or ''),
            'placeId': str(place.get('id') or ''),
            'placeName': str(place.get('name') or ''),
            'occupation': occupation,
            'householdId': hid,
            'ties': ties[:4],
            'personalInterest': interest,
            'observed': observed,
            'activity': occupation,
            'summary': (
                f"{row.get('name')} vit à {place.get('name')} comme {occupation}."
                if lang == 'fr'
                else f"{row.get('name')} lives at {place.get('name')} as {occupation}."
            ),
        }
        used_households[hid]['memberIds'].append(person['id'])
        inhabitants.append(person)

    # Encounter pool: first NPCs depend on arrival place (and later, moment).
    by_place: dict[str, list[dict[str, Any]]] = {}
    for person in inhabitants:
        by_place.setdefault(str(person.get('placeId') or ''), []).append(person)

    inhabited_places = []
    for place in occupied_places:
        pid = str(place.get('id') or '')
        inhabited_places.append({
            'id': pid,
            'name': str(place.get('name') or ''),
            'usage': milieu['livelihood'] if pid == milieu.get('anchorPlaceId') else milieu['exchange'],
            'summary': str(place.get('summary') or '')[:400],
            'inhabitantIds': [p['id'] for p in by_place.get(pid, [])][:6],
        })

    return {
        'version': 'inhabited_region_v1',
        'ready': True,
        'worldId': world_id,
        'language': lang,
        'milieu': milieu,
        'places': inhabited_places,
        'institutions': bound_institutions,
        'households': households[:8],
        'inhabitants': inhabitants,
        'encounterPoolByPlaceId': {
            pid: [
                {
                    'characterId': p['id'],
                    'characterName': p['name'],
                    'occupation': p['occupation'],
                    'observed': p['observed'],
                    'personalInterest': p['personalInterest'],
                }
                for p in rows[:4]
            ]
            for pid, rows in by_place.items()
        },
        'namingLedger': naming.snapshot(),
        'source': 'milieu_population',
    }


def merge_inhabited_into_world(world_doc: dict[str, Any], inhabited: dict[str, Any]) -> dict[str, Any]:
    """Install inhabited region; fold new locals into characters without dropping canon ids."""
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    if not inhabited.get('ready'):
        doc['inhabitedRegion'] = inhabited
        return doc
    doc['inhabitedRegion'] = inhabited
    if isinstance(inhabited.get('namingLedger'), dict):
        doc['namingLedger'] = deepcopy(inhabited['namingLedger'])
    existing = {str(c.get('id') or ''): c for c in (doc.get('characters') or []) if isinstance(c, dict)}
    for person in inhabited.get('inhabitants') or []:
        if not isinstance(person, dict) or not person.get('id'):
            continue
        pid = str(person['id'])
        if pid in existing:
            row = existing[pid]
            row.setdefault('placeId', person.get('placeId'))
            row['occupation'] = person.get('occupation') or row.get('role')
            row['householdId'] = person.get('householdId') or row.get('familyId')
            row['personalInterest'] = person.get('personalInterest')
            row['observed'] = person.get('observed')
            row['ties'] = list(person.get('ties') or [])[:4]
            if person.get('summary') and not row.get('summary'):
                row['summary'] = person.get('summary')
            known = list(row.get('knownInfo') or [])
            if person.get('observed'):
                known.append(str(person.get('observed')))
            row['knownInfo'] = list(dict.fromkeys(str(x) for x in known if str(x).strip()))[:8]
            continue
        existing[pid] = {
            'id': pid,
            'name': person.get('name'),
            'role': person.get('occupation') or 'habitant',
            'occupation': person.get('occupation'),
            'placeId': person.get('placeId'),
            'summary': person.get('summary') or '',
            'knownInfo': [person.get('observed')] if person.get('observed') else [],
            'secrets': [person.get('personalInterest')] if person.get('personalInterest') else [],
            'householdId': person.get('householdId'),
            'familyId': person.get('householdId'),
            'ties': list(person.get('ties') or [])[:4],
            'personalInterest': person.get('personalInterest'),
            'observed': person.get('observed'),
            'genre': str((doc.get('constraints') or {}).get('genre') or doc.get('genre') or ''),
        }
    doc['characters'] = list(existing.values())
    cats = doc.setdefault('categories', {})
    cats['characters'] = {
        'summary': f"{len(doc['characters'])} habitants préparés depuis le milieu (avant scénario).",
        'entries': [
            {'id': c['id'], 'label': c.get('name'), 'placeId': c.get('placeId')}
            for c in doc['characters'] if isinstance(c, dict)
        ],
    }
    return doc


def encounter_candidates_for_arrival(
    world_doc: dict[str, Any] | None,
    *,
    place_id: str = '',
    place_name: str = '',
    moment_key: str = 'arrival',
    limit: int = 3,
) -> list[dict[str, Any]]:
    """First NPCs met depend on where (and when) the PCs arrive."""
    if not isinstance(world_doc, dict):
        return []
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    pool = region.get('encounterPoolByPlaceId') if isinstance(region.get('encounterPoolByPlaceId'), dict) else {}
    pid = str(place_id or '')
    if not pid and place_name:
        for place in region.get('places') or []:
            if isinstance(place, dict) and str(place.get('name') or '').casefold() == str(place_name).casefold():
                pid = str(place.get('id') or '')
                break
    rows = list(pool.get(pid) or [])
    if not rows:
        # Fallback: any inhabitant at a matching place in the cast.
        for person in region.get('inhabitants') or []:
            if not isinstance(person, dict):
                continue
            if pid and str(person.get('placeId') or '') != pid:
                continue
            rows.append({
                'characterId': person.get('id'),
                'characterName': person.get('name'),
                'occupation': person.get('occupation'),
                'observed': person.get('observed'),
                'personalInterest': person.get('personalInterest'),
            })
    # Moment only reorders deterministically — does not invent a new cast.
    if moment_key and rows:
        shift = sum(ord(c) for c in str(moment_key)) % max(1, len(rows))
        rows = rows[shift:] + rows[:shift]
    return rows[: max(1, int(limit))]
