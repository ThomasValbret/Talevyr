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
    # Aggregate footing: order of magnitude + presence pattern per place (not a headcount of sheets).
    magnitude_ladder = (3, 8, 20, 45, 90) if kind_is_space(milieu) else (5, 15, 40, 120, 300)
    for idx, place in enumerate(occupied_places):
        pid = str(place.get('id') or '')
        local_n = len(by_place.get(pid, []))
        # Seasonal / visitor / empty patterns from tags and position.
        tags = ' '.join(str(t) for t in (place.get('tags') or [])).casefold()
        if any(t in tags for t in ('ruin', 'derelict', 'abandoned', 'quarantine', 'radiation')):
            presence = 'uninhabited_or_restricted'
            magnitude = 0
        elif any(t in tags for t in ('seasonal', 'market', 'ferry', 'transfer', 'transit')):
            presence = 'seasonal_or_transit'
            magnitude = magnitude_ladder[min(2, idx)]
        elif local_n == 0 and idx >= 3:
            presence = 'frequented_by_elsewhere'
            magnitude = magnitude_ladder[min(1, idx)]
        else:
            presence = 'resident'
            magnitude = magnitude_ladder[min(len(magnitude_ladder) - 1, max(local_n - 1, idx))]
        depends_on = []
        if bound_institutions:
            depends_on.append({
                'kind': 'institution',
                'id': bound_institutions[idx % len(bound_institutions)].get('id'),
                'name': bound_institutions[idx % len(bound_institutions)].get('name'),
                'reason': bound_institutions[idx % len(bound_institutions)].get('controls'),
            })
        if idx + 1 < len(occupied_places):
            other = occupied_places[idx + 1]
            depends_on.append({
                'kind': 'place',
                'id': other.get('id'),
                'name': other.get('name'),
                'reason': milieu['exchange'] if lang == 'fr' else milieu['exchange'],
            })
        inhabited_places.append({
            'id': pid,
            'name': str(place.get('name') or ''),
            'usage': milieu['livelihood'] if pid == milieu.get('anchorPlaceId') else milieu['exchange'],
            'summary': str(place.get('summary') or '')[:400],
            'inhabitantIds': [p['id'] for p in by_place.get(pid, [])][:6],
            'populationMagnitude': magnitude,
            'presencePattern': presence,
            'dependsOn': depends_on[:3],
            'writtenCount': local_n,
        })
    # Also mark remaining world places as frequented / empty without inventing sheets.
    for place in places[len(occupied_places):len(occupied_places) + 4]:
        pid = str(place.get('id') or '')
        if any(str(p.get('id')) == pid for p in inhabited_places):
            continue
        inhabited_places.append({
            'id': pid,
            'name': str(place.get('name') or ''),
            'usage': str(place.get('summary') or milieu['exchange'])[:200],
            'summary': str(place.get('summary') or '')[:400],
            'inhabitantIds': [],
            'populationMagnitude': magnitude_ladder[0],
            'presencePattern': 'frequented_by_elsewhere',
            'dependsOn': [{
                'kind': 'place',
                'id': milieu.get('anchorPlaceId'),
                'name': milieu.get('anchorPlaceName'),
                'reason': milieu['livelihood'],
            }],
            'writtenCount': 0,
        })

    aggregate = {
        'totalWritten': len(inhabitants),
        'totalMagnitudeEstimate': sum(int(p.get('populationMagnitude') or 0) for p in inhabited_places),
        'presencePatterns': sorted({str(p.get('presencePattern') or '') for p in inhabited_places}),
        'note': (
            'Les fiches écrites sont un sous-ensemble ; l’ordre de grandeur décrit qui pourrait être là.'
            if lang == 'fr'
            else 'Written sheets are a subset; magnitude describes who could be present.'
        ),
    }

    return {
        'version': 'inhabited_region_v1',
        'ready': True,
        'worldId': world_id,
        'language': lang,
        'milieu': milieu,
        'aggregate': aggregate,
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
        'offscreenAffairs': [],
        'practiceShifts': [],
        'namingLedger': naming.snapshot(),
        'source': 'milieu_population',
    }


def kind_is_space(milieu: dict[str, Any] | str) -> bool:
    if isinstance(milieu, dict):
        return str(milieu.get('kind') or '') == 'space'
    return str(milieu or '') == 'space'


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


def who_would_be_here(
    world_doc: dict[str, Any] | None,
    *,
    place_id: str = '',
    place_name: str = '',
    moment_key: str = 'day',
    limit: int = 4,
) -> dict[str, Any]:
    """Answer « who would be here at this hour and why? » from footing + written sheets."""
    if not isinstance(world_doc, dict):
        return {'ready': False, 'present': [], 'reason': 'no_world'}
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    if not region.get('ready'):
        return {'ready': False, 'present': [], 'reason': 'no_inhabited_region'}
    places = [p for p in (region.get('places') or []) if isinstance(p, dict)]
    pid = str(place_id or '')
    place_row: dict[str, Any] = {}
    if not pid and place_name:
        for place in places:
            if str(place.get('name') or '').casefold() == str(place_name).casefold():
                pid = str(place.get('id') or '')
                place_row = place
                break
    else:
        place_row = next((p for p in places if str(p.get('id') or '') == pid), {})
    presence = str(place_row.get('presencePattern') or 'resident')
    magnitude = int(place_row.get('populationMagnitude') or 0)
    written = encounter_candidates_for_arrival(
        world_doc, place_id=pid, place_name=place_name, moment_key=moment_key, limit=limit,
    )
    why = {
        'resident': 'résidents liés au lieu et à son usage',
        'seasonal_or_transit': 'passage saisonnier ou de transit — certains viennent d’ailleurs',
        'frequented_by_elsewhere': 'fréquenté par des gens qui résident ailleurs',
        'uninhabited_or_restricted': 'lieu inhabité ou restreint — présence rare ou exceptionnelle',
    }.get(presence, 'présence locale selon le milieu')
    if magnitude == 0 and presence == 'uninhabited_or_restricted':
        written = []
    return {
        'ready': True,
        'placeId': pid,
        'placeName': str(place_row.get('name') or place_name or ''),
        'presencePattern': presence,
        'populationMagnitude': magnitude,
        'writtenCount': int(place_row.get('writtenCount') or len(written)),
        'dependsOn': list(place_row.get('dependsOn') or [])[:3],
        'momentKey': moment_key,
        'whyHere': why,
        'present': written[: max(1, int(limit))] if written else [],
        'note': (
            'Les fiches écrites ne mesurent pas l’effectif ; elles répondent à qui peut parler ici.'
        ),
    }


def _pick_inhabitant(
    inhabitants: list[dict[str, Any]],
    *,
    used: set[str],
    prefer_place: str = '',
    prefer_role_tokens: tuple[str, ...] = (),
) -> dict[str, Any] | None:
    ranked: list[tuple[int, dict[str, Any]]] = []
    for person in inhabitants:
        if not isinstance(person, dict) or not person.get('id'):
            continue
        pid = str(person['id'])
        if pid in used:
            continue
        score = 0
        if prefer_place and str(person.get('placeId') or '') == prefer_place:
            score += 3
        blob = ' '.join([
            str(person.get('occupation') or ''),
            str(person.get('observed') or ''),
            str(person.get('personalInterest') or ''),
            str(person.get('summary') or ''),
        ]).casefold()
        for tok in prefer_role_tokens:
            if tok and tok in blob:
                score += 2
        ranked.append((score, person))
    if not ranked:
        return None
    ranked.sort(key=lambda row: (-row[0], str(row[1].get('id') or '')))
    return ranked[0][1]


def _actor_fiche(person: dict[str, Any], *, role_in_situation: str, lang: str = 'fr') -> dict[str, Any]:
    """Proportionate sheet: enough to act, answer, or take an initiative off-screen."""
    ties = list(person.get('ties') or [])[:4]
    interest = str(person.get('personalInterest') or '')
    observed = str(person.get('observed') or '')
    if lang == 'fr':
        if_ignored = (
            f"Sans les PJ, {person.get('name') or 'cette personne'} poursuit "
            f"{interest or 'son activité locale'} et peut transmettre ce qu’elle a observé."
        )
    else:
        if_ignored = (
            f"Without the PCs, {person.get('name') or 'this person'} keeps pursuing "
            f"{interest or 'local work'} and may pass on what they observed."
        )
    return {
        'characterId': person.get('id'),
        'characterName': person.get('name'),
        'roleInSituation': role_in_situation,
        'placeId': person.get('placeId'),
        'placeName': person.get('placeName'),
        'occupation': person.get('occupation'),
        'anchorage': {
            'householdId': person.get('householdId'),
            'ties': ties,
            'reasonHere': observed[:240] or interest[:240],
        },
        'interests': [interest] if interest else [],
        'knowsOrBelieves': [observed] if observed else [],
        'canAnswerOrAct': [
            observed[:200] if observed else '',
            interest[:200] if interest else '',
        ],
        'ifPlayersNeverCome': if_ignored[:400],
        'reusedFromPopulation': True,
    }


def bind_situation_cast(
    world_doc: dict[str, Any],
    *,
    scenario_seed: int = 0,
    central_place_id: str = '',
    language: str = 'fr',
) -> dict[str, Any]:
    """Before opening: bind main intrigue, secondary intrigue, and ordinary contacts from population."""
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    inhabitants = [p for p in (region.get('inhabitants') or []) if isinstance(p, dict) and p.get('id')]
    places = [p for p in (region.get('places') or []) if isinstance(p, dict)]
    lang = str(language or region.get('language') or 'fr').lower()
    if lang.startswith('fr'):
        lang = 'fr'
    central = str(central_place_id or '')
    if not central and places:
        # Prefer resident place with written people.
        for place in places:
            if str(place.get('presencePattern') or '') == 'resident' and place.get('inhabitantIds'):
                central = str(place.get('id') or '')
                break
        if not central:
            central = str(places[0].get('id') or '')
    used: set[str] = set()
    # Main intrigue: someone who can act / oppose / hold a stake near the central place.
    main_person = _pick_inhabitant(
        inhabitants, used=used, prefer_place=central,
        prefer_role_tokens=('conseil', 'registre', 'garde', 'taxe', 'council', 'warden', 'steward'),
    )
    main_actor = None
    if main_person:
        used.add(str(main_person['id']))
        main_actor = _actor_fiche(main_person, role_in_situation='main_intrigue', lang=lang)
        # Fixed mystery fact upstream — players discover meaning, may act otherwise.
        main_actor['mysteryFact'] = {
            'id': _stable_id('fact', str(main_person['id']), 'mystery', digest=f'{scenario_seed:x}'),
            'text': str(main_person.get('observed') or main_person.get('personalInterest') or '')[:320],
            'holderId': main_person.get('id'),
            'resolutionDependsOn': 'player_discovery_and_choice',
            'fixedUpstream': True,
        }
    # Secondary intrigue: another viewpoint / interest, preferably elsewhere.
    other_place = ''
    for place in places:
        pid = str(place.get('id') or '')
        if pid and pid != central:
            other_place = pid
            break
    secondary_person = _pick_inhabitant(
        inhabitants, used=used, prefer_place=other_place or central,
        prefer_role_tokens=('échange', 'dette', 'rumeur', 'jardin', 'dock', 'atelier'),
    )
    secondary_actor = None
    if secondary_person:
        used.add(str(secondary_person['id']))
        secondary_actor = _actor_fiche(secondary_person, role_in_situation='secondary_intrigue', lang=lang)
        secondary_actor['mysteryFact'] = {
            'id': _stable_id('fact', str(secondary_person['id']), 'side', digest=f'{scenario_seed + 1:x}'),
            'text': str(secondary_person.get('personalInterest') or secondary_person.get('observed') or '')[:320],
            'holderId': secondary_person.get('id'),
            'resolutionDependsOn': 'player_discovery_and_choice',
            'fixedUpstream': True,
        }
    # Ordinary contacts: travel, reception, work, service, kin — reuse remaining inhabitants.
    contact_roles = (
        ('travel', ('passage', 'sas', 'gué', 'transit', 'ferry')),
        ('reception', ('hôte', 'accueil', 'registre', 'steward')),
        ('service', ('réparation', 'mécanicien', 'atelier', 'clerc')),
        ('kin_or_household', ('foyer', 'ménage', 'famille', 'household')),
    )
    ordinary_contacts: list[dict[str, Any]] = []
    for role_key, tokens in contact_roles:
        person = _pick_inhabitant(inhabitants, used=used, prefer_place=central, prefer_role_tokens=tokens)
        if not person:
            person = _pick_inhabitant(inhabitants, used=used)
        if not person:
            break
        used.add(str(person['id']))
        fiche = _actor_fiche(person, role_in_situation=f'ordinary_{role_key}', lang=lang)
        fiche['ordinaryContactKind'] = role_key
        ordinary_contacts.append(fiche)
    # Same person may count in several situations when life explains it — allow main as travel contact if alone.
    cast_ids = []
    for row in ([main_actor, secondary_actor] + ordinary_contacts):
        if isinstance(row, dict) and row.get('characterId'):
            cid = str(row['characterId'])
            if cid not in cast_ids:
                cast_ids.append(cid)
    return {
        'version': 'situation_cast_v1',
        'ready': bool(main_actor or ordinary_contacts),
        'centralPlaceId': central,
        'mainIntrigue': main_actor,
        'secondaryIntrigue': secondary_actor,
        'ordinaryContacts': ordinary_contacts,
        'castCharacterIds': cast_ids,
        'source': 'inhabited_population',
        'note': (
            'Acteurs déduits de la population et des usages ; pas un catalogue de métiers.'
            if lang == 'fr'
            else 'Actors derived from population and local uses; not a job catalogue.'
        ),
    }


def individualize_from_population(
    world_doc: dict[str, Any],
    state: dict[str, Any] | None = None,
    *,
    place_id: str = '',
    place_name: str = '',
    hint: str = '',
    seed: int = 0,
) -> dict[str, Any] | None:
    """When an unexpected contact matters: individualize someone from the concerned population.

    Naming does not grow local magnitude. Prefer an already-written inhabitant; else
    promote a magnitude slot into a written sheet without increasing populationMagnitude.
    """
    if not isinstance(world_doc, dict):
        return None
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    if not region.get('ready'):
        return None
    lang = str(region.get('language') or 'fr')
    places = [p for p in (region.get('places') or []) if isinstance(p, dict)]
    pid = str(place_id or '')
    place_row: dict[str, Any] = {}
    if not pid and place_name:
        for place in places:
            if str(place.get('name') or '').casefold() == str(place_name).casefold():
                pid = str(place.get('id') or '')
                place_row = place
                break
    else:
        place_row = next((p for p in places if str(p.get('id') or '') == pid), {})
    # 1) Prefer already-written inhabitant at place (or any).
    candidates = [
        p for p in (region.get('inhabitants') or [])
        if isinstance(p, dict) and (not pid or str(p.get('placeId') or '') == pid)
    ]
    if not candidates:
        candidates = [p for p in (region.get('inhabitants') or []) if isinstance(p, dict)]
    hint_l = str(hint or '').casefold()
    chosen = None
    if hint_l:
        for person in candidates:
            blob = ' '.join([
                str(person.get('name') or ''),
                str(person.get('occupation') or ''),
                str(person.get('observed') or ''),
                str(person.get('personalInterest') or ''),
            ]).casefold()
            if any(tok in blob for tok in hint_l.split() if len(tok) > 3):
                chosen = person
                break
    if chosen is None and candidates:
        # Deterministic pick from remaining pool.
        idx = int(seed or 0) % len(candidates)
        chosen = candidates[idx]
    magnitude_before = int(place_row.get('populationMagnitude') or 0)
    written_before = int(place_row.get('writtenCount') or len(place_row.get('inhabitantIds') or []))
    if chosen is None:
        # 2) Promote from aggregate magnitude without increasing it.
        if magnitude_before <= 0 and str(place_row.get('presencePattern') or '') == 'uninhabited_or_restricted':
            return None
        milieu = region.get('milieu') if isinstance(region.get('milieu'), dict) else {}
        occupations = list((
            _MILIEU.get('space' if milieu.get('kind') == 'space' else 'terrestrial') or {}
        ).get('occupations') or ('habitant',))
        rng = random.Random(int(seed or 0) ^ (hash(pid) & 0xFFFF))
        occupation = occupations[rng.randrange(len(occupations))]
        naming = WorldNameLedger.from_snapshot(region.get('namingLedger') if isinstance(region.get('namingLedger'), dict) else {})
        new_id = _stable_id('char', 'indiv', pid or 'place', digest=f'{seed:x}')
        name = naming.assign(new_id, kind='person', genre=str((world_doc.get('constraints') or {}).get('genre') or ''), language=lang)
        chosen = {
            'id': new_id,
            'name': name,
            'placeId': pid or place_row.get('id'),
            'placeName': place_row.get('name') or place_name,
            'occupation': occupation,
            'householdId': '',
            'observed': (
                f"Présent·e ici pour {occupation} ; individualisé·e depuis la population locale."
                if lang.startswith('fr')
                else f"Present for {occupation}; individualized from local population."
            ),
            'personalInterest': (
                f"Garder sa place dans {occupation} malgré les changements."
                if lang.startswith('fr')
                else f"Keep a foothold in {occupation} despite changes."
            ),
            'ties': [],
            'summary': f"{name} — {occupation}",
            'individualizedFromAggregate': True,
        }
        inhabitants = list(region.get('inhabitants') or [])
        inhabitants.append(chosen)
        region['inhabitants'] = inhabitants
        # Update place written count; magnitude unchanged.
        for place in places:
            if str(place.get('id') or '') == pid:
                ids = list(place.get('inhabitantIds') or [])
                if new_id not in ids:
                    ids.append(new_id)
                place['inhabitantIds'] = ids[:8]
                place['writtenCount'] = len(ids)
                # Explicit: naming does not grow headcount estimate.
                place['populationMagnitude'] = magnitude_before if magnitude_before > 0 else max(written_before + 1, 1)
                break
        region['places'] = places
        region['namingLedger'] = naming.snapshot()
        world_doc['inhabitedRegion'] = region
        # Fold into world characters in place (merge helper deep-copies; reinstall slice).
        merged = merge_inhabited_into_world(world_doc, region)
        world_doc['characters'] = list(merged.get('characters') or [])
        world_doc['categories'] = merged.get('categories') or world_doc.get('categories')
        world_doc['inhabitedRegion'] = merged.get('inhabitedRegion') or region
        if isinstance(merged.get('namingLedger'), dict):
            world_doc['namingLedger'] = merged['namingLedger']
        place_row = next(
            (p for p in (world_doc.get('inhabitedRegion') or {}).get('places') or []
             if isinstance(p, dict) and str(p.get('id') or '') == pid),
            place_row,
        )
    # Continuity index on campaign state.
    if isinstance(state, dict):
        index = state.setdefault('populationContinuity', {})
        if not isinstance(index, dict):
            index = {}
            state['populationContinuity'] = index
        by_id = index.setdefault('byCharacterId', {})
        by_id[str(chosen['id'])] = {
            'characterId': chosen.get('id'),
            'characterName': chosen.get('name'),
            'placeId': chosen.get('placeId'),
            'placeName': chosen.get('placeName'),
            'occupation': chosen.get('occupation'),
            'privateNotes': list((by_id.get(str(chosen['id'])) or {}).get('privateNotes') or []),
            'promises': list((by_id.get(str(chosen['id'])) or {}).get('promises') or []),
            'refusals': list((by_id.get(str(chosen['id'])) or {}).get('refusals') or []),
            'individualizedAt': 'play',
        }
        index.setdefault('byPlaceId', {}).setdefault(str(chosen.get('placeId') or ''), [])
        place_list = index['byPlaceId'][str(chosen.get('placeId') or '')]
        if str(chosen['id']) not in place_list:
            place_list.append(str(chosen['id']))
    return {
        'characterId': chosen.get('id'),
        'characterName': chosen.get('name'),
        'placeId': chosen.get('placeId'),
        'placeName': chosen.get('placeName'),
        'occupation': chosen.get('occupation'),
        'observed': chosen.get('observed'),
        'personalInterest': chosen.get('personalInterest'),
        'ties': list(chosen.get('ties') or [])[:4],
        'fromPopulation': True,
        'magnitudeUnchanged': True,
        'populationMagnitude': int((place_row or {}).get('populationMagnitude') or magnitude_before),
        'individualizedFromAggregate': bool(chosen.get('individualizedFromAggregate')),
    }


def lookup_individualized(
    state: dict[str, Any] | None,
    *,
    character_id: str = '',
    character_name: str = '',
    place_id: str = '',
) -> dict[str, Any] | None:
    """Find a previously individualized / contacted person by id, name, or place."""
    if not isinstance(state, dict):
        return None
    index = state.get('populationContinuity') if isinstance(state.get('populationContinuity'), dict) else {}
    by_id = index.get('byCharacterId') if isinstance(index.get('byCharacterId'), dict) else {}
    if character_id and character_id in by_id:
        return deepcopy(by_id[character_id])
    if character_name:
        needle = character_name.casefold()
        for row in by_id.values():
            if isinstance(row, dict) and str(row.get('characterName') or '').casefold() == needle:
                return deepcopy(row)
    if place_id:
        ids = list((index.get('byPlaceId') or {}).get(place_id) or [])
        if ids and ids[0] in by_id:
            return deepcopy(by_id[ids[0]])
    return None


def record_population_interaction(
    state: dict[str, Any],
    *,
    character_id: str,
    kind: str,
    text: str,
    shared_with: str = 'private',
) -> dict[str, Any]:
    """Preserve what was played: refusal, promise, privately entrusted information."""
    index = state.setdefault('populationContinuity', {})
    if not isinstance(index, dict):
        index = {}
        state['populationContinuity'] = index
    by_id = index.setdefault('byCharacterId', {})
    row = by_id.setdefault(str(character_id), {'characterId': character_id})
    bucket = {
        'refusal': 'refusals',
        'promise': 'promises',
        'private_info': 'privateNotes',
        'info': 'privateNotes',
    }.get(str(kind or 'info'), 'privateNotes')
    notes = list(row.get(bucket) or [])
    notes.append({'text': str(text or '')[:400], 'sharedWith': shared_with, 'kind': kind})
    row[bucket] = notes[-12:]
    by_id[str(character_id)] = row
    return deepcopy(row)


def apply_practice_shift_from_individual(
    world_doc: dict[str, Any],
    state: dict[str, Any],
    *,
    character_id: str,
    shift_text: str,
    practice_kind: str = 'local_usage',
) -> dict[str, Any]:
    """Individual initiative may alter a collective practice; others feel it differently via ties."""
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    person = next(
        (p for p in (region.get('inhabitants') or []) if isinstance(p, dict) and str(p.get('id')) == character_id),
        None,
    )
    shift = {
        'id': _stable_id('shift', character_id, practice_kind),
        'characterId': character_id,
        'characterName': (person or {}).get('name'),
        'practiceKind': practice_kind,
        'text': str(shift_text or '')[:400],
        'placeId': (person or {}).get('placeId'),
        'affectedByTies': [
            {'characterId': t.get('characterId'), 'kind': t.get('kind'), 'reason': t.get('reason')}
            for t in list((person or {}).get('ties') or [])[:4]
            if isinstance(t, dict)
        ],
    }
    shifts = list(region.get('practiceShifts') or [])
    shifts.append(shift)
    region['practiceShifts'] = shifts[-24:]
    world_doc['inhabitedRegion'] = region
    # Mirror into playable localPractice when present — bidirectional consequence.
    playable = world_doc.get('playableRegion') if isinstance(world_doc.get('playableRegion'), dict) else {}
    practice = playable.get('localPractice') if isinstance(playable.get('localPractice'), dict) else {}
    if practice:
        notes = list(practice.get('consequenceNotes') or [])
        notes.append(str(shift_text or '')[:240])
        practice['consequenceNotes'] = notes[-8:]
        practice['lastIndividualShiftId'] = shift['id']
        playable['localPractice'] = practice
        world_doc['playableRegion'] = playable
    # Differentiated effect on tied people in continuity index.
    index = state.setdefault('populationContinuity', {})
    by_id = index.setdefault('byCharacterId', {}) if isinstance(index, dict) else {}
    for tie in shift['affectedByTies']:
        tid = str(tie.get('characterId') or '')
        if not tid:
            continue
        row = by_id.setdefault(tid, {'characterId': tid})
        effects = list(row.get('practiceEffects') or [])
        effects.append({
            'shiftId': shift['id'],
            'text': f"Effet via lien ({tie.get('kind')}): {shift_text}"[:320],
            'fromCharacterId': character_id,
        })
        row['practiceEffects'] = effects[-8:]
    if isinstance(state.get('populationContinuity'), dict):
        state['populationContinuity']['byCharacterId'] = by_id
    return shift


def advance_offscreen_affairs(
    world_doc: dict[str, Any],
    state: dict[str, Any] | None = None,
    *,
    minutes: int = 0,
    reason: str = '',
) -> list[dict[str, Any]]:
    """Advance intrigue actors' off-screen plans with fiction time."""
    if minutes <= 0 or not isinstance(world_doc, dict):
        return []
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    scenario = None
    if isinstance(state, dict):
        store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
        scenario = store.get('acceptedScenario') if isinstance(store.get('acceptedScenario'), dict) else None
        if not scenario:
            prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
            scenario = prepared.get('situationCast')  # may be cast only
    situation = {}
    if isinstance(scenario, dict):
        situation = scenario.get('situationCast') if isinstance(scenario.get('situationCast'), dict) else {}
    actors = []
    for key in ('mainIntrigue', 'secondaryIntrigue'):
        row = situation.get(key)
        if isinstance(row, dict) and row.get('characterId'):
            actors.append(row)
    for row in situation.get('ordinaryContacts') or []:
        if isinstance(row, dict) and row.get('characterId'):
            actors.append(row)
    if not actors:
        # Fall back to first inhabitants with interests.
        for person in (region.get('inhabitants') or [])[:3]:
            if isinstance(person, dict):
                actors.append({
                    'characterId': person.get('id'),
                    'characterName': person.get('name'),
                    'ifPlayersNeverCome': person.get('personalInterest'),
                    'interests': [person.get('personalInterest')],
                })
    events = []
    ticks = max(1, minutes // 60)  # one step per fiction hour, bounded
    for idx, actor in enumerate(actors[:4]):
        if idx >= ticks and minutes < 180:
            continue
        plan = str(actor.get('ifPlayersNeverCome') or (actor.get('interests') or [''])[0] or '')
        if not plan:
            continue
        event = {
            'id': _stable_id('affair', str(actor.get('characterId')), str(minutes), digest=f'{idx}'),
            'characterId': actor.get('characterId'),
            'characterName': actor.get('characterName'),
            'minutes': minutes,
            'reason': reason or 'fiction_time',
            'summary': plan[:320],
            'visibility': 'gm_and_related',
        }
        events.append(event)
    affairs = list(region.get('offscreenAffairs') or [])
    affairs.extend(events)
    region['offscreenAffairs'] = affairs[-32:]
    world_doc['inhabitedRegion'] = region
    if isinstance(state, dict) and events:
        log = state.setdefault('populationOffscreenLog', [])
        if isinstance(log, list):
            log.extend(events)
            state['populationOffscreenLog'] = log[-48:]
    return events


def inhabited_region_for_prompt(world_doc: dict[str, Any] | None, state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compact GM/NPC-facing slice: footing + who is here + situation cast continuity."""
    if not isinstance(world_doc, dict):
        return {'ready': False}
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    if not region.get('ready'):
        return {'ready': False}
    scene_place = ''
    if isinstance(state, dict):
        scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
        scene_place = str(scene.get('locationId') or scene.get('location') or '')
    presence = who_would_be_here(world_doc, place_id=scene_place, place_name=scene_place, moment_key='now', limit=3)
    store = {}
    if isinstance(state, dict):
        wp = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
        scen = wp.get('acceptedScenario') if isinstance(wp.get('acceptedScenario'), dict) else {}
        store = scen.get('situationCast') if isinstance(scen.get('situationCast'), dict) else {}
    return {
        'ready': True,
        'aggregate': deepcopy(region.get('aggregate') or {}),
        'milieu': {
            'kind': (region.get('milieu') or {}).get('kind'),
            'livelihood': (region.get('milieu') or {}).get('livelihood'),
            'exchange': (region.get('milieu') or {}).get('exchange'),
        },
        'places': [
            {
                'id': p.get('id'),
                'name': p.get('name'),
                'populationMagnitude': p.get('populationMagnitude'),
                'presencePattern': p.get('presencePattern'),
                'writtenCount': p.get('writtenCount'),
                'dependsOn': list(p.get('dependsOn') or [])[:2],
            }
            for p in (region.get('places') or [])[:6]
            if isinstance(p, dict)
        ],
        'whoWouldBeHere': presence,
        'situationCast': {
            'main': (store.get('mainIntrigue') or {}).get('characterName') if isinstance(store.get('mainIntrigue'), dict) else None,
            'secondary': (store.get('secondaryIntrigue') or {}).get('characterName') if isinstance(store.get('secondaryIntrigue'), dict) else None,
            'ordinaryContactCount': len(store.get('ordinaryContacts') or []) if isinstance(store, dict) else 0,
        },
        'practiceShifts': list(region.get('practiceShifts') or [])[-3:],
        'offscreenAffairs': list(region.get('offscreenAffairs') or [])[-3:],
        'source': 'inhabited_region',
    }
