"""Observable separation: reusable world · campaign continuity · scenario prep.

Three operations, three write targets (Lot31 architecture):

1. Create a world → ``worldPrep.reusableWorld`` (+ ``worldVersionId``).
   Geography, history to a reference date, institutions, population footing,
   identified inhabitants and initial relations, pre-game tensions/secrets.
   Two tables selecting the same version must see the same starting facts.

2. Create a campaign (or autonomous single-scenario save) → ``campaignContinuity``.
   PCs, start date, game choices, long-term stakes, cross-scenario continuity.
   Individualized inhabitants, promises, disappearances, power shifts land here.
   Saves keep ``sourceWorldVersionId``. The next scenario reads the world *as it
   became for this campaign* via ``effective_world_document``.

3. Prepare a scenario → ``worldPrep.acceptedScenario`` only.
   Stakes, secondary intrigues, role distribution, clues, possible evolutions.
   References established people/places. Prepare / regenerate / abandon never
   fire scenario events into campaign continuity; only play does.

Autonomous path: mode ``autonomous_scenario`` — same continuity store, no
campaign-studio product required; the session save is the campaign surface.
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


LAYERS_VERSION = 'world_campaign_scenario_layers_v1'
REUSABLE_WORLD_VERSION = 'reusable_world_v1'
CAMPAIGN_CONTINUITY_VERSION = 'campaign_continuity_v1'


def _utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _canonical(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _canonical(value[k]) for k in sorted(value) if k not in {
            'updatedAt', 'acceptedAt', 'createdAt', 'sealedAt', 'preparedAt',
            'lastTouchedAt', 'revision',
        }}
    if isinstance(value, list):
        return [_canonical(v) for v in value]
    return value


def _hierarchy_fingerprint_slice(world_doc: dict[str, Any] | None) -> dict[str, Any] | None:
    try:
        from branch_demo.world_hierarchy import hierarchy_fingerprint_slice
    except Exception:
        return None
    return hierarchy_fingerprint_slice(world_doc)


def _causal_geography_fingerprint_slice(world_doc: dict[str, Any] | None) -> dict[str, Any] | None:
    try:
        from branch_demo.causal_geography import causal_geography_document
    except Exception:
        return None
    geo = causal_geography_document(world_doc)
    if not geo or not geo.get('ready'):
        return None
    return {
        'version': geo.get('version'),
        'pairKey': geo.get('pairKey'),
        'mechanism': geo.get('mechanism'),
        'constraints': [
            {
                'id': c.get('id'), 'key': c.get('key'), 'value': c.get('value'),
                'provenance': c.get('provenance'), 'validationStatus': c.get('validationStatus'),
            }
            for c in (geo.get('constraints') or []) if isinstance(c, dict)
        ],
        'infrastructures': [
            {
                'id': i.get('id'), 'kind': i.get('kind'),
                'existence': i.get('existence'),
                'fromPlaceId': i.get('fromPlaceId'), 'toPlaceId': i.get('toPlaceId'),
                'warrantedByBarrier': i.get('warrantedByBarrier'),
            }
            for i in (geo.get('infrastructures') or []) if isinstance(i, dict)
        ],
        'infrastructureNeeds': [
            {'id': n.get('id'), 'kind': n.get('kind'), 'mechanism': n.get('mechanism')}
            for n in (geo.get('infrastructureNeeds') or []) if isinstance(n, dict)
        ],
        'accessRules': [
            {
                'id': a.get('id'), 'practicable': a.get('practicable'), 'reason': a.get('reason'),
                'fromPlaceId': a.get('fromPlaceId'), 'toPlaceId': a.get('toPlaceId'),
            }
            for a in (geo.get('accessRules') or []) if isinstance(a, dict)
        ],
        'activities': [
            {
                'id': a.get('id'), 'kind': a.get('kind'), 'enabled': a.get('enabled'),
                'requiresAccessId': a.get('requiresAccessId'),
            }
            for a in (geo.get('activities') or []) if isinstance(a, dict)
        ],
        'edges': [
            {'id': e.get('id'), 'kind': e.get('kind'), 'from': e.get('from'), 'to': e.get('to')}
            for e in (geo.get('edges') or []) if isinstance(e, dict)
        ],
    }


def _causal_societies_fingerprint_slice(world_doc: dict[str, Any] | None) -> dict[str, Any] | None:
    try:
        from branch_demo.causal_societies import causal_societies_document
    except Exception:
        return None
    soc = causal_societies_document(world_doc)
    if not soc or not soc.get('ready'):
        return None
    return {
        'version': soc.get('version'),
        'sharedEnvironmentId': (soc.get('sharedEnvironment') or {}).get('id'),
        'resourceId': (soc.get('sharedEnvironment') or {}).get('resourceId'),
        'communities': [
            {
                'id': c.get('id'),
                'organizationRegime': c.get('organizationRegime'),
                'livelihoodMode': c.get('livelihoodMode'),
                'placeId': c.get('placeId'),
                'institutionForm': (c.get('institution') or {}).get('form'),
                'allocationRule': (c.get('practice') or {}).get('allocationRule'),
                'responsibilityKind': (c.get('responsibility') or {}).get('kind'),
            }
            for c in (soc.get('communities') or []) if isinstance(c, dict)
        ],
        'relations': [
            {
                'id': r.get('id'), 'kind': r.get('kind'), 'layer': r.get('layer'),
                'from': r.get('from'), 'to': r.get('to'),
                'validFrom': r.get('validFrom'), 'validTo': r.get('validTo'),
            }
            for r in (soc.get('relations') or []) if isinstance(r, dict)
        ],
    }


def world_content_fingerprint(world_doc: dict[str, Any] | None) -> str:
    """Stable identity of reusable starting facts (ignores timestamps)."""
    if not isinstance(world_doc, dict):
        return ''
    slice_ = {
        'worldId': world_doc.get('worldId'),
        'title': world_doc.get('title'),
        'constraints': world_doc.get('constraints'),
        'places': [
            {
                'id': p.get('id'), 'name': p.get('name'), 'summary': p.get('summary'),
                'tags': p.get('tags'), 'resources': p.get('resources'),
                'physicalEnvironment': p.get('physicalEnvironment'),
                'environment': p.get('environment'),
                # Author route duration/access/use distinguish versions of the same seed.
                'routes': [
                    {
                        'toPlaceId': r.get('toPlaceId') or r.get('to'),
                        'distance': r.get('distance'),
                        'accessCondition': r.get('accessCondition'),
                        'ordinaryUse': r.get('ordinaryUse'),
                        'authorProvided': r.get('authorProvided'),
                    }
                    for r in (p.get('routes') or []) if isinstance(r, dict)
                ],
            }
            for p in (world_doc.get('places') or []) if isinstance(p, dict)
        ],
        'institutions': [
            {'id': i.get('id'), 'name': i.get('name'), 'role': i.get('role'), 'summary': i.get('summary')}
            for i in (world_doc.get('institutions') or []) if isinstance(i, dict)
        ],
        'characters': [
            {
                'id': c.get('id'), 'name': c.get('name'), 'role': c.get('role'),
                'placeId': c.get('placeId'), 'summary': c.get('summary'),
                'secrets': c.get('secrets'), 'knownInfo': c.get('knownInfo'),
            }
            for c in (world_doc.get('characters') or []) if isinstance(c, dict)
        ],
        'categories': world_doc.get('categories'),
        'inhabitedRegion': {
            'ready': (world_doc.get('inhabitedRegion') or {}).get('ready'),
            'aggregate': (world_doc.get('inhabitedRegion') or {}).get('aggregate'),
            'places': [
                {
                    'id': p.get('id'),
                    'populationMagnitude': p.get('populationMagnitude'),
                    'presencePattern': p.get('presencePattern'),
                    'writtenCount': p.get('writtenCount'),
                    'inhabitantIds': p.get('inhabitantIds'),
                    'mjBriefing': p.get('mjBriefing'),
                    'ordinaryPracticeIds': p.get('ordinaryPracticeIds'),
                }
                for p in ((world_doc.get('inhabitedRegion') or {}).get('places') or [])
                if isinstance(p, dict)
            ],
            'inhabitants': [
                {
                    'id': p.get('id'), 'name': p.get('name'), 'placeId': p.get('placeId'),
                    'occupation': p.get('occupation'), 'ties': p.get('ties'),
                    'observed': p.get('observed'), 'personalInterest': p.get('personalInterest'),
                    'practiceRoles': p.get('practiceRoles'),
                }
                for p in ((world_doc.get('inhabitedRegion') or {}).get('inhabitants') or [])
                if isinstance(p, dict)
            ],
            'ordinaryPractices': [
                {
                    'id': p.get('id'), 'key': p.get('key'), 'label': p.get('label'),
                    'placeId': p.get('placeId'), 'authorityRegime': p.get('authorityRegime'),
                    'modality': p.get('modality'),
                    'knownBy': p.get('knownBy'), 'canModify': p.get('canModify'),
                    'whatChanged': p.get('whatChanged'),
                }
                for p in ((world_doc.get('inhabitedRegion') or {}).get('ordinaryPractices') or [])
                if isinstance(p, dict)
            ],
            'milieu': (world_doc.get('inhabitedRegion') or {}).get('milieu'),
        } if isinstance(world_doc.get('inhabitedRegion'), dict) else None,
        'presentState': world_doc.get('presentState'),
        # Author / accepted milieu gates participate in the sealed fingerprint.
        'milieuFacts': {
            key: (world_doc.get('milieuFacts') or {}).get(key)
            for key in (
                'physicalEnvironment', 'requiresResourceController', 'socialOrganisation',
                'settlementReason', 'livelihood', 'exchange', 'resourceControl', 'pastEvent',
                'source', 'authorProvided', 'fieldProvenance',
            )
            if isinstance(world_doc.get('milieuFacts'), dict)
            and key in (world_doc.get('milieuFacts') or {})
        } if isinstance(world_doc.get('milieuFacts'), dict) else None,
        'playableRegion': {
            'link': {
                'id': ((world_doc.get('playableRegion') or {}).get('link') or {}).get('id'),
                'ordinaryUse': ((world_doc.get('playableRegion') or {}).get('link') or {}).get('ordinaryUse'),
                'travel': ((world_doc.get('playableRegion') or {}).get('link') or {}).get('travel'),
                'travelProvenance': ((world_doc.get('playableRegion') or {}).get('link') or {}).get('travelProvenance'),
                'travelSource': ((world_doc.get('playableRegion') or {}).get('link') or {}).get('travelSource'),
            },
            'localPractice': (world_doc.get('playableRegion') or {}).get('localPractice'),
        } if isinstance(world_doc.get('playableRegion'), dict) else None,
        # Lot37: hierarchical spatial structure participates in the sealed fingerprint.
        'worldHierarchy': _hierarchy_fingerprint_slice(world_doc),
        # Lot38: causal geography baseline (not campaign consequences).
        'causalGeography': _causal_geography_fingerprint_slice(world_doc),
        # Lot39: societies / local institutions baseline (events stay in campaign overlay).
        'causalSocieties': _causal_societies_fingerprint_slice(world_doc),
    }
    # Add WF fields only when present, preserving legacy fingerprint inputs.
    wf = {}
    for key in ('generationParams', 'causalGeographyNetwork', 'settlementFoundations', 'localEcology', 'economicModel', 'historicalMode', 'historicalDossier', 'historicalDossierDigest', 'historicalAuthority', 'geographicDepth', 'regionalNetwork'):
        if key in world_doc:
            wf[key] = world_doc[key]
    geo = world_doc.get('causalGeography') or {}
    soc = world_doc.get('causalSocieties') or {}
    if 'baselineHistoricalEvents' in geo:
        wf['geographyHistory'] = geo['baselineHistoricalEvents']
    if 'historicalEvents' in soc:
        wf['societyHistory'] = soc['historicalEvents']
    if soc.get('memberProfilesAttached'):
        wf['societyMembers'] = [
            {'communityId': c.get('id'), 'members': c.get('members')}
            for c in soc.get('communities') or [] if isinstance(c, dict)
        ]
    physical = []
    for place in world_doc.get('places') or []:
        if not isinstance(place, dict):
            continue
        row = {k: place[k] for k in ('waterLevel', 'hydrology', 'riverAccess',
                'pressureStatus', 'pressureDifferential', 'crossingInfrastructure') if k in place}
        if row:
            physical.append({'id': place.get('id'), **row})
    if physical:
        wf['physicalFacts'] = physical
    if wf:
        slice_['worldForgeFacts'] = wf
    raw = json.dumps(_canonical(slice_), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def world_version_id(world_doc: dict[str, Any] | None) -> str:
    fp = world_content_fingerprint(world_doc)
    wid = str((world_doc or {}).get('worldId') or 'world')
    return f'{wid}@{fp[:16]}' if fp else wid


def seal_reusable_world(state: dict[str, Any], world_doc: dict[str, Any]) -> dict[str, Any]:
    """Operation 1 write: freeze the reusable world baseline. Does not open a campaign."""
    from branch_demo.world_prep_contract import ensure_world_prep_store
    from branch_demo.historical_dossier import requested, historical_readiness
    if requested(world_doc):
        ready = historical_readiness(world_doc, extent=world_doc.get('extent') or 'medium')
        if not ready['ready']:
            raise ValueError('; '.join(ready['missing']))
    store = ensure_world_prep_store(state)
    sealed = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    # Strip play-only mutations if any leaked into the doc before seal.
    region = sealed.get('inhabitedRegion') if isinstance(sealed.get('inhabitedRegion'), dict) else {}
    if region:
        region = deepcopy(region)
        region['practiceShifts'] = []
        region['offscreenAffairs'] = []
        # Drop play-time individualized aggregate sheets from the reusable baseline.
        inhabitants = [
            p for p in (region.get('inhabitants') or [])
            if isinstance(p, dict) and not p.get('individualizedFromAggregate')
        ]
        region['inhabitants'] = inhabitants
        for place in region.get('places') or []:
            if not isinstance(place, dict):
                continue
            ids = {str(p.get('id')) for p in inhabitants if isinstance(p, dict)}
            local_ids = [i for i in (place.get('inhabitantIds') or []) if str(i) in ids]
            place['inhabitantIds'] = local_ids
            place['writtenCount'] = len(local_ids)
        sealed['inhabitedRegion'] = region
    version = world_version_id(sealed)
    store['reusableWorld'] = sealed
    store['worldVersionId'] = version
    store['worldContentFingerprint'] = world_content_fingerprint(sealed)
    store['reusableWorldMeta'] = {
        'version': REUSABLE_WORLD_VERSION,
        'layersVersion': LAYERS_VERSION,
        'worldVersionId': version,
        'sealedAt': _utc(),
        'writes': 'create_world',
        'reads': 'campaign_open|scenario_prepare|autonomous_bootstrap',
    }
    # acceptedWorld remains the session working pointer for legacy readers;
    # it must stay equal to the reusable baseline (play overlays live in campaign).
    store['acceptedWorld'] = deepcopy(sealed)
    # Mark present_state accepted so later materialize/ticks resume the seal
    # instead of silently rebuilding from pack content.
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else None
    if isinstance(plan, dict):
        steps = plan.setdefault('steps', {})
        present = steps.get('present_state') if isinstance(steps.get('present_state'), dict) else {}
        if not present.get('accepted'):
            steps['present_state'] = {
                **present,
                'status': 'accepted',
                'accepted': True,
                'updatedAt': _utc(),
                'artifact': {
                    'worldId': sealed.get('worldId'),
                    'worldDocument': sealed,
                    'sealed': True,
                },
            }
            plan['steps'] = steps
            store['plan'] = plan
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    return {
        'operation': 'create_world',
        'writes': 'worldPrep.reusableWorld',
        'worldVersionId': version,
        'fingerprint': store['worldContentFingerprint'],
        'worldId': sealed.get('worldId'),
    }


def reusable_world_document(state: dict[str, Any] | None) -> dict[str, Any] | None:
    """Read the sealed reusable world (starting facts). Never includes campaign overlays."""
    if not isinstance(state, dict):
        return None
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    doc = store.get('reusableWorld')
    if isinstance(doc, dict):
        return deepcopy(doc)
    # Legacy sessions: fall back to acceptedWorld once, without campaign overlays.
    doc = store.get('acceptedWorld')
    return deepcopy(doc) if isinstance(doc, dict) else None


def ensure_campaign_continuity(
    state: dict[str, Any],
    *,
    mode: str = 'campaign',
    campaign_name: str = '',
    seed: int = 0,
) -> dict[str, Any]:
    """Operation 2 write surface: open or resume campaign continuity for this table/save."""
    existing = state.get('campaignContinuity') if isinstance(state.get('campaignContinuity'), dict) else None
    world = reusable_world_document(state)
    version = ''
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    version = str(store.get('worldVersionId') or '') or (world_version_id(world) if world else '')
    if existing and str(existing.get('version') or '') == CAMPAIGN_CONTINUITY_VERSION:
        if version and not existing.get('sourceWorldVersionId'):
            existing['sourceWorldVersionId'] = version
        if world and not existing.get('sourceWorldId'):
            existing['sourceWorldId'] = world.get('worldId')
        existing['lastTouchedAt'] = _utc()
        # Prefer the live session alias when present (forks / tests may rewrite it);
        # otherwise restore from the durable campaign copy.
        live_pop = state.get('populationContinuity') if isinstance(state.get('populationContinuity'), dict) else None
        if live_pop is not None:
            existing['populationContinuity'] = live_pop
        elif isinstance(existing.get('populationContinuity'), dict):
            state['populationContinuity'] = existing['populationContinuity']
        state['campaignContinuity'] = existing
        return existing
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    pcs = [
        {'id': a.get('id'), 'name': a.get('name'), 'role': a.get('role')}
        for a in (actors.get('humans') or [])
        if isinstance(a, dict) and a.get('id')
    ]
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    continuity = {
        'version': CAMPAIGN_CONTINUITY_VERSION,
        'layersVersion': LAYERS_VERSION,
        'mode': 'autonomous_scenario' if mode == 'autonomous_scenario' else 'campaign',
        'campaignId': f"camp_{(campaign_name or config.get('campaignName') or 'table').strip().casefold().replace(' ', '-')[:40]}_{int(seed or state.get('seed') or 0) % 100000}",
        'campaignName': str(campaign_name or config.get('campaignName') or ''),
        'sourceWorldId': (world or {}).get('worldId'),
        'sourceWorldVersionId': version,
        'sourceWorldFingerprint': str(store.get('worldContentFingerprint') or world_content_fingerprint(world) or ''),
        'startDate': _utc(),
        'gameChoices': {
            'language': config.get('language'),
            'gmMode': config.get('gmMode'),
            'scenarioMode': config.get('scenarioMode'),
            'gameTypes': list((config.get('launchIntent') or {}).get('gameTypes') or [])
            if isinstance(config.get('launchIntent'), dict) else [],
        },
        'longTermStakes': [],
        'playerCharacters': pcs,
        'populationContinuity': state.get('populationContinuity')
        if isinstance(state.get('populationContinuity'), dict) else {'byCharacterId': {}, 'byPlaceId': {}},
        'populationOverlays': {
            'inhabitantsAdded': [],
            'practiceShifts': [],
            'offscreenAffairs': [],
            'disappearances': [],
            'powerChanges': [],
        },
        'scenarioHistory': [],
        'revision': 1,
        'createdAt': _utc(),
        'lastTouchedAt': _utc(),
        'writes': 'create_campaign|play_act',
        'reads': 'scenario_prepare|save_resume|next_scenario',
    }
    state['campaignContinuity'] = continuity
    state['populationContinuity'] = continuity['populationContinuity']
    return continuity


def campaign_continuity_document(state: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(state, dict):
        return None
    row = state.get('campaignContinuity')
    return deepcopy(row) if isinstance(row, dict) else None


def _apply_character_cast_overlays(
    doc: dict[str, Any],
    cast_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Upsert campaign/scenario cast rows onto world.characters (read model)."""
    if not cast_rows:
        return doc
    chars = {
        str(c.get('id')): deepcopy(c)
        for c in (doc.get('characters') or [])
        if isinstance(c, dict) and c.get('id')
    }
    for row in cast_rows:
        cid = str(row.get('id') or '')
        if not cid:
            continue
        prev = chars.get(cid)
        if prev is None:
            merged = deepcopy(row)
            merged['fromCampaignOverlay'] = True
            chars[cid] = merged
            continue
        merged = deepcopy(prev)
        for key in ('name', 'role', 'summary', 'placeId', 'occupation'):
            if row.get(key) and not merged.get(key):
                merged[key] = row.get(key)
            elif row.get(key) and key in {'summary', 'role', 'occupation'}:
                if key == 'summary' and row.get(key) and row.get(key) != merged.get(key):
                    merged[key] = row.get(key)
                elif key != 'summary':
                    merged[key] = row.get(key) or merged.get(key)
        for list_key in ('secrets', 'knownInfo', 'objectives'):
            combined = list(merged.get(list_key) or []) + list(row.get(list_key) or [])
            merged[list_key] = list(dict.fromkeys(str(x) for x in combined if str(x).strip()))
        merged['fromCampaignOverlay'] = True
        chars[cid] = merged
    doc['characters'] = list(chars.values())
    cats = doc.get('categories') if isinstance(doc.get('categories'), dict) else {}
    if isinstance(cats, dict):
        cats = dict(cats)
        cats['characters'] = {
            'summary': f'{len(chars)} characterized figures; campaign cast overlays applied.',
            'entries': [
                {'id': c['id'], 'label': c.get('name'), 'placeId': c.get('placeId')}
                for c in chars.values()
            ],
        }
        doc['categories'] = cats
    return doc


def _merge_campaign_overlays_into_world(
    world_doc: dict[str, Any],
    continuity: dict[str, Any],
) -> dict[str, Any]:
    """Build the world *as it became for this campaign* — read model, not a write."""
    doc = deepcopy(world_doc)
    overlays = continuity.get('populationOverlays') if isinstance(continuity.get('populationOverlays'), dict) else {}
    # Cast overlays apply even when inhabited region is not ready — readers must see NPCs.
    cast_rows = [c for c in (overlays.get('characters') or []) if isinstance(c, dict) and c.get('id')]
    if cast_rows:
        doc = _apply_character_cast_overlays(doc, cast_rows)
    region = doc.get('inhabitedRegion') if isinstance(doc.get('inhabitedRegion'), dict) else {}
    if not region.get('ready'):
        if cast_rows or overlays:
            doc['campaignOverlayMeta'] = {
                'sourceWorldVersionId': continuity.get('sourceWorldVersionId'),
                'campaignId': continuity.get('campaignId'),
                'campaignRevision': continuity.get('revision'),
                'mode': continuity.get('mode'),
                'readModel': 'reusable_world+campaign_overlays',
            }
        return doc
    added = [p for p in (overlays.get('inhabitantsAdded') or []) if isinstance(p, dict) and p.get('id')]
    if added:
        by_id = {
            str(p.get('id')): deepcopy(p)
            for p in (region.get('inhabitants') or [])
            if isinstance(p, dict) and p.get('id')
        }
        for person in added:
            by_id[str(person['id'])] = deepcopy(person)
        region['inhabitants'] = list(by_id.values())
        for place in region.get('places') or []:
            if not isinstance(place, dict):
                continue
            pid = str(place.get('id') or '')
            local = [p for p in region['inhabitants'] if str(p.get('placeId') or '') == pid]
            place['inhabitantIds'] = [p['id'] for p in local]
            place['writtenCount'] = len(local)
            # Magnitude never grows from individualization.
        chars = {
            str(c.get('id')): c
            for c in (doc.get('characters') or [])
            if isinstance(c, dict) and c.get('id')
        }
        for person in added:
            pid = str(person.get('id') or '')
            if pid in chars:
                continue
            chars[pid] = {
                'id': pid,
                'name': person.get('name'),
                'role': person.get('occupation') or 'habitant',
                'occupation': person.get('occupation'),
                'placeId': person.get('placeId'),
                'summary': person.get('summary') or '',
                'knownInfo': [person.get('observed')] if person.get('observed') else [],
                'secrets': [person.get('personalInterest')] if person.get('personalInterest') else [],
                'ties': list(person.get('ties') or [])[:4],
                'fromCampaignOverlay': True,
            }
        doc['characters'] = list(chars.values())
    shifts = list(overlays.get('practiceShifts') or [])
    if shifts:
        region['practiceShifts'] = deepcopy(shifts)
    affairs = list(overlays.get('offscreenAffairs') or [])
    if affairs:
        region['offscreenAffairs'] = deepcopy(affairs)
    doc['inhabitedRegion'] = region
    from branch_demo.material_economy import project_population
    project_population(doc, continuity)
    doc['campaignOverlayMeta'] = {
        'sourceWorldVersionId': continuity.get('sourceWorldVersionId'),
        'campaignId': continuity.get('campaignId'),
        'campaignRevision': continuity.get('revision'),
        'mode': continuity.get('mode'),
        'readModel': 'reusable_world+campaign_overlays',
    }
    return doc


def effective_world_document(state: dict[str, Any] | None) -> dict[str, Any] | None:
    """World as this campaign/autonomous save currently knows it (for play & next scenario)."""
    base = reusable_world_document(state)
    if not isinstance(base, dict):
        return None
    continuity = campaign_continuity_document(state)
    if not continuity:
        return base
    return _merge_campaign_overlays_into_world(base, continuity)


def record_campaign_inhabitant_overlay(
    state: dict[str, Any],
    person: dict[str, Any],
) -> dict[str, Any]:
    """Play write: individualized inhabitant → campaign overlays, not reusable world."""
    continuity = ensure_campaign_continuity(state)
    overlays = continuity.setdefault('populationOverlays', {})
    added = list(overlays.get('inhabitantsAdded') or [])
    pid = str(person.get('id') or '')
    added = [row for row in added if str((row or {}).get('id') or '') != pid]
    row = deepcopy(person)
    row['recordedBy'] = 'play_act'
    row['recordedAt'] = _utc()
    added.append(row)
    overlays['inhabitantsAdded'] = added
    continuity['populationOverlays'] = overlays
    continuity['revision'] = int(continuity.get('revision') or 1) + 1
    continuity['lastTouchedAt'] = _utc()
    state['campaignContinuity'] = continuity
    return row


def record_campaign_character_overlays(
    state: dict[str, Any],
    characters: list[dict[str, Any]],
    *,
    source: str = 'npc_and_cast',
) -> list[dict[str, Any]]:
    """Persist cast create/enrich onto campaign overlays (not the sealed reusable world).

    Scope: campaign/scenario content. World-construction cast that lands before seal
    is already part of the reusable baseline via materialize.
    """
    rows = [c for c in characters if isinstance(c, dict) and c.get('id')]
    if not rows:
        return []
    continuity = ensure_campaign_continuity(state)
    overlays = continuity.setdefault('populationOverlays', {})
    existing = {
        str(c.get('id')): deepcopy(c)
        for c in (overlays.get('characters') or [])
        if isinstance(c, dict) and c.get('id')
    }
    stamped: list[dict[str, Any]] = []
    for row in rows:
        cid = str(row.get('id') or '')
        payload = deepcopy(row)
        payload['recordedBy'] = source
        payload['recordedAt'] = _utc()
        prev = existing.get(cid)
        if prev is None:
            existing[cid] = payload
        else:
            merged = deepcopy(prev)
            for key in ('name', 'role', 'summary', 'placeId', 'occupation', 'source'):
                if payload.get(key):
                    merged[key] = payload.get(key)
            for list_key in ('secrets', 'knownInfo', 'objectives'):
                combined = list(merged.get(list_key) or []) + list(payload.get(list_key) or [])
                merged[list_key] = list(dict.fromkeys(str(x) for x in combined if str(x).strip()))
            merged['recordedBy'] = source
            merged['recordedAt'] = _utc()
            existing[cid] = merged
        stamped.append(existing[cid])
    overlays['characters'] = list(existing.values())
    continuity['populationOverlays'] = overlays
    continuity['revision'] = int(continuity.get('revision') or 1) + 1
    continuity['lastTouchedAt'] = _utc()
    state['campaignContinuity'] = continuity
    return stamped


def persist_npc_cast_enrichment(
    state: dict[str, Any],
    synced_world: dict[str, Any],
    *,
    source: str = 'npc_and_cast',
) -> dict[str, Any]:
    """Write cast deltas to the durable layer play actually reads.

    - Sealed reusable exists → campaign character overlays (isolation across campaigns).
    - No reusable yet → return synced world for the caller to seal as baseline.
    Syncs ``acceptedWorld`` to the effective read model so legacy pointers match opening.
    """
    from branch_demo.world_prep_contract import ensure_world_prep_store

    store = ensure_world_prep_store(state)
    reusable = store.get('reusableWorld') if isinstance(store.get('reusableWorld'), dict) else None
    synced_chars = [c for c in (synced_world.get('characters') or []) if isinstance(c, dict) and c.get('id')]
    if reusable is None:
        store['acceptedWorld'] = deepcopy(synced_world)
        store['updatedAt'] = _utc()
        state['worldPrep'] = store
        return {'scope': 'world_construction', 'characterCount': len(synced_chars), 'world': synced_world}

    baseline_ids = {
        str(c.get('id'))
        for c in (reusable.get('characters') or [])
        if isinstance(c, dict) and c.get('id')
    }
    baseline_by_id = {
        str(c.get('id')): c
        for c in (reusable.get('characters') or [])
        if isinstance(c, dict) and c.get('id')
    }
    deltas: list[dict[str, Any]] = []
    for row in synced_chars:
        cid = str(row.get('id') or '')
        if cid not in baseline_ids:
            deltas.append(deepcopy(row))
            continue
        prev = baseline_by_id.get(cid) or {}
        changed = False
        for list_key in ('secrets', 'knownInfo', 'objectives'):
            prev_set = {str(x) for x in (prev.get(list_key) or []) if str(x).strip()}
            new_items = [str(x) for x in (row.get(list_key) or []) if str(x).strip() and str(x) not in prev_set]
            if new_items:
                changed = True
        if row.get('summary') and row.get('summary') != prev.get('summary'):
            changed = True
        if row.get('role') and row.get('role') != prev.get('role'):
            changed = True
        if changed:
            deltas.append(deepcopy(row))
    ensure_campaign_continuity(state)
    record_campaign_character_overlays(state, deltas, source=source)
    effective = effective_world_document(state) or synced_world
    store = ensure_world_prep_store(state)
    store['acceptedWorld'] = deepcopy(effective)
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    return {
        'scope': 'campaign',
        'overlayCount': len(deltas),
        'characterCount': len((effective.get('characters') or [])),
        'world': effective,
    }


def record_campaign_practice_shift(
    state: dict[str, Any],
    shift: dict[str, Any],
) -> dict[str, Any]:
    continuity = ensure_campaign_continuity(state)
    overlays = continuity.setdefault('populationOverlays', {})
    shifts = list(overlays.get('practiceShifts') or [])
    row = deepcopy(shift)
    row['recordedBy'] = 'play_act'
    row['recordedAt'] = _utc()
    shifts.append(row)
    overlays['practiceShifts'] = shifts
    continuity['populationOverlays'] = overlays
    continuity['revision'] = int(continuity.get('revision') or 1) + 1
    continuity['lastTouchedAt'] = _utc()
    state['campaignContinuity'] = continuity
    return row


def record_campaign_offscreen_affairs(
    state: dict[str, Any],
    events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if not events:
        return []
    continuity = ensure_campaign_continuity(state)
    overlays = continuity.setdefault('populationOverlays', {})
    affairs = list(overlays.get('offscreenAffairs') or [])
    stamped = []
    for event in events:
        row = deepcopy(event)
        row['recordedBy'] = 'play_act'
        row['recordedAt'] = _utc()
        stamped.append(row)
        affairs.append(row)
    overlays['offscreenAffairs'] = affairs
    continuity['populationOverlays'] = overlays
    continuity['revision'] = int(continuity.get('revision') or 1) + 1
    continuity['lastTouchedAt'] = _utc()
    state['campaignContinuity'] = continuity
    return stamped


def sync_population_continuity_into_campaign(state: dict[str, Any]) -> None:
    """Keep campaignContinuity.populationContinuity as the durable home for promises/refusals."""
    continuity = ensure_campaign_continuity(state)
    pop = state.get('populationContinuity') if isinstance(state.get('populationContinuity'), dict) else {}
    continuity['populationContinuity'] = pop
    continuity['lastTouchedAt'] = _utc()
    state['campaignContinuity'] = continuity


def bind_scenario_to_layers(
    state: dict[str, Any],
    scenario_doc: dict[str, Any],
    *,
    prepared: bool = True,
) -> dict[str, Any]:
    """Operation 3 write: scenario prep only. Never fires events into campaign continuity."""
    from branch_demo.world_prep_contract import ensure_world_prep_store
    store = ensure_world_prep_store(state)
    continuity = campaign_continuity_document(state) or ensure_campaign_continuity(state)
    doc = deepcopy(scenario_doc) if isinstance(scenario_doc, dict) else {}
    doc['sourceWorldVersionId'] = continuity.get('sourceWorldVersionId') or store.get('worldVersionId')
    doc['sourceWorldId'] = continuity.get('sourceWorldId') or (store.get('reusableWorld') or {}).get('worldId')
    doc['campaignId'] = continuity.get('campaignId')
    doc['campaignRevisionAtPrep'] = continuity.get('revision')
    doc['layersVersion'] = LAYERS_VERSION
    doc['prepDoesNotFireEvents'] = True
    if prepared:
        store['acceptedScenario'] = doc
        store['updatedAt'] = _utc()
        state['worldPrep'] = store
        history = list(continuity.get('scenarioHistory') or [])
        history.append({
            'scenarioId': doc.get('scenarioId'),
            'title': doc.get('title'),
            'preparedAt': _utc(),
            'campaignRevision': continuity.get('revision'),
            'status': 'prepared',
            'eventsFired': False,
        })
        continuity['scenarioHistory'] = history
        continuity['lastTouchedAt'] = _utc()
        state['campaignContinuity'] = continuity
    return {
        'operation': 'prepare_scenario',
        'writes': 'worldPrep.acceptedScenario',
        'doesNotWrite': 'campaignContinuity.populationOverlays|reusableWorld',
        'scenarioId': doc.get('scenarioId'),
        'sourceWorldVersionId': doc.get('sourceWorldVersionId'),
        'campaignId': doc.get('campaignId'),
    }


def open_next_campaign_scenario(
    state: dict[str, Any],
    *,
    seed: int = 0,
    title: str = '',
) -> dict[str, Any]:
    """Table path: abandon current scenario prep and open the next from campaign state.

    Reuses the sealed world + campaign overlays (effective world). Does not fire
    abandoned scenario events. Suitable for A → A2 without hand-editing saves.
    """
    # A rejected successor must not destroy the currently playable scenario.
    candidate = deepcopy(state)
    result = _prepare_next_campaign_scenario(candidate, seed=seed, title=title)
    state.clear()
    state.update(candidate)
    return result


def _prepare_next_campaign_scenario(state: dict[str, Any], *, seed: int, title: str) -> dict[str, Any]:
    from branch_demo.world_prep_contract import (
        build_scenario_document,
        enrich_scenario_from_provider_plan,
        materialize_scenario_artifact_for_session,
        scenario_readiness,
        accepted_world_document,
    )
    continuity = ensure_campaign_continuity(state)
    history = list(continuity.get('scenarioHistory') or [])
    previous = ((state.get('worldPrep') or {}).get('acceptedScenario') or {})
    previous_ids = {str(row.get('scenarioId')) for row in history if isinstance(row, dict) and row.get('scenarioId')}
    if previous.get('scenarioId'):
        previous_ids.add(str(previous['scenarioId']))
    from branch_demo.open_situations import current_situation, local_successor
    prior_situation = current_situation(state)
    abandoned = abandon_scenario_prep(state)
    world = effective_world_document(state) or accepted_world_document(state) or reusable_world_document(state)
    if not isinstance(world, dict):
        raise ValueError('no reusable world available for next scenario')
    # Keep the world seed immutable, but allocate a fresh scenario seed per
    # successful successor. Explicit seeds remain reproducible.
    ordinal = max(len([row for row in history if isinstance(row, dict) and row.get('status') == 'prepared']),
                  int(continuity.get('nextScenarioOrdinal') or 0), 1)
    use_seed = int(seed or (int(state.get('seed') or 0) + 17 + ordinal))
    if prior_situation.get('status') in {'structured_proposal','local_current_world'}:
        prepared = state.setdefault('preparedScenario', {})
        continuity = state['campaignContinuity']
        continuity.setdefault('scenarioSituationArchive', []).append({
            'scenarioId': previous.get('scenarioId'), 'situation': prior_situation,
            'providerPlan': deepcopy(prepared.get('providerScenarioPlan') or {})})
        fresh = local_successor(state, world)
        if len(fresh['handles']) < 2:
            raise ValueError('next scenario lacks current local affordances')
        for key in ('providerScenarioPlan','providerNpcCast','fronts','narrativeBeats','leadWeb','hiddenTruth',
                    'hiddenArchitecture','activeFront','activeBeat','beatSeedKit','revelationLadder','contingencyRoutes',
                    'entryFrames','scenarioGenerationPlan','providerSummary','providerOpeningPressure','openingSceneFrame'):
            prepared.pop(key,None)
        prepared['openSituation'] = fresh
        prepared['providerScenarioPlan'] = {'openSituation':fresh,'summary':fresh['premise'],
                                            'regionPlaceRefs':list(dict.fromkeys(h['placeId'] for h in fresh['handles'])),
                                            'title':str(title or 'Scénario suivant'),
                                            'source':'local_current_world_not_provider'}
        from branch_demo.prepared_objectives import invalidate
        invalidate(state)
        state.setdefault('scene', {})['objective'] = fresh['premise']
        state['scene']['danger'] = ''
        # Clear obsolete opening prose without removing world memory or actor
        # records. This is a new local proposal, not a new provider execution.
        state['openingSceneFrame'] = {'title':str(title or 'Scénario suivant'),
                                      'text':fresh['premise'], 'location':state['scene'].get('location'),
                                      'objective':fresh['premise']}
        prepared['openingSceneFrame'] = deepcopy(state['openingSceneFrame'])
        prepared['visibleHook'] = fresh['premise']
        prepared['opening'] = fresh['premise']
        prepared['onboardingFrame'] = deepcopy(state['openingSceneFrame'])
        state.setdefault('promptDossier', {})['preparedScenarioSummary'] = fresh['premise']
        from branch_demo.narrative_focus import refresh_accepted_scenario_prompts
        refresh_accepted_scenario_prompts(state, prepared['providerScenarioPlan'], successor=True)
    result = materialize_scenario_artifact_for_session(state, seed=use_seed, title_override=title)
    if not result.get('scenarioReady'):
        if prior_situation.get('status') in {'structured_proposal','local_current_world'}:
            raise ValueError('next open situation not ready')
        pc_ids = [
            str(a.get('id')) for a in (state.get('actors') or {}).get('humans') or []
            if isinstance(a, dict) and a.get('id')
        ]
        scenario = build_scenario_document(
            world_doc=world,
            campaign_pack={
                'title': str(title or 'Scénario suivant')[:120],
                'game': {},
                'preview': {'visibleHook': 'Reprise de campagne'},
                'record': {},
            },
            seed=use_seed,
            player_character_ids=pc_ids,
        )
        scenario = enrich_scenario_from_provider_plan(
            scenario, world, None,
            player_rows=list((state.get('actors') or {}).get('humans') or []),
            npc_cast=None,
        )
        scenario.setdefault('causalSituation', {
            'summary': 'La campagne reprend sur l’état courant du monde pour cette table.',
            'source': 'campaign_next_scenario',
            'centralPlaceId': (scenario.get('regionPlaceIds') or [None])[0],
        })
        bind_scenario_to_layers(state, scenario)
        ready = scenario_readiness(scenario, world)
        if not ready.get('ready'):
            raise ValueError(f"next scenario not ready: {ready.get('missing')}")
        result = {'scenarioReady': True, 'scenarioId': scenario.get('scenarioId')}
    accepted = ((state.get('worldPrep') or {}).get('acceptedScenario') or {})
    scenario_id = str(accepted.get('scenarioId') or '')
    if not scenario_id or scenario_id in previous_ids:
        raise ValueError('next scenario requires a new accepted scenario identity')
    continuity = state['campaignContinuity']
    continuity['nextScenarioOrdinal'] = ordinal + 1
    continuity['lastTouchedAt'] = _utc()
    # Persist the actual accepted identity, including on the primary path.
    result['scenarioId'] = scenario_id
    # Clear async opening gates so the table can resume play.
    prep = state.setdefault('asyncPreparation', {})
    if isinstance(prep, dict):
        for _task_id, row in list((prep.get('tasks') or {}).items()):
            if isinstance(row, dict):
                row.update({'status': 'done', 'progress': 1.0, 'blocking': False, 'blocksOpening': False})
        prep.update({'blockingCount': 0, 'status': 'done', 'enabled': True})
    scene = state.setdefault('scene', {})
    if isinstance(scene, dict):
        scene['status'] = 'active'
        scene.setdefault('flowMode', 'free')
    return {
        'operation': 'open_next_campaign_scenario',
        'abandoned': abandoned,
        'scenarioReady': bool(result.get('scenarioReady')),
        'scenarioId': result.get('scenarioId'),
        'scenarioSeed': use_seed,
        'scenarioOrdinal': ordinal,
        'sourceWorldVersionId': (campaign_continuity_document(state) or {}).get('sourceWorldVersionId'),
        'reads': 'effective_world_document=reusableWorld+campaignOverlays',
        'writes': 'worldPrep.acceptedScenario|campaignContinuity.scenarioHistory',
        'eventsFired': False,
    }


def abandon_scenario_prep(state: dict[str, Any]) -> dict[str, Any]:
    """Clear prepared scenario without applying any of its possible evolutions."""
    from branch_demo.world_prep_contract import ensure_world_prep_store
    store = ensure_world_prep_store(state)
    previous = store.get('acceptedScenario') if isinstance(store.get('acceptedScenario'), dict) else {}
    store['acceptedScenario'] = None
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else {}
    steps = plan.get('steps') if isinstance(plan.get('steps'), dict) else {}
    for step_id in ('local_scenario', 'verify_publish'):
        row = steps.get(step_id) if isinstance(steps.get(step_id), dict) else None
        if row:
            row.update({'status': 'pending', 'accepted': False, 'artifact': None, 'updatedAt': _utc()})
    store['plan'] = plan
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    continuity = campaign_continuity_document(state)
    if continuity and previous.get('scenarioId'):
        history = list(continuity.get('scenarioHistory') or [])
        history.append({
            'scenarioId': previous.get('scenarioId'),
            'title': previous.get('title'),
            'abandonedAt': _utc(),
            'status': 'abandoned',
            'eventsFired': False,
        })
        continuity['scenarioHistory'] = history
        state['campaignContinuity'] = continuity
    return {
        'operation': 'abandon_scenario',
        'writes': 'worldPrep.acceptedScenario=null',
        'eventsFired': False,
        'reusableWorldUnchanged': True,
        'campaignOverlaysUnchanged': True,
    }


def attach_world_version_to_save_meta(state: dict[str, Any]) -> dict[str, Any]:
    """Ensure saves keep the world version they started from."""
    continuity = ensure_campaign_continuity(state)
    meta = state.setdefault('meta', {})
    if not isinstance(meta, dict):
        meta = {}
        state['meta'] = meta
    meta['sourceWorldVersionId'] = continuity.get('sourceWorldVersionId')
    meta['sourceWorldId'] = continuity.get('sourceWorldId')
    meta['sourceWorldFingerprint'] = continuity.get('sourceWorldFingerprint')
    meta['campaignId'] = continuity.get('campaignId')
    meta['campaignMode'] = continuity.get('mode')
    meta['layersVersion'] = LAYERS_VERSION
    return {
        'sourceWorldVersionId': meta.get('sourceWorldVersionId'),
        'campaignId': meta.get('campaignId'),
        'mode': meta.get('campaignMode'),
    }


def circulation_map(state: dict[str, Any] | None) -> dict[str, Any]:
    """Receipt helper: which operation writes each fact class and where the next scenario re-reads it."""
    continuity = campaign_continuity_document(state) or {}
    store = (state or {}).get('worldPrep') if isinstance((state or {}).get('worldPrep'), dict) else {}
    return {
        'layersVersion': LAYERS_VERSION,
        'facts': [
            {
                'fact': 'geography_history_institutions_initial_population',
                'writtenBy': 'create_world',
                'writtenTo': 'worldPrep.reusableWorld',
                'rereadBy': 'prepare_scenario|open_campaign|autonomous_bootstrap',
                'rereadFrom': 'worldPrep.reusableWorld / worldVersionId',
            },
            {
                'fact': 'individualized_inhabitant_promise_refusal_practice_shift',
                'writtenBy': 'play_act (campaign continuity)',
                'writtenTo': 'campaignContinuity.populationContinuity|populationOverlays',
                'rereadBy': 'prepare_scenario (next) / effective_world_document',
                'rereadFrom': 'campaignContinuity → effective_world_document',
            },
            {
                'fact': 'scenario_stakes_intrigues_role_distribution_clues',
                'writtenBy': 'prepare_scenario',
                'writtenTo': 'worldPrep.acceptedScenario',
                'rereadBy': 'play opening / GM context',
                'rereadFrom': 'worldPrep.acceptedScenario',
                'note': 'prepare/regenerate/abandon never fires these as events',
            },
            {
                'fact': 'events_that_actually_happened',
                'writtenBy': 'play_act',
                'writtenTo': 'campaignContinuity (+ history)',
                'rereadBy': 'next_scenario of same campaign',
                'rereadFrom': 'campaignContinuity',
            },
        ],
        'current': {
            'worldVersionId': store.get('worldVersionId') or continuity.get('sourceWorldVersionId'),
            'reusableFingerprint': store.get('worldContentFingerprint') or continuity.get('sourceWorldFingerprint'),
            'campaignId': continuity.get('campaignId'),
            'campaignRevision': continuity.get('revision'),
            'campaignMode': continuity.get('mode'),
            'scenarioId': (store.get('acceptedScenario') or {}).get('scenarioId')
            if isinstance(store.get('acceptedScenario'), dict) else None,
        },
    }
