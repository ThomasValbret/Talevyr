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
from branch_demo.milieu_sketch import (
    MILIEU_SKETCH_VERSION,
    build_milieu_sketch,
    fold_foundry_milieu_facts,
    kind_is_space,
)

INHABITED_REGION_VERSION = 'inhabited_region_v2'


def _stable_id(prefix: str, *parts: str, digest: str = '') -> str:
    import hashlib
    material = ':'.join(str(p or '') for p in parts) + (f'#{digest}' if digest else '')
    digest_hex = hashlib.sha1(material.encode('utf-8')).hexdigest()[:10]
    slug = '-'.join(
        ''.join(ch if ch.isalnum() else '-' for ch in str(p).casefold()).strip('-')[:24]
        for p in parts if str(p).strip()
    ) or 'x'
    return f'{prefix}.{slug}.{digest_hex}'


# Legacy bank kept for individualize_from_population fallbacks that still index by kind.
_MILIEU = {
    'space': {
        'occupations': (
            'technicien de sas', 'clerc du conseil', 'steward des rations',
            'mécanicien de modules', 'hôte du réfectoire', 'tenue de registre',
        ),
    },
    'terrestrial': {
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
    'salvage pilot': 'pilote de récupération',
    'Salvage pilot': 'pilote de récupération',
    'Salvage Pilot': 'pilote de récupération',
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
    'passerby': 'passant',
    'technician': 'technicien',
    'mechanic': 'mécanicien',
}


def _stable_rung(place_id: str, *, modulus: int, salt: str = 'mag') -> int:
    """Order-of-magnitude rung from place identity — immune to list reorder / biography edits."""
    import hashlib
    mod = max(1, int(modulus or 1))
    digest = hashlib.sha1(f'{salt}:{place_id}'.encode('utf-8')).hexdigest()
    return int(digest[:8], 16) % mod


def _milieu_kind(genre: str, era: str = '', world_doc: dict[str, Any] | None = None) -> str:
    """Deprecated genre/era shortcut — prefer build_milieu_sketch physical classification.

    Kept for call sites that only have genre/era; does **not** treat SF/future as orbital.
    """
    if isinstance(world_doc, dict):
        sketch = build_milieu_sketch(world_doc, seed=0, language='fr')
        return str(sketch.get('kind') or 'underspecified')
    _ = (genre, era)
    return 'underspecified'


def localize_occupation(label: str, *, language: str = 'fr') -> str:
    raw = str(label or '').strip()
    if not raw:
        return 'habitant'
    if not str(language or 'fr').lower().startswith('fr'):
        return raw
    if raw in _OCCUPATION_FR:
        return _OCCUPATION_FR[raw]
    low = raw.casefold()
    for key, fr in _OCCUPATION_FR.items():
        if key.casefold() == low:
            return fr
    # Soft phrase map for authored English job titles still intelligible in FR play.
    soft = {
        'salvage pilot': 'pilote de récupération',
        'flight engineer': 'ingénieur de vol',
        'mission specialist': 'spécialiste de mission',
        'systems investigator': 'enquêteur systèmes',
        'security officer': 'officier de sécurité',
        'habitat mediator': 'médiateur d’habitat',
        'salvage diver': 'plongeur de récupération',
        'fork broker': 'courtier de bifurcation',
        'mesh broker': 'courtier de maille',
        'dock steward': 'steward de quai',
    }
    return soft.get(low, raw)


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
        return {
            'version': INHABITED_REGION_VERSION,
            'algorithmVersion': INHABITED_REGION_VERSION,
            'milieuAlgorithmVersion': MILIEU_SKETCH_VERSION,
            'ready': False,
            'missing': ['need_place'],
            'milieu': milieu,
        }

    institutions = [i for i in (doc.get('institutions') or []) if isinstance(i, dict) and i.get('id')]
    characters = [c for c in (doc.get('characters') or []) if isinstance(c, dict) and c.get('id')]

    if naming is None:
        raw = doc.get('namingLedger') if isinstance(doc.get('namingLedger'), dict) else {}
        naming = WorldNameLedger.from_snapshot(raw) if raw else WorldNameLedger(
            seed=seed, language=lang, genre=genre, era=era, tone=tone,
        )

    rng = random.Random(int(seed) ^ 0x504F5055)
    # Stable occupied set by place id — reordering the places list must not reshuffle who lives where.
    occupied_places = sorted(
        [p for p in places if isinstance(p, dict) and p.get('id')],
        key=lambda p: str(p.get('id') or ''),
    )[: min(4, len(places))]
    occ_pool = list(milieu.get('occupationPool') or ['habitant'])

    # Institutions answer resource control / livelihood when the milieu requires a controller.
    requires_controller = bool(milieu.get('requiresResourceController'))
    bound_institutions: list[dict[str, Any]] = []
    for idx, inst in enumerate(institutions[:4] or []):
        controls = ''
        if requires_controller and milieu.get('resourceControl'):
            controls = milieu['resourceControl'] if idx == 0 else milieu['exchange']
        elif not requires_controller:
            controls = str(milieu.get('exchange') or milieu.get('livelihood') or '')[:160]
        bound_institutions.append({
            'id': str(inst.get('id') or ''),
            'name': str(inst.get('name') or ''),
            'role': localize_occupation(str(inst.get('role') or 'institution'), language=lang),
            'summary': str(inst.get('summary') or '')[:400],
            'placeId': str(inst.get('placeId') or occupied_places[idx % len(occupied_places)].get('id') or ''),
            'controls': controls,
        })

    households: list[dict[str, Any]] = []
    inhabitants: list[dict[str, Any]] = []
    # Prefer enriching existing cast; otherwise compose new locals.
    source_rows = list(characters) if characters else []
    target = max(6, min(12, len(occupied_places) * 3))
    # Pair consecutive generated locals at the same place into one shared household.
    pending_shared_hid: str | None = None
    pending_shared_place: str | None = None
    while len(source_rows) < target:
        i = len(source_rows)
        place = occupied_places[i % len(occupied_places)]
        place_id = str(place.get('id') or '')
        occupation = occ_pool[i % len(occ_pool)]
        if pending_shared_hid and pending_shared_place == place_id:
            hid = pending_shared_hid
            pending_shared_hid = None
            pending_shared_place = None
            family_id = hid
        elif (i % 5 == 0) and (i + 1 < target):
            hid = _household_id(world_id, place_id, i, shared=True)
            pending_shared_hid = hid
            pending_shared_place = place_id
            family_id = hid
        else:
            hid = ''
            family_id = ''
        eid = _stable_id('char', world_id, 'local', occupation, digest=f'{seed + 200 + i:x}')
        person = naming.name(
            eid, kind='person', role=occupation, function=occupation,
            family_id=family_id,
            related_place=str(place.get('name') or ''),
        )
        source_rows.append({
            'id': eid,
            'name': person,
            'role': occupation,
            'placeId': place_id,
            'familyId': family_id,
            'summary': '',
            'generatedLocal': True,
        })

    # Ensure at least one multi-member household among cast at the densest place.
    by_src_place: dict[str, list[dict[str, Any]]] = {}
    for row in source_rows[:target]:
        by_src_place.setdefault(str(row.get('placeId') or ''), []).append(row)
    densest = max(by_src_place.values(), key=len) if by_src_place else []
    if len(densest) >= 2 and not any(
        str(a.get('familyId') or '') and str(a.get('familyId')) == str(b.get('familyId') or '')
        for a, b in zip(densest, densest[1:])
    ):
        shared_hid = _household_id(
            world_id, str(densest[0].get('placeId') or ''), seed % 97, shared=True,
        )
        densest[0]['familyId'] = shared_hid
        densest[1]['familyId'] = shared_hid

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
        interest_core = str(milieu.get('exchange') or milieu.get('livelihood') or '').split(':', 1)[-1].strip()[:80]
        if not requires_controller and lang == 'fr':
            interest = f"Veut préserver {interest_core or 'les liens locaux'}"
        elif lang == 'fr':
            interest = f"Veut préserver {interest_core}"
        else:
            interest = f"Wants to keep {interest_core or 'local ties'}"
        past_core = str(milieu.get('pastEvent') or '').split(':', 1)[-1].strip()[:120]
        observed = (
            f"A personnellement vu : {past_core}"
            if lang == 'fr'
            else f"Personally observed: {past_core}"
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
        if bound_institutions and requires_controller:
            inst = bound_institutions[idx % len(bound_institutions)]
            ties.append({
                'institutionId': str(inst.get('id') or ''),
                'institutionName': str(inst.get('name') or ''),
                'kind': 'institution',
                'reason': str(inst.get('controls') or milieu.get('resourceControl') or '')[:160],
            })
        elif idx > 0 and inhabitants and not requires_controller:
            # Intimate / customary milieux organise around people, not a resource desk.
            other = inhabitants[idx - 1]
            if not any(t.get('characterId') == other.get('id') for t in ties):
                ties.append({
                    'characterId': str(other.get('id') or ''),
                    'characterName': str(other.get('name') or ''),
                    'kind': 'proche' if lang == 'fr' else 'kin',
                    'reason': (
                        str(milieu.get('socialOrganisation') or 'lien local')[:160]
                        if lang == 'fr'
                        else str(milieu.get('socialOrganisation') or 'local bond')[:160]
                    ),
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
    # Rung is stable on place id — reordering places or appending biography must not repopulate.
    magnitude_ladder = (3, 8, 20, 45, 90) if kind_is_space(milieu) else (5, 15, 40, 120, 300)
    for idx, place in enumerate(occupied_places):
        pid = str(place.get('id') or '')
        local_n = len(by_place.get(pid, []))
        tags = ' '.join(str(t) for t in (place.get('tags') or [])).casefold()
        summary_l = str(place.get('summary') or '').casefold()
        name_l = str(place.get('name') or '').casefold()
        blob = f'{tags} {summary_l} {name_l}'
        if any(t in blob for t in ('ruin', 'derelict', 'abandoned', 'quarantine', 'radiation', 'désert', 'desert')):
            presence = 'uninhabited_or_restricted'
            magnitude = 0
        elif any(t in blob for t in ('seasonal', 'market', 'ferry', 'transfer', 'transit', 'relais', 'gué')):
            presence = 'seasonal_or_transit'
            magnitude = magnitude_ladder[_stable_rung(pid, modulus=3, salt='seasonal')]
        elif local_n == 0 and any(t in blob for t in ('passage', 'sas', 'dock', 'quai', 'visite', 'frequented')):
            presence = 'frequented_by_elsewhere'
            magnitude = magnitude_ladder[_stable_rung(pid, modulus=2, salt='freq')]
        elif local_n == 0:
            # Populated milieu with no local sheet yet — still an inhabited order of magnitude,
            # not a free borrow from another quarter at play time.
            presence = 'frequented_by_elsewhere'
            magnitude = magnitude_ladder[_stable_rung(pid, modulus=2, salt='freq')]
        else:
            presence = 'resident'
            rung = _stable_rung(pid, modulus=len(magnitude_ladder), salt='resident')
            # Written sheets are a subset; magnitude is an order-of-magnitude estimate, not local_n.
            magnitude = max(local_n, magnitude_ladder[rung])
        depends_on = []
        if requires_controller and bound_institutions:
            depends_on.append({
                'kind': 'institution',
                'id': bound_institutions[idx % len(bound_institutions)].get('id'),
                'name': bound_institutions[idx % len(bound_institutions)].get('name'),
                'reason': bound_institutions[idx % len(bound_institutions)].get('controls'),
            })
        elif requires_controller and idx == 0 and milieu.get('resourceControl'):
            # Resource matters, but nobody holds it alone when no institution is listed.
            depends_on.append({
                'kind': 'resource',
                'id': f'resource:{world_id}:control',
                'name': (milieu.get('resourceControl') or '')[:80] or 'resource',
                'reason': milieu.get('resourceControl') or milieu.get('livelihood') or '',
            })
        if idx + 1 < len(occupied_places):
            other = occupied_places[(idx + 1) % len(occupied_places)]
            # Prefer a stable neighbour via place-id order among occupied, not list position alone.
            ordered = sorted(occupied_places, key=lambda p: str(p.get('id') or ''))
            try:
                oidx = next(i for i, p in enumerate(ordered) if str(p.get('id') or '') == pid)
                other = ordered[(oidx + 1) % len(ordered)]
            except StopIteration:
                pass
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
    occupied_ids = {str(p.get('id') or '') for p in occupied_places}
    remaining = [
        p for p in sorted(places, key=lambda row: str(row.get('id') or ''))
        if str(p.get('id') or '') not in occupied_ids
    ][:4]
    for place in remaining:
        pid = str(place.get('id') or '')
        if any(str(p.get('id')) == pid for p in inhabited_places):
            continue
        tags = ' '.join(str(t) for t in (place.get('tags') or [])).casefold()
        summary_l = str(place.get('summary') or '').casefold()
        if any(t in f'{tags} {summary_l}' for t in ('ruin', 'derelict', 'abandoned', 'quarantine', 'radiation')):
            presence = 'uninhabited_or_restricted'
            magnitude = 0
        else:
            presence = 'frequented_by_elsewhere'
            magnitude = magnitude_ladder[_stable_rung(pid, modulus=2, salt='freq')]
        inhabited_places.append({
            'id': pid,
            'name': str(place.get('name') or ''),
            'usage': str(place.get('summary') or milieu['exchange'])[:200],
            'summary': str(place.get('summary') or '')[:400],
            'inhabitantIds': [],
            'populationMagnitude': magnitude,
            'presencePattern': presence,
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

    practices, place_briefings = _build_ordinary_practices(
        inhabited_places=inhabited_places,
        inhabitants=inhabitants,
        households=households,
        institutions=bound_institutions,
        milieu=milieu,
        language=lang,
        world_id=world_id,
        seed=seed,
    )
    # Attach MJ briefing per place: what is here, who can know what, what changed when/why.
    briefing_by_place = {str(b.get('placeId') or ''): b for b in place_briefings if isinstance(b, dict)}
    for place_row in inhabited_places:
        brief = briefing_by_place.get(str(place_row.get('id') or ''))
        if brief:
            place_row['mjBriefing'] = brief
            place_row['ordinaryPracticeIds'] = list(brief.get('ordinaryPracticeIds') or [])

    # Stamp each inhabitant with their roles on local practices (know / decide / initiative).
    roles_by_person: dict[str, list[dict[str, Any]]] = {}
    for practice in practices:
        for row in list(practice.get('livedBy') or []) + list(practice.get('knownBy') or []) + list(practice.get('canModify') or []):
            if not isinstance(row, dict):
                continue
            cid = str(row.get('characterId') or '')
            if not cid:
                continue
            roles_by_person.setdefault(cid, []).append({
                'practiceId': practice.get('id'),
                'practiceLabel': practice.get('label'),
                'authorityRegime': practice.get('authorityRegime'),
                'role': row.get('role') or row.get('capacity') or 'participant',
                'authority': row.get('authority') or 'knows_only',
                'knowledgeSource': row.get('knowledgeSource') or '',
                'knows': row.get('knows') or practice.get('modality') or '',
                'means': row.get('means') or '',
                'needsAgreementFrom': row.get('needsAgreementFrom') or '',
                'needsAgreementName': row.get('needsAgreementName') or '',
            })
    for person in inhabitants:
        person['practiceRoles'] = roles_by_person.get(str(person.get('id') or ''), [])[:6]

    return {
        'version': INHABITED_REGION_VERSION,
        'algorithmVersion': INHABITED_REGION_VERSION,
        'milieuAlgorithmVersion': MILIEU_SKETCH_VERSION,
        'ready': True,
        'worldId': world_id,
        'language': lang,
        'milieu': milieu,
        'aggregate': aggregate,
        'places': inhabited_places,
        'institutions': bound_institutions,
        'households': households[:8],
        'inhabitants': inhabitants,
        'ordinaryPractices': practices,
        'encounterPoolByPlaceId': {
            pid: [
                {
                    'characterId': p['id'],
                    'characterName': p['name'],
                    'occupation': p['occupation'],
                    'observed': p['observed'],
                    'personalInterest': p['personalInterest'],
                    'practiceRoles': list(p.get('practiceRoles') or [])[:3],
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


def _build_ordinary_practices(
    *,
    inhabited_places: list[dict[str, Any]],
    inhabitants: list[dict[str, Any]],
    households: list[dict[str, Any]],
    institutions: list[dict[str, Any]],
    milieu: dict[str, Any],
    language: str,
    world_id: str,
    seed: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Ordinary practices from concrete dependencies (people × place × what matters).

    Family / institutional / informal are possibilities inferred from the facts —
    not three fixed couples stamped on the first places. Absence of an institution
    has real implications (no sole can_decide via institutional authority).
    """
    french = str(language).lower().startswith('fr')
    by_place: dict[str, list[dict[str, Any]]] = {}
    for person in inhabitants:
        by_place.setdefault(str(person.get('placeId') or ''), []).append(person)
    household_by_id = {
        str(h.get('id') or ''): h for h in households if isinstance(h, dict) and h.get('id')
    }
    occupied = [p for p in inhabited_places if int(p.get('writtenCount') or 0) > 0] or list(inhabited_places)[:3]
    if not occupied:
        return [], []

    livelihood = str(milieu.get('livelihood') or '')
    exchange = str(milieu.get('exchange') or '')
    control = str(milieu.get('resourceControl') or '')
    past = str(milieu.get('pastEvent') or '')
    has_institutions = bool(institutions)

    def _tokens_from(*blobs: str) -> list[str]:
        stop = {
            'les', 'des', 'une', 'un', 'et', 'ou', 'de', 'du', 'la', 'le', 'en', 'au', 'aux',
            'pour', 'avec', 'dans', 'sur', 'qui', 'que', 'par', 'the', 'and', 'for', 'with',
            'from', 'that', 'this', 'they', 'their', 'ils', 'elles', 'sont', 'est',
        }
        found: list[str] = []
        for blob in blobs:
            for tok in _normalize_act_text(blob).replace(':', ' ').split():
                if len(tok) >= 4 and tok not in stop and tok not in found:
                    found.append(tok)
        return found[:10]

    def _label_for(kind: str, what: str) -> str:
        core = what.split(':', 1)[-1].strip()[:72] or what[:72]
        if kind == 'allocate':
            return (f"allocation — {core}" if french else f"allotment — {core}")
        if kind == 'exchange':
            return (f"échanges — {core}" if french else f"exchanges — {core}")
        if kind == 'household':
            return (f"entretien du foyer — {core}" if french else f"household upkeep — {core}")
        return (f"usage local — {core}" if french else f"local usage — {core}")

    # Concrete dependencies already on the place / milieu / foundry bindings.
    candidates: list[dict[str, Any]] = []
    for place in occupied:
        pid = str(place.get('id') or '')
        locals_here = list(by_place.get(pid) or [])
        deps = list(place.get('dependsOn') or [])
        for dep in deps:
            if not isinstance(dep, dict):
                continue
            dkind = str(dep.get('kind') or '')
            reason = str(dep.get('reason') or '')
            if dkind == 'institution':
                regime = 'hierarchical_institution' if has_institutions else 'informal_community'
                candidates.append({
                    'key': f"alloc-{pid[-8:]}-{str(dep.get('id') or '')[-6:]}",
                    'kind': 'allocate',
                    'regime': regime,
                    'what': reason or control or livelihood,
                    'how': reason or control,
                    'place': place,
                    'institutionId': str(dep.get('id') or ''),
                    'institutionName': str(dep.get('name') or ''),
                    'history': past,
                    'implicationIfNoInstitution': (
                        'Sans institution, personne ne tranche seul : il faut un accord local.'
                        if french and not has_institutions else
                        'Without an institution, nobody decides alone: a local accord is required.'
                        if not has_institutions else ''
                    ),
                })
            elif dkind == 'place':
                candidates.append({
                    'key': f"exch-{pid[-8:]}-{str(dep.get('id') or '')[-6:]}",
                    'kind': 'exchange',
                    'regime': 'informal_community',
                    'what': reason or exchange or livelihood,
                    'how': reason or exchange,
                    'place': place,
                    'linkedPlaceId': str(dep.get('id') or ''),
                    'linkedPlaceName': str(dep.get('name') or ''),
                    'history': past,
                    'implicationIfNoInstitution': '',
                })
            elif dkind == 'resource':
                candidates.append({
                    'key': f"res-{pid[-8:]}-{str(dep.get('id') or '')[-6:]}",
                    'kind': 'allocate',
                    'regime': 'informal_community',
                    'what': reason or control or livelihood,
                    'how': reason or control,
                    'place': place,
                    'history': past,
                    'implicationIfNoInstitution': (
                        'Sans institution, personne ne tranche seul : il faut un accord local.'
                        if french else
                        'Without an institution, nobody decides alone: a local accord is required.'
                    ),
                })
        # Shared household at this place → family upkeep dependency.
        for person in locals_here:
            hid = str(person.get('householdId') or '')
            house = household_by_id.get(hid) or {}
            members = list(house.get('memberIds') or [])
            if len(members) >= 2:
                candidates.append({
                    'key': f"house-{hid[-8:] or pid[-8:]}",
                    'kind': 'household',
                    'regime': 'family',
                    'what': str(house.get('livelihood') or livelihood or exchange),
                    'how': str(house.get('livelihood') or livelihood),
                    'place': place,
                    'householdId': hid,
                    'history': past,
                    'implicationIfNoInstitution': '',
                })
                break
        # Place with people but no deps yet: still a lived usage from place.usage.
        if locals_here and not any(c.get('place') is place or str((c.get('place') or {}).get('id')) == pid for c in candidates):
            candidates.append({
                'key': f"usage-{pid[-8:]}",
                'kind': 'usage',
                'regime': 'informal_community' if not has_institutions else 'hierarchical_institution',
                'what': str(place.get('usage') or livelihood or exchange),
                'how': str(place.get('usage') or livelihood),
                'place': place,
                'institutionId': str((institutions[0] or {}).get('id') or '') if has_institutions else '',
                'institutionName': str((institutions[0] or {}).get('name') or '') if has_institutions else '',
                'history': past,
                'implicationIfNoInstitution': (
                    'Sans institution, l’usage ne change que par accord entre présents.'
                    if french and not has_institutions else ''
                ),
            })

    # Deduplicate by key; prefer regime diversity so family / institution / informal
    # can all appear when the facts support them (not three fixed stamps).
    seen_keys: set[str] = set()
    unique: list[dict[str, Any]] = []
    for row in candidates:
        key = str(row.get('key') or '')
        if not key or key in seen_keys:
            continue
        seen_keys.add(key)
        unique.append(row)
    preferred: list[dict[str, Any]] = []
    seen_regimes: set[str] = set()
    for row in unique:
        regime = str(row.get('regime') or '')
        if regime and regime not in seen_regimes:
            preferred.append(row)
            seen_regimes.add(regime)
    for row in unique:
        if row not in preferred:
            preferred.append(row)
    unique = preferred[:4]

    practices: list[dict[str, Any]] = []
    for idx, cand in enumerate(unique):
        place = cand['place'] if isinstance(cand.get('place'), dict) else occupied[0]
        pid = str(place.get('id') or '')
        locals_here = list(by_place.get(pid) or []) or list(inhabitants)[:3]
        if not locals_here:
            continue
        regime = str(cand.get('regime') or 'informal_community')
        # Absence of institution: demote hierarchical to informal with real stakes.
        if regime == 'hierarchical_institution' and not has_institutions:
            regime = 'informal_community'
            cand['implicationIfNoInstitution'] = cand.get('implicationIfNoInstitution') or (
                'Pas d’institution : personne ne peut trancher seul.'
                if french else 'No institution: nobody may decide alone.'
            )
        what = str(cand.get('what') or '')
        how = str(cand.get('how') or what)
        history = str(cand.get('history') or past)
        practice_id = _stable_id('practice', world_id, cand['key'], pid, digest=f'{seed + 40 + idx:x}')
        label = _label_for(str(cand.get('kind') or 'usage'), what)
        tokens = _tokens_from(label, what, how, str(place.get('name') or ''))
        # Always allow discovery verbs tied to the dependency kind.
        if cand.get('kind') == 'allocate':
            tokens = list(dict.fromkeys(tokens + ['allocation', 'ressource', 'tient', 'controle', 'contrôle', 'liste']))
        elif cand.get('kind') == 'exchange':
            tokens = list(dict.fromkeys(tokens + ['echange', 'échange', 'voisin', 'contre']))
        elif cand.get('kind') == 'household':
            tokens = list(dict.fromkeys(tokens + ['foyer', 'entretien', 'famille', 'maison']))
        # Keep short resource nouns and use-verbs so « arroser » still finds the water practice.
        tokens = list(dict.fromkeys(tokens + _resource_use_tokens(what + ' ' + how)))

        lived_by = [{
            'characterId': p.get('id'), 'characterName': p.get('name'),
            'role': 'participant', 'authority': 'knows_only',
        } for p in locals_here[:4]]
        known_by: list[dict[str, Any]] = []
        can_modify: list[dict[str, Any]] = []
        institution_ref = None
        household_ref = None

        if regime == 'hierarchical_institution':
            inst_id = str(cand.get('institutionId') or '')
            inst = next((i for i in institutions if str(i.get('id') or '') == inst_id), None)
            if inst is None and institutions:
                inst = institutions[idx % len(institutions)]
            decider = None
            for person in locals_here:
                ties = list(person.get('ties') or [])
                if any(str(t.get('institutionId') or '') == str((inst or {}).get('id') or '') for t in ties):
                    decider = person
                    break
            if decider is None:
                decider = locals_here[0]
            witness = next((p for p in locals_here if p.get('id') != decider.get('id')), locals_here[0])
            known_by.append({
                'characterId': witness.get('id'), 'characterName': witness.get('name'),
                'role': 'knower', 'authority': 'knows_only',
                'knowledgeSource': 'experience', 'knows': how[:240],
                'knowledgeCurrency': 'current',
            })
            if witness.get('id') != decider.get('id'):
                known_by.append({
                    'characterId': decider.get('id'), 'characterName': decider.get('name'),
                    'role': 'knower', 'authority': 'can_decide',
                    'knowledgeSource': 'institution', 'knows': how[:240],
                    'knowledgeCurrency': 'current',
                })
            can_modify.append({
                'characterId': decider.get('id'), 'characterName': decider.get('name'),
                'role': 'modifier', 'capacity': 'modifier', 'authority': 'can_decide',
                'means': (
                    f"autorité de {(inst or {}).get('name') or 'l’institution locale'}"
                    if french else f"authority of {(inst or {}).get('name') or 'the local institution'}"
                ),
                'needsAgreementFrom': str((inst or {}).get('id') or ''),
                'needsAgreementName': str((inst or {}).get('name') or ''),
            })
            for person in locals_here:
                if person.get('id') == decider.get('id'):
                    continue
                can_modify.append({
                    'characterId': person.get('id'), 'characterName': person.get('name'),
                    'role': 'initiative', 'capacity': 'initiative', 'authority': 'initiative_only',
                    'means': (
                        'peut accompagner, réunir des voisins ou négocier avec un proche'
                        if french else 'may accompany, gather neighbours, or negotiate with a relative'
                    ),
                    'needsAgreementFrom': str(decider.get('id') or ''),
                    'needsAgreementName': str(decider.get('name') or ''),
                    'initiatives': ['accompany', 'gather_neighbours', 'negotiate_relative'],
                })
                break
            institution_ref = {'id': (inst or {}).get('id'), 'name': (inst or {}).get('name')}
        elif regime == 'family':
            hid = str(cand.get('householdId') or '')
            members = [p for p in inhabitants if str(p.get('householdId') or '') == hid] or locals_here[:2]
            head, junior = members[0], (members[1] if len(members) > 1 else members[0])
            known_by.append({
                'characterId': junior.get('id'), 'characterName': junior.get('name'),
                'role': 'knower', 'authority': 'knows_only',
                'knowledgeSource': 'household', 'knows': how[:240],
                'knowledgeCurrency': 'current',
            })
            known_by.append({
                'characterId': head.get('id'), 'characterName': head.get('name'),
                'role': 'knower', 'authority': 'can_decide',
                'knowledgeSource': 'household', 'knows': how[:240],
                'knowledgeCurrency': 'current',
            })
            can_modify.append({
                'characterId': head.get('id'), 'characterName': head.get('name'),
                'role': 'modifier', 'capacity': 'modifier', 'authority': 'can_decide',
                'means': (
                    'accord du foyer et charge quotidienne'
                    if french else 'household agreement and daily charge'
                ),
                'needsAgreementFrom': hid,
                'needsAgreementName': (f"foyer {hid[-6:]}" if french and hid else 'household'),
            })
            if junior.get('id') != head.get('id'):
                can_modify.append({
                    'characterId': junior.get('id'), 'characterName': junior.get('name'),
                    'role': 'initiative', 'capacity': 'initiative', 'authority': 'initiative_only',
                    'means': (
                        'peut convaincre un aîné du foyer ou accompagner le PJ'
                        if french else 'may persuade a household elder or accompany the PC'
                    ),
                    'needsAgreementFrom': str(head.get('id') or ''),
                    'needsAgreementName': str(head.get('name') or ''),
                    'initiatives': ['accompany', 'negotiate_relative', 'gather_neighbours'],
                })
            household_ref = {'id': hid, 'memberIds': [m.get('id') for m in members[:4]]}
        else:  # informal_community
            witness = locals_here[0]
            ally = locals_here[1] if len(locals_here) > 1 else locals_here[0]
            known_by.append({
                'characterId': witness.get('id'), 'characterName': witness.get('name'),
                'role': 'knower', 'authority': 'knows_only',
                'knowledgeSource': 'experience', 'knows': how[:240],
                'knowledgeCurrency': 'current',
            })
            can_modify.append({
                'characterId': ally.get('id'), 'characterName': ally.get('name'),
                'role': 'modifier', 'capacity': 'modifier', 'authority': 'needs_accord',
                'means': (
                    'réunir assez de voisins pour faire tenir un nouvel usage'
                    if french else 'gather enough neighbours for a new usage to hold'
                ),
                'needsAgreementFrom': 'neighbours',
                'needsAgreementName': ('voisins du lieu' if french else 'local neighbours'),
                'initiatives': ['gather_neighbours', 'accompany', 'negotiate_relative'],
            })
            if witness.get('id') != ally.get('id'):
                can_modify.append({
                    'characterId': witness.get('id'), 'characterName': witness.get('name'),
                    'role': 'initiative', 'capacity': 'initiative', 'authority': 'initiative_only',
                    'means': (
                        'peut orienter vers qui tient l’usage et réunir des proches'
                        if french else 'may point to who keeps the usage and gather kin'
                    ),
                    'needsAgreementFrom': str(ally.get('id') or ''),
                    'needsAgreementName': str(ally.get('name') or ''),
                    'initiatives': ['accompany', 'gather_neighbours', 'negotiate_relative'],
                })

        resource_summary = _resource_summary(what or how, french=french)
        practices.append({
            'id': practice_id,
            'key': cand['key'],
            'dependencyKind': cand.get('kind'),
            'label': label,
            'modality': how[:320],
            'whatMatters': what[:240],
            'resourceSummary': resource_summary,
            'accessMode': 'mediated',  # initial: authority mediates; campaign may open a register
            'registerOpen': False,
            'placeId': pid,
            'placeName': place.get('name'),
            'authorityRegime': regime,
            'topicTokens': tokens,
            'livedBy': lived_by[:4],
            'knownBy': known_by[:4],
            'canModify': can_modify[:4],
            'institution': institution_ref,
            'household': household_ref,
            'linkedPlaceId': cand.get('linkedPlaceId') or '',
            'linkedPlaceName': cand.get('linkedPlaceName') or '',
            'implicationIfNoInstitution': cand.get('implicationIfNoInstitution') or '',
            'whatChanged': {
                'text': history[:240],
                'when': ('encore cité localement' if french else 'still cited locally'),
                'why': (control or exchange or what)[:160],
            },
            'provenance': 'place_dependency',
        })

    briefings: list[dict[str, Any]] = []
    for place in occupied[:4]:
        pid = str(place.get('id') or '')
        local_practices = [p for p in practices if str(p.get('placeId') or '') == pid]
        who_knows = []
        for practice in local_practices:
            for knower in practice.get('knownBy') or []:
                who_knows.append({
                    'characterId': knower.get('characterId'),
                    'characterName': knower.get('characterName'),
                    'knows': knower.get('knows') or practice.get('modality'),
                    'source': knower.get('knowledgeSource'),
                    'practiceId': practice.get('id'),
                })
        briefings.append({
            'placeId': pid,
            'placeName': place.get('name'),
            'whatIsHere': {
                'usage': place.get('usage'),
                'presencePattern': place.get('presencePattern'),
                'populationMagnitude': place.get('populationMagnitude'),
                'summary': place.get('summary'),
                'dependsOn': list(place.get('dependsOn') or [])[:3],
            },
            'whoCanKnowWhat': who_knows[:8],
            'whatChanged': (local_practices[0].get('whatChanged') if local_practices else {
                'text': past[:240],
                'when': ('encore cité localement' if french else 'still cited locally'),
                'why': control[:160],
            }),
            'ordinaryPracticeIds': [p.get('id') for p in local_practices],
        })
    return practices, briefings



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


def _needed_ordinary_contact_roles(
    region: dict[str, Any],
    *,
    places: list[dict[str, Any]],
    language: str = 'fr',
) -> list[tuple[str, tuple[str, ...]]]:
    """Derive which ordinary contacts the prepared places/uses/intrigues actually need."""
    milieu = region.get('milieu') if isinstance(region.get('milieu'), dict) else {}
    blob = ' '.join([
        str(milieu.get('livelihood') or ''),
        str(milieu.get('exchange') or ''),
        str(milieu.get('resourceControl') or ''),
        ' '.join(str(p.get('usage') or '') for p in places),
        ' '.join(str(p.get('presencePattern') or '') for p in places),
        ' '.join(str(p.get('name') or '') for p in places),
        ' '.join(
            str(person.get('occupation') or '')
            for person in (region.get('inhabitants') or [])[:12]
            if isinstance(person, dict)
        ),
    ]).casefold()
    roles: list[tuple[str, tuple[str, ...]]] = []
    if any(t in blob for t in ('passage', 'sas', 'gué', 'transit', 'ferry', 'relais', 'quai', 'dock', 'route')):
        roles.append(('travel', ('passage', 'sas', 'gué', 'transit', 'ferry', 'quai', 'relais')))
    if any(t in blob for t in ('hôte', 'accueil', 'registre', 'steward', 'audience', 'conseil', 'réfectoire')):
        roles.append(('reception', ('hôte', 'accueil', 'registre', 'steward', 'conseil', 'clerc')))
    if any(t in blob for t in ('réparation', 'mécanicien', 'atelier', 'technicien', 'module', 'pièce', 'clerc')):
        roles.append(('service', ('réparation', 'mécanicien', 'atelier', 'technicien', 'clerc', 'ingénieur')))
    households = [h for h in (region.get('households') or []) if isinstance(h, dict)]
    if any(len(h.get('memberIds') or []) >= 2 for h in households) or any(
        t in blob for t in ('foyer', 'ménage', 'famille', 'household', 'jardin')
    ):
        roles.append(('kin_or_household', ('foyer', 'ménage', 'famille', 'household', 'jardin', 'voisin')))
    # No fixed quota of four — a service may simply be absent when the milieu has none.
    return roles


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
    for place in sorted(places, key=lambda p: str(p.get('id') or '')):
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
    contact_roles = _needed_ordinary_contact_roles(region, places=places, language=lang)
    ordinary_contacts: list[dict[str, Any]] = []
    dual_allowed = {str(main_person['id'])} if main_person else set()
    if secondary_person:
        dual_allowed.add(str(secondary_person['id']))
    for role_key, tokens in contact_roles:
        person = _pick_inhabitant(inhabitants, used=used, prefer_place=central, prefer_role_tokens=tokens)
        if not person:
            # Same person may fill two justified functions when life explains it.
            person = _pick_inhabitant(
                inhabitants, used=set(), prefer_place=central, prefer_role_tokens=tokens,
            )
            if person and str(person.get('id') or '') not in dual_allowed and str(person.get('id') or '') in used:
                # Only reuse someone already cast when their tokens clearly match this second role.
                blob = ' '.join([
                    str(person.get('occupation') or ''),
                    str(person.get('observed') or ''),
                    str(person.get('personalInterest') or ''),
                ]).casefold()
                if not any(tok in blob for tok in tokens if tok):
                    person = None
            elif person and str(person.get('id') or '') in used and str(person.get('id') or '') not in dual_allowed:
                person = None
        if not person:
            # Service / role absent — do not invent a filler contact.
            continue
        used.add(str(person['id']))
        dual_allowed.add(str(person['id']))
        fiche = _actor_fiche(person, role_in_situation=f'ordinary_{role_key}', lang=lang)
        fiche['ordinaryContactKind'] = role_key
        ordinary_contacts.append(fiche)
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
        'neededContactKinds': [role for role, _ in contact_roles],
        'absentContactKinds': [
            role for role, _ in (
                ('travel', ()), ('reception', ()), ('service', ()), ('kin_or_household', ()),
            )
            if role not in {c.get('ordinaryContactKind') for c in ordinary_contacts}
            and role not in {r for r, _ in contact_roles}
        ],
        'source': 'inhabited_population',
        'note': (
            'Acteurs déduits des lieux, usages et intrigues préparés ; un service peut manquer.'
            if lang == 'fr'
            else 'Actors derived from prepared places, uses and intrigues; a service may be absent.'
        ),
    }


def _request_tokens(hint: str) -> list[str]:
    return [tok for tok in str(hint or '').casefold().replace("'", ' ').split() if len(tok) > 2]


def _person_blob(person: dict[str, Any]) -> str:
    return ' '.join([
        str(person.get('name') or ''),
        str(person.get('occupation') or ''),
        str(person.get('activity') or ''),
        str(person.get('observed') or ''),
        str(person.get('personalInterest') or ''),
        str(person.get('summary') or ''),
        ' '.join(
            str(t.get('reason') or '') + ' ' + str(t.get('kind') or '')
            for t in (person.get('ties') or [])
            if isinstance(t, dict)
        ),
    ]).casefold()


def _score_request_fit(person: dict[str, Any], hint: str) -> int:
    tokens = _request_tokens(hint)
    if not tokens:
        return 1
    blob = _person_blob(person)
    return sum(2 for tok in tokens if tok in blob)


def _presence_link(
    person: dict[str, Any],
    *,
    place_id: str,
    place_row: dict[str, Any],
) -> tuple[bool, str]:
    """A written person is a good choice only if identity/activity/travel/relation explains presence.

    A populated place without local sheets must not silently borrow a neighbour's sheet.
    Only an explicit tie/usage link to *this* place justifies presence from elsewhere.
    """
    if not place_id:
        return True, 'unspecified_place'
    if str(person.get('placeId') or '') == place_id:
        return True, 'anchored_here'
    presence = str(place_row.get('presencePattern') or '')
    place_name = str(place_row.get('name') or '').casefold()
    usage = str(place_row.get('usage') or place_row.get('summary') or '').casefold()
    if presence not in {'seasonal_or_transit', 'frequented_by_elsewhere'}:
        return False, ''
    # Strong links only — place name in a tie reason, or dependsOn edge to their home.
    for tie in person.get('ties') or []:
        if not isinstance(tie, dict):
            continue
        reason = str(tie.get('reason') or '').casefold()
        if place_name and place_name in reason:
            return True, f"tie_place:{tie.get('kind')}"
        if str(tie.get('placeId') or '') == place_id:
            return True, f"tie_id:{tie.get('kind')}"
    for dep in place_row.get('dependsOn') or []:
        if not isinstance(dep, dict):
            continue
        if str(dep.get('id') or '') == str(person.get('placeId') or '') and str(dep.get('kind') or '') == 'place':
            # Established movement / exchange with their home quarter.
            blob = _person_blob(person)
            if usage and any(tok in blob for tok in usage.split() if len(tok) > 4):
                return True, 'depends_on_home_and_usage'
    return False, ''


def individualize_from_population(
    world_doc: dict[str, Any],
    state: dict[str, Any] | None = None,
    *,
    place_id: str = '',
    place_name: str = '',
    hint: str = '',
    seed: int = 0,
) -> dict[str, Any] | None:
    """When an unexpected contact matters: choose or individualize from the concerned population.

    A place alone does not designate the last interlocutor. Prefer a written person whose
    identity, activity, travel or relation explains presence *and* fits the request. Else,
    when the milieu allows, individualize a local aggregate slot without growing magnitude.
    A desert site may stay empty; an impossible ask may yield absence or a credible lead.
    """
    if not isinstance(world_doc, dict):
        return None
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    from branch_demo.site_life import resolve_site, contact_candidates
    site_id = resolve_site(world_doc, place_id, place_name)
    if site_id:
        candidates = contact_candidates(world_doc, state, place_id=site_id)
        people = {p['id']:p for p in region.get('inhabitants',[]) if p.get('id')}
        # Explicit names take priority; a generic request can use any eligible
        # contact, but a specific name must never be replaced by someone else.
        from branch_demo.table_intents import normalized
        value = ' ' + normalized(hint) + ' '
        named = {cid for cid,p in people.items() if p.get('name') and
                 ' '+normalized(p['name']).strip()+' ' in value}
        ranked = [p for p in candidates if not named or p['characterId'] in named]
        if not named:
            ranked.sort(key=lambda p:(-_score_request_fit(people[p['characterId']],hint),p['characterId']))
        site = next(p for p in world_doc['places'] if p['id']==site_id)
        if not ranked:
            return {'outcome':'absent','reason':'no_scheduled_or_present_contact',
                    'placeId':site_id,'placeName':site['name'],'fromPopulation':True,
                    'magnitudeUnchanged':True,'individualizedFromAggregate':False}
        candidate=ranked[0]
        chosen=deepcopy(people[candidate['characterId']])
        chosen['homePlaceId']=chosen.get('placeId')
        chosen['placeId']=site_id
        chosen['placeName']=site['name']
        presence_link=candidate['presenceSource']
        _remember_population_contact(state, chosen, presence_link)
        return {'outcome':'found','characterId':chosen['id'],'characterName':chosen['name'],
                'placeId':site_id,'placeName':site['name'],'occupation':chosen.get('occupation'),
                'observed':chosen.get('observed'),'personalInterest':chosen.get('personalInterest'),
                'ties':chosen.get('ties',[]),'fromPopulation':True,'magnitudeUnchanged':True,
                'individualizedFromAggregate':False,'presenceLink':presence_link}
    # WF4: prefer causal-society members at the place before aggregate individualization.
    try:
        from branch_demo.causal_societies import find_society_member_for_place
        bridged = find_society_member_for_place(
            world_doc, place_id=str(place_id or ''), hint=str(hint or ''),
        )
        if isinstance(bridged, dict) and bridged.get('characterId'):
            if isinstance(state, dict):
                from branch_demo.world_campaign_layers import (
                    ensure_campaign_continuity,
                    record_campaign_inhabitant_overlay,
                )
                ensure_campaign_continuity(state, seed=int(seed or state.get('seed') or 0))
                record_campaign_inhabitant_overlay(state, {
                    'id': bridged['characterId'],
                    'name': bridged.get('characterName'),
                    'placeId': bridged.get('placeId'),
                    'occupation': bridged.get('position'),
                    'biography': bridged.get('biography'),
                    'routines': bridged.get('routines'),
                    'personalInterest': bridged.get('personalObjective'),
                    'fromSociety': True,
                    'summary': f"{bridged.get('characterName')} — {bridged.get('position')}",
                })
            return bridged
    except Exception:
        pass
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
    magnitude_before = int(place_row.get('populationMagnitude') or 0)
    written_before = int(place_row.get('writtenCount') or len(place_row.get('inhabitantIds') or []))
    presence = str(place_row.get('presencePattern') or '')
    # Desert / restricted stays empty — do not borrow a neighbour.
    if presence == 'uninhabited_or_restricted' or (magnitude_before <= 0 and pid):
        return {
            'outcome': 'absent',
            'reason': 'uninhabited_or_restricted',
            'placeId': pid or place_row.get('id'),
            'placeName': place_row.get('name') or place_name,
            'fromPopulation': True,
            'magnitudeUnchanged': True,
            'populationMagnitude': magnitude_before,
            'individualizedFromAggregate': False,
        }

    inhabitants = [p for p in (region.get('inhabitants') or []) if isinstance(p, dict) and p.get('id')]
    ranked: list[tuple[int, dict[str, Any], str]] = []
    for person in inhabitants:
        ok, link = _presence_link(person, place_id=pid, place_row=place_row or {})
        if not ok:
            continue
        fit = _score_request_fit(person, hint)
        if hint and fit <= 0 and str(person.get('placeId') or '') == pid:
            # Local person present, but request does not match — weak candidate only if no hint tokens.
            fit = 0
        if hint and fit <= 0:
            continue
        score = fit * 10
        if str(person.get('placeId') or '') == pid:
            score += 5
        if link.startswith('anchored'):
            score += 3
        ranked.append((score, person, link))
    chosen = None
    presence_link = ''
    if ranked:
        ranked.sort(key=lambda row: (-row[0], str(row[1].get('id') or '')))
        # Require a real fit when the player asked for something specific.
        if not hint or ranked[0][0] > 0:
            chosen = ranked[0][1]
            presence_link = ranked[0][2]

    if chosen is None and magnitude_before > written_before:
        # Individualize an inhabitant of *this* population — never borrow another quarter's sheet.
        milieu = region.get('milieu') if isinstance(region.get('milieu'), dict) else {}
        occupations = list((
            _MILIEU.get('space' if milieu.get('kind') == 'space' else 'terrestrial') or {}
        ).get('occupations') or ('habitant',))
        rng = random.Random(int(seed or 0) ^ (_stable_rung(pid or 'place', modulus=0xFFFF, salt='indiv')))
        occupation = occupations[rng.randrange(len(occupations))]
        hint_l = str(hint or '').casefold()
        for occ in occupations:
            if any(tok in str(occ).casefold() for tok in _request_tokens(hint_l) if len(tok) > 3):
                occupation = occ
                break
        occupation = localize_occupation(occupation, language=lang)
        ledger_raw = region.get('namingLedger') if isinstance(region.get('namingLedger'), dict) else {}
        if not ledger_raw:
            constraints = world_doc.get('constraints') if isinstance(world_doc.get('constraints'), dict) else {}
            ledger_raw = {
                'seed': int(seed or constraints.get('seed') or 1),
                'language': lang,
                'genre': str(constraints.get('genre') or world_doc.get('genre') or ''),
                'era': str(constraints.get('era') or ''),
                'tone': str(constraints.get('tone') or 'heroic'),
            }
        naming = WorldNameLedger.from_snapshot(ledger_raw)
        new_id = _stable_id('char', 'indiv', pid or 'place', digest=f'{seed:x}')
        name = naming.name(
            new_id,
            kind='person',
            role=occupation,
            function=occupation,
            related_place=str(place_row.get('name') or place_name or ''),
        )
        presence_link = 'individualized_local_aggregate'
        reason_here = (
            f"Présent·e à {place_row.get('name') or place_name or 'cet endroit'} pour {occupation} ; "
            f"individualisé·e depuis la population locale (effectif inchangé)."
            if lang.startswith('fr')
            else f"Present at {place_row.get('name') or place_name or 'this place'} for {occupation}; "
            f"individualized from local population (headcount unchanged)."
        )
        chosen = {
            'id': new_id,
            'name': name,
            'placeId': pid or place_row.get('id'),
            'placeName': place_row.get('name') or place_name,
            'occupation': occupation,
            'householdId': '',
            'observed': reason_here,
            'personalInterest': (
                f"Garder sa place dans {occupation} malgré les changements."
                if lang.startswith('fr')
                else f"Keep a foothold in {occupation} despite changes."
            ),
            'ties': [{
                'kind': 'lieu',
                'reason': reason_here[:160],
                'placeId': pid or place_row.get('id'),
            }],
            'summary': f"{name} — {occupation}",
            'individualizedFromAggregate': True,
            'activity': occupation,
        }
        # Play write → campaign overlays only. Reusable world stays sealed.
        if isinstance(state, dict):
            from branch_demo.world_campaign_layers import (
                ensure_campaign_continuity,
                record_campaign_inhabitant_overlay,
            )
            ensure_campaign_continuity(state, seed=int(seed or state.get('seed') or 0))
            record_campaign_inhabitant_overlay(state, chosen)
        # Working copy for this call only (caller must not seal this back into reusableWorld).
        inhabitants = list(region.get('inhabitants') or [])
        inhabitants.append(chosen)
        region['inhabitants'] = inhabitants
        for place in places:
            if str(place.get('id') or '') == pid:
                ids = list(place.get('inhabitantIds') or [])
                if new_id not in ids:
                    ids.append(new_id)
                place['inhabitantIds'] = ids[:8]
                place['writtenCount'] = len(ids)
                place['populationMagnitude'] = magnitude_before
                break
        region['places'] = places
        region['namingLedger'] = naming.snapshot()
        world_doc['inhabitedRegion'] = region
    elif chosen is None:
        # Nobody fits here: absence, or a credible lead elsewhere (not a teleport).
        lead = None
        lead_score = -1
        for person in inhabitants:
            fit = _score_request_fit(person, hint)
            if fit > lead_score:
                lead_score = fit
                lead = person
        if lead is not None and lead_score > 0:
            return {
                'outcome': 'lead',
                'reason': 'no_fit_here',
                'characterId': lead.get('id'),
                'characterName': lead.get('name'),
                'placeId': lead.get('placeId'),
                'placeName': lead.get('placeName'),
                'occupation': localize_occupation(str(lead.get('occupation') or ''), language=lang),
                'observed': lead.get('observed'),
                'personalInterest': lead.get('personalInterest'),
                'ties': list(lead.get('ties') or [])[:4],
                'fromPopulation': True,
                'magnitudeUnchanged': True,
                'populationMagnitude': magnitude_before,
                'individualizedFromAggregate': False,
                'notPresentHere': True,
                'requestedPlaceId': pid,
                'requestedPlaceName': place_row.get('name') or place_name,
                'presenceLink': 'credible_lead_elsewhere',
            }
        return {
            'outcome': 'absent',
            'reason': 'no_suitable_person',
            'placeId': pid or place_row.get('id'),
            'placeName': place_row.get('name') or place_name,
            'fromPopulation': True,
            'magnitudeUnchanged': True,
            'populationMagnitude': magnitude_before,
            'individualizedFromAggregate': False,
        }

    occupation = localize_occupation(str(chosen.get('occupation') or ''), language=lang)
    chosen['occupation'] = occupation
    _remember_population_contact(state, chosen, presence_link)
    return {
        'outcome': 'found',
        'characterId': chosen.get('id'),
        'characterName': chosen.get('name'),
        'placeId': chosen.get('placeId'),
        'placeName': chosen.get('placeName'),
        'occupation': occupation,
        'observed': chosen.get('observed'),
        'personalInterest': chosen.get('personalInterest'),
        'ties': list(chosen.get('ties') or [])[:4],
        'fromPopulation': True,
        'magnitudeUnchanged': True,
        'populationMagnitude': int((place_row or {}).get('populationMagnitude') or magnitude_before),
        'individualizedFromAggregate': bool(chosen.get('individualizedFromAggregate')),
        'presenceLink': presence_link,
        'writtenTo': 'campaignContinuity' if isinstance(state, dict) else 'call_only',
    }


def _remember_population_contact(state, chosen, presence_link):
    if isinstance(state, dict):
        index = state.setdefault('populationContinuity', {})
        if not isinstance(index, dict):
            index = {}
            state['populationContinuity'] = index
        by_id = index.setdefault('byCharacterId', {})
        prior = by_id.get(str(chosen['id'])) if isinstance(by_id.get(str(chosen['id'])), dict) else {}
        by_id[str(chosen['id'])] = {
            'characterId': chosen.get('id'),
            'characterName': chosen.get('name'),
            'placeId': chosen.get('placeId'),
            'placeName': chosen.get('placeName'),
            'occupation': chosen.get('occupation'),
            'presenceLink': presence_link,
            'observed': chosen.get('observed') or prior.get('observed') or '',
            'personalInterest': chosen.get('personalInterest') or prior.get('personalInterest') or '',
            'privateNotes': list(prior.get('privateNotes') or []),
            'promises': list(prior.get('promises') or []),
            'refusals': list(prior.get('refusals') or []),
            'practiceEffects': list(prior.get('practiceEffects') or []),
            'individualizedAt': prior.get('individualizedAt') or 'play',
        }
        index.setdefault('byPlaceId', {}).setdefault(str(chosen.get('placeId') or ''), [])
        place_list = index['byPlaceId'][str(chosen.get('placeId') or '')]
        if str(chosen['id']) not in place_list:
            place_list.append(str(chosen['id']))
        from branch_demo.world_campaign_layers import sync_population_continuity_into_campaign
        sync_population_continuity_into_campaign(state)


def lookup_individualized(
    state: dict[str, Any] | None,
    *,
    character_id: str = '',
    character_name: str = '',
    place_id: str = '',
    hint: str = '',
) -> dict[str, Any] | None:
    """Find a previously individualized / contacted person by id or name.

    A place alone does not designate the last interlocutor met there.
    """
    if not isinstance(state, dict):
        return None
    index = state.get('populationContinuity') if isinstance(state.get('populationContinuity'), dict) else {}
    if not index:
        camp = state.get('campaignContinuity') if isinstance(state.get('campaignContinuity'), dict) else {}
        index = camp.get('populationContinuity') if isinstance(camp.get('populationContinuity'), dict) else {}
    by_id = index.get('byCharacterId') if isinstance(index.get('byCharacterId'), dict) else {}
    if character_id and character_id in by_id:
        return deepcopy(by_id[character_id])
    if character_name:
        needle = character_name.casefold()
        for row in by_id.values():
            if isinstance(row, dict) and str(row.get('characterName') or '').casefold() == needle:
                return deepcopy(row)
    if place_id and hint:
        # Only when the request still fits someone previously met at that place.
        ids = list((index.get('byPlaceId') or {}).get(place_id) or [])
        tokens = _request_tokens(hint)
        for cid in ids:
            row = by_id.get(cid)
            if not isinstance(row, dict):
                continue
            blob = ' '.join([
                str(row.get('characterName') or ''),
                str(row.get('occupation') or ''),
                str(row.get('presenceLink') or ''),
            ]).casefold()
            if tokens and any(tok in blob for tok in tokens):
                return deepcopy(row)
    return None


def record_population_interaction(
    state: dict[str, Any],
    *,
    character_id: str,
    kind: str,
    text: str,
    shared_with: str = 'private',
    committed_by: str = '',
    toward_actor_id: str = '',
    commitment: str = '',
    act_key: str = '',
    recipients: list[str] | None = None,
) -> dict[str, Any]:
    """Preserve what was played: refusal, promise, privately entrusted information.

    A promise fact identifies who committed, toward whom, and to what.
    Execution of that promise is a later, distinct event (executed stays False here).
    Writes into campaign continuity — never into the reusable world document.
    """
    index = state.setdefault('populationContinuity', {})
    if not isinstance(index, dict):
        index = {}
        state['populationContinuity'] = index
    by_id = index.setdefault('byCharacterId', {})
    row = by_id.setdefault(str(character_id), {'characterId': character_id})
    bucket = {
        'refusal': 'refusals',
        'promise': 'promises',
        'condition': 'promises',
        'private_info': 'privateNotes',
        'info': 'privateNotes',
        'answer': 'privateNotes',
    }.get(str(kind or 'info'), 'privateNotes')
    notes = list(row.get(bucket) or [])
    # Idempotent rewrite of the same authoritative command must not duplicate memory.
    if act_key:
        for existing in notes:
            if isinstance(existing, dict) and str(existing.get('actKey') or '') == act_key:
                by_id[str(character_id)] = row
                from branch_demo.world_campaign_layers import sync_population_continuity_into_campaign
                sync_population_continuity_into_campaign(state)
                return deepcopy(row)
    entry = {
        'text': str(text or '')[:400],
        'sharedWith': shared_with,
        'kind': kind,
        'executed': False if kind in {'promise', 'condition'} else None,
        'writtenBy': 'play_act',
        'committedBy': str(committed_by or (character_id if kind in {'promise', 'condition'} else '')),
        'towardActorId': str(toward_actor_id or ''),
        'commitment': str(commitment or text or '')[:400],
        'actKey': str(act_key or ''),
        'recipients': [str(r) for r in (recipients or []) if str(r)],
    }
    notes.append(entry)
    row[bucket] = notes  # Durable played facts; prompt projections may be bounded.
    by_id[str(character_id)] = row
    from branch_demo.world_campaign_layers import sync_population_continuity_into_campaign
    sync_population_continuity_into_campaign(state)
    return deepcopy(row)


def private_memory_visible_to(
    state: dict[str, Any],
    *,
    character_id: str,
    viewer_actor_id: str,
) -> list[dict[str, Any]]:
    """A confidence stays readable only to people who received it (and the holder)."""
    row = lookup_individualized(state, character_id=character_id) or {}
    visible: list[dict[str, Any]] = []
    viewer = str(viewer_actor_id or '')
    for bucket in ('promises', 'refusals', 'privateNotes'):
        for note in list(row.get(bucket) or []):
            if not isinstance(note, dict):
                continue
            shared = str(note.get('sharedWith') or 'private')
            recipients = [str(r) for r in (note.get('recipients') or []) if str(r)]
            toward = str(note.get('towardActorId') or '')
            if shared in {'public', 'table'}:
                visible.append(deepcopy(note))
            elif viewer and (viewer == toward or viewer in recipients or viewer == str(character_id)):
                visible.append(deepcopy(note))
    return visible


def apply_practice_shift_from_individual(
    world_doc: dict[str, Any],
    state: dict[str, Any],
    *,
    character_id: str,
    shift_text: str,
    practice_kind: str = 'local_usage',
    implementer_id: str = '',
    concrete_difference: str = '',
) -> dict[str, Any]:
    """Individual initiative may alter a collective practice; others feel it differently via ties.

    Requires an implementer who can put the change into effect, and a concrete difference
    that third parties can notice without knowing the private exchange that caused it.
    Theme-agnostic: works for any collective practice, not only quay/créneau.
    """
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    # Prefer campaign overlay person if the reusable world sheet is absent.
    person = next(
        (p for p in (region.get('inhabitants') or []) if isinstance(p, dict) and str(p.get('id')) == character_id),
        None,
    )
    if person is None and isinstance(state, dict):
        prior = lookup_individualized(state, character_id=character_id)
        if isinstance(prior, dict):
            person = {
                'id': prior.get('characterId'),
                'name': prior.get('characterName'),
                'placeId': prior.get('placeId'),
                'ties': [],
                'occupation': prior.get('occupation'),
            }
    implementer = str(implementer_id or character_id or '')
    difference = str(concrete_difference or '').strip()
    if not difference:
        difference = _concrete_practice_difference(str(shift_text or ''), language='fr')
    shift = {
        'id': _stable_id('shift', character_id, practice_kind, str(shift_text or '')[:40]),
        'characterId': character_id,
        'characterName': (person or {}).get('name'),
        'practiceKind': practice_kind,
        'text': str(shift_text or '')[:400],
        'placeId': (person or {}).get('placeId'),
        'implementerId': implementer,
        'implementerName': (person or {}).get('name'),
        'concreteDifference': difference[:320],
        'publicEffect': difference[:320],
        'affectedByTies': [
            {'characterId': t.get('characterId'), 'kind': t.get('kind'), 'reason': t.get('reason')}
            for t in list((person or {}).get('ties') or [])[:4]
            if isinstance(t, dict)
        ],
    }
    # Campaign write — reusable world is not mutated.
    from branch_demo.world_campaign_layers import (
        record_campaign_practice_shift,
        sync_population_continuity_into_campaign,
    )
    record_campaign_practice_shift(state, shift)
    # Working copy for callers that still hold an effective world doc.
    shifts = list(region.get('practiceShifts') or [])
    shifts.append(shift)
    region['practiceShifts'] = shifts[-24:]
    world_doc['inhabitedRegion'] = region
    playable = world_doc.get('playableRegion') if isinstance(world_doc.get('playableRegion'), dict) else {}
    practice = playable.get('localPractice') if isinstance(playable.get('localPractice'), dict) else {}
    if practice:
        notes = list(practice.get('consequenceNotes') or [])
        notes.append(str(shift_text or '')[:240])
        practice['consequenceNotes'] = notes[-8:]
        practice['lastIndividualShiftId'] = shift['id']
        playable['localPractice'] = practice
        world_doc['playableRegion'] = playable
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
            'knowsPrivateConversation': False,
        })
        row['practiceEffects'] = effects[-8:]
    if isinstance(state.get('populationContinuity'), dict):
        state['populationContinuity']['byCharacterId'] = by_id
    sync_population_continuity_into_campaign(state)
    shift['writtenTo'] = 'campaignContinuity.populationOverlays.practiceShifts'
    return shift


def advance_offscreen_affairs(
    world_doc: dict[str, Any],
    state: dict[str, Any] | None = None,
    *,
    minutes: int = 0,
    reason: str = '',
) -> list[dict[str, Any]]:
    """Advance intrigue actors' off-screen plans with fiction time.

    WF4: when causal societies are ready, also mutate access/practice/rumour
    via ``advance_causal_offscreen`` (not GM summaries alone).
    """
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
    clock = ((state or {}).get('worldContinuityRuntime') or {}).get('clock') or {}
    event_time = clock.get('elapsedMinutes', minutes)
    ticks = max(1, minutes // 60)  # one step per fiction hour, bounded
    for idx, actor in enumerate(actors[:4]):
        if idx >= ticks and minutes < 180:
            continue
        plan = str(actor.get('ifPlayersNeverCome') or (actor.get('interests') or [''])[0] or '')
        if not plan:
            continue
        event = {
            'id': _stable_id('affair', str(actor.get('characterId')), str(event_time), digest=f'{idx}'),
            'characterId': actor.get('characterId'),
            'characterName': actor.get('characterName'),
            'minutes': minutes,
            'reason': reason or 'fiction_time',
            'summary': plan[:320],
            'visibility': 'gm_and_related',
        }
        events.append(event)
    # WF4 causal clock — mutates practice/access/rumour when societies exist.
    if isinstance(state, dict):
        try:
            from branch_demo.causal_societies import (
                advance_causal_offscreen,
                causal_societies_document,
            )
            if (causal_societies_document(world_doc) or {}).get('ready'):
                causal_events = advance_causal_offscreen(
                    state, world_doc,
                    minutes=minutes,
                    reason=reason or 'fiction_time',
                    seed=int(state.get('seed') or 0),
                )
                for ce in causal_events:
                    if isinstance(ce, dict):
                        events.append({
                            **ce,
                            'summary': (
                                f"Offscreen causal: {ce.get('afterStatus')} "
                                f"({ce.get('accessModifier')})"
                            )[:320],
                            'characterId': ce.get('communityId'),
                            'causal': True,
                        })
        except Exception:
            pass
    if isinstance(state, dict) and events:
        from branch_demo.world_campaign_layers import record_campaign_offscreen_affairs
        record_campaign_offscreen_affairs(state, events)
        log = state.setdefault('populationOffscreenLog', [])
        if isinstance(log, list):
            log.extend(events)
            state['populationOffscreenLog'] = log[-48:]
    # Working copy only — durable copy lives in campaign overlays.
    affairs = list(region.get('offscreenAffairs') or [])
    affairs.extend(events)
    region['offscreenAffairs'] = affairs[-32:]
    world_doc['inhabitedRegion'] = region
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
            'physicalEnvironment': (region.get('milieu') or {}).get('physicalEnvironment'),
            'settlementReason': (region.get('milieu') or {}).get('settlementReason'),
            'livelihood': (region.get('milieu') or {}).get('livelihood'),
            'exchange': (region.get('milieu') or {}).get('exchange'),
            'resourceControl': (region.get('milieu') or {}).get('resourceControl'),
            'pastEvent': (region.get('milieu') or {}).get('pastEvent'),
            'socialOrganisation': (region.get('milieu') or {}).get('socialOrganisation'),
            'requiresResourceController': (region.get('milieu') or {}).get('requiresResourceController'),
            'provenance': (region.get('milieu') or {}).get('provenance'),
            'version': (region.get('milieu') or {}).get('version') or region.get('milieuAlgorithmVersion'),
        },
        'algorithmVersion': region.get('algorithmVersion') or region.get('version'),
        'ordinaryPractices': [
            {
                'id': p.get('id'),
                'label': p.get('label'),
                'dependencyKind': p.get('dependencyKind'),
                'modality': p.get('modality'),
                'whatMatters': p.get('whatMatters'),
                'authorityRegime': p.get('authorityRegime'),
            }
            for p in (region.get('ordinaryPractices') or [])[:4]
            if isinstance(p, dict)
        ],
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


def _normalize_act_text(text: str) -> str:
    return str(text or '').casefold().replace("'", ' ').replace('’', ' ')


def _resource_use_tokens(blob: str) -> list[str]:
    """Use-verbs and short nouns derived from a resource description (theme-agnostic)."""
    low = _normalize_act_text(blob)
    out: list[str] = []
    pairs = (
        (('eau', 'irrig', 'jardin', 'culture', 'arro'), ('eau', 'arroser', 'arrosage', 'tour', 'tours')),
        (('air', 'pression', 'respir', 'cycle'), ('air', 'pression', 'respirer', 'relève', 'releve')),
        (('créneau', 'creneau', 'passage', 'sas', 'fenêtre', 'fenetre'),
         ('creneau', 'créneau', 'passage', 'fenetre', 'fenêtre', 'horaire')),
        (('registre', 'crédit', 'credit', 'invitation'), ('registre', 'credits', 'crédits', 'liste')),
        (('ration', 'main-d', 'oeuvre', 'œuvre'), ('ration', 'tour', 'tours', 'maindoeuvre')),
    )
    for needles, extras in pairs:
        if any(n in low for n in needles):
            out.extend(extras)
    # Keep significant short nouns (≥3) that _tokens_from would drop.
    for tok in low.replace(':', ' ').split():
        if 3 <= len(tok) <= 4 and tok not in {'les', 'des', 'une', 'aux', 'qui', 'que', 'par', 'pour', 'avec'}:
            out.append(tok)
    return list(dict.fromkeys(out))


def _resource_summary(blob: str, *, french: bool = True) -> str:
    """Compact resource phrase kept through decision → campaign → public reply."""
    text = str(blob or '').strip()
    for prefix in (
        'Ressource tenue :', 'Ils échangent :', 'Ils vivent surtout de :',
        'Resource held:', 'They exchange:', 'They live mainly on:',
    ):
        if text.casefold().startswith(prefix.casefold()):
            text = text[len(prefix):].strip()
            break
    # Prefer the clause after the controller verb when present.
    for marker in ('alloue', 'tient', 'ouvre', 'ferme', 'répartit', 'allocates', 'holds'):
        idx = text.casefold().find(marker)
        if idx >= 0:
            after = text[idx + len(marker):].strip(' :.—-')
            if after:
                text = after
                break
    cleaned = text.strip().rstrip('.').strip()
    return cleaned[:160] or ('ressource locale' if french else 'local resource')


def _is_consult_or_exercise(text: str) -> bool:
    """Player tries to use or read a practice outcome (register, turn, watering…) — not a rewrite.

    Topic words alone (``arroser``) never decide: a refusal or a request addressed to
    someone else must not collapse into consultation.
    """
    low = _normalize_act_text(text)
    if _is_practice_change_request(text) or _is_commitment_request(text) or _is_speaker_refusal(text):
        return False
    # Asking another person for information is ask_info, not self-consultation.
    if any(tok in low for tok in (
        'lui demande', 'leur demande', 'te demande', 'vous demande',
        'ask him', 'ask her', 'ask them', 'ask you',
    )):
        return False
    return any(tok in low for tok in (
        'vais voir quand', 'voir quand je', 'quand je peux', 'quand pourrai',
        'consulte le registre', 'consulter le registre', 'consulte la liste', 'consulter la liste',
        'lire la liste', 'lire le registre', 'verifier mon tour', 'vérifier mon tour',
        'mon tour', 'utiliser mon', 'exercer mon',
        'je vais arroser', 'je veux arroser', 'je peux arroser',
        'check my slot', 'check the roster', 'consult the register', 'when i can water',
        'when can i', 'see when i',
    ))


def _is_info_question(text: str) -> bool:
    """A direct or indirect ask for information; it must not rewrite a collective practice.

    Covers « Je lui demande l’heure » and « Qui change le linge ? » — same cause:
    accessible knowledge on an ordinary practice, not a durable rewrite.
    """
    raw = str(text or '').strip()
    low = _normalize_act_text(raw)
    # Imperative change / commitment requests are not mere questions even with '?'.
    if any(tok in low for tok in (
        'passe en', 'change la pratique', 'change le roulement', 'ouvre la liste',
        'rendre public', 'promet', 'engagement', 'accepte de',
    )):
        return False
    if _is_consult_or_exercise(text):
        return False
    if '?' in raw:
        return True
    return any(tok in low for tok in (
        'demande l heure', 'demande l’heure', 'ask the time', 'what time',
        'qui change', 'qui tient', 'qui s occupe', "qui s'occupe", 'who changes',
        'who keeps', 'demande qui', 'ask who', 'demande si', 'ask whether',
        'demande ce que', 'ask what', 'demande quand', 'ask when',
        'lui demande quand', 'lui demande si', 'lui demande qui',
        'comment fonctionne', 'how does', 'how do',
    ))


def _is_practice_change_request(text: str) -> bool:
    """Only an explicit ask to alter a collective practice may shift one."""
    low = _normalize_act_text(text)
    change_markers = (
        'passe en', 'passent en', 'change la pratique', 'change le', 'change la routine',
        'ouvre la liste', 'rendre public', 'rendre publique', 'liste ouverte',
        'nouvelle pratique', 'modifie la pratique', 'modifie le roulement',
        'change the practice', 'make it public', 'open the roster', 'open the list',
        'alter the routine', 'new rota',
    )
    return any(tok in low for tok in change_markers)


def _is_commitment_request(text: str) -> bool:
    """True only for an ask that creates/obtains a promise — not mere information asks.

    « Je lui demande quand je peux arroser » is information, not a commitment.
    « Je lui demande un engagement… / me promettre… » is a commitment witness.
    """
    low = _normalize_act_text(text)
    # Negated speaker promise is handled separately.
    if any(tok in low for tok in (
        'ne promets rien', 'ne promet rien', 'je ne promets', 'je ne promet',
        'sans engagement', 'aucun engagement', 'pas d engagement', 'no commitment',
    )):
        return False
    # Explicit commitment / promise vocabulary required — bare « je lui demande » is not enough.
    return any(tok in low for tok in (
        'demande un engagement', 'demande une promesse', 'me promettre', 'te promettre',
        'promet-moi', 'promets-moi', 'promets moi', 'accepte de me',
        's engage a', "s'engage a", 's’engage à', "s'engage à", 's engage à',
        'promise me', 'ask for a promise', 'ask them to promise',
        'demande de s engager', "demande de s'engager", 'demande de t engager',
        'engagement prive', 'engagement privé',
    )) or (
        ('promet' in low or 'promise' in low or 'engagement' in low)
        and any(tok in low for tok in ('demande', 'ask', 'veux', 'want', 'exige'))
    )


def _is_speaker_refusal(text: str) -> bool:
    low = _normalize_act_text(text)
    if any(tok in low for tok in (
        'abstiens', 'n insiste pas', 'ne insiste pas', 'renonce', 'je refuse',
        'aucun engagement', 'pas d engagement', 'sans engagement',
        'ne promets rien', 'ne promet rien', 'je ne promets', 'je ne promet',
        'abstain', 'do not insist', 'never mind', 'no commitment', 'i refuse',
        'i promise nothing', 'i make no promise',
    )):
        return True
    # Negated will toward an action (« Je ne veux pas arroser ») — not a consult.
    if any(tok in low for tok in (
        'ne veux pas', 'ne veut pas', 'ne veux plus', 'ne veut plus',
        'je refuse de', 'pas question de', 'do not want to', "don't want to",
        'i do not want', 'i refuse to',
    )):
        return True
    return False


def _detect_population_act_kind(text: str) -> str:
    """Classify a declaration for population continuity.

    Order matters: seek → speaker refusal → consult/exercise → info question →
    commitment request → practice change. Topic words alone never decide.
    """
    low = _normalize_act_text(text)
    if any(tok in low for tok in (
        'cherche quelqu', 'chercher quelqu', 'trouve quelqu', 'trouver quelqu',
        'demande de l aide', 'm adresse a quelqu', 'm adresse à quelqu',
        'veux parler a quelqu', 'veux parler à quelqu',
        'look for someone', 'find someone', 'ask someone for',
    )):
        return 'seek_contact'
    if _is_speaker_refusal(text):
        return 'refusal_or_abstention'
    if _is_consult_or_exercise(text):
        return 'consult_or_exercise'
    if _is_info_question(text):
        return 'ask_info'
    if _is_commitment_request(text):
        return 'request_commitment'
    if _is_practice_change_request(text):
        return 'practice_shift'
    return ''


def population_act_key(*, actor_id: str, kind: str, text: str, command_id: str = '') -> str:
    """Stable key: same authoritative command → one effect; distinct commands stay distinct."""
    import hashlib
    material = '|'.join([
        str(command_id or '').strip(),
        str(actor_id or '').strip(),
        str(kind or '').strip(),
        str(text or '').strip()[:400],
    ])
    return hashlib.sha1(material.encode('utf-8')).hexdigest()[:16]


def _conversation_for_actor(state: dict[str, Any], actor_id: str) -> dict[str, Any]:
    threads = state.get('populationConversations')
    if not isinstance(threads, dict):
        threads = {}
        state['populationConversations'] = threads
    row = threads.get(str(actor_id or ''))
    if isinstance(row, dict) and row.get('characterId'):
        return row
    # Fallback: last population act only if it belongs to this speaker.
    last = state.get('lastPopulationAct') if isinstance(state.get('lastPopulationAct'), dict) else {}
    if str(last.get('actorId') or '') in {'', str(actor_id or '')} and last.get('characterId'):
        return {
            'characterId': last.get('characterId'),
            'characterName': last.get('characterName'),
            'occupation': last.get('occupation'),
        }
    return {}


def _bind_conversation(
    state: dict[str, Any],
    *,
    actor_id: str,
    character_id: str,
    character_name: str,
    occupation: str = '',
) -> None:
    threads = state.setdefault('populationConversations', {})
    if not isinstance(threads, dict):
        threads = {}
        state['populationConversations'] = threads
    threads[str(actor_id or '')] = {
        'characterId': str(character_id or ''),
        'characterName': str(character_name or ''),
        'occupation': str(occupation or ''),
    }


def _resolve_named_addressee(
    text: str,
    world_doc: dict[str, Any],
    state: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """When the player names who they address, prefer that person over the prior thread.

    Patterns: « je m'adresse à X », « je parle à X », « je demande à X ».
    """
    raw = str(text or '').strip()
    if not raw:
        return None
    import re
    match = re.search(
        r"(?:m['’ ]?adresse\s+à|parle\s+à|demande\s+à|speak(?:s|ing)?\s+to|ask(?:s|ing)?\s+)\s+"
        r"([A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][\w’'\-]+(?:\s+[A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][\w’'\-]+){0,3})",
        raw,
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    needle = str(match.group(1) or '').strip().casefold()
    if not needle or len(needle) < 3:
        return None
    candidates: list[dict[str, Any]] = []
    region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
    for inhab in list(region.get('inhabitants') or []):
        if isinstance(inhab, dict) and inhab.get('id'):
            candidates.append({
                'characterId': str(inhab.get('id') or ''),
                'characterName': str(inhab.get('name') or ''),
                'occupation': str(inhab.get('occupation') or ''),
            })
    for char in list(world_doc.get('characters') or []):
        if isinstance(char, dict) and char.get('id'):
            candidates.append({
                'characterId': str(char.get('id') or ''),
                'characterName': str(char.get('name') or ''),
                'occupation': str(char.get('occupation') or char.get('role') or ''),
            })
    if isinstance(state, dict):
        for row in list(((state.get('campaignContinuity') or {}).get('populationContinuity') or {}).get('individualized') or []):
            if isinstance(row, dict) and row.get('characterId'):
                candidates.append({
                    'characterId': str(row.get('characterId') or ''),
                    'characterName': str(row.get('characterName') or ''),
                    'occupation': str(row.get('occupation') or ''),
                })
        # Practice canModify / knownBy names are also addressable.
        for practice in ordinary_practices_from_state(state, world_doc):
            for bucket in ('canModify', 'knownBy', 'livedBy'):
                for entry in list(practice.get(bucket) or []):
                    if isinstance(entry, dict) and entry.get('characterId'):
                        candidates.append({
                            'characterId': str(entry.get('characterId') or ''),
                            'characterName': str(entry.get('characterName') or ''),
                            'occupation': str(entry.get('role') or ''),
                        })
    best: dict[str, Any] | None = None
    best_len = 0
    for cand in candidates:
        name = str(cand.get('characterName') or '').strip()
        if not name:
            continue
        low_name = name.casefold()
        if low_name == needle or low_name.startswith(needle) or needle.startswith(low_name):
            if len(low_name) > best_len:
                best = cand
                best_len = len(low_name)
    return best


def _concrete_practice_difference(
    shift_text: str,
    *,
    practice: dict[str, Any] | None = None,
    language: str = 'fr',
) -> str:
    """Public effect of a reform — keeps the practice's resource, never a generic placeholder."""
    low = _normalize_act_text(shift_text)
    french = str(language).lower().startswith('fr')
    resource = ''
    if isinstance(practice, dict):
        resource = str(
            practice.get('resourceSummary')
            or _resource_summary(
                str(practice.get('whatMatters') or practice.get('modality') or ''),
                french=french,
            )
            or ''
        ).strip()
    if 'liste ouverte' in low or 'open the list' in low or 'open the roster' in low or 'ouvre la liste' in low:
        if resource:
            return (
                f"Le registre d’allocation de {resource} devient consultable sans passe-droit."
                if french else
                f"The allocation register for {resource} becomes readable without special favour."
            )
        return (
            'Le registre d’allocation locale devient consultable sans passe-droit.'
            if french else 'The local allocation register becomes readable without special favour.'
        )
    if 'roulement' in low or 'rota' in low or 'horaire' in low or 'hours' in low:
        target = resource or ('le lieu' if french else 'the place')
        return (
            f"Le roulement affiché pour {target} change pour tout le monde au même endroit."
            if french else
            f"The posted rota for {target} changes for everyone at the same place."
        )
    if 'public' in low:
        target = resource or ('cette pratique' if french else 'this practice')
        return (
            f"Ce qui concernait {target} se décide désormais à vue de tous."
            if french else
            f"What concerned {target} is now settled in public view."
        )
    if resource:
        return (
            f"L’usage local de {resource} change de façon visible pour les présents."
            if french else
            f"Local use of {resource} changes in a way present people can notice."
        )
    return (
        'Une pratique collective locale change de façon visible pour les présents.'
        if french else 'A local collective practice changes in a way present people can notice.'
    )


def _register_is_open(practice: dict[str, Any] | None) -> bool:
    if not isinstance(practice, dict):
        return False
    if practice.get('registerOpen') or practice.get('accessMode') == 'public_register':
        return True
    effect = _normalize_act_text(
        str(practice.get('publicEffect') or practice.get('modality') or '')
    )
    return 'consultable' in effect or 'readable without' in effect or 'registre' in effect and 'ouvert' in effect


def _register_content_for(practice: dict[str, Any], *, french: bool = True) -> str:
    """What a published register actually shows — derived from world facts, not invented slots."""
    resource = str(
        practice.get('resourceSummary')
        or _resource_summary(str(practice.get('whatMatters') or practice.get('modality') or ''), french=french)
        or ''
    )
    holder = ''
    inst = practice.get('institution') if isinstance(practice.get('institution'), dict) else {}
    if inst.get('name'):
        holder = str(inst.get('name'))
    elif practice.get('authorityRegime') == 'family':
        holder = (practice.get('household') or {}).get('id') and 'le foyer' or 'le foyer'
        if french:
            holder = 'le foyer'
        else:
            holder = 'the household'
    else:
        decider = next(
            (m for m in list(practice.get('canModify') or []) if isinstance(m, dict) and m.get('authority') == 'can_decide'),
            None,
        )
        holder = str((decider or {}).get('characterName') or ('l’usage local' if french else 'local usage'))
    place = str(practice.get('placeName') or '')
    if french:
        return (
            f"tenue par {holder}"
            f"{(' à ' + place) if place else ''} ; "
            f"objet : {resource or practice.get('label') or 'allocation locale'} ; "
            f"tours et disponibilités selon les conditions propres à chaque attribution."
        )
    return (
        f"kept by {holder}"
        f"{(' at ' + place) if place else ''}; "
        f"object: {resource or practice.get('label') or 'local allocation'}; "
        f"slots and availability follow each attribution’s own conditions."
    )


def _actor_allocation_slot(
    state: dict[str, Any] | None,
    *,
    practice_id: str,
    actor_id: str,
) -> dict[str, Any] | None:
    """Return an attributed tour/slot for this actor if campaign recorded one — else None."""
    if not isinstance(state, dict) or not practice_id or not actor_id:
        return None
    from branch_demo.world_campaign_layers import campaign_continuity_document
    continuity = campaign_continuity_document(state) or {}
    overlays = continuity.get('populationOverlays') if isinstance(continuity.get('populationOverlays'), dict) else {}
    slots = overlays.get('allocationSlots') if isinstance(overlays.get('allocationSlots'), dict) else {}
    by_practice = slots.get(practice_id) if isinstance(slots.get(practice_id), dict) else {}
    row = by_practice.get(actor_id)
    return row if isinstance(row, dict) and row.get('slot') else None


def _consult_or_exercise_practice(
    state: dict[str, Any],
    *,
    person: dict[str, Any] | None,
    request_text: str,
    practices: list[dict[str, Any]],
    actor_id: str,
    french: bool,
) -> dict[str, Any]:
    """Exercise or consult a practice: open register ≠ attributed tour ≠ water availability."""
    practice = _match_practice(request_text, practices)
    name = str((person or {}).get('characterName') or (person or {}).get('name') or ('Ici' if french else 'Here'))
    if not practice:
        answer = (
            f"{name} ne rattache pas cette demande à un usage local connu."
            if french else f"{name} cannot tie that request to a known local usage."
        )
        return {
            'outcome': 'unknown',
            'answer': answer,
            'publicHint': answer,
            'allocationIntact': True,
            'canNow': 'seek_or_clarify',
        }
    resource = str(
        practice.get('resourceSummary')
        or _resource_summary(str(practice.get('whatMatters') or practice.get('modality') or ''), french=french)
        or practice.get('label')
        or ''
    )
    open_reg = _register_is_open(practice)
    slot = _actor_allocation_slot(state, practice_id=str(practice.get('id') or ''), actor_id=actor_id)
    authority_name = ''
    inst = practice.get('institution') if isinstance(practice.get('institution'), dict) else {}
    if inst.get('name'):
        authority_name = str(inst.get('name'))
    else:
        decider = next(
            (m for m in list(practice.get('canModify') or []) if isinstance(m, dict) and m.get('authority') == 'can_decide'),
            None,
        )
        authority_name = str((decider or {}).get('characterName') or name)

    if open_reg:
        content = _register_content_for(practice, french=french)
        if slot:
            answer = (
                f"Le registre de {resource} est consultable ({content}). "
                f"Votre tour attribué : {slot.get('slot')}. "
                f"La disponibilité de la ressource reste soumise à ses propres conditions."
                if french else
                f"The register for {resource} is readable ({content}). "
                f"Your attributed slot: {slot.get('slot')}. "
                f"Resource availability still follows its own conditions."
            )
            can_now = 'use_attributed_slot'
        else:
            answer = (
                f"Le registre d’allocation de {resource} est consultable : {content} "
                f"Aucun tour ne vous y est attribué. Vous pouvez demander une attribution "
                f"ou négocier, sans que la consultation seule change l’allocation."
                if french else
                f"The allocation register for {resource} is readable: {content} "
                f"No slot is attributed to you. You may request an attribution or negotiate; "
                f"consulting alone does not change the allocation."
            )
            can_now = 'request_attribution_or_negotiate'
        return {
            'outcome': 'register_readable',
            'answer': answer,
            'publicHint': answer,
            'practiceId': practice.get('id'),
            'resourceSummary': resource,
            'registerOpen': True,
            'slotAttributed': bool(slot),
            'slot': slot,
            'allocationIntact': True,
            'canNow': can_now,
            'worldFact': str(practice.get('whatMatters') or practice.get('modality') or '')[:240],
        }

    # Initial mediated access — character on site still sees the rule; NPC may only know modality.
    answer = (
        f"L’allocation de {resource} reste sous le contrôle de {authority_name}. "
        f"Le registre n’est pas public : pour savoir quand vous pourrez en bénéficier, "
        f"il faut passer par cette autorité. Aucun tour ne vous est attribué."
        if french else
        f"Allocation of {resource} remains under {authority_name}. "
        f"The register is not public: to learn when you may benefit, go through that authority. "
        f"No slot is attributed to you."
    )
    return {
        'outcome': 'mediated_access',
        'answer': answer,
        'publicHint': answer,
        'practiceId': practice.get('id'),
        'resourceSummary': resource,
        'registerOpen': False,
        'slotAttributed': False,
        'allocationIntact': True,
        'canNow': 'seek_authority_for_slot',
        'authorityName': authority_name,
        'worldFact': str(practice.get('whatMatters') or practice.get('modality') or '')[:240],
    }


def ordinary_practices_from_state(state: dict[str, Any] | None, world_doc: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Resolve ordinary practices from effective/reusable world (never invent at play).

    Campaign overlays supply the *current* modality after a successful table act.
    GM, NPCs and arbitration all read this same current state.
    """
    docs: list[dict[str, Any]] = []
    if isinstance(world_doc, dict):
        docs.append(world_doc)
    if isinstance(state, dict):
        from branch_demo.world_campaign_layers import effective_world_document, reusable_world_document
        for loader in (effective_world_document, reusable_world_document):
            try:
                doc = loader(state)
            except Exception:
                doc = None
            if isinstance(doc, dict):
                docs.append(doc)
        prep = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
        for key in ('acceptedWorld', 'reusableWorld'):
            row = prep.get(key)
            if isinstance(row, dict):
                docs.append(row)
    base: list[dict[str, Any]] = []
    for doc in docs:
        region = doc.get('inhabitedRegion') if isinstance(doc.get('inhabitedRegion'), dict) else {}
        practices = list(region.get('ordinaryPractices') or [])
        if practices:
            base = [deepcopy(p) for p in practices if isinstance(p, dict)]
            break
    if not base or not isinstance(state, dict):
        return base
    return apply_campaign_practice_state(state, base)


def apply_campaign_practice_state(
    state: dict[str, Any],
    practices: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Merge campaign practiceStates into baseline practices; mark outdated knowers."""
    from branch_demo.world_campaign_layers import campaign_continuity_document
    continuity = campaign_continuity_document(state) or {}
    overlays = continuity.get('populationOverlays') if isinstance(continuity.get('populationOverlays'), dict) else {}
    practice_states = overlays.get('practiceStates') if isinstance(overlays.get('practiceStates'), dict) else {}
    awareness = overlays.get('practiceAwareness') if isinstance(overlays.get('practiceAwareness'), dict) else {}
    out: list[dict[str, Any]] = []
    for practice in practices:
        row = deepcopy(practice)
        pid = str(row.get('id') or '')
        st = practice_states.get(pid) if isinstance(practice_states.get(pid), dict) else None
        if st:
            row['initialModality'] = row.get('modality')
            row['modality'] = str(st.get('modality') or row.get('modality') or '')[:320]
            row['publicEffect'] = st.get('publicEffect') or st.get('concreteDifference') or ''
            row['changedAt'] = st.get('changedAt')
            row['changedBy'] = st.get('changedBy')
            row['campaignRevision'] = st.get('revision')
            row['currentState'] = 'changed'
            row['effectKind'] = st.get('effectKind') or ''
            if st.get('resourceSummary'):
                row['resourceSummary'] = st.get('resourceSummary')
            if st.get('accessMode') == 'public_register' or _register_is_open(row):
                row['accessMode'] = 'public_register'
                row['registerOpen'] = True
        else:
            row['currentState'] = 'initial'
            row['registerOpen'] = bool(row.get('registerOpen'))
            row['accessMode'] = row.get('accessMode') or 'mediated'
        # Witnesses who never learned of the change still hold the initial modality.
        knowers = []
        for knower in list(row.get('knownBy') or []):
            if not isinstance(knower, dict):
                continue
            k = deepcopy(knower)
            cid = str(k.get('characterId') or '')
            aware_rev = int(awareness.get(f'{pid}:{cid}') or 0)
            cur_rev = int((st or {}).get('revision') or 0)
            if st and aware_rev < cur_rev and k.get('authority') in {'knows_only', 'initiative_only', None, ''}:
                k['knowledgeCurrency'] = 'outdated'
                k['knows'] = str(st.get('previousModality') or practice.get('modality') or k.get('knows') or '')[:240]
                k['outdatedBecause'] = 'practice_changed_without_witness'
            else:
                k['knowledgeCurrency'] = 'current'
                if st and k.get('authority') in {'can_decide', 'needs_accord'}:
                    k['knows'] = str(st.get('modality') or k.get('knows') or '')[:240]
            knowers.append(k)
        row['knownBy'] = knowers
        out.append(row)
    return out


def record_campaign_practice_current_state(
    state: dict[str, Any],
    *,
    practice_id: str,
    previous_modality: str,
    modality: str,
    public_effect: str,
    changed_by: str,
    implementer_id: str = '',
    effect_kind: str = '',
    resource_summary: str = '',
    access_mode: str = '',
    bump_revision: bool = True,
) -> dict[str, Any]:
    """Durable current practice state for the campaign (distinct from witness knowledge)."""
    from branch_demo.world_campaign_layers import ensure_campaign_continuity
    continuity = ensure_campaign_continuity(state)
    overlays = continuity.setdefault('populationOverlays', {})
    states = overlays.setdefault('practiceStates', {})
    if not isinstance(states, dict):
        states = {}
        overlays['practiceStates'] = states
    prior = states.get(practice_id) if isinstance(states.get(practice_id), dict) else {}
    revision = int(prior.get('revision') or 0)
    if bump_revision:
        revision = revision + 1
    elif revision < 1:
        revision = 1
    effect = str(public_effect or prior.get('publicEffect') or '')[:320]
    access = access_mode or prior.get('accessMode') or (
        'public_register' if 'consultable' in effect.casefold() or 'readable without' in effect.casefold()
        else 'mediated'
    )
    row = {
        'practiceId': practice_id,
        'previousModality': str(previous_modality or prior.get('modality') or '')[:320],
        'modality': str(modality or prior.get('modality') or '')[:320],
        'publicEffect': effect,
        'concreteDifference': effect,
        'effectKind': str(effect_kind or prior.get('effectKind') or '')[:80],
        'resourceSummary': str(resource_summary or prior.get('resourceSummary') or '')[:240],
        'accessMode': access,
        'registerOpen': access == 'public_register',
        'changedBy': str(changed_by or prior.get('changedBy') or ''),
        'implementerId': str(implementer_id or changed_by or prior.get('implementerId') or ''),
        'revision': revision,
        'changedAt': (
            prior.get('changedAt')
            if not bump_revision and prior.get('changedAt')
            else __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat().replace('+00:00', 'Z')
        ),
    }
    states[practice_id] = row
    # Implementer is aware of the new state; other knowers stay outdated until told.
    awareness = overlays.setdefault('practiceAwareness', {})
    if not isinstance(awareness, dict):
        awareness = {}
        overlays['practiceAwareness'] = awareness
    if implementer_id:
        awareness[f'{practice_id}:{implementer_id}'] = revision
    overlays['practiceStates'] = states
    continuity['populationOverlays'] = overlays
    continuity['revision'] = int(continuity.get('revision') or 1) + 1
    state['campaignContinuity'] = continuity
    return deepcopy(row)


def mark_practice_awareness(
    state: dict[str, Any],
    *,
    practice_id: str,
    character_id: str,
) -> None:
    """A witness who just received current info is no longer outdated."""
    from branch_demo.world_campaign_layers import ensure_campaign_continuity, campaign_continuity_document
    continuity = ensure_campaign_continuity(state)
    overlays = continuity.setdefault('populationOverlays', {})
    states = overlays.get('practiceStates') if isinstance(overlays.get('practiceStates'), dict) else {}
    st = states.get(practice_id) if isinstance(states.get(practice_id), dict) else {}
    revision = int(st.get('revision') or 0)
    awareness = overlays.setdefault('practiceAwareness', {})
    if not isinstance(awareness, dict):
        awareness = {}
        overlays['practiceAwareness'] = awareness
    awareness[f'{practice_id}:{character_id}'] = revision
    continuity['populationOverlays'] = overlays
    state['campaignContinuity'] = continuity


def _match_practice(question: str, practices: list[dict[str, Any]]) -> dict[str, Any] | None:
    low = _normalize_act_text(question)
    ranked: list[tuple[int, dict[str, Any]]] = []
    for practice in practices:
        tokens = [str(t).casefold() for t in (practice.get('topicTokens') or [])]
        label = _normalize_act_text(str(practice.get('label') or ''))
        modality = _normalize_act_text(str(practice.get('modality') or ''))
        what = _normalize_act_text(str(practice.get('whatMatters') or practice.get('resourceSummary') or ''))
        score = sum(1 for tok in tokens if tok and tok in low)
        if any(tok in low for tok in label.split() if len(tok) > 4):
            score += 1
        if any(tok in modality or tok in what for tok in low.split() if len(tok) > 4):
            score += 1
        # Use-verbs linked to this practice's resource (arroser ↔ eau, etc.).
        for use_tok in _resource_use_tokens(what + ' ' + modality):
            if use_tok and use_tok in low:
                score += 2
        # Prefer a practice whose register is already open when consulting a list/register.
        if _register_is_open(practice) and any(tok in low for tok in ('registre', 'liste', 'consult', 'register', 'roster')):
            score += 3
        if score:
            ranked.append((score, practice))
    if not ranked:
        return None
    ranked.sort(key=lambda row: (-row[0], str(row[1].get('id') or '')))
    return ranked[0][1]


def _upgrade_knows_only_role(role: dict[str, Any]) -> dict[str, Any]:
    """A knower who cannot decide still keeps initiative latitude for change requests."""
    if not isinstance(role, dict) or str(role.get('authority') or '') != 'knows_only':
        return role
    return {
        **role,
        'authority': 'initiative_only',
        'initiatives': list(role.get('initiatives') or []) or [
            'accompany', 'gather_neighbours', 'negotiate_relative',
        ],
        'means': role.get('means') or (
            'peut orienter, accompagner ou réunir sans décider seul·e'
        ),
    }


def _person_practice_role(person: dict[str, Any] | None, practice: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(person, dict) or not isinstance(practice, dict):
        return {}
    pid = str(practice.get('id') or '')
    stamped = [
        role for role in list(person.get('practiceRoles') or [])
        if isinstance(role, dict) and str(role.get('practiceId') or '') == pid
    ]
    # Prefer the strongest authority stamp when several roles share a practice.
    _rank = {'can_decide': 3, 'needs_accord': 2, 'initiative_only': 1, 'knows_only': 0}
    if stamped:
        stamped.sort(key=lambda row: -_rank.get(str(row.get('authority') or ''), 0))
        return _upgrade_knows_only_role(stamped[0])
    cid = str(person.get('characterId') or person.get('id') or '')
    found: list[dict[str, Any]] = []
    for bucket, default_auth in (
        ('canModify', 'initiative_only'),
        ('knownBy', 'knows_only'),
        ('livedBy', 'knows_only'),
    ):
        for row in list(practice.get(bucket) or []):
            if isinstance(row, dict) and str(row.get('characterId') or '') == cid:
                found.append({
                    'practiceId': pid,
                    'practiceLabel': practice.get('label'),
                    'authorityRegime': practice.get('authorityRegime'),
                    'role': row.get('role') or row.get('capacity') or bucket,
                    'authority': row.get('authority') or default_auth,
                    'knowledgeSource': row.get('knowledgeSource') or '',
                    'knows': row.get('knows') or practice.get('modality') or '',
                    'means': row.get('means') or '',
                    'needsAgreementFrom': row.get('needsAgreementFrom') or '',
                    'needsAgreementName': row.get('needsAgreementName') or '',
                    'initiatives': list(row.get('initiatives') or []),
                })
    if not found:
        return {}
    found.sort(key=lambda row: -_rank.get(str(row.get('authority') or ''), 0))
    return _upgrade_knows_only_role(found[0])


def _change_capacity(
    person: dict[str, Any] | None,
    practice: dict[str, Any] | None,
    request_text: str,
) -> dict[str, Any]:
    """Distinguish wants / can promise / can realize for a change request."""
    role = _person_practice_role(person, practice)
    interest = str((person or {}).get('personalInterest') or '')
    authority = str(role.get('authority') or 'initiative_only')
    wants = False
    low_req = _normalize_act_text(request_text)
    if interest and any(tok in interest.casefold() for tok in low_req.split() if len(tok) > 4):
        wants = True
    if 'préserver' in interest.casefold() or 'preserver' in interest.casefold() or 'keep' in interest.casefold():
        # Protective interest: may want a clearer public list, not chaos.
        if any(tok in low_req for tok in ('liste ouverte', 'open the list', 'public')):
            wants = True
    can_promise = authority in {'can_decide', 'needs_accord'}
    can_realize = authority == 'can_decide'
    initiatives = list(role.get('initiatives') or [])
    if authority == 'initiative_only' and not initiatives:
        initiatives = ['accompany', 'gather_neighbours', 'negotiate_relative']
    return {
        'wantsTo': wants,
        'canPromise': can_promise,
        'canRealize': can_realize,
        'authority': authority,
        'authorityRegime': role.get('authorityRegime') or (practice or {}).get('authorityRegime'),
        'means': role.get('means') or '',
        'needsAgreementFrom': role.get('needsAgreementFrom') or '',
        'needsAgreementName': role.get('needsAgreementName') or '',
        'initiatives': initiatives if not can_realize else [],
        'practiceId': (practice or {}).get('id'),
        'practiceLabel': (practice or {}).get('label'),
        'knows': role.get('knows') or (practice or {}).get('modality') or '',
    }


def _recipient_commitment_decision(
    person: dict[str, Any] | None,
    request_text: str,
    *,
    practices: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Recipient decides accept / condition / refuse / initiative from facts + capacity."""
    interest = str((person or {}).get('personalInterest') or (person or {}).get('stanceReason') or '')
    observed = str((person or {}).get('observed') or '')
    occupation = str((person or {}).get('occupation') or '')
    practice = _match_practice(request_text, list(practices or []))
    capacity = _change_capacity(person, practice, request_text) if practice else {}
    if capacity:
        if capacity.get('canRealize') and capacity.get('wantsTo'):
            return {
                'decision': 'accept',
                'reason': capacity.get('means') or interest or observed,
                'capacity': capacity,
            }
        if capacity.get('canPromise') and not capacity.get('canRealize'):
            return {
                'decision': 'condition',
                'reason': capacity.get('means') or interest,
                'condition': (
                    f"sous réserve de l’accord de {capacity.get('needsAgreementName') or 'ceux qui tiennent l’usage'}"
                ),
                'capacity': capacity,
            }
        if capacity.get('authority') == 'initiative_only':
            initiatives = capacity.get('initiatives') or []
            label = {
                'accompany': 'accompagner le PJ',
                'gather_neighbours': 'réunir d’autres habitants',
                'negotiate_relative': 'négocier avec un proche',
            }
            offer = ', '.join(label.get(i, i) for i in initiatives[:3])
            return {
                'decision': 'initiative',
                'reason': capacity.get('means') or interest or observed,
                'initiativeOffer': offer,
                'initiatives': initiatives,
                'capacity': capacity,
            }
        if capacity.get('canRealize'):
            return {
                'decision': 'condition',
                'reason': interest or capacity.get('means') or 'prudence',
                'condition': 'sous réserve de ses moyens et de ses priorités',
                'capacity': capacity,
            }
        return {
            'decision': 'refuse',
            'reason': capacity.get('means') or interest or 'pas les moyens',
            'capacity': capacity,
        }
    # Fallback without a matched practice: interests / knowledge heuristics.
    blob = f'{interest} {observed} {occupation}'.casefold()
    tokens = [tok for tok in _normalize_act_text(request_text).split() if len(tok) > 4]
    overlap = sum(1 for tok in tokens if tok in blob)
    if any(tok in blob for tok in ('refuse', 'secret', 'cacher', 'hide')) and overlap < 2:
        return {'decision': 'refuse', 'reason': interest or observed or occupation}
    if overlap >= 2 or any(tok in blob for tok in ('proteger', 'préserver', 'preserver', 'aider', 'help', 'fenetre', 'fenêtre')):
        return {'decision': 'accept', 'reason': interest or observed or occupation}
    if occupation and overlap >= 1:
        return {
            'decision': 'condition',
            'reason': interest or observed or occupation,
            'condition': (
                f"à condition de préserver {occupation}"
                if occupation else 'sous condition locale'
            ),
        }
    return {'decision': 'condition', 'reason': interest or observed or 'prudence', 'condition': 'sous réserve de ses moyens'}


def _answer_from_knowledge(
    person: dict[str, Any] | None,
    question: str,
    *,
    french: bool,
    practices: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """A question obtains information the person can know — never a practice rewrite.

    Outcomes: answered · unknown · redirect. Redirect names someone for an established reason.
    """
    observed = str((person or {}).get('observed') or '')
    interest = str((person or {}).get('personalInterest') or '')
    occupation = str((person or {}).get('occupation') or '')
    name = str((person or {}).get('characterName') or (person or {}).get('name') or 'Cette personne')
    practice_list = list(practices or [])
    practice = _match_practice(question, practice_list)
    role = _person_practice_role(person, practice) if practice else {}

    # Matched ordinary practice: answer, redirect, or admit ignorance from roles.
    if practice:
        label = str(practice.get('label') or 'cette pratique')
        # Prefer the knower row (may be outdated after a campaign change).
        knower_row = next(
            (
                k for k in list(practice.get('knownBy') or [])
                if isinstance(k, dict)
                and str(k.get('characterId') or '') == str(person.get('characterId') or person.get('id') or '')
            ),
            None,
        )
        currency = str((knower_row or {}).get('knowledgeCurrency') or role.get('knowledgeCurrency') or 'current')
        if role.get('knows') or knower_row or role.get('authority') in {'can_decide', 'knows_only', 'needs_accord', 'initiative_only'}:
            known = str(
                (knower_row or {}).get('knows')
                or role.get('knows')
                or (practice.get('initialModality') if currency == 'outdated' else practice.get('modality'))
                or ''
            )
            source = str(role.get('knowledgeSource') or (knower_row or {}).get('knowledgeSource') or 'experience')
            source_fr = {
                'experience': 'par expérience',
                'relation': 'par relation',
                'institution': 'via l’institution',
                'household': 'par le foyer',
            }.get(source, source)
            if currency == 'outdated':
                answer = (
                    f"{name} répond sincèrement d’après ce qu’iel savait encore de « {label} » "
                    f"(information périmée) : {known[:220]}"
                    if french else
                    f"{name} answers sincerely from what they still knew of « {label} » "
                    f"(outdated): {known[:220]}"
                )
            else:
                answer = (
                    f"{name} connaît les modalités de « {label} » {source_fr} : {known[:240]}"
                    if french else
                    f"{name} knows how « {label} » works via {source}: {known[:240]}"
                )
            return {
                'outcome': 'answered',
                'answer': answer,
                'publicHint': answer,
                'knownFact': known[:320],
                'practiceId': practice.get('id'),
                'knowledgeSource': source,
                'knowledgeCurrency': currency,
                'outdated': currency == 'outdated',
            }
        # Person does not know — point to an established knower when available.
        for knower in list(practice.get('knownBy') or []):
            if str(knower.get('characterId') or '') == str(person.get('characterId') or person.get('id') or ''):
                continue
            knower_name = str(knower.get('characterName') or 'quelqu’un du lieu')
            reason = (
                f"{knower_name} en connaît les modalités ({knower.get('knowledgeSource') or 'expérience'})."
                if french else
                f"{knower_name} knows the modalities ({knower.get('knowledgeSource') or 'experience'})."
            )
            answer = (
                f"{name} ne détient pas ce détail sur « {label} », mais oriente vers {knower_name} : {reason}"
                if french else
                f"{name} does not hold that detail on « {label} », and points to {knower_name}: {reason}"
            )
            return {
                'outcome': 'redirect',
                'answer': answer,
                'publicHint': answer,
                'redirectTo': {
                    'characterId': knower.get('characterId'),
                    'characterName': knower_name,
                    'reason': reason,
                },
                'practiceId': practice.get('id'),
            }
        answer = (
            f"{name} reconnaît ne pas savoir comment « {label} » est tenu ici."
            if french else
            f"{name} admits not knowing how « {label} » is kept here."
        )
        return {
            'outcome': 'unknown',
            'answer': answer,
            'publicHint': answer,
            'practiceId': practice.get('id'),
        }

    # No matched practice: fall back to personal observation / interest, else ignorance.
    known = observed or interest
    if known:
        answer = (
            f"{name} répond d’après ce qu’iel sait : {known[:280]}"
            if french else f"{name} answers from what they know: {known[:280]}"
        )
        return {'outcome': 'answered', 'answer': answer, 'publicHint': answer, 'knownFact': known[:320]}
    if occupation:
        answer = (
            f"{name} ne peut rien affirmer hors de son travail de {occupation}."
            if french else f"{name} cannot affirm anything outside their work as {occupation}."
        )
        return {'outcome': 'unknown', 'answer': answer, 'publicHint': answer}
    answer = (
        f"{name} ne peut rien affirmer de précis sur ce point."
        if french else f"{name} cannot affirm anything precise on that point."
    )
    return {'outcome': 'unknown', 'answer': answer, 'publicHint': answer}


def _can_implement_practice(person: dict[str, Any] | None, shift_text: str) -> bool:
    """Who can put a collective practice change into effect (theme-agnostic)."""
    if not isinstance(person, dict):
        return False
    occupation = str(person.get('occupation') or '').casefold()
    interest = str(person.get('personalInterest') or '').casefold()
    # Anyone already individualized at the place with a local footing can attempt it;
    # lack of means becomes a refused / ineffective shift rather than a silent world edit.
    if occupation or interest or person.get('characterId') or person.get('id'):
        return True
    return False


def apply_player_population_act(
    state: dict[str, Any],
    *,
    text: str,
    actor_id: str = '',
    command_id: str = '',
) -> dict[str, Any] | None:
    """Route a player declaration through population continuity (engine-owned identities).

    Flow: declaration → recipient (per-speaker conversation) → arbitration decision →
    durable write → public text that must match the decision even if a provider errs.
    """
    # Lot38: causal geography crossing (material access) before social population acts.
    try:
        from branch_demo.causal_geography import (
            attempt_causal_crossing,
            causal_geography_document,
            _is_crossing_intent,
        )
        from branch_demo.world_campaign_layers import effective_world_document
        world_for_causal = effective_world_document(state)
        if (
            _is_crossing_intent(text)
            and isinstance(causal_geography_document(world_for_causal), dict)
            and (causal_geography_document(world_for_causal) or {}).get('ready')
        ):
            packet = attempt_causal_crossing(
                state, world_for_causal or {},
                text=text, actor_id=actor_id, command_id=command_id,
                seed=int(state.get('seed') or 0),
            )
            if packet.get('ok'):
                return packet
    except Exception:
        pass

    # Lot39: society event interrogation / unplanned initiative (simulated provider path).
    try:
        from branch_demo.causal_societies import (
            ask_inhabitant_about_event,
            causal_societies_document,
            record_unplanned_initiative,
        )
        from branch_demo.world_campaign_layers import effective_world_document
        world_for_soc = effective_world_document(state)
        soc = causal_societies_document(world_for_soc)
        if isinstance(soc, dict) and soc.get('ready'):
            low = str(text or '').casefold()
            # Ask a named member about the local event / passage incident.
            member_by_name = {}
            for com in soc.get('communities') or []:
                if not isinstance(com, dict):
                    continue
                for m in com.get('members') or []:
                    if isinstance(m, dict) and m.get('name'):
                        member_by_name[str(m['name']).casefold()] = str(m.get('id') or '')
            asked_id = ''
            for name, mid in member_by_name.items():
                if name and name in low and any(
                    tok in low for tok in ('demande', 'ask', 'interroge', 'questionne', 'parle', 'quoi', 'que s')
                ):
                    asked_id = mid
                    break
            if asked_id and any(
                tok in low for tok in (
                    'incident', 'événement', 'evenement', 'passage', 'gué', 'gué',
                    'assemblée', 'assemblee', 'contrat', 'tour', 'event',
                )
            ):
                packet = ask_inhabitant_about_event(
                    state, world_for_soc or {},
                    character_id=asked_id, text=text,
                    actor_id=actor_id, command_id=command_id,
                )
                if packet.get('ok'):
                    state['lastPopulationAct'] = packet
                    return packet
            initiative_tokens = (
                'proposer un tour', 'propose un tour',
                'convoquer l’assemblée', "convoquer l'assemblée",
                'convoquer l’assemblee', "convoquer l'assemblee",
                'convoque l’assemblée', "convoque l'assemblée",
                'proposer un nouveau contrat', 'propose un nouveau contrat',
                'exiger l’attestation', "exiger l'attestation",
                'exige l’attestation', "exige l'attestation",
                'propose a stewardship', 'call the passage assembly',
                'propose a new passage contract',
                'convoquer le conseil de maisonnée', 'convoque le conseil de maisonnée',
                'parrainer un passage', 'parraine un passage',
                'convene the household counsel', 'sponsor a kin passage',
            )
            # Also match affordance labels already on the sealed societies document.
            for com in soc.get('communities') or []:
                if not isinstance(com, dict):
                    continue
                for aff in com.get('actionAffordances') or []:
                    if not isinstance(aff, dict):
                        continue
                    label = str(aff.get('label') or '').casefold()
                    if label and label in low:
                        initiative_tokens = initiative_tokens + (label,)
            if any(tok in low for tok in initiative_tokens):
                packet = record_unplanned_initiative(
                    state, world_for_soc or {},
                    text=text, actor_id=actor_id, command_id=command_id,
                    seed=int(state.get('seed') or 0),
                )
                if packet.get('ok'):
                    out = {
                        'ok': True,
                        'kind': 'society_initiative',
                        **packet,
                    }
                    state['lastPopulationAct'] = out
                    return out
    except Exception:
        pass

    kind = _detect_population_act_kind(text)
    if not kind:
        return None
    act_key = population_act_key(actor_id=actor_id, kind=kind, text=text, command_id=command_id)
    last_any = state.get('lastPopulationAct') if isinstance(state.get('lastPopulationAct'), dict) else {}
    if str(last_any.get('actKey') or '') == act_key:
        return deepcopy(last_any)

    from branch_demo.world_campaign_layers import (
        effective_world_document,
        ensure_campaign_continuity,
        attach_world_version_to_save_meta,
    )
    ensure_campaign_continuity(state, seed=int(state.get('seed') or 0))
    attach_world_version_to_save_meta(state)
    world_doc = effective_world_document(state)
    if not isinstance(world_doc, dict):
        return None
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    place_id = str(scene.get('locationId') or '')
    place_name = str(scene.get('location') or '')
    lang = str((state.get('config') or {}).get('language') or 'fr')
    french = str(lang).lower().startswith('fr')
    request_text = str(text or '')[:400]
    from branch_demo.site_life import resolve_site, person_available
    # Only an explicitly established actor position can enable a nested contact.
    speaker = next((p for rows in (state.get('actors') or {}).values() if isinstance(rows,list)
                    for p in rows if isinstance(p,dict) and p.get('id')==actor_id),{})
    own_site=resolve_site(world_doc,speaker.get('currentLocationId'),speaker.get('currentLocation'))
    scene_site=resolve_site(world_doc,place_id,place_name)
    if own_site:
        place_id=own_site
        place_name=next(p['name'] for p in world_doc['places'] if p['id']==own_site)
    elif scene_site:
        # A different player's scene is not evidence that the speaker is here.
        return None

    if kind == 'seek_contact':
        found = individualize_from_population(
            world_doc, state,
            place_id=place_id, place_name=place_name,
            hint=str(text or '')[:240],
            seed=int(state.get('seed') or 0) + int(state.get('turn') or 0),
        )
        if not found:
            return None
        outcome = str(found.get('outcome') or 'found')
        packet: dict[str, Any] = {
            'kind': 'seek_contact',
            'outcome': outcome,
            'writtenTo': 'campaignContinuity',
            'placeId': place_id or found.get('placeId'),
            'placeName': place_name or found.get('placeName'),
            'actorId': actor_id,
            'requestText': request_text,
            'actKey': act_key,
            'commandId': str(command_id or ''),
        }
        if outcome == 'absent':
            packet['introductionFacts'] = [
                'Le lieu reste désert ou inaccessible pour cette demande.'
                if french else 'The place stays empty or unreachable for this request.'
            ]
            packet['publicHint'] = packet['introductionFacts'][0]
        elif outcome == 'lead':
            packet.update({
                'characterId': found.get('characterId'),
                'characterName': found.get('characterName'),
                'occupation': found.get('occupation'),
                'notPresentHere': True,
                'introductionFacts': [
                    (
                        f"Personne d’adéquat ici ; une piste crédible pointe vers "
                        f"{found.get('characterName')} ({found.get('occupation')}) ailleurs."
                    ) if french else (
                        f"No suitable person here; a credible lead points to "
                        f"{found.get('characterName')} ({found.get('occupation')}) elsewhere."
                    )
                ],
            })
            packet['publicHint'] = packet['introductionFacts'][0]
            _bind_conversation(
                state, actor_id=actor_id,
                character_id=str(found.get('characterId') or ''),
                character_name=str(found.get('characterName') or ''),
                occupation=str(found.get('occupation') or ''),
            )
        else:
            occupation = localize_occupation(str(found.get('occupation') or ''), language=lang)
            interest = str(found.get('personalInterest') or '')
            observed = str(found.get('observed') or '')
            stance = 'hesitate'
            stance_reason = interest or observed
            low_req = _normalize_act_text(text)
            if any(tok in (interest + ' ' + observed).casefold() for tok in low_req.split() if len(tok) > 4):
                stance = 'accept'
            elif 'secret' in observed.casefold() or 'refuse' in interest.casefold():
                stance = 'refuse'
            packet.update({
                'characterId': found.get('characterId'),
                'characterName': found.get('characterName'),
                'occupation': occupation,
                'presenceLink': found.get('presenceLink'),
                'observed': observed,
                'personalInterest': interest,
                'ties': list(found.get('ties') or [])[:4],
                'stanceTowardRequest': stance,
                'stanceReason': stance_reason[:240],
                'individualizedFromAggregate': bool(found.get('individualizedFromAggregate')),
                'introductionFacts': [
                    (
                        f"Vous trouvez {found.get('characterName')}, {occupation}. "
                        f"{observed[:160]} "
                        f"{'Iel pourrait aider' if stance == 'accept' else 'Iel hésite' if stance == 'hesitate' else 'Iel serait enclin·e à refuser'} "
                        f"parce que : {stance_reason[:140]}."
                    ) if french else (
                        f"You find {found.get('characterName')}, {occupation}. {observed[:160]}"
                    )
                ],
            })
            packet['publicHint'] = packet['introductionFacts'][0]
            from branch_demo.ordinary_npc import spawn_ordinary_npc
            spawn_ordinary_npc(
                state,
                name=str(found.get('characterName') or ''),
                role=occupation,
                function_in_scene=str(text or '')[:200],
                location=place_name,
                source='player_seek_contact',
            )
            _bind_conversation(
                state, actor_id=actor_id,
                character_id=str(found.get('characterId') or ''),
                character_name=str(found.get('characterName') or ''),
                occupation=occupation,
            )
        state['lastPopulationAct'] = packet
        return packet

    practices = ordinary_practices_from_state(state, world_doc)
    if own_site:
        from branch_demo.site_life import site_context
        context=site_context(world_doc,state,place_id=own_site,include_economy=False)
        practices=[p for p in practices if p.get('id') in context['practiceIds']]

    # On-site consult/exercise reads the current practice rule — interlocutor optional.
    if kind == 'consult_or_exercise':
        thread = _conversation_for_actor(state, actor_id)
        target_id = str(thread.get('characterId') or '')
        target_name = str(thread.get('characterName') or '')
        person_row = lookup_individualized(state, character_id=target_id) if target_id else None
        if not isinstance(person_row, dict):
            person_row = {
                'characterId': target_id or actor_id,
                'characterName': target_name or ('sur place' if french else 'on site'),
            }
        consulted = _consult_or_exercise_practice(
            state,
            person=person_row,
            request_text=request_text,
            practices=practices,
            actor_id=actor_id,
            french=french,
        )
        if target_id:
            record_population_interaction(
                state, character_id=target_id, kind='consult',
                text=str(consulted.get('answer') or '')[:400],
                shared_with='private',
                toward_actor_id=actor_id,
                act_key=act_key,
                recipients=[actor_id] if actor_id else [],
            )
            if consulted.get('practiceId') and consulted.get('registerOpen'):
                mark_practice_awareness(
                    state,
                    practice_id=str(consulted.get('practiceId') or ''),
                    character_id=target_id,
                )
        packet = {
            'kind': 'consult_or_exercise',
            'outcome': consulted.get('outcome'),
            'characterId': target_id or None,
            'characterName': target_name or None,
            'answer': consulted.get('answer'),
            'practiceId': consulted.get('practiceId'),
            'resourceSummary': consulted.get('resourceSummary'),
            'registerOpen': bool(consulted.get('registerOpen')),
            'slotAttributed': bool(consulted.get('slotAttributed')),
            'allocationIntact': True,
            'practiceShifted': False,
            'canNow': consulted.get('canNow'),
            'worldFact': consulted.get('worldFact'),
            'writtenTo': 'campaignContinuity.populationContinuity' if target_id else 'none',
            'actorId': actor_id,
            'requestText': request_text,
            'actKey': act_key,
            'commandId': str(command_id or ''),
            'publicHint': str(consulted.get('publicHint') or ''),
        }
        state['lastPopulationAct'] = packet
        return packet

    # Follow-ups use this speaker's conversation thread (multiplayer-safe).
    # An explicit named addressee in the declaration rebinds the thread.
    thread = _conversation_for_actor(state, actor_id)
    named = _resolve_named_addressee(request_text, world_doc, state)
    if named and named.get('characterId'):
        target_id = str(named.get('characterId') or '')
        target_name = str(named.get('characterName') or '')
        _bind_conversation(
            state, actor_id=actor_id,
            character_id=target_id,
            character_name=target_name,
            occupation=str(named.get('occupation') or ''),
        )
        thread = {
            'characterId': target_id,
            'characterName': target_name,
            'occupation': named.get('occupation'),
        }
    else:
        target_id = str(thread.get('characterId') or '')
        target_name = str(thread.get('characterName') or '')
    if not target_id:
        prior = lookup_individualized(state, character_name=target_name) if target_name else None
        if isinstance(prior, dict):
            target_id = str(prior.get('characterId') or '')
            target_name = str(prior.get('characterName') or target_name)
    if not target_id:
        return None
    if own_site and not person_available(world_doc,state,target_id,own_site):
        packet={'kind':kind,'outcome':'absent','actorId':actor_id,'actKey':act_key,
                'commandId':str(command_id or ''),'placeId':own_site,
                'publicHint':'Cet interlocuteur n’est pas établi ici.' if french else 'This contact is not established here.'}
        state['lastPopulationAct']=packet
        return packet
    person_row = lookup_individualized(state, character_id=target_id) or {
        'characterId': target_id,
        'characterName': target_name,
        'occupation': thread.get('occupation'),
        'personalInterest': '',
        'observed': '',
    }

    # Enrich person_row with practiceRoles from world sheet or campaign continuity.
    if not person_row.get('practiceRoles'):
        region = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
        for inhab in list(region.get('inhabitants') or []):
            if isinstance(inhab, dict) and str(inhab.get('id') or '') == target_id:
                person_row = {
                    **person_row,
                    'practiceRoles': list(inhab.get('practiceRoles') or []),
                    'observed': person_row.get('observed') or inhab.get('observed') or '',
                    'personalInterest': person_row.get('personalInterest') or inhab.get('personalInterest') or '',
                    'householdId': person_row.get('householdId') or inhab.get('householdId') or '',
                    'ties': person_row.get('ties') or list(inhab.get('ties') or []),
                }
                break
    if not person_row.get('practiceRoles'):
        prior_roles = list((lookup_individualized(state, character_id=target_id) or {}).get('practiceRoles') or [])
        if prior_roles:
            person_row = {**person_row, 'practiceRoles': prior_roles}

    if kind == 'ask_info':
        answered = _answer_from_knowledge(
            person_row, request_text, french=french, practices=practices,
        )
        record_population_interaction(
            state, character_id=target_id, kind='answer',
            text=str(answered.get('answer') or '')[:400],
            shared_with='private',
            toward_actor_id=actor_id,
            act_key=act_key,
            recipients=[actor_id] if actor_id else [],
        )
        # Current answers update awareness; outdated ones stay sincere and unupdated.
        if answered.get('practiceId') and not answered.get('outdated'):
            mark_practice_awareness(
                state,
                practice_id=str(answered.get('practiceId') or ''),
                character_id=target_id,
            )
        packet = {
            'kind': 'ask_info',
            'outcome': answered.get('outcome'),
            'characterId': target_id,
            'characterName': target_name,
            'answer': answered.get('answer'),
            'knownFact': answered.get('knownFact'),
            'redirectTo': answered.get('redirectTo'),
            'practiceId': answered.get('practiceId'),
            'knowledgeSource': answered.get('knowledgeSource'),
            'knowledgeCurrency': answered.get('knowledgeCurrency'),
            'outdated': bool(answered.get('outdated')),
            'practiceShifted': False,
            'writtenTo': 'campaignContinuity.populationContinuity',
            'actorId': actor_id,
            'requestText': request_text,
            'actKey': act_key,
            'commandId': str(command_id or ''),
            'publicHint': str(answered.get('publicHint') or ''),
        }
        state['lastPopulationAct'] = packet
        return packet

    if kind == 'request_commitment':
        decision = _recipient_commitment_decision(
            person_row, request_text, practices=practices,
        )
        verdict = str(decision.get('decision') or 'refuse')
        reason = str(decision.get('reason') or '')[:240]
        capacity = decision.get('capacity') if isinstance(decision.get('capacity'), dict) else {}
        if verdict == 'accept':
            row = record_population_interaction(
                state, character_id=target_id, kind='promise',
                text=request_text, shared_with='private',
                committed_by=target_id, toward_actor_id=actor_id,
                commitment=request_text, act_key=act_key,
                recipients=[actor_id] if actor_id else [],
            )
            public = (
                f"{target_name} accepte et s’engage en privé envers vous. "
                f"Iel veut le faire, peut le promettre et a les moyens de le réaliser. "
                f"La promesse n’est pas encore exécutée."
                if french else
                f"{target_name} accepts and commits privately toward you. "
                f"They want it, can promise it, and have the means. Not yet executed."
            )
            packet = {
                'kind': 'request_commitment',
                'outcome': 'accepted',
                'decision': 'accept',
                'characterId': target_id,
                'characterName': target_name,
                'promise': (row.get('promises') or [])[-1] if row.get('promises') else None,
                'executed': False,
                'committedBy': target_id,
                'towardActorId': actor_id,
                'stanceReason': reason,
                'capacity': capacity,
                'writtenTo': 'campaignContinuity.populationContinuity',
                'actorId': actor_id,
                'requestText': request_text,
                'actKey': act_key,
                'commandId': str(command_id or ''),
                'publicHint': public,
            }
        elif verdict == 'condition':
            condition = str(decision.get('condition') or '')
            row = record_population_interaction(
                state, character_id=target_id, kind='condition',
                text=f"{request_text} — {condition}"[:400],
                shared_with='private',
                committed_by=target_id, toward_actor_id=actor_id,
                commitment=f"{request_text} ({condition})"[:400],
                act_key=act_key,
                recipients=[actor_id] if actor_id else [],
            )
            public = (
                f"{target_name} peut promettre sous condition : {condition}. "
                f"Ce n’est pas encore réalisé."
                if french else
                f"{target_name} can promise under condition: {condition}. "
                f"Not yet realized."
            )
            packet = {
                'kind': 'request_commitment',
                'outcome': 'conditioned',
                'decision': 'condition',
                'characterId': target_id,
                'characterName': target_name,
                'promise': (row.get('promises') or [])[-1] if row.get('promises') else None,
                'executed': False,
                'condition': condition,
                'committedBy': target_id,
                'towardActorId': actor_id,
                'stanceReason': reason,
                'capacity': capacity,
                'writtenTo': 'campaignContinuity.populationContinuity',
                'actorId': actor_id,
                'requestText': request_text,
                'actKey': act_key,
                'commandId': str(command_id or ''),
                'publicHint': public,
            }
        elif verdict == 'initiative':
            offer = str(decision.get('initiativeOffer') or '')
            record_population_interaction(
                state, character_id=target_id, kind='info',
                text=f"initiative: {offer}"[:400],
                shared_with='private',
                toward_actor_id=actor_id, act_key=act_key,
                recipients=[actor_id] if actor_id else [],
            )
            public = (
                f"{target_name} n’a pas l’autorité de décider seul·e, mais propose : {offer}. "
                f"Aucun changement de pratique n’est encore tenu pour accompli."
                if french else
                f"{target_name} lacks sole authority, but offers: {offer}. "
                f"No practice change is treated as done yet."
            )
            packet = {
                'kind': 'request_commitment',
                'outcome': 'initiative',
                'decision': 'initiative',
                'characterId': target_id,
                'characterName': target_name,
                'initiativeOffer': offer,
                'initiatives': list(decision.get('initiatives') or []),
                'executed': False,
                'promiseRecorded': False,
                'stanceReason': reason,
                'capacity': capacity,
                'writtenTo': 'campaignContinuity.populationContinuity',
                'actorId': actor_id,
                'requestText': request_text,
                'actKey': act_key,
                'commandId': str(command_id or ''),
                'publicHint': public,
            }
        else:
            row = record_population_interaction(
                state, character_id=target_id, kind='refusal',
                text=request_text, shared_with='private',
                toward_actor_id=actor_id, act_key=act_key,
                recipients=[actor_id] if actor_id else [],
            )
            public = (
                f"{target_name} refuse l’engagement demandé."
                if french else f"{target_name} refuses the requested commitment."
            )
            packet = {
                'kind': 'request_commitment',
                'outcome': 'refused',
                'decision': 'refuse',
                'characterId': target_id,
                'characterName': target_name,
                'refusal': (row.get('refusals') or [])[-1] if row.get('refusals') else None,
                'executed': False,
                'stanceReason': reason,
                'capacity': capacity,
                'writtenTo': 'campaignContinuity.populationContinuity',
                'actorId': actor_id,
                'requestText': request_text,
                'actKey': act_key,
                'commandId': str(command_id or ''),
                'publicHint': public,
            }
        if packet.get('decision') == 'accept':
            packet['legacyKind'] = 'promise'
        state['lastPopulationAct'] = packet
        return packet

    if kind == 'refusal_or_abstention':
        # Speaker refuses / abstains — the NPC is not thereby engaged.
        row = record_population_interaction(
            state, character_id=target_id, kind='refusal',
            text=request_text, shared_with='private',
            committed_by=actor_id, toward_actor_id=target_id,
            act_key=act_key,
            recipients=[actor_id] if actor_id else [],
        )
        public = (
            f"Vous n’obtenez aucun engagement de {target_name}. Aucune promesse n’est enregistrée."
            if french else
            f"You obtain no commitment from {target_name}. No promise is recorded."
        )
        packet = {
            'kind': 'refusal_or_abstention',
            'outcome': 'no_commitment',
            'decision': 'abstain',
            'characterId': target_id,
            'characterName': target_name,
            'refusal': (row.get('refusals') or [])[-1] if row.get('refusals') else None,
            'promiseRecorded': False,
            'writtenTo': 'campaignContinuity.populationContinuity',
            'actorId': actor_id,
            'requestText': request_text,
            'actKey': act_key,
            'commandId': str(command_id or ''),
            'publicHint': public,
        }
        state['lastPopulationAct'] = packet
        return packet

    if kind == 'practice_shift':
        practice = _match_practice(request_text, practices)
        capacity = _change_capacity(person_row, practice, request_text) if practice else {
            'canRealize': _can_implement_practice(person_row, request_text),
            'authority': 'can_decide' if _can_implement_practice(person_row, request_text) else 'initiative_only',
            'initiatives': ['accompany', 'gather_neighbours', 'negotiate_relative'],
            'means': '',
        }
        if not capacity.get('canRealize'):
            if capacity.get('authority') == 'initiative_only':
                offer = ', '.join({
                    'accompany': 'accompagner le PJ',
                    'gather_neighbours': 'réunir d’autres habitants',
                    'negotiate_relative': 'négocier avec un proche',
                }.get(i, i) for i in (capacity.get('initiatives') or [])[:3])
                public = (
                    f"{target_name} sait peut-être, mais ne peut pas décider. "
                    f"Iel propose : {offer}. Aucun changement collectif n’est encore en vigueur."
                    if french else
                    f"{target_name} may know, but cannot decide. They offer: {offer}. "
                    f"No collective change is in force yet."
                )
                packet = {
                    'kind': 'practice_shift',
                    'outcome': 'initiative_only',
                    'decision': 'initiative',
                    'characterId': target_id,
                    'characterName': target_name,
                    'capacity': capacity,
                    'initiativeOffer': offer,
                    'writtenTo': 'none',
                    'actorId': actor_id,
                    'requestText': request_text,
                    'causingAct': request_text,
                    'actKey': act_key,
                    'commandId': str(command_id or ''),
                    'publicHint': public,
                }
            else:
                public = (
                    f"{target_name} n’a pas les moyens de changer cette pratique collective"
                    f"{(' sans ' + str(capacity.get('needsAgreementName'))) if capacity.get('needsAgreementName') else ''}."
                    if french else
                    f"{target_name} lacks the means to change that collective practice."
                )
                packet = {
                    'kind': 'practice_shift',
                    'outcome': 'not_implemented',
                    'characterId': target_id,
                    'characterName': target_name,
                    'capacity': capacity,
                    'writtenTo': 'none',
                    'actorId': actor_id,
                    'requestText': request_text,
                    'causingAct': request_text,
                    'actKey': act_key,
                    'commandId': str(command_id or ''),
                    'publicHint': public,
                }
            state['lastPopulationAct'] = packet
            return packet

        difference = _concrete_practice_difference(request_text, practice=practice, language=lang)
        practice_id = str((practice or {}).get('id') or '')
        resource = str(
            (practice or {}).get('resourceSummary')
            or _resource_summary(str((practice or {}).get('whatMatters') or (practice or {}).get('modality') or ''), french=french)
            or ''
        )
        # Reform already in force with a new command: keep the existing revision.
        if practice and _register_is_open(practice) and (
            'liste ouverte' in _normalize_act_text(request_text)
            or 'open the list' in _normalize_act_text(request_text)
            or 'open the roster' in _normalize_act_text(request_text)
        ):
            prior_state = None
            from branch_demo.world_campaign_layers import campaign_continuity_document
            overlays = (campaign_continuity_document(state) or {}).get('populationOverlays') or {}
            states = overlays.get('practiceStates') if isinstance(overlays.get('practiceStates'), dict) else {}
            prior_state = states.get(practice_id) if isinstance(states.get(practice_id), dict) else None
            current = record_campaign_practice_current_state(
                state,
                practice_id=practice_id,
                previous_modality=str((prior_state or {}).get('previousModality') or (practice or {}).get('initialModality') or ''),
                modality=str((prior_state or {}).get('modality') or (practice or {}).get('modality') or ''),
                public_effect=str((prior_state or {}).get('publicEffect') or difference),
                changed_by=target_id,
                implementer_id=target_id,
                effect_kind='register_open',
                resource_summary=resource,
                access_mode='public_register',
                bump_revision=False,
            )
            public = (
                f"Cette réforme est déjà en vigueur (révision {current.get('revision')}). "
                f"{current.get('publicEffect') or difference}"
                if french else
                f"That reform is already in force (revision {current.get('revision')}). "
                f"{current.get('publicEffect') or difference}"
            )
            packet = {
                'kind': 'practice_shift',
                'outcome': 'already_in_force',
                'decision': 'realize',
                'characterId': target_id,
                'characterName': target_name,
                'practiceId': practice_id,
                'implementerId': target_id,
                'implementerName': target_name,
                'concreteDifference': current.get('publicEffect') or difference,
                'previousModality': current.get('previousModality'),
                'currentModality': current.get('modality'),
                'practiceState': current,
                'revisionPreserved': True,
                'capacity': capacity,
                'resourceSummary': resource,
                'writtenTo': 'campaignContinuity.populationOverlays.practiceStates',
                'causingAct': request_text,
                'actorId': actor_id,
                'requestText': request_text,
                'actKey': act_key,
                'commandId': str(command_id or ''),
                'publicHint': public,
            }
            state['lastPopulationAct'] = packet
            return packet

        previous_modality = str((practice or {}).get('initialModality') or (practice or {}).get('modality') or '')
        # Prefer baseline modality when recording the first change.
        if (practice or {}).get('currentState') == 'changed' and (practice or {}).get('initialModality'):
            previous_modality = str(practice.get('initialModality') or previous_modality)
        new_modality = (
            f"{previous_modality} — désormais : {difference}"
            if previous_modality else difference
        )
        shift = apply_practice_shift_from_individual(
            world_doc, state,
            character_id=target_id,
            shift_text=request_text,
            implementer_id=target_id,
            concrete_difference=difference,
        )
        if not practice_id:
            practice_id = str((shift or {}).get('id') or '')
        current = record_campaign_practice_current_state(
            state,
            practice_id=practice_id,
            previous_modality=previous_modality,
            modality=new_modality[:320],
            public_effect=difference,
            changed_by=target_id,
            implementer_id=target_id,
            effect_kind='register_open' if 'consultable' in difference.casefold() else 'practice_change',
            resource_summary=resource,
            access_mode='public_register' if 'consultable' in difference.casefold() else 'mediated',
        )
        packet = {
            'kind': 'practice_shift',
            'outcome': 'practice_changed',
            'decision': 'realize',
            'characterId': target_id,
            'characterName': target_name,
            'shift': shift,
            'practiceId': practice_id,
            'implementerId': target_id,
            'implementerName': target_name,
            'concreteDifference': difference,
            'previousModality': previous_modality,
            'currentModality': new_modality[:320],
            'practiceState': current,
            'capacity': capacity,
            'resourceSummary': resource,
            'writtenTo': 'campaignContinuity.populationOverlays.practiceShifts|practiceStates',
            'causingAct': request_text,
            'actorId': actor_id,
            'requestText': request_text,
            'actKey': act_key,
            'commandId': str(command_id or ''),
            'publicHint': (
                f"{difference} "
                f"Des proches peuvent en subir l’effet sans connaître l’échange privé."
                if french else
                f"{difference} Others may feel the effect without knowing the private exchange."
            ),
        }
        state['lastPopulationAct'] = packet
        return packet
    return None


# Back-compat alias used by older call sites / tests.
def _legacy_promise_kind(kind: str) -> str:
    return 'promise' if kind == 'request_commitment' else kind
