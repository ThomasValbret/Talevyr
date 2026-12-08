"""World / campaign / scenario preparation contract (Lot22 priority pass).

Separates durable reference objects from prompt-scoped context. Reuses
world_studio, campaign_studio, campaign_frame fingerprints, and generation_cost
checkpoints. Prompt or batch limits must never truncate stored content.
"""
from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from branch_demo.campaign_studio import generate_campaign_frame
from branch_demo.content import build_inline_pack
from branch_demo.world_studio import COMPLEXITY_BLUEPRINTS, GENRE_BLUEPRINTS, generate_world_frame

WORLD_PREP_CONTRACT_VERSION = 'world_prep_contract_v1'
ARTIFACT_PLAN_VERSION = 'world_prep_artifact_plan_v1'

REQUIRED_WORLD_CATEGORIES = (
    'geography',
    'history',
    'civilizations',
    'establishments',
    'technologies',
    'fauna_flora',
    'characters',
)

ARTIFACT_STEPS = (
    'choices_constraints',
    'physical_world',
    'history_societies',
    'establishments_characters',
    'present_state',
    'local_scenario',
    'verify_publish',
)

_SAFE = re.compile(r'[^a-z0-9_\-]+')


def _utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def stable_id(prefix: str, *parts: str, digest: str = '') -> str:
    """Stable entity id. Long names never collide: content hash survives truncation."""
    raw = '-'.join(str(p).strip().lower() for p in parts if str(p).strip())
    slug = _SAFE.sub('-', raw).strip('-') or 'anon'
    content_hash = hashlib.sha256(f'{raw}|{digest}'.encode()).hexdigest()[:10]
    short_slug = slug[:48]
    return f'{prefix}.{short_slug}.{content_hash}'


def empty_artifact_plan(*, extent: str = 'medium', genre: str = '') -> dict[str, Any]:
    """Plan shell. Missing genre stays unspecified — never silently fantasy."""
    resolved_genre = str(genre or '').strip() or 'unspecified'
    return {
        'version': ARTIFACT_PLAN_VERSION,
        'extent': str(extent or 'medium'),
        'genre': resolved_genre,
        'createdAt': _utc(),
        'updatedAt': _utc(),
        'steps': {
            step: {
                'id': step,
                'status': 'pending',
                'accepted': False,
                'fingerprint': '',
                'artifact': None,
                'missing': [],
                'updatedAt': '',
            }
            for step in ARTIFACT_STEPS
        },
    }


def artifact_fingerprint(artifact: dict[str, Any] | None) -> str:
    payload = artifact if isinstance(artifact, dict) else {}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def _accept_step(plan: dict[str, Any], step_id: str, artifact: dict[str, Any], *, missing: list[str] | None = None) -> None:
    steps = plan.setdefault('steps', {})
    row = steps.setdefault(step_id, {'id': step_id})
    gaps = [str(x) for x in (missing or []) if str(x).strip()]
    row.update({
        'status': 'incomplete' if gaps else 'accepted',
        'accepted': not gaps,
        'fingerprint': artifact_fingerprint(artifact),
        'artifact': deepcopy(artifact),
        'missing': gaps,
        'updatedAt': _utc(),
    })
    plan['updatedAt'] = _utc()


def world_readiness(world_doc: dict[str, Any], *, extent: str = 'medium') -> dict[str, Any]:
    """Criteria for declaring an initial world ready for the chosen extent."""
    from branch_demo.historical_dossier import requested, historical_readiness
    if requested(world_doc):
        return historical_readiness(world_doc, extent=extent)
    blueprint = COMPLEXITY_BLUEPRINTS.get(str(extent or 'medium')) or COMPLEXITY_BLUEPRINTS['medium']
    categories = world_doc.get('categories') if isinstance(world_doc.get('categories'), dict) else {}
    places = world_doc.get('places') if isinstance(world_doc.get('places'), list) else []
    characters = world_doc.get('characters') if isinstance(world_doc.get('characters'), list) else []
    institutions = world_doc.get('institutions') if isinstance(world_doc.get('institutions'), list) else []
    missing: list[str] = []
    if not str(world_doc.get('worldId') or '').strip():
        missing.append('worldId')
    for key in REQUIRED_WORLD_CATEGORIES:
        block = categories.get(key)
        if not isinstance(block, dict) or not (block.get('entries') or block.get('summary')):
            missing.append(f'category:{key}')
    if len(places) < int(blueprint.get('regions') or 2):
        missing.append('places_below_extent')
    if len(characters) < max(2, int(blueprint.get('factions') or 2)):
        missing.append('characters_below_extent')
    if len(institutions) < 1:
        missing.append('institutions')
    # Stable cross-refs: every character/institution placeRef must resolve when set.
    place_ids = {str(p.get('id') or '') for p in places if isinstance(p, dict)}
    seen_ids: set[str] = set()
    for row in places + characters + institutions:
        if not isinstance(row, dict):
            continue
        eid = str(row.get('id') or '').strip()
        if not eid:
            missing.append('entity_missing_id')
            continue
        if eid in seen_ids:
            missing.append(f'duplicate_id:{eid}')
        seen_ids.add(eid)
    for row in characters + institutions:
        if not isinstance(row, dict):
            continue
        ref = str(row.get('placeId') or '')
        if ref and ref not in place_ids:
            missing.append(f'broken_place_ref:{ref}')
    if world_doc.get('geographicDepth'):
        from branch_demo.geographic_depth import validate_depth
        missing.extend(validate_depth(world_doc))
    if world_doc.get('regionalNetwork'):
        from branch_demo.regional_network import validate_regional_network
        missing.extend(validate_regional_network(world_doc))
    # Structural vs creative: empty-looking filler summaries are structural failures.
    for key in ('geography', 'history', 'civilizations'):
        block = categories.get(key) if isinstance(categories.get(key), dict) else {}
        summary = str(block.get('summary') or '').strip()
        entries = block.get('entries') or []
        if summary and len(summary) < 12 and not entries:
            missing.append(f'category_thin:{key}')
    return {
        'ready': not missing,
        'extent': extent,
        'missing': sorted(set(missing)),
        'counts': {
            'places': len(places),
            'characters': len(characters),
            'institutions': len(institutions),
            'categories': len([k for k in REQUIRED_WORLD_CATEGORIES if categories.get(k)]),
        },
        'validationKind': 'structural',
    }


def scenario_readiness(scenario_doc: dict[str, Any], world_doc: dict[str, Any]) -> dict[str, Any]:
    """Scenario must reference world entities, not redefine them."""
    missing: list[str] = []
    if not str(scenario_doc.get('scenarioId') or '').strip():
        missing.append('scenarioId')
    if not str(scenario_doc.get('worldId') or '').strip():
        missing.append('worldId')
    elif str(scenario_doc.get('worldId')) != str(world_doc.get('worldId') or ''):
        missing.append('worldId_mismatch')
    world_place_ids = {str(p.get('id') or '') for p in (world_doc.get('places') or []) if isinstance(p, dict)}
    world_char_ids = {str(c.get('id') or '') for c in (world_doc.get('characters') or []) if isinstance(c, dict)}
    region_ids = [str(x) for x in (scenario_doc.get('regionPlaceIds') or []) if str(x).strip()]
    cast_ids = [str(x) for x in (scenario_doc.get('castCharacterIds') or []) if str(x).strip()]
    if not region_ids:
        missing.append('regionPlaceIds')
    for pid in region_ids:
        if pid not in world_place_ids:
            missing.append(f'unknown_place:{pid}')
    if not cast_ids:
        missing.append('castCharacterIds')
    for cid in cast_ids:
        if cid not in world_char_ids:
            missing.append(f'unknown_character:{cid}')
    stakes = scenario_doc.get('personalStakes') if isinstance(scenario_doc.get('personalStakes'), list) else []
    approaches = scenario_doc.get('openApproaches') if isinstance(scenario_doc.get('openApproaches'), list) else []
    if len(stakes) < 1:
        missing.append('personalStakes')
    else:
        # Personal stakes must point at real PCs (or attached cast) when bindings exist.
        pc_ids = {str(x) for x in (scenario_doc.get('playerCharacterIds') or []) if str(x).strip()}
        attach_ids = {str(x) for x in (scenario_doc.get('attachmentCharacterIds') or []) if str(x).strip()}
        allowed = pc_ids | attach_ids | set(cast_ids) | world_char_ids
        for stake in stakes:
            if not isinstance(stake, dict):
                missing.append('stake_shape')
                continue
            ref = str(stake.get('actorRef') or stake.get('playerCharacterId') or '').strip()
            if not ref:
                missing.append('stake_missing_actor_ref')
            elif allowed and ref not in allowed:
                missing.append(f'stake_unknown_actor:{ref}')
    if len(approaches) < 2:
        missing.append('openApproaches')
    else:
        structured = [a for a in approaches if isinstance(a, dict)]
        if len(structured) < 2:
            missing.append('approaches_not_structured')
        else:
            consequence_keys: list[str] = []
            for approach in structured:
                if not str(approach.get('id') or '').strip():
                    missing.append('approach_missing_id')
                kind = str(approach.get('consequenceKind') or '').strip()
                text = str(approach.get('consequence') or approach.get('outcome') or '').strip()
                if _is_empty_consequence_token(text) or text == 'None':
                    missing.append('approach_none_consequence')
                elif kind and kind not in CONSEQUENCE_KINDS:
                    missing.append(f'approach_bad_consequence_kind:{kind}')
                elif not kind:
                    missing.append('approach_missing_consequence_kind')
                else:
                    consequence_keys.append(f'{kind}:{text.casefold()}')
            if consequence_keys and len(set(consequence_keys)) < 2:
                missing.append('approaches_not_distinct')
            if any(a.get('exhaustive') is True for a in structured):
                missing.append('approaches_marked_exhaustive')
    optional = scenario_doc.get('optionalThreads') if isinstance(scenario_doc.get('optionalThreads'), list) else []
    if optional and not any(isinstance(t, dict) and t.get('required') is False for t in optional):
        missing.append('optional_threads_unmarked')
    causal = scenario_doc.get('causalSituation') if isinstance(scenario_doc.get('causalSituation'), dict) else {}
    if not str(causal.get('summary') or '').strip():
        missing.append('causalSituation')
    # Central intrigue place must sit inside accessible scenario geography.
    geo = scenario_doc.get('geographyResolution') if isinstance(scenario_doc.get('geographyResolution'), dict) else {}
    if geo.get('ambiguous'):
        missing.append('ambiguous_place_refs')
    if geo.get('unresolved'):
        missing.append('unresolved_place_refs')
    central_ids = [str(x) for x in (geo.get('centralPlaceIds') or []) if str(x).strip()]
    if not central_ids:
        central_token = str(
            causal.get('centralPlaceId')
            or causal.get('placeId')
            or scenario_doc.get('centralPlaceId')
            or ''
        ).strip()
        if central_token:
            central_ids = [central_token]
    for pid in central_ids:
        if pid not in world_place_ids:
            missing.append(f'central_place_unknown:{pid}')
        elif region_ids and pid not in set(region_ids):
            missing.append(f'central_place_outside_region:{pid}')
    playable = scenario_doc.get('playablePlaces') if isinstance(scenario_doc.get('playablePlaces'), list) else []
    if region_ids and len(playable) < 1:
        missing.append('playablePlaces')
    else:
        playable_ids = {str(p.get('placeId') or '') for p in playable if isinstance(p, dict)}
        for pid in region_ids:
            if pid not in playable_ids:
                missing.append(f'playable_missing_region:{pid}')
        for row in playable:
            if not isinstance(row, dict):
                missing.append('playable_shape')
                continue
            opps = row.get('opportunities')
            if not isinstance(opps, list) or not opps:
                missing.append('playable_opportunities_missing')
                continue
            for opp in opps:
                if not isinstance(opp, dict):
                    missing.append('playable_opportunity_not_structured')
                    break
                if not str(opp.get('id') or opp.get('approachId') or '').strip():
                    missing.append('playable_opportunity_missing_id')
                if _is_empty_consequence_token(opp.get('consequence')) or str(opp.get('consequence')) == 'None':
                    missing.append('playable_opportunity_none_consequence')
    developments = scenario_doc.get('possibleDevelopments') if isinstance(scenario_doc.get('possibleDevelopments'), list) else []
    if len(developments) < 1:
        missing.append('possibleDevelopments')
    else:
        for dev in developments:
            if not isinstance(dev, dict):
                missing.append('development_shape')
                continue
            act = str(dev.get('ifPlayersAct') or '').strip()
            ignore = str(dev.get('ifPlayersIgnore') or '').strip()
            if not act or not ignore:
                missing.append('development_missing_branch')
            elif act == ignore and not str(dev.get('invariantReason') or '').strip():
                missing.append('development_invariant_undocumented')
    if not isinstance(scenario_doc.get('ifIgnored'), dict) or not str((scenario_doc.get('ifIgnored') or {}).get('summary') or '').strip():
        missing.append('ifIgnored')
    return {
        'ready': not missing,
        'missing': sorted(set(missing)),
        'counts': {
            'regionPlaceIds': len(region_ids),
            'castCharacterIds': len(cast_ids),
            'stakes': len(stakes),
            'approaches': len(approaches),
            'optionalThreads': len(optional),
            'playablePlaces': len(playable),
            'developments': len(developments),
        },
        'validationKind': 'structural',
        'geographyResolution': {
            'ambiguous': list(geo.get('ambiguous') or []),
            'unresolved': list(geo.get('unresolved') or []),
            'centralPlaceIds': central_ids,
        },
    }


def select_call_context(
    *,
    world_doc: dict[str, Any],
    scenario_doc: dict[str, Any] | None = None,
    place_ids: list[str] | None = None,
    character_ids: list[str] | None = None,
    max_entities: int = 12,
) -> dict[str, Any]:
    """Prompt-scoped projection. Never mutates or truncates the stored documents."""
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict)]
    characters = [c for c in (world_doc.get('characters') or []) if isinstance(c, dict)]
    wanted_places = {str(x) for x in (place_ids or []) if str(x).strip()}
    wanted_chars = {str(x) for x in (character_ids or []) if str(x).strip()}
    if scenario_doc:
        wanted_places |= {str(x) for x in (scenario_doc.get('regionPlaceIds') or []) if str(x)}
        wanted_chars |= {str(x) for x in (scenario_doc.get('castCharacterIds') or []) if str(x)}
    selected_places = [p for p in places if not wanted_places or str(p.get('id')) in wanted_places]
    selected_chars = [c for c in characters if not wanted_chars or str(c.get('id')) in wanted_chars]
    # Projection may limit what is *sent* to a model; stored docs remain full.
    return {
        'version': WORLD_PREP_CONTRACT_VERSION,
        'kind': 'call_context',
        'worldId': str(world_doc.get('worldId') or ''),
        'scenarioId': str((scenario_doc or {}).get('scenarioId') or ''),
        'places': deepcopy(selected_places[: max(1, int(max_entities))]),
        'characters': deepcopy(selected_chars[: max(1, int(max_entities))]),
        'storedPlaceCount': len(places),
        'storedCharacterCount': len(characters),
        'truncatedForPromptOnly': len(selected_places) > max(1, int(max_entities)) or len(selected_chars) > max(1, int(max_entities)),
        'note': 'Prompt limits affect this projection only; world/scenario documents keep full populations.',
    }


def _genre_constraints(
    genre: str,
    magic_level: str,
    *,
    tech_level: str = '',
    era: str = '',
    tone: str = '',
    secrecy: str = '',
    extent: str = '',
) -> dict[str, Any]:
    blueprint = GENRE_BLUEPRINTS.get(genre) or {}
    forbidden = (blueprint.get('forbidden_templates') or {}).get(magic_level) or (blueprint.get('forbidden_templates') or {}).get('medium') or []
    return {
        'genre': genre,
        'era': str(era or ''),
        'techLevel': str(tech_level or ''),
        'magicLevel': str(magic_level or ''),
        'tone': str(tone or ''),
        'secrecy': str(secrecy or ''),
        'extent': str(extent or ''),
        'pillars': list(blueprint.get('world_pillar_templates') or [])[:6],
        'forbidden': list(forbidden)[:6],
        'tags': list(blueprint.get('tags') or []),
    }


def _resolve_entity_place_id(
    entity: dict[str, Any],
    places: list[dict[str, Any]],
    *,
    fallback_index: int = 0,
) -> tuple[str, str | None]:
    """Resolve an authored place reference; default only when the place is unknown.

    Returns ``(place_id, issue)`` where ``issue`` is set when an explicit author
    reference cannot be matched — the unresolved id is kept so readiness can
    surface ``broken_place_ref``.
    """
    place_by_id = {str(p.get('id') or ''): p for p in places if isinstance(p, dict) and p.get('id')}
    place_by_name = {
        str(p.get('name') or '').casefold(): p
        for p in places if isinstance(p, dict) and str(p.get('name') or '').strip()
    }
    explicit = str(
        entity.get('placeId')
        or entity.get('placeRef')
        or entity.get('locationId')
        or ''
    ).strip()
    if explicit:
        if explicit in place_by_id:
            return explicit, None
        by_name = place_by_name.get(explicit.casefold())
        if by_name:
            return str(by_name.get('id') or ''), None
        # Keep the authored token so structural validation can flag it.
        return explicit, 'unresolved_place_ref'
    if places:
        return str(places[fallback_index % len(places)].get('id') or ''), None
    return '', None


def build_world_document_from_frame(frame_result: dict[str, Any], *, extent: str, seed: int, genre: str = '') -> dict[str, Any]:
    """Normalize world_studio generate_world_frame output into a durable world doc."""
    record = frame_result.get('record') if isinstance(frame_result.get('record'), dict) else {}
    preview = frame_result.get('preview') if isinstance(frame_result.get('preview'), dict) else {}
    game = record.get('game') if isinstance(record.get('game'), dict) else {}
    from branch_demo.historical_dossier import requested, build_documented_world
    if requested(game):
        return build_documented_world(game.get('historicalDossier'), extent=extent,
                                      title=str(record.get('title') or ''),
                                      language=str((game.get('frame') or {}).get('language') or 'fr'))
    frame = game.get('frame') if isinstance(game.get('frame'), dict) else {}
    foundry = game.get('worldFoundry') if isinstance(game.get('worldFoundry'), dict) else {}
    title = str(record.get('title') or preview.get('title') or 'Untitled world')
    world_id = stable_id('world', title, digest=f'{seed:x}')
    resolved_genre = str(genre or frame.get('genre') or preview.get('genre') or 'unspecified')
    magic = str(frame.get('magicLevel') or 'unspecified')
    tech = str(frame.get('techLevel') or 'unspecified')
    era = str(frame.get('era') or '')
    tone = str(frame.get('tone') or '')
    secrecy = str(frame.get('secrecy') or '')

    places: list[dict[str, Any]] = []
    seen_place_names: set[str] = set()
    # Author-supplied places keep their identities when present.
    for idx, row in enumerate(list(game.get('places') or game.get('locations') or [])):
        if not isinstance(row, dict):
            continue
        name = str(row.get('name') or row.get('label') or f'Place {idx + 1}').strip()
        if not name:
            continue
        pid = str(row.get('id') or row.get('placeId') or '').strip() or stable_id('place', world_id, name, digest=f'{seed + idx:x}')
        place_row: dict[str, Any] = {
            'id': pid,
            'name': name,
            'kind': str(row.get('kind') or 'location'),
            'summary': str(row.get('summary') or row.get('description') or '')[:800],
            'landmark': str(row.get('landmark') or ''),
            'tags': list(row.get('tags') or [])[:6],
            'authorProvided': True,
        }
        # Author physical / social milieu fields must survive into the durable world doc.
        for key in (
            'physicalEnvironment', 'environment', 'habitat', 'activities', 'relations',
            'dependsOn', 'ordinaryUse', 'resources',
            'waterLevel', 'hydrology', 'riverAccess', 'pressureStatus',
            'pressureDifferential', 'crossingInfrastructure',
            'terrain', 'climate', 'elevationM', 'annualPrecipitationMm', 'meanTemperatureC',
        ):
            if key in row and row.get(key) not in (None, '', []):
                place_row[key] = deepcopy(row.get(key)) if isinstance(row.get(key), (dict, list)) else row.get(key)
        for key in ('economyInputs', 'demographyInputs'):
            if key in row:
                place_row[key] = deepcopy(row[key])
                place_row.setdefault('physicalFactProvenance', {})[key] = 'author'
        # Preserve authored routes field-by-field (duration / access / ordinaryUse + provenance flags).
        authored_routes: list[dict[str, Any]] = []
        for route in list(row.get('routes') or []):
            if not isinstance(route, dict):
                continue
            stamped = deepcopy(route)
            src = str(stamped.get('source') or '')
            if src not in {'provider_world_foundry', 'foundry', 'world_foundry'}:
                stamped.setdefault('authorProvided', True)
                if not src:
                    stamped['source'] = 'author'
            authored_routes.append(stamped)
        if authored_routes:
            place_row['routes'] = authored_routes
        if row.get('resources') and 'resources' not in place_row:
            place_row['resources'] = list(row.get('resources') or [])[:8]
        places.append(place_row)
        seen_place_names.add(name.casefold())
    for idx, row in enumerate(list(preview.get('regions') or [])):
        if not isinstance(row, dict):
            continue
        name = str(row.get('name') or f'Region {idx + 1}')
        if name.casefold() in seen_place_names:
            continue
        places.append({
            'id': stable_id('place', world_id, name, digest=f'{seed + idx:x}'),
            'name': name,
            'kind': 'region',
            'summary': str(row.get('function') or row.get('pressure') or '')[:800],
            'landmark': str(row.get('landmark') or ''),
            'tags': [str(row.get('pressure') or ''), str(row.get('function') or '')][:4],
        })
        seen_place_names.add(name.casefold())
    for idx, name in enumerate(list(game.get('startingLocations') or [])[:8]):
        label = str(name).strip()
        if not label or label.casefold() in seen_place_names:
            continue
        places.append({
            'id': stable_id('place', world_id, 'start', label, digest=f'{seed + 40 + idx:x}'),
            'name': label,
            'kind': 'location',
            'summary': 'Starting location from the world frame.',
            'tags': ['starting'],
            'parentRegionId': places[0]['id'] if places else '',
        })
        seen_place_names.add(label.casefold())

    institutions: list[dict[str, Any]] = []
    for idx, fac in enumerate(list(preview.get('factions') or [])):
        if not isinstance(fac, dict):
            continue
        name = str(fac.get('name') or f'Faction {idx + 1}')
        place_id, _issue = _resolve_entity_place_id(fac, places, fallback_index=idx)
        institutions.append({
            'id': str(fac.get('id') or stable_id('inst', world_id, name, digest=f'{seed + 80 + idx:x}')),
            'name': name,
            'kind': 'institution',
            'role': str(fac.get('role') or fac.get('kind') or 'institution'),
            'summary': ' · '.join(
                str(fac.get(k) or '') for k in ('agenda', 'method', 'signature', 'summary') if fac.get(k)
            )[:800],
            'placeId': place_id,
            'weakness': str(fac.get('weakness') or ''),
        })

    characters: list[dict[str, Any]] = []
    npc_rows = [dict(n) for n in (game.get('npcs') or []) if isinstance(n, dict)]
    archetypes = list((GENRE_BLUEPRINTS.get(resolved_genre) or {}).get('archetypes') or ['Witness', 'Guide', 'Rival', 'Keeper'])
    from branch_demo.world_naming import WorldNameLedger
    naming_raw = (
        (game.get('namingLedger') if isinstance(game.get('namingLedger'), dict) else None)
        or ((foundry.get('namingLedger') if isinstance(foundry, dict) else None))
        or {}
    )
    naming = WorldNameLedger.from_snapshot(naming_raw) if naming_raw else WorldNameLedger(
        seed=seed,
        language=str(frame.get('language') or 'fr'),
        genre=resolved_genre,
        era=era or 'medieval',
        tone=tone or 'heroic',
    )
    for place in places:
        if isinstance(place, dict) and place.get('id') and place.get('name'):
            naming.register_canon(str(place['id']), str(place['name']), kind='place', reason='world_document_place')
    for inst in institutions:
        if isinstance(inst, dict) and inst.get('id') and inst.get('name'):
            naming.register_canon(
                str(inst['id']),
                str(inst['name']),
                kind='institution',
                reason='world_document_institution',
            )
    for npc in npc_rows:
        if isinstance(npc, dict) and npc.get('name'):
            naming.register_canon(
                str(npc.get('id') or npc.get('name')),
                str(npc.get('name')),
                kind='person',
                reason='frame_or_pack_npc',
            )
    # Population may exceed legacy create_game_session [:8] truncations; selection stays lot-based.
    # Occupations localized; kinship only when a household is explicitly shared (not every 5th NPC).
    from branch_demo.inhabited_region import localize_occupation
    lang = str(frame.get('language') or 'fr')
    target_pop = max(12, int((COMPLEXITY_BLUEPRINTS.get(extent) or {}).get('factions') or 4) * 3)
    while len(npc_rows) < target_pop:
        i = len(npc_rows)
        role_raw = archetypes[i % len(archetypes)]
        role = localize_occupation(str(role_raw), language=lang)
        place = places[i % len(places)] if places else {}
        family_id = ''
        eid = stable_id('char', world_id, 'gen', role_raw, digest=f'{seed + 120 + i:x}')
        person_name = naming.name(
            eid, kind='person', role=str(role_raw), function=str(role_raw),
            family_id=family_id, related_place=str(place.get('name') or ''),
        )
        place_label = place.get('name') or ('la région préparée' if lang.startswith('fr') else 'the prepared region')
        npc_rows.append({
            'id': eid,
            'name': person_name,
            'role': role,
            'summary': (
                f'{person_name} vit près de {place_label} comme {role}.'
                if lang.startswith('fr')
                else f'{role_raw} tied to {place_label}.'
            ),
            'knownInfo': [
                f'Connaît un détail local sur {place_label}.'
                if lang.startswith('fr')
                else f'Knows a local detail about {place_label}.'
            ],
            'secrets': [
                f'Pression privée liée à {place.get("landmark") or place_label}.'
                if lang.startswith('fr')
                else f'Private pressure linked to {place.get("landmark") or place_label}.'
            ],
            'familyId': family_id,
            'placeId': str(place.get('id') or ''),
        })
    unresolved_place_refs: list[str] = []
    for idx, npc in enumerate(npc_rows):
        name = str(npc.get('name') or f'Character {idx + 1}')
        place_id, place_issue = _resolve_entity_place_id(npc, places, fallback_index=idx)
        if place_issue:
            unresolved_place_refs.append(f'{npc.get("id") or name}:{place_id}')
        cid = str(npc.get('id') or stable_id('char', world_id, name, digest=f'{seed + 120 + idx:x}'))
        characters.append({
            'id': cid,
            'name': name,
            'role': str(npc.get('role') or 'witness'),
            'summary': str(npc.get('summary') or npc.get('biography') or '')[:800],
            'placeId': place_id,
            'secrets': list(npc.get('secrets') or [])[:6],
            'knownInfo': list(npc.get('knownInfo') or npc.get('known_info') or [])[:8],
            'genre': resolved_genre,
            'familyId': str(npc.get('familyId') or ''),
            **({'placeRefUnresolved': True} if place_issue else {}),
        })
    naming_snapshot = naming.snapshot()

    constraints = _genre_constraints(
        resolved_genre, magic,
        tech_level=tech, era=era, tone=tone, secrecy=secrecy, extent=extent,
    )
    timeline = list(preview.get('worldTimeline') or foundry.get('worldTimeline') or [])[:12]
    geography_summary = str(game.get('summary') or preview.get('premise') or foundry.get('premise') or '')[:600]
    if era and era.replace('_', ' ') not in geography_summary.casefold() and geography_summary:
        # Keep era visible as a world fact when an older pack summary omitted it.
        geography_summary = f'{geography_summary} Era constraint: {era.replace("_", " ")}.'[:600]
    categories = {
        'geography': {
            'summary': geography_summary,
            'entries': [{'id': p['id'], 'label': p['name']} for p in places],
        },
        'history': {
            'summary': 'History threads and clocks prepared with the world frame.',
            'entries': timeline or list(preview.get('adventureSeeds') or foundry.get('adventureSeeds') or [])[:8],
        },
        'civilizations': {
            'summary': 'Societies and customs derived from factions and genre pillars.',
            'entries': institutions[:12],
        },
        'establishments': {
            'summary': 'Persistent institutions and signatures.',
            'entries': [{'id': i['id'], 'label': i['name'], 'placeId': i.get('placeId')} for i in institutions],
        },
        'technologies': {
            'summary': f'Tech/magic posture: tech={tech}, magic={magic}, era={era or "unspecified"}.',
            'entries': list(constraints.get('pillars') or [])[:6] + (
                list(foundry.get('invariants') or [])[:4] if isinstance(foundry.get('invariants'), list) else []
            ),
        },
        'fauna_flora': {
            'summary': 'Local landmarks and ecological pressure points.',
            'entries': [p.get('landmark') for p in places if p.get('landmark')][:8],
        },
        'characters': {
            'summary': f'{len(characters)} characterized figures; prompt batches select subsets without truncating storage.',
            'entries': [{'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')} for c in characters],
        },
    }
    doc = {
        'version': WORLD_PREP_CONTRACT_VERSION,
        'kind': 'world_initial',
        'worldId': world_id,
        'title': title,
        'extent': extent,
        'genre': resolved_genre,
        'constraints': constraints,
        'categories': categories,
        'places': places,
        'institutions': institutions,
        'characters': characters,
        'namingLedger': naming_snapshot,
        'sourcePackId': str(record.get('id') or ''),
        'createdAt': _utc(),
    }
    # Author-supplied milieuFacts (pack / frame game) take author tier.
    author_milieu = game.get('milieuFacts') if isinstance(game.get('milieuFacts'), dict) else {}
    hints = foundry.get('milieuHints') if isinstance(foundry.get('milieuHints'), dict) else {}
    milieu_facts: dict[str, Any] = {}
    field_prov: dict[str, Any] = {}
    if author_milieu:
        for key in (
            'physicalEnvironment', 'requiresResourceController', 'socialOrganisation',
            'settlementReason', 'livelihood', 'exchange', 'resourceControl', 'pastEvent',
            'occupations', 'waterLevel', 'hydrology', 'riverAccess',
            'pressureStatus', 'pressureDifferential', 'crossingInfrastructure',
        ):
            if key in author_milieu and author_milieu[key] not in (None, ''):
                milieu_facts[key] = deepcopy(author_milieu[key])
                field_prov[key] = {'tier': 'author', 'source': 'author'}
        if author_milieu.get('fieldProvenance') and isinstance(author_milieu.get('fieldProvenance'), dict):
            for key, row in author_milieu['fieldProvenance'].items():
                if isinstance(row, dict) and key in milieu_facts:
                    field_prov[key] = deepcopy(row)
        if milieu_facts:
            milieu_facts['source'] = 'author'
            milieu_facts['authorProvided'] = True
    if hints:
        # Studio gates are provisional — accepted foundry / author may override.
        hint_prov = hints.get('fieldProvenance') if isinstance(hints.get('fieldProvenance'), dict) else {}
        for key in ('physicalEnvironment', 'requiresResourceController', 'socialOrganisation'):
            if key not in hints or hints[key] in ('', None):
                continue
            if key in milieu_facts and field_prov.get(key, {}).get('tier') == 'author':
                continue
            milieu_facts[key] = hints[key]
            row = hint_prov.get(key) if isinstance(hint_prov.get(key), dict) else {}
            field_prov[key] = {
                'tier': str(row.get('tier') or 'provisional_studio'),
                'source': str(row.get('source') or 'world_studio_milieu_hints'),
            }
        if milieu_facts and not milieu_facts.get('source'):
            milieu_facts['source'] = 'world_studio_milieu_hints'
        doc['milieuHints'] = dict(hints)
    if milieu_facts:
        if field_prov:
            milieu_facts['fieldProvenance'] = field_prov
        doc['milieuFacts'] = milieu_facts
    from branch_demo.generation_params import params_from_payload
    params = game.get('generationParams') or frame_result.get('generationParams') or preview.get('generationParams')
    doc['generationParams'] = deepcopy(params) if isinstance(params, dict) else params_from_payload(frame)
    if unresolved_place_refs:
        doc['unresolvedPlaceRefs'] = unresolved_place_refs[:24]
    return doc


def build_scenario_document(
    *,
    world_doc: dict[str, Any],
    campaign_pack: dict[str, Any],
    seed: int,
    region_count: int = 2,
    cast_count: int = 4,
    player_character_ids: list[str] | None = None,
    attachment_character_ids: list[str] | None = None,
) -> dict[str, Any]:
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict)]
    characters = [c for c in (world_doc.get('characters') or []) if isinstance(c, dict)]
    # Prefer the playable region link when ready; else foundry / route_node places.
    playable = world_doc.get('playableRegion') if isinstance(world_doc.get('playableRegion'), dict) else {}
    playable_ids = [str(x) for x in (playable.get('placeIds') or []) if str(x).strip()]
    if playable.get('ready') and len(playable_ids) >= 2:
        region_ids = playable_ids[: max(2, region_count)]
    else:
        preferred = [p for p in places if str(p.get('source') or '') == 'provider_world_foundry']
        ordered_places = preferred + [p for p in places if p not in preferred]
        region_ids = [str(p['id']) for p in ordered_places[: max(1, region_count)]]
    pc_ids = [str(x) for x in (player_character_ids or []) if str(x).strip()]
    attach_ids = [str(x) for x in (attachment_character_ids or []) if str(x).strip()]
    record = campaign_pack.get('record') if isinstance(campaign_pack.get('record'), dict) else {}
    preview = campaign_pack.get('preview') if isinstance(campaign_pack.get('preview'), dict) else {}
    game = record.get('game') if isinstance(record.get('game'), dict) else (
        campaign_pack.get('game') if isinstance(campaign_pack.get('game'), dict) else campaign_pack
    )
    title = str(record.get('title') or preview.get('title') or campaign_pack.get('title') or game.get('title') or 'Local scenario')
    scenario_id = stable_id('scenario', world_doc.get('worldId', 'world'), title, digest=f'{seed:x}')
    # Bind cast from inhabited population (main / secondary / ordinary contacts) when ready.
    from branch_demo.inhabited_region import bind_situation_cast, who_would_be_here
    central_place = ''
    playable_central = playable.get('placeIds') if isinstance(playable.get('placeIds'), list) else []
    if playable_central:
        central_place = str(playable_central[0] or '')
    elif region_ids:
        central_place = str(region_ids[0] or '')
    lang = str(world_doc.get('language') or (world_doc.get('constraints') or {}).get('language') or 'fr')
    situation_cast = bind_situation_cast(
        world_doc,
        scenario_seed=seed,
        central_place_id=central_place,
        language=lang,
    )
    cast_ids = list(situation_cast.get('castCharacterIds') or [])
    if len(cast_ids) < max(2, cast_count):
        for c in characters:
            cid = str(c.get('id') or '')
            if cid and cid not in cast_ids:
                cast_ids.append(cid)
            if len(cast_ids) >= max(2, cast_count):
                break
    hooks = list(preview.get('entryFrames') or preview.get('openingVariations') or game.get('hooks') or [])
    approaches: list[dict[str, Any]] = []
    for idx, item in enumerate(hooks[:6]):
        normalized = normalize_approach(item, scenario_id=scenario_id, idx=idx, seed=seed)
        if normalized:
            approaches.append(normalized)
    visible = str(preview.get('visibleHook') or '').strip()
    if visible and not any(a.get('label') == visible[:240] for a in approaches):
        approaches.insert(0, normalize_approach(
            {
                'label': visible[:240],
                'consequence': {
                    'kind': 'cost_or_risk',
                    'text': 'Engagement public qui déplace l’attention d’une faction.',
                },
            },
            scenario_id=scenario_id,
            idx=0,
            seed=seed + 9,
        ) or {
            'id': stable_id('approach', scenario_id, 'visible', digest=f'{seed + 9:x}'),
            'label': visible[:240],
            'consequence': 'Engagement public qui déplace l’attention d’une faction.',
            'consequenceKind': 'cost_or_risk',
            'exhaustive': False,
        })
    if len(approaches) < 2:
        approaches = [
            normalize_approach(
                {
                    'label': 'Négocier avec les figures présentes sur place.',
                    'consequence': {
                        'kind': 'cost_or_risk',
                        'text': 'Gagne un allié local mais expose une dette publique.',
                    },
                },
                scenario_id=scenario_id, idx=0, seed=seed + 11,
            ),
            normalize_approach(
                {
                    'label': 'Observer discrètement un site persistant avant d’agir.',
                    'consequence': {
                        'kind': 'possible',
                        'text': 'Conserve la discrétion mais laisse avancer une horloge adverse.',
                    },
                },
                scenario_id=scenario_id, idx=1, seed=seed + 12,
            ),
            normalize_approach(
                {
                    'label': 'Suivre une piste secondaire facultative sans bloquer l’objectif.',
                    'consequence': {
                        'kind': 'possible',
                        'text': 'Ouvre une intrigue optionnelle sans résoudre le front principal.',
                    },
                },
                scenario_id=scenario_id, idx=2, seed=seed + 13,
            ),
        ]
        approaches = [a for a in approaches if isinstance(a, dict)]
    # Bind stakes to real PCs when available, else to cast attachments.
    stake_targets = pc_ids or attach_ids or cast_ids
    stakes = []
    if stake_targets:
        stakes.append({
            'actorRef': stake_targets[0],
            'playerCharacterId': stake_targets[0] if stake_targets[0] in pc_ids else '',
            'text': 'Protéger une obligation personnelle avant la fermeture du lieu.',
        })
    if len(stake_targets) > 1:
        stakes.append({
            'actorRef': stake_targets[1],
            'playerCharacterId': stake_targets[1] if stake_targets[1] in pc_ids else '',
            'text': 'Obtenir une information que seul un personnage local détient.',
        })
    elif stake_targets:
        stakes.append({
            'actorRef': stake_targets[0],
            'playerCharacterId': stake_targets[0] if stake_targets[0] in pc_ids else '',
            'text': 'Choisir quelle attache personnelle sacrifier pour avancer.',
        })
    antagonist_id = ''
    main = situation_cast.get('mainIntrigue') if isinstance(situation_cast.get('mainIntrigue'), dict) else {}
    if main.get('characterId'):
        antagonist_id = str(main.get('characterId') or '')
    if not antagonist_id:
        for c in characters:
            role = str(c.get('role') or '').casefold()
            if any(tok in role for tok in ('rival', 'antagon', 'hunter', 'warden', 'tax')):
                antagonist_id = str(c.get('id') or '')
                break
    if not antagonist_id and cast_ids:
        antagonist_id = cast_ids[-1]
    secondary = situation_cast.get('secondaryIntrigue') if isinstance(situation_cast.get('secondaryIntrigue'), dict) else {}
    optional_threads = [
        {
            'id': stable_id('thread', scenario_id, 'side', digest=f'{seed + 1:x}'),
            'label': (
                f"Intrigue secondaire — {secondary.get('characterName') or 'acteur local'}"
                if secondary else 'Rumeur locale facultative'
            ),
            'required': False,
            'characterId': secondary.get('characterId') or '',
        },
        {
            'id': stable_id('thread', scenario_id, 'debt', digest=f'{seed + 2:x}'),
            'label': 'Dettes d’un établissement',
            'required': False,
        },
    ]
    concrete_places = [
        {
            'placeId': pid,
            'detail': next((str(p.get('landmark') or p.get('summary') or p.get('name') or '') for p in places if str(p.get('id')) == pid), ''),
            'whoWouldBeHere': who_would_be_here(world_doc, place_id=pid, moment_key='opening', limit=3),
        }
        for pid in region_ids
    ]
    mystery_facts = []
    for row in (main, secondary):
        fact = row.get('mysteryFact') if isinstance(row, dict) else None
        if isinstance(fact, dict) and fact.get('text'):
            mystery_facts.append(fact)
    return {
        'version': WORLD_PREP_CONTRACT_VERSION,
        'kind': 'scenario_dossier',
        'scenarioId': scenario_id,
        'worldId': str(world_doc.get('worldId') or ''),
        'title': title,
        'regionPlaceIds': region_ids,
        'castCharacterIds': cast_ids,
        'playerCharacterIds': pc_ids,
        'attachmentCharacterIds': attach_ids,
        'personalStakes': stakes,
        'openApproaches': approaches,
        'optionalThreads': optional_threads,
        'concretePlaces': concrete_places,
        'antagonistCharacterId': antagonist_id,
        'situationCast': situation_cast,
        'mysteryFacts': mystery_facts,
        'genreConstraints': deepcopy(world_doc.get('constraints') or {}),
        'concretePuzzle': {
            'id': stable_id('puzzle', scenario_id, digest=f'{seed + 3:x}'),
            'label': 'Repère concret à vérifier sur place',
            'text': (
                mystery_facts[0].get('text')
                if mystery_facts
                else 'Un détail matériel du lieu (sceau, registre, mécanisme) doit être confronté avant de conclure.'
            ),
            'placeId': region_ids[0] if region_ids else '',
            'holderId': mystery_facts[0].get('holderId') if mystery_facts else '',
        },
        'playableRegion': playable_region_for_prompt(world_doc),
        'createdAt': _utc(),
    }


def run_deterministic_prep_chain(
    *,
    extent: str = 'medium',
    genre: str = 'fantasy',
    seed: int = 4222,
    resume_plan: dict[str, Any] | None = None,
    stop_after: str | None = None,
) -> dict[str, Any]:
    """First verifiable prep chain: choices → world → scenario → verify.

    Deterministic studios only (no paid provider). Supports resume of accepted steps.
    """
    plan = deepcopy(resume_plan) if isinstance(resume_plan, dict) else empty_artifact_plan(extent=extent, genre=genre)
    plan['extent'] = extent
    plan['genre'] = genre

    steps = plan.get('steps') if isinstance(plan.get('steps'), dict) else {}

    def done(step_id: str) -> bool:
        row = steps.get(step_id) if isinstance(steps.get(step_id), dict) else {}
        return bool(row.get('accepted')) and isinstance(row.get('artifact'), dict)

    # 1. choices / constraints
    if not done('choices_constraints'):
        choices = {
            'extent': extent,
            'genre': genre,
            'seed': seed,
            'complexity': deepcopy(COMPLEXITY_BLUEPRINTS.get(extent) or COMPLEXITY_BLUEPRINTS['medium']),
            'constraints': _genre_constraints(genre, 'medium' if genre != 'hard_science' else 'none'),
        }
        _accept_step(plan, 'choices_constraints', choices)
        if stop_after == 'choices_constraints':
            return {'plan': plan, 'world': None, 'scenario': None, 'stoppedAfter': stop_after, 'worldReady': False, 'scenarioReady': False}

    choices = (steps.get('choices_constraints') or {}).get('artifact') or {}

    # 2–5. physical world + societies + establishments/characters + present state
    # (single studio frame, then split into inspectable artifacts)
    if not done('physical_world'):
        frame = generate_world_frame({
            'seed': seed,
            'complexityLevel': extent,
            'genre': genre,
            'detailDepth': 'table_ready',
            'language': 'fr',
        })
        world_doc = build_world_document_from_frame(frame, extent=extent, seed=seed, genre=genre)
        _accept_step(plan, 'physical_world', {
            'places': world_doc['places'],
            'geography': world_doc['categories']['geography'],
        })
        _accept_step(plan, 'history_societies', {
            'history': world_doc['categories']['history'],
            'civilizations': world_doc['categories']['civilizations'],
            'constraints': world_doc['constraints'],
        })
        _accept_step(plan, 'establishments_characters', {
            'institutions': world_doc['institutions'],
            'characters': world_doc['characters'],
            'establishments': world_doc['categories']['establishments'],
        })
        _accept_step(plan, 'present_state', {
            'worldId': world_doc['worldId'],
            'technologies': world_doc['categories']['technologies'],
            'fauna_flora': world_doc['categories']['fauna_flora'],
            'worldDocument': world_doc,
        })
        if stop_after in {'physical_world', 'history_societies', 'establishments_characters', 'present_state'}:
            ready = world_readiness(world_doc, extent=extent)
            return {'plan': plan, 'world': world_doc, 'scenario': None, 'stoppedAfter': stop_after, 'worldReady': ready['ready'], 'scenarioReady': False, 'worldReadiness': ready}

    world_doc = ((steps.get('present_state') or {}).get('artifact') or {}).get('worldDocument')
    if not isinstance(world_doc, dict):
        # Rebuild from physical_world if resume mid-chain without present_state artifact body
        frame = generate_world_frame({
            'seed': seed, 'complexityLevel': extent, 'genre': genre,
            'detailDepth': 'table_ready', 'language': 'fr',
        })
        world_doc = build_world_document_from_frame(frame, extent=extent, seed=seed, genre=genre)

    world_ready = world_readiness(world_doc, extent=extent)
    if not world_ready['ready']:
        _accept_step(plan, 'verify_publish', {'worldReadiness': world_ready, 'scenarioReadiness': None}, missing=world_ready['missing'])
        return {
            'plan': plan,
            'world': world_doc,
            'scenario': None,
            'worldReady': False,
            'scenarioReady': False,
            'worldReadiness': world_ready,
            'blocked': True,
            'reason': 'world_incomplete',
        }

    # 6. local scenario referencing world entities
    if not done('local_scenario'):
        world_pack = build_inline_pack(
            'world',
            {
                'id': str(world_doc.get('sourcePackId') or world_doc['worldId']),
                'title': str(world_doc.get('title') or 'World'),
                'description': '',
                'game': {
                    'genre': genre,
                    'npcs': world_doc.get('characters') or [],
                    'regions': world_doc.get('places') or [],
                },
            },
            fallback_id=str(world_doc.get('worldId') or 'world_prep'),
            fallback_title=str(world_doc.get('title') or 'World'),
        )
        campaign = generate_campaign_frame(
            {'seed': seed + 17, 'title': 'Région de scénario', 'prepDepth': 'table_ready'},
            world=world_pack,
        )
        scenario_doc = build_scenario_document(world_doc=world_doc, campaign_pack=campaign, seed=seed + 17)
        scenario_doc = enrich_scenario_from_provider_plan(scenario_doc, world_doc, None, player_rows=[], npc_cast=None)
        _accept_step(plan, 'local_scenario', {'scenarioDocument': scenario_doc, 'campaignTitle': str(campaign.get('title') or '')})
        if stop_after == 'local_scenario':
            sready = scenario_readiness(scenario_doc, world_doc)
            return {'plan': plan, 'world': world_doc, 'scenario': scenario_doc, 'stoppedAfter': stop_after, 'worldReady': True, 'scenarioReady': sready['ready'], 'scenarioReadiness': sready}

    scenario_doc = ((steps.get('local_scenario') or {}).get('artifact') or {}).get('scenarioDocument')
    if isinstance(scenario_doc, dict) and not (scenario_doc.get('causalSituation') or {}).get('summary'):
        scenario_doc = enrich_scenario_from_provider_plan(scenario_doc, world_doc, None, player_rows=[], npc_cast=None)
    scenario_ready = scenario_readiness(scenario_doc or {}, world_doc)

    # 7. verify / publish
    missing = list(world_ready['missing']) + [f'scenario:{m}' for m in scenario_ready['missing']]
    publish = {
        'worldId': world_doc.get('worldId'),
        'scenarioId': (scenario_doc or {}).get('scenarioId'),
        'worldReadiness': world_ready,
        'scenarioReadiness': scenario_ready,
        'callContextSample': select_call_context(world_doc=world_doc, scenario_doc=scenario_doc, max_entities=4),
        'publishedAt': _utc() if not missing else '',
    }
    _accept_step(plan, 'verify_publish', publish, missing=missing)

    return {
        'plan': plan,
        'world': world_doc,
        'scenario': scenario_doc,
        'worldReady': world_ready['ready'],
        'scenarioReady': scenario_ready['ready'],
        'worldReadiness': world_ready,
        'scenarioReadiness': scenario_ready,
        'published': not missing,
        'callContextSample': publish['callContextSample'],
    }


def apply_recorded_world_event(world_doc: dict[str, Any], *, event_id: str, place_id: str, summary: str, changes: dict[str, Any] | None = None) -> dict[str, Any]:
    """Campaign-facing evolution: record an event and update a place without rewriting ids."""
    doc = deepcopy(world_doc)
    history = doc.setdefault('eventLog', [])
    if not isinstance(history, list):
        history = []
        doc['eventLog'] = history
    history.append({
        'id': str(event_id or stable_id('evt', doc.get('worldId', 'world'))),
        'placeId': place_id,
        'summary': str(summary or '')[:500],
        'at': _utc(),
        'changes': deepcopy(changes or {}),
    })
    for place in doc.get('places') or []:
        if isinstance(place, dict) and str(place.get('id')) == str(place_id):
            if changes and changes.get('condition'):
                place['condition'] = str(changes.get('condition'))
            place['lastEventId'] = history[-1]['id']
            break
    return doc


def actor_knowledge_slice(
    world_doc: dict[str, Any],
    character_id: str,
    *,
    viewer_actor_id: str = '',
    viewer_role: str = '',
    include_gm_secrets: bool = False,
) -> dict[str, Any]:
    """Project knowledge for one character. Passing character_id alone never authorizes secrets.

    Secrets are returned only when the viewer is that character, or when an explicit
    GM/operator role is authorized via viewer_role / include_gm_secrets.
    """
    row = next(
        (c for c in (world_doc.get('characters') or []) if isinstance(c, dict) and str(c.get('id')) == str(character_id)),
        None,
    )
    if not isinstance(row, dict):
        return {'characterId': character_id, 'knownInfo': [], 'secrets': [], 'missing': True, 'authorized': False}
    known = list(row.get('knownInfo') or [])
    secrets = list(row.get('secrets') or [])
    gm_roles = {'gm', 'gm_presenter', 'operator', 'creative_critique', 'campaign_architect', 'world_foundry'}
    is_self = bool(viewer_actor_id) and str(viewer_actor_id) == str(character_id)
    is_gm = bool(include_gm_secrets) or str(viewer_role or '').strip().lower() in gm_roles
    authorized = is_self or is_gm
    return {
        'characterId': character_id,
        'knownInfo': known,
        'secrets': secrets if authorized else [],
        'authorized': authorized,
        'authorization': 'self' if is_self else ('gm_role' if is_gm else 'denied'),
        'note': 'character_id alone does not authorize secret disclosure.',
    }


def ensure_world_prep_store(state: dict[str, Any]) -> dict[str, Any]:
    """Persist worldPrep beside preparationArtifacts; not a second orchestrator."""
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    if str(store.get('version') or '') != WORLD_PREP_CONTRACT_VERSION:
        extent = str(((state.get('config') or {}).get('worldComplexity') or (state.get('meta') or {}).get('worldComplexity') or 'medium'))
        genre = str((((state.get('meta') or {}).get('launchIntent') or {}).get('settingGenre') or ((state.get('config') or {}).get('launchIntent') or {}).get('settingGenre') or 'unspecified'))
        store = {
            'version': WORLD_PREP_CONTRACT_VERSION,
            'plan': empty_artifact_plan(extent=extent or 'medium', genre=genre or 'unspecified'),
            'acceptedWorld': None,
            'acceptedScenario': None,
            'provisional': {},
            'updatedAt': _utc(),
        }
    state['worldPrep'] = store
    return store


def accepted_world_document(state: dict[str, Any] | None) -> dict[str, Any] | None:
    """Legacy reader: prefer effective (campaign-aware) world when continuity exists.

    For the sealed baseline alone, use ``reusable_world_document``.
    """
    if not isinstance(state, dict):
        return None
    try:
        from branch_demo.world_campaign_layers import (
            campaign_continuity_document,
            effective_world_document,
            reusable_world_document,
        )
        if campaign_continuity_document(state):
            eff = effective_world_document(state)
            if isinstance(eff, dict):
                return eff
        base = reusable_world_document(state)
        if isinstance(base, dict):
            return base
    except Exception:
        pass
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    doc = store.get('acceptedWorld')
    return deepcopy(doc) if isinstance(doc, dict) else None


def accepted_scenario_document(state: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(state, dict):
        return None
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    doc = store.get('acceptedScenario')
    return deepcopy(doc) if isinstance(doc, dict) else None


def world_prep_opening_blockers(state: dict[str, Any]) -> list[str]:
    """Opening depends on the same world view play uses (effective / accepted reader)."""
    blockers: list[str] = []
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    world = accepted_world_document(state)
    scenario = store.get('acceptedScenario') if isinstance(store.get('acceptedScenario'), dict) else None
    if not world:
        blockers.append('Monde préparé non accepté')
    else:
        ready = world_readiness(world, extent=str((store.get('plan') or {}).get('extent') or world.get('extent') or 'medium'))
        if not ready['ready']:
            blockers.append('Monde incomplet: ' + ', '.join(ready['missing'][:4]))
    if not scenario:
        blockers.append('Dossier de scénario non accepté')
    elif world:
        sready = scenario_readiness(scenario, world)
        if not sready['ready']:
            blockers.append('Scénario incomplet: ' + ', '.join(sready['missing'][:4]))
    return blockers


def invalidate_world_prep_steps(state: dict[str, Any], *, task_ids: list[str] | None = None) -> list[str]:
    """Clear accepted artefacts when upstream prep tasks are invalidated."""
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else None
    if not isinstance(store, dict):
        return []
    changed = set(task_ids or [])
    cleared: list[str] = []
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else empty_artifact_plan()
    steps = plan.get('steps') if isinstance(plan.get('steps'), dict) else {}
    if 'world_context' in changed:
        for step_id in ('physical_world', 'history_societies', 'establishments_characters', 'present_state', 'local_scenario', 'verify_publish'):
            row = steps.get(step_id) if isinstance(steps.get(step_id), dict) else None
            if row:
                row.update({'status': 'pending', 'accepted': False, 'fingerprint': '', 'artifact': None, 'missing': [], 'updatedAt': _utc()})
                cleared.append(step_id)
        store['acceptedWorld'] = None
        store['acceptedScenario'] = None
        store['provisional'] = {}
    elif 'scenario_plan' in changed:
        for step_id in ('local_scenario', 'verify_publish'):
            row = steps.get(step_id) if isinstance(steps.get(step_id), dict) else None
            if row:
                row.update({'status': 'pending', 'accepted': False, 'fingerprint': '', 'artifact': None, 'missing': [], 'updatedAt': _utc()})
                cleared.append(step_id)
        store['acceptedScenario'] = None
    plan['steps'] = steps
    store['plan'] = plan
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    return cleared


def _label_of(item: Any) -> str:
    if isinstance(item, dict):
        return str(item.get('name') or item.get('label') or item.get('title') or item.get('text') or '').strip()
    return str(item or '').strip()


def _merge_unique_entries(existing: list[Any], incoming: list[Any], *, keyfn) -> list[Any]:
    seen = {keyfn(row) for row in existing if keyfn(row)}
    out = list(existing)
    for row in incoming:
        key = keyfn(row)
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


_EMPTY_CONSEQUENCE_TOKENS = frozenset({'', 'none', 'null', 'nil', 'n/a', 'na'})
CONSEQUENCE_KINDS = ('possible', 'cost_or_risk', 'intentional_none', 'undetermined')


def _is_empty_consequence_token(value: Any) -> bool:
    if value is None:
        return True
    return str(value).strip().casefold() in _EMPTY_CONSEQUENCE_TOKENS


def normalize_consequence(raw: Any, *, default_kind: str = 'possible', default_text: str = '') -> dict[str, Any]:
    """Structured consequence. Never stores the literal string \"None\" as text."""
    kind = default_kind if default_kind in CONSEQUENCE_KINDS else 'possible'
    text = str(default_text or '').strip()
    if isinstance(raw, dict):
        raw_kind = str(raw.get('kind') or raw.get('consequenceKind') or '').strip()
        if raw_kind in CONSEQUENCE_KINDS:
            kind = raw_kind
        candidate = raw.get('text', raw.get('summary', raw.get('label', raw.get('consequence'))))
        if not _is_empty_consequence_token(candidate):
            text = str(candidate).strip()[:320]
        elif raw.get('intentionalNone') is True or kind == 'intentional_none':
            kind = 'intentional_none'
            text = str(raw.get('note') or 'Aucun effet intentionnel sur l’état durable.').strip()[:320]
        elif candidate is None and not text:
            kind = 'undetermined'
            text = ''
    elif _is_empty_consequence_token(raw):
        if default_kind == 'intentional_none':
            kind = 'intentional_none'
            text = text or 'Aucun effet intentionnel sur l’état durable.'
        else:
            kind = 'undetermined'
            text = ''
    else:
        text = str(raw).strip()[:320]
        lowered = text.casefold()
        if any(tok in lowered for tok in ('risk', 'cost', 'coût', 'risque', 'expose', 'dette')):
            kind = 'cost_or_risk'
        elif any(tok in lowered for tok in ('no durable', 'aucun effet', 'intentional none', 'sans effet')):
            kind = 'intentional_none'
    if _is_empty_consequence_token(text) and kind not in {'intentional_none', 'undetermined'}:
        kind = 'undetermined'
        text = ''
    if kind == 'intentional_none' and not text:
        text = 'Aucun effet intentionnel sur l’état durable.'
    if kind == 'undetermined' and not text:
        text = 'Conséquence encore indéterminée au moment de la préparation.'
    return {'kind': kind, 'text': text[:320]}


def normalize_approach(item: Any, *, scenario_id: str, idx: int, seed: int = 0) -> dict[str, Any] | None:
    """Keep approaches as reusable structured objects (never str(dict))."""
    if isinstance(item, dict):
        label = str(
            item.get('label') or item.get('text') or item.get('summary') or item.get('purpose') or item.get('visibleHook') or ''
        ).strip()
        approach_id = str(item.get('id') or '').strip() or stable_id(
            'approach', scenario_id, label[:40] or f'a{idx}', digest=f'{seed + 10 + idx:x}'
        )
        raw_consequence = item.get('consequence')
        if raw_consequence is None and item.get('consequenceKind') == 'intentional_none':
            raw_consequence = {'kind': 'intentional_none'}
        if raw_consequence is None and item.get('purpose') and not item.get('outcome'):
            # Beat purpose without consequence → undetermined, not the string \"None\".
            consequence = normalize_consequence(None, default_kind='undetermined')
        else:
            consequence = normalize_consequence(
                raw_consequence if raw_consequence is not None else item.get('outcome'),
                default_kind='possible',
                default_text=f'Conséquence possible de l’approche {idx + 1} sur un lieu concret.',
            )
        note = str(item.get('note') or item.get('playerNote') or '').strip()
    else:
        label = str(item or '').strip()
        if not label:
            return None
        approach_id = stable_id('approach', scenario_id, label[:40], digest=f'{seed + 10 + idx:x}')
        consequence = normalize_consequence(
            None,
            default_kind='possible',
            default_text=f'Conséquence possible de l’approche {idx + 1} sur un lieu concret.',
        )
        note = ''
    if not label:
        return None
    return {
        'id': approach_id,
        'label': label[:240],
        'consequence': consequence['text'],
        'consequenceKind': consequence['kind'],
        'note': note[:240],
        'exhaustive': False,
    }


def resolve_place_references(
    world_doc: dict[str, Any],
    refs: list[Any],
) -> dict[str, Any]:
    """Resolve explicit place ids / names / aliases once. Ambiguous refs are reported, not guessed."""
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    by_id = {str(p.get('id')): p for p in places}
    by_name: dict[str, list[dict[str, Any]]] = {}
    for place in places:
        keys = [str(place.get('name') or '').casefold()]
        keys.extend(str(a).casefold() for a in (place.get('aliases') or []) if str(a).strip())
        for key in keys:
            if not key:
                continue
            by_name.setdefault(key, []).append(place)
    resolved_ids: list[str] = []
    ambiguous: list[dict[str, Any]] = []
    unresolved: list[str] = []
    seen: set[str] = set()
    for raw in refs:
        if isinstance(raw, dict):
            token = str(raw.get('id') or raw.get('placeId') or raw.get('name') or raw.get('ref') or '').strip()
        else:
            token = str(raw or '').strip()
        if not token:
            continue
        if token in by_id:
            pid = token
            if pid not in seen:
                resolved_ids.append(pid)
                seen.add(pid)
            continue
        matches = by_name.get(token.casefold()) or []
        # De-duplicate match list by id
        uniq: dict[str, dict[str, Any]] = {str(m.get('id')): m for m in matches}
        if len(uniq) == 1:
            pid = next(iter(uniq))
            if pid not in seen:
                resolved_ids.append(pid)
                seen.add(pid)
        elif len(uniq) > 1:
            ambiguous.append({'ref': token, 'candidates': list(uniq.keys())})
        else:
            unresolved.append(token)
    return {
        'resolvedIds': resolved_ids,
        'ambiguous': ambiguous,
        'unresolved': unresolved,
    }


def extract_narrative_place_refs(plan: dict[str, Any] | None, scenario_doc: dict[str, Any] | None = None) -> list[str]:
    """Collect explicit geographic refs from the narrative plan (and dossier fields)."""
    refs: list[str] = []
    plan = plan if isinstance(plan, dict) else {}
    scenario_doc = scenario_doc if isinstance(scenario_doc, dict) else {}
    for key in ('openingLocation', 'centralPlace', 'primaryPlace'):
        val = plan.get(key)
        if val:
            refs.append(str(val).strip())
    for key in ('regionPlaceRefs', 'placeRefs', 'focusPlaces', 'geographyRefs'):
        for item in list(plan.get(key) or []):
            if isinstance(item, dict):
                token = str(item.get('id') or item.get('placeId') or item.get('name') or item.get('ref') or '').strip()
            else:
                token = str(item or '').strip()
            if token:
                refs.append(token)
    for lead in list(plan.get('leadWeb') or []):
        if isinstance(lead, dict):
            for key in ('placeId', 'placeRef', 'location', 'place'):
                if lead.get(key):
                    refs.append(str(lead.get(key)).strip())
    causal = scenario_doc.get('causalSituation') if isinstance(scenario_doc.get('causalSituation'), dict) else {}
    for key in ('placeId', 'placeRef', 'centralPlaceId'):
        if causal.get(key):
            refs.append(str(causal.get(key)).strip())
        if plan.get(key):
            refs.append(str(plan.get(key)).strip())
    has_plan_geo = bool(refs)
    # Keep prior region ids only when the plan did not name geography (local bootstrap).
    if not has_plan_geo:
        for pid in list(scenario_doc.get('regionPlaceIds') or []):
            if str(pid).strip():
                refs.append(str(pid).strip())
    # Stable unique order
    out: list[str] = []
    seen: set[str] = set()
    for ref in refs:
        key = ref.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(ref)
    return out


def select_scenario_region_place_ids(
    world_doc: dict[str, Any],
    plan: dict[str, Any] | None,
    *,
    fallback_ids: list[str] | None = None,
    scenario_doc: dict[str, Any] | None = None,
    max_count: int = 4,
) -> dict[str, Any]:
    """Pick region places from narrative targets first; report unresolved/ambiguous refs."""
    refs = extract_narrative_place_refs(plan, scenario_doc)
    resolution = resolve_place_references(world_doc, refs)
    region_ids = list(resolution['resolvedIds'])
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict)]
    by_id = {str(p.get('id')): p for p in places}
    by_name = {str(p.get('name') or '').casefold(): str(p.get('id')) for p in places if p.get('name')}
    central_refs = [
        str(x).strip()
        for x in (
            (plan or {}).get('openingLocation'),
            (plan or {}).get('centralPlace'),
            (plan or {}).get('primaryPlace'),
        )
        if str(x or '').strip()
    ]
    # Pull route neighbours of resolved narrative places when still short.
    for pid in list(region_ids):
        place = by_id.get(pid) or {}
        for route in list(place.get('routes') or [])[:4]:
            if not isinstance(route, dict):
                continue
            dest = str(route.get('to') or route.get('placeId') or '').strip()
            if not dest:
                continue
            dest_id = dest if dest in by_id else by_name.get(dest.casefold(), '')
            if dest_id and dest_id not in region_ids:
                region_ids.append(dest_id)
    # Pack fallbacks only when the plan did not name a central place.
    if not region_ids and not central_refs:
        for pid in fallback_ids or []:
            if pid in by_id and pid not in region_ids:
                region_ids.append(pid)
            if len(region_ids) >= max_count:
                break
    region_ids = region_ids[: max(1, max_count)] if region_ids else []
    central_resolved_ids: list[str] = []
    for ref in central_refs:
        hit = resolve_place_references(world_doc, [ref])
        central_resolved_ids.extend(hit['resolvedIds'])
    return {
        'regionPlaceIds': region_ids,
        'resolution': resolution,
        'centralRefs': central_refs,
        'centralResolvedIds': list(dict.fromkeys(central_resolved_ids)),
        'centralResolved': bool(central_refs) and bool(central_resolved_ids) and not resolution['unresolved'] and not resolution['ambiguous'],
    }


def normalize_development(item: dict[str, Any], *, scenario_id: str, idx: int = 0) -> dict[str, Any]:
    """Conditional evolutions: distinguish act vs ignore, or document causal invariance."""
    label = _label_of(item) or f'Development {idx + 1}'
    act = str(item.get('ifPlayersAct') or item.get('onAct') or item.get('whenPlayersAct') or '').strip()
    ignore = str(item.get('ifPlayersIgnore') or item.get('onIgnore') or item.get('whenPlayersIgnore') or '').strip()
    pressure = str(item.get('pressure') or item.get('summary') or '').strip()
    invariant = str(item.get('invariantReason') or item.get('sameOutcomeReason') or '').strip()
    independent = item.get('independentOfPlayers')
    if not act and not ignore and pressure:
        # Single pressure without branches: treat as independent clock unless told otherwise.
        if independent is False:
            act = f'Intervention des PJ : la pression « {pressure} » est contestée ou réorientée.'
            ignore = pressure
        else:
            act = pressure
            ignore = pressure
            invariant = invariant or (
                'Horloge ou initiative indépendante : le même résultat s’applique que les PJ agissent ou non.'
            )
    if not act:
        act = 'Les approches ouvertes modifient les lieux persistants.'
    if not ignore:
        ignore = 'Les horloges du présent avancent sans les PJ.'
    if act == ignore and not invariant:
        invariant = (
            'Même issue causale documentée : aucune différence justifiée entre agir et ne pas agir.'
        )
    return {
        'id': str(item.get('id') or '') or stable_id(
            'dev', scenario_id, label, digest=hashlib.sha256(f'{label}:{idx}'.encode()).hexdigest()[:8]
        ),
        'label': label[:240],
        'ifPlayersAct': act[:320],
        'ifPlayersIgnore': ignore[:320],
        'invariantReason': invariant[:320],
        'independentOfPlayers': bool(independent) if independent is not None else bool(invariant and act == ignore),
        'factionInitiative': str(item.get('factionInitiative') or item.get('npcInitiative') or '').strip()[:240],
    }


def enrich_world_from_provider_foundry(
    world_doc: dict[str, Any],
    foundry: dict[str, Any] | None,
    critique: dict[str, Any] | None = None,
    *,
    seed: int = 0,
) -> dict[str, Any]:
    """Fold validated LLM foundry/critique into durable world entities without wiping ids."""
    doc = deepcopy(world_doc)
    if doc.get('historicalMode') == 'documented' or not isinstance(foundry, dict):
        return doc
    world_id = str(doc.get('worldId') or 'world')
    places = doc.setdefault('places', [])
    institutions = doc.setdefault('institutions', [])
    categories = doc.setdefault('categories', {})
    provenance = doc.setdefault('creativeProvenance', {})
    provenance['worldFoundry'] = {
        'provider': str(foundry.get('provider') or ''),
        'model': str(foundry.get('model') or ''),
        'version': str(foundry.get('version') or ''),
        'integratedAt': _utc(),
    }

    # Geography → places (routes/resources when present).
    # Enrich matching accepted places in place; only append truly new names.
    by_name = {
        str(p.get('name') or '').casefold(): p
        for p in places if isinstance(p, dict) and p.get('name')
    }
    new_places = []
    for idx, row in enumerate(list(foundry.get('geography') or [])):
        if isinstance(row, dict):
            name = _label_of(row)
            summary = str(row.get('pressure') or row.get('summary') or row.get('function') or '')[:800]
            resources = list(row.get('resources') or [])[:6]
            routes = [r for r in list(row.get('routes') or row.get('distances') or [])[:6] if isinstance(r, dict) or str(r).strip()]
        else:
            name = _label_of(row)
            summary = ''
            resources, routes = [], []
        if not name:
            continue
        existing = by_name.get(name.casefold())
        if existing is not None:
            if summary and not str(existing.get('summary') or '').strip():
                existing['summary'] = summary
            if resources:
                existing['resources'] = list(dict.fromkeys(
                    list(existing.get('resources') or []) + resources
                ))[:8]
            if routes:
                merged_routes = [r for r in (existing.get('routes') or []) if isinstance(r, dict)]
                for route in routes:
                    if isinstance(route, dict):
                        stamped = dict(route)
                        stamped.setdefault('source', 'provider_world_foundry')
                        merged_routes.append(stamped)
                    elif str(route).strip():
                        merged_routes.append({
                            'to': str(route).strip(),
                            'source': 'provider_world_foundry',
                        })
                existing['routes'] = merged_routes[:8]
                if existing.get('kind') == 'region':
                    existing['kind'] = 'route_node'
            existing.setdefault('source', 'provider_world_foundry')
            continue
        place = {
            'id': stable_id('place', world_id, 'foundry', name, digest=f'{seed + 900 + idx:x}'),
            'name': name,
            'kind': 'region' if not routes else 'route_node',
            'summary': summary or f'Geography pressure around {name}.',
            'resources': resources,
            'routes': [dict(r) if isinstance(r, dict) else {'to': str(r)} for r in routes],
            'source': 'provider_world_foundry',
        }
        new_places.append(place)
        by_name[name.casefold()] = place
    places[:] = _merge_unique_entries(
        [p for p in places if isinstance(p, dict)],
        new_places,
        keyfn=lambda p: str(p.get('name') or '').casefold(),
    )

    # History beats → history category + present pressures (not forced antagonists).
    history_entries = list((categories.get('history') or {}).get('entries') or [])
    for beat in list(foundry.get('historyBeats') or []):
        text = _label_of(beat) if not isinstance(beat, dict) else str(beat.get('text') or beat.get('label') or beat.get('name') or '')
        if text:
            history_entries.append({'id': stable_id('hist', world_id, text[:40], digest=hashlib.sha256(text.encode()).hexdigest()[:8]), 'label': text[:240], 'source': 'provider_world_foundry'})
    categories['history'] = {
        'summary': str((categories.get('history') or {}).get('summary') or '') or 'History threads enriched by world foundry.',
        'entries': history_entries[:24],
    }

    # Factions → institutions (no automatic antagonist flag).
    place_ids = [str(p.get('id')) for p in places if isinstance(p, dict) and p.get('id')]
    new_inst = []
    for idx, fac in enumerate(list(foundry.get('factions') or [])):
        if not isinstance(fac, dict):
            name = _label_of(fac)
            fac = {'name': name} if name else {}
        name = _label_of(fac)
        if not name:
            continue
        agenda = _faction_agenda(fac)
        summary_bits = [agenda] + [str(fac.get(k) or '') for k in ('method', 'signature', 'pressure') if fac.get(k)]
        new_inst.append({
            'id': stable_id('inst', world_id, 'foundry', name, digest=f'{seed + 950 + idx:x}'),
            'name': name,
            'kind': 'faction',
            'summary': ' · '.join(x for x in summary_bits if x)[:800]
            or str(fac.get('summary') or '')[:800],
            'placeId': place_ids[idx % len(place_ids)] if place_ids else '',
            'objectives': [agenda] if agenda else [],
            'agenda': agenda,
            'source': 'provider_world_foundry',
        })
    institutions[:] = _merge_unique_entries(
        [i for i in institutions if isinstance(i, dict)],
        new_inst,
        keyfn=lambda i: str(i.get('name') or '').casefold(),
    )
    # Normalize foundry routes against known places; mark broken vs unexplored.
    doc = normalize_and_validate_place_routes(doc)

    pillars = [str(x) for x in (foundry.get('pillars') or []) if str(x).strip()]
    invariants = [str(x) for x in (foundry.get('invariants') or []) if str(x).strip()]
    if pillars or invariants:
        constraints = doc.setdefault('constraints', {})
        constraints['pillars'] = list(dict.fromkeys(list(constraints.get('pillars') or []) + pillars))[:12]
        constraints['invariants'] = list(dict.fromkeys(list(constraints.get('invariants') or []) + invariants))[:12]

    # Present pressures / independent evolutions (not player-triggered crises by default).
    pressures = []
    for hook in list(foundry.get('improvisationHooks') or []):
        text = _label_of(hook)
        if text:
            pressures.append({'id': stable_id('pressure', world_id, text[:40], digest=hashlib.sha256(text.encode()).hexdigest()[:8]), 'text': text[:240], 'source': 'provider_world_foundry'})
    contradictions = [str(x) for x in (foundry.get('contradictionsToWatch') or []) if str(x).strip()]
    doc['presentState'] = {
        'pressures': pressures[:12],
        'contradictionsToWatch': contradictions[:8],
        'independentEvolutions': [
            {'id': stable_id('evol', world_id, 'clock', digest=f'{seed + 990:x}'), 'text': 'Local clocks advance even if the party stays idle.', 'source': 'provider_world_foundry'}
        ],
    }

    if isinstance(critique, dict) and critique.get('revisedSummary'):
        provenance['creativeCritique'] = {
            'subject': str(critique.get('subject') or 'world_foundry'),
            'revisedSummary': str(critique.get('revisedSummary') or '')[:1200],
            'revisedHooks': list(critique.get('revisedHooks') or [])[:8],
            'integratedAt': _utc(),
        }
        for hook in list(critique.get('revisedHooks') or []):
            text = str(hook).strip()
            if text:
                doc['presentState']['pressures'].append({
                    'id': stable_id('pressure', world_id, 'critique', text[:40], digest=hashlib.sha256(text.encode()).hexdigest()[:8]),
                    'text': text[:240],
                    'source': 'provider_creative_critique',
                })
        geo = categories.setdefault('geography', {'summary': '', 'entries': []})
        geo['summary'] = (str(critique.get('revisedSummary') or '')[:600] + ' ' + str(geo.get('summary') or '')).strip()[:800]

    # Refresh category indexes from entities (do not invent antagonists per region).
    _pressures = list(((doc.get('presentState') or {}).get('pressures') or []))
    _pressure0 = _pressures[0] if _pressures and isinstance(_pressures[0], dict) else {}
    categories['geography'] = {
        'summary': str(
            (categories.get('geography') or {}).get('summary')
            or _pressure0.get('text')
            or 'Geography enriched by foundry.'
        )[:800],
        'entries': [{'id': p['id'], 'label': p['name'], 'resources': p.get('resources'), 'routes': p.get('routes')} for p in places if isinstance(p, dict)][:40],
    }
    categories['civilizations'] = {
        'summary': str((categories.get('civilizations') or {}).get('summary') or 'Societies and customs from factions and foundry pillars.')[:800],
        'entries': institutions[:24],
    }
    categories['establishments'] = {
        'summary': str((categories.get('establishments') or {}).get('summary') or 'Persistent institutions and signatures.')[:800],
        'entries': [{'id': i['id'], 'label': i['name'], 'placeId': i.get('placeId')} for i in institutions if isinstance(i, dict)][:24],
    }
    categories['characters'] = {
        'summary': str((categories.get('characters') or {}).get('summary') or f"{len(doc.get('characters') or [])} characterized figures.")[:800],
        'entries': [{'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')} for c in (doc.get('characters') or []) if isinstance(c, dict)][:80],
    }
    doc['places'] = places
    doc['institutions'] = institutions
    doc['categories'] = categories
    return doc


def enrich_world_from_session_actors(world_doc: dict[str, Any], state: dict[str, Any], *, seed: int = 0) -> dict[str, Any]:
    """Sync NPC roster into accepted world characters without truncating population."""
    doc = deepcopy(world_doc)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    places = doc.get('places') or []
    characters = list(doc.get('characters') or [])
    by_id = {str(c.get('id')): idx for idx, c in enumerate(characters) if isinstance(c, dict)}

    def _unique_name_index(label: str) -> int | None:
        hits = [
            idx for idx, c in enumerate(characters)
            if isinstance(c, dict) and str(c.get('name') or '').casefold() == label.casefold()
        ]
        return hits[0] if len(hits) == 1 else None

    for idx, npc in enumerate(actors.get('npcs') or []):
        if not isinstance(npc, dict):
            continue
        nid = str(npc.get('id') or '')
        name = str(npc.get('name') or '')
        secrets = []
        if npc.get('providerSecret'):
            secrets.append(str(npc.get('providerSecret')))
        if npc.get('secret'):
            secrets.append(str(npc.get('secret')))
        secrets.extend([str(s) for s in (npc.get('secrets') or []) if str(s).strip()])
        known = list(npc.get('knownInfo') or [])
        if npc.get('providerNpcHook'):
            known.append(str(npc.get('providerNpcHook')))
        place_id, place_issue = _resolve_entity_place_id(npc, places, fallback_index=idx)
        payload = {
            'id': nid or stable_id('char', doc.get('worldId', 'world'), name or f'npc-{idx}', digest=f'{seed + 700 + idx:x}'),
            'name': name or f'NPC {idx + 1}',
            'role': str(npc.get('narrativeRole') or npc.get('role') or 'witness'),
            'summary': str(npc.get('biography') or npc.get('summary') or npc.get('providerAgenda') or '')[:800],
            'placeId': place_id,
            'secrets': list(dict.fromkeys(secrets))[:8],
            'knownInfo': list(dict.fromkeys(str(x) for x in known if str(x).strip()))[:10],
            'objectives': [str(npc.get('providerAgenda') or '')] if npc.get('providerAgenda') else [],
            'source': 'session_actors',
            **({'placeRefUnresolved': True} if place_issue else {}),
        }
        target = by_id.get(nid) if nid else None
        if target is None and not nid and name:
            # Legacy id-less input only. A supplied distinct id is authoritative.
            target = _unique_name_index(name)
        if target is None:
            characters.append(payload)
            by_id[payload['id']] = len(characters) - 1
        else:
            # Enrich without erasing prior facts / stable id / authored place.
            prev = characters[target]
            payload['id'] = str(prev.get('id') or payload['id'])
            payload['secrets'] = list(dict.fromkeys(list(prev.get('secrets') or []) + payload['secrets']))
            payload['knownInfo'] = list(dict.fromkeys(list(prev.get('knownInfo') or []) + payload['knownInfo']))
            if prev.get('summary') and not payload.get('summary'):
                payload['summary'] = prev.get('summary')
            incoming_explicit = str(npc.get('placeId') or npc.get('placeRef') or npc.get('locationId') or '').strip()
            if incoming_explicit:
                resolved_id, issue = _resolve_entity_place_id(npc, places, fallback_index=idx)
                payload['placeId'] = resolved_id
                if issue:
                    payload['placeRefUnresolved'] = True
                else:
                    payload.pop('placeRefUnresolved', None)
            elif prev.get('placeId'):
                payload['placeId'] = prev.get('placeId')
                if prev.get('placeRefUnresolved'):
                    payload['placeRefUnresolved'] = True
            characters[target] = payload
            by_id[payload['id']] = target
    # Also fold providerNpcCast newNpcs / updates carried on preparedScenario when present.
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    provider_cast = prepared.get('providerNpcCast') if isinstance(prepared.get('providerNpcCast'), dict) else {}
    for idx, newbie in enumerate(list(provider_cast.get('newNpcs') or [])[:8]):
        if not isinstance(newbie, dict):
            continue
        name = str(newbie.get('name') or '')
        nid = str(newbie.get('id') or '')
        target = by_id.get(nid) if nid else None
        if target is None and not nid and name:
            target = _unique_name_index(name)
        place_id, place_issue = _resolve_entity_place_id(newbie, places, fallback_index=idx)
        payload = {
            'id': nid or stable_id('char', doc.get('worldId', 'world'), name or f'cast-{idx}', digest=f'{seed + 800 + idx:x}'),
            'name': name or f'Cast {idx + 1}',
            'role': str(newbie.get('role') or 'witness'),
            'summary': str(newbie.get('agenda') or newbie.get('hook') or '')[:800],
            'placeId': place_id,
            'secrets': [str(newbie.get('secret') or '')] if newbie.get('secret') else [],
            'knownInfo': [str(newbie.get('hook') or '')] if newbie.get('hook') else [],
            'objectives': [str(newbie.get('agenda') or '')] if newbie.get('agenda') else [],
            'source': 'provider_npc_cast',
            **({'placeRefUnresolved': True} if place_issue else {}),
        }
        if target is None:
            characters.append(payload)
            by_id[payload['id']] = len(characters) - 1
        else:
            prev = characters[target]
            payload['id'] = str(prev.get('id') or payload['id'])
            payload['secrets'] = list(dict.fromkeys(list(prev.get('secrets') or []) + payload['secrets']))
            payload['knownInfo'] = list(dict.fromkeys(list(prev.get('knownInfo') or []) + payload['knownInfo']))
            incoming_explicit = str(newbie.get('placeId') or newbie.get('placeRef') or '').strip()
            if incoming_explicit:
                resolved_id, issue = _resolve_entity_place_id(newbie, places, fallback_index=idx)
                payload['placeId'] = resolved_id
                if issue:
                    payload['placeRefUnresolved'] = True
                else:
                    payload.pop('placeRefUnresolved', None)
            elif prev.get('placeId'):
                payload['placeId'] = prev.get('placeId')
            characters[target] = payload
    for upd in list(provider_cast.get('npcUpdates') or [])[:12]:
        if not isinstance(upd, dict):
            continue
        target_row, how = _match_cast_update_target(characters, upd)
        if target_row is None or how == 'ambiguous_name':
            continue
        tid = str(target_row.get('id') or '')
        tidx = by_id.get(tid)
        if tidx is None:
            continue
        prev = characters[tidx]
        secrets = list(prev.get('secrets') or [])
        if upd.get('secret'):
            secrets.append(str(upd.get('secret')))
        known = list(prev.get('knownInfo') or [])
        if upd.get('hook'):
            known.append(str(upd.get('hook')))
        objectives = list(prev.get('objectives') or [])
        if upd.get('agenda'):
            objectives.append(str(upd.get('agenda')))
        prev['secrets'] = list(dict.fromkeys(str(x) for x in secrets if str(x).strip()))
        prev['knownInfo'] = list(dict.fromkeys(str(x) for x in known if str(x).strip()))
        prev['objectives'] = list(dict.fromkeys(str(x) for x in objectives if str(x).strip()))
        if upd.get('role') and not prev.get('role'):
            prev['role'] = str(upd.get('role'))
        characters[tidx] = prev
    doc['characters'] = characters
    cats = doc.setdefault('categories', {})
    cats['characters'] = {
        'summary': f'{len(characters)} characterized figures; lots select subsets without truncating storage.',
        'entries': [{'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')} for c in characters if isinstance(c, dict)],
    }
    return doc


def effective_provider_plan(provider_plan: dict[str, Any] | None) -> dict[str, Any]:
    """Merge normalized plan with raw payload so geography/approaches survive engine normalization."""
    plan = provider_plan if isinstance(provider_plan, dict) else {}
    raw = plan.get('raw') if isinstance(plan.get('raw'), dict) else {}
    out = dict(raw)
    out.update({k: v for k, v in plan.items() if k != 'raw'})
    for key in (
        'openingLocation', 'centralPlace', 'primaryPlace', 'regionPlaceRefs', 'placeRefs',
        'focusPlaces', 'openApproaches', 'approaches', 'leadWeb',
    ):
        if not out.get(key) and raw.get(key):
            out[key] = deepcopy(raw.get(key))
    # Restore causal front branches stripped by thin normalizers.
    raw_fronts = [f for f in (raw.get('fronts') or []) if isinstance(f, dict)]
    if raw_fronts and out.get('fronts'):
        by_name = {
            str(f.get('name') or f.get('label') or '').casefold(): f
            for f in raw_fronts
        }
        merged_fronts = []
        for front in list(out.get('fronts') or []):
            if not isinstance(front, dict):
                continue
            raw_front = by_name.get(str(front.get('name') or front.get('label') or '').casefold()) or {}
            row = dict(front)
            for key in ('ifPlayersAct', 'ifPlayersIgnore', 'invariantReason', 'factionInitiative', 'independentOfPlayers', 'pressure'):
                if not row.get(key) and raw_front.get(key) is not None:
                    row[key] = raw_front.get(key)
            merged_fronts.append(row)
        out['fronts'] = merged_fronts
    return out


def enrich_scenario_from_provider_plan(
    scenario_doc: dict[str, Any],
    world_doc: dict[str, Any],
    provider_plan: dict[str, Any] | None,
    *,
    player_rows: list[dict[str, Any]] | None = None,
    npc_cast: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a true scenario dossier on top of accepted world + provider plan + PCs."""
    doc = deepcopy(scenario_doc)
    plan = effective_provider_plan(provider_plan)
    world_chars = {str(c.get('id')): c for c in (world_doc.get('characters') or []) if isinstance(c, dict)}
    world_places = {str(p.get('id')): p for p in (world_doc.get('places') or []) if isinstance(p, dict)}
    scenario_id = str(doc.get('scenarioId') or 'scenario')

    if plan.get('title'):
        doc['title'] = str(plan.get('title'))

    # Resolve narrative geography once before acceptance.
    region_selection = select_scenario_region_place_ids(
        world_doc,
        plan,
        fallback_ids=list(doc.get('regionPlaceIds') or []),
        scenario_doc=doc,
        max_count=max(2, len(list(doc.get('regionPlaceIds') or [])) or 2),
    )
    region_ids = list(region_selection['regionPlaceIds'])
    situation = plan.get('openSituation') or {}
    if situation.get('status') in {'structured_proposal','local_current_world'}:
        for h in situation.get('handles') or []:
            pid = h.get('placeId')
            if pid in world_places and pid not in region_ids:
                region_ids.append(pid)
    resolution = region_selection['resolution']
    central_place_ids = list(region_selection.get('centralResolvedIds') or [])
    if not central_place_ids and region_selection['centralRefs'] and resolution['resolvedIds']:
        central_place_ids = resolution['resolvedIds'][:1]
    doc['regionPlaceIds'] = region_ids
    doc['centralPlaceId'] = central_place_ids[0] if central_place_ids else ''
    doc['geographyResolution'] = {
        'resolvedIds': list(resolution['resolvedIds']),
        'ambiguous': list(resolution['ambiguous']),
        'unresolved': list(resolution['unresolved']),
        'centralPlaceIds': central_place_ids,
        'centralRefs': list(region_selection['centralRefs']),
    }

    causal_summary = str(
        plan.get('summary')
        or plan.get('openingPressure')
        or (doc.get('causalSituation') or {}).get('summary')
        or ''
    ).strip()
    if not causal_summary:
        approaches = doc.get('openApproaches') or []
        first = approaches[0] if approaches else {}
        approach_label = first.get('label') if isinstance(first, dict) else str(first or '')
        causal_summary = (
            f"{doc.get('title') or 'Situation locale'} — "
            f"pression initiale sur les lieux persistants"
            f"{(' ; amorce : ' + approach_label) if approach_label else ''}."
        )
    doc['causalSituation'] = {
        'summary': causal_summary[:1200],
        'tone': str(plan.get('tone') or ''),
        'openingPressure': str(plan.get('openingPressure') or '')[:800],
        'centralPlaceId': doc.get('centralPlaceId') or '',
        'source': 'provider_scenario_plan' if plan else 'local_bootstrap',
    }
    # Collective + individual stakes from real PCs.
    pcs = [p for p in (player_rows or []) if isinstance(p, dict) and p.get('id')]
    stakes = list(doc.get('personalStakes') or [])
    for pc in pcs:
        pid = str(pc.get('id'))
        if any(str(s.get('actorRef')) == pid for s in stakes if isinstance(s, dict)):
            continue
        stakes.append({
            'actorRef': pid,
            'playerCharacterId': pid,
            'text': str(pc.get('privateObjective') or pc.get('biography') or f"Obligation personnelle de {pc.get('name') or 'PJ'} dans la région.")[:320],
            'scope': 'individual',
        })
    if pcs and not any(s.get('scope') == 'collective' for s in stakes if isinstance(s, dict)):
        stakes.append({
            'actorRef': str(pcs[0].get('id')),
            'playerCharacterId': str(pcs[0].get('id')),
            'text': str(plan.get('summary') or 'Tenir ensemble face à la pression locale sans perdre leurs attaches.')[:320],
            'scope': 'collective',
        })
    doc['personalStakes'] = stakes

    # Approaches: structured objects with reusable ids (possibilities, not an exhaustive action list).
    approaches: list[dict[str, Any]] = []
    raw_approaches = list(plan.get('openApproaches') or plan.get('approaches') or [])
    if not raw_approaches:
        raw_approaches = list(doc.get('openApproaches') or [])
    for beat in list(plan.get('beats') or [])[:4]:
        raw_approaches.append(beat if isinstance(beat, dict) else {'label': str(beat)})
    if plan.get('openingPressure'):
        raw_approaches.insert(0, {
            'label': str(plan.get('openingPressure'))[:240],
            'consequence': {
                'kind': 'cost_or_risk',
                'text': 'Engagement visible qui déplace l’attention locale.',
            },
        })
    seen_labels: set[str] = set()
    for idx, item in enumerate(raw_approaches[:8]):
        normalized = normalize_approach(item, scenario_id=scenario_id, idx=idx, seed=idx + 3)
        if not normalized:
            continue
        key = str(normalized.get('label') or '').casefold()
        if key in seen_labels:
            continue
        seen_labels.add(key)
        approaches.append(normalized)
    if len(approaches) < 2:
        for idx, fallback in enumerate([
            {
                'label': 'Approche publique sur le lieu central.',
                'consequence': {'kind': 'cost_or_risk', 'text': 'Gagne du temps visible mais attire une faction.'},
            },
            {
                'label': 'Approche discrète via un corridor secondaire.',
                'consequence': {'kind': 'possible', 'text': 'Préserve la discrétion au prix d’un risque de preuve perdue.'},
            },
        ]):
            normalized = normalize_approach(fallback, scenario_id=scenario_id, idx=20 + idx, seed=20 + idx)
            if normalized and str(normalized['label']).casefold() not in seen_labels:
                approaches.append(normalized)
    doc['openApproaches'] = approaches
    doc['approachPolicy'] = {
        'kind': 'prepared_possibilities',
        'exhaustive': False,
        'note': 'Les approches préparées sont des possibilités, jamais la liste exhaustive des actions autorisées.',
    }

    # Important NPCs from world cast ids; optional cast payload applied via sync helper.
    doc['importantNpcs'] = _important_npcs_from_world(doc, world_chars)
    if isinstance(npc_cast, dict):
        doc = sync_accepted_scenario_after_cast(doc, world_doc, npc_cast)

    # Playable places with structured opportunity objects (ids reusable).
    playable = []
    opportunity_rows = [
        {
            'id': str(a.get('id') or ''),
            'approachId': str(a.get('id') or ''),
            'label': str(a.get('label') or ''),
            'consequence': str(a.get('consequence') or ''),
            'consequenceKind': str(a.get('consequenceKind') or 'possible'),
        }
        for a in approaches[:4]
        if isinstance(a, dict)
    ]
    for pid in region_ids:
        place = world_places.get(str(pid)) or {}
        playable.append({
            'placeId': str(pid),
            'name': str(place.get('name') or ''),
            'disposition': str(place.get('summary') or '')[:400],
            'persistentElements': [
                x for x in [place.get('landmark'), *(place.get('resources') or [])] if x
            ][:6],
            'opportunities': deepcopy(opportunity_rows),
            'obstacles': list((doc.get('concretePuzzle') and [doc['concretePuzzle'].get('label')]) or [])[:3],
        })
    doc['playablePlaces'] = playable
    if isinstance(doc.get('concretePuzzle'), dict) and region_ids:
        doc['concretePuzzle']['placeId'] = doc.get('centralPlaceId') or region_ids[0]
    doc['cluesAndInfo'] = [str(x) for x in (plan.get('memorySeeds') or plan.get('npcHooks') or []) if str(x).strip()][:10]

    # Possible developments with causal act/ignore branches (or documented invariance).
    fronts = [f for f in (plan.get('fronts') or []) if isinstance(f, dict)]
    developments = [normalize_development(fr, scenario_id=scenario_id, idx=idx) for idx, fr in enumerate(fronts[:6])]
    # Preserve independent faction / NPC initiatives from the accepted world present state.
    present = world_doc.get('presentState') if isinstance(world_doc.get('presentState'), dict) else {}
    for idx, evo in enumerate(list(present.get('independentEvolutions') or [])[:4]):
        if not isinstance(evo, dict):
            continue
        developments.append(normalize_development(
            {
                'id': str(evo.get('id') or ''),
                'label': str(evo.get('text') or 'Initiative indépendante')[:240],
                'pressure': str(evo.get('text') or ''),
                'independentOfPlayers': True,
                'invariantReason': 'Initiative indépendante de faction/PNJ déjà présente dans le présent du monde.',
                'factionInitiative': str(evo.get('text') or '')[:240],
            },
            scenario_id=scenario_id,
            idx=100 + idx,
        ))
    if not developments:
        developments = [normalize_development(
            {
                'label': 'Pression locale',
                'ifPlayersAct': 'Les approches ouvertes modifient les lieux persistants.',
                'ifPlayersIgnore': 'Les horloges du présentState avancent sans les PJ.',
            },
            scenario_id=scenario_id,
            idx=0,
        )]
    doc['possibleDevelopments'] = developments
    doc['ifIgnored'] = {
        'summary': 'Si les PJ abandonnent, les pressions du présent et les fronts locaux évoluent sans réécrire les identités.',
        'developments': [d.get('ifPlayersIgnore') for d in developments][:4],
    }

    # Antagonist / puzzle only when fronts or plan warrant it — do not invent per region.
    if fronts:
        ant = str(doc.get('antagonistCharacterId') or '')
        if ant:
            doc['antagonist'] = {'characterId': ant, 'reason': 'Front pressure implies opposition', 'optional': False}
    else:
        doc.pop('antagonist', None)

    doc['prepTools'] = {
        'fronts': fronts[:6],
        'beats': list(plan.get('beats') or [])[:8],
        'causalThreadBinding': deepcopy(plan.get('causalThreadBinding') or {}),
        'note': 'Fronts and beats are preparation tools, not a mandatory script. Approaches are possibilities only.',
    }
    from branch_demo.open_situations import apply_dossier
    apply_dossier(doc, plan.get('openSituation') or {})
    doc['creativeProvenance'] = {
        'providerScenarioPlan': bool(plan),
        'provider': str(plan.get('provider') or ''),
        'model': str(plan.get('model') or ''),
        'integratedAt': _utc(),
    }
    return doc


def _important_npcs_from_world(scenario_doc: dict[str, Any], world_chars: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    important = []
    for cid in list(scenario_doc.get('castCharacterIds') or [])[:12]:
        char = world_chars.get(str(cid)) or {}
        important.append({
            'characterId': str(cid),
            'name': str(char.get('name') or ''),
            'objectives': list(char.get('objectives') or [])[:4],
            'knownInfo': list(char.get('knownInfo') or [])[:6],
            'secrets': list(char.get('secrets') or [])[:4],
        })
    return important


def _match_cast_update_target(
    characters: list[dict[str, Any]],
    update: dict[str, Any],
) -> tuple[dict[str, Any] | None, str]:
    """Match cast enrichments by id first; name only when unique. Never clobber ambiguous names."""
    uid = str(update.get('id') or update.get('characterId') or '').strip()
    by_id = {str(c.get('id')): c for c in characters if isinstance(c, dict) and c.get('id')}
    if uid:
        return (by_id[uid], 'id') if uid in by_id else (None, 'unmatched_id')
    name = str(update.get('name') or '').strip()
    if not name:
        return None, 'unmatched'
    hits = [c for c in characters if isinstance(c, dict) and str(c.get('name') or '').casefold() == name.casefold()]
    if len(hits) == 1:
        return hits[0], 'unique_name'
    if len(hits) > 1:
        return None, 'ambiguous_name'
    return None, 'unmatched'


def sync_accepted_scenario_after_cast(
    scenario_doc: dict[str, Any],
    world_doc: dict[str, Any],
    npc_cast: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Refresh scenario cast facts from world after npc_and_cast without changing identity ids."""
    doc = deepcopy(scenario_doc)
    characters = [c for c in (world_doc.get('characters') or []) if isinstance(c, dict)]
    world_chars = {str(c.get('id')): c for c in characters}
    cast_ids = [str(x) for x in (doc.get('castCharacterIds') or []) if str(x).strip()]
    important = _important_npcs_from_world(doc, world_chars)
    by_important = {str(row.get('characterId')): idx for idx, row in enumerate(important) if row.get('characterId')}
    match_log: list[dict[str, Any]] = []
    if isinstance(npc_cast, dict):
        for upd in list(npc_cast.get('npcUpdates') or [])[:12]:
            if not isinstance(upd, dict):
                continue
            target, how = _match_cast_update_target(characters, upd)
            match_log.append({
                'name': str(upd.get('name') or ''),
                'id': str(upd.get('id') or ''),
                'match': how,
                'characterId': str((target or {}).get('id') or ''),
            })
            if target is None:
                # Ambiguous or unmatched updates must not rewrite another character.
                continue
            cid = str(target.get('id') or '')
            row = {
                'characterId': cid,
                'name': str(target.get('name') or upd.get('name') or ''),
                'objectives': list(dict.fromkeys(
                    list(target.get('objectives') or [])
                    + ([str(upd.get('agenda') or '')] if upd.get('agenda') else [])
                ))[:4],
                'knownInfo': list(dict.fromkeys(
                    list(target.get('knownInfo') or [])
                    + ([str(upd.get('hook') or '')] if upd.get('hook') else [])
                ))[:6],
                # Preserve prior secrets and rights; append only newly provided secret text.
                'secrets': list(dict.fromkeys(
                    list(target.get('secrets') or [])
                    + ([str(upd.get('secret') or '')] if upd.get('secret') else [])
                ))[:4],
                'source': 'provider_npc_cast',
            }
            if cid in by_important:
                important[by_important[cid]] = row
            else:
                by_important[cid] = len(important)
                important.append(row)
                if cid not in cast_ids:
                    cast_ids.append(cid)
        for newbie in list(npc_cast.get('newNpcs') or [])[:6]:
            if not isinstance(newbie, dict):
                continue
            target, how = _match_cast_update_target(characters, newbie)
            match_log.append({
                'name': str(newbie.get('name') or ''),
                'id': str(newbie.get('id') or ''),
                'match': how or 'new',
                'characterId': str((target or {}).get('id') or ''),
            })
            if target is None:
                continue
            cid = str(target.get('id') or '')
            if cid in by_important:
                # Already cited: refresh without changing id.
                prev = important[by_important[cid]]
                prev['objectives'] = list(dict.fromkeys(list(prev.get('objectives') or []) + (
                    [str(newbie.get('agenda') or '')] if newbie.get('agenda') else []
                )))[:4]
                prev['knownInfo'] = list(dict.fromkeys(list(prev.get('knownInfo') or []) + (
                    [str(newbie.get('hook') or '')] if newbie.get('hook') else []
                )))[:6]
                prev['secrets'] = list(dict.fromkeys(list(prev.get('secrets') or []) + (
                    [str(newbie.get('secret') or '')] if newbie.get('secret') else []
                )))[:4]
                continue
            important.append({
                'characterId': cid,
                'name': str(target.get('name') or newbie.get('name') or ''),
                'objectives': [str(newbie.get('agenda') or '')] if newbie.get('agenda') else list(target.get('objectives') or [])[:4],
                'knownInfo': [str(newbie.get('hook') or '')] if newbie.get('hook') else list(target.get('knownInfo') or [])[:6],
                'secrets': list(dict.fromkeys(list(target.get('secrets') or []) + (
                    [str(newbie.get('secret') or '')] if newbie.get('secret') else []
                )))[:4],
                'source': 'provider_npc_cast_new',
            })
            by_important[cid] = len(important) - 1
            if cid not in cast_ids:
                cast_ids.append(cid)
    doc['castCharacterIds'] = cast_ids
    doc['importantNpcs'] = important
    doc['castSync'] = {
        'updatedAt': _utc(),
        'matches': match_log[:20],
        'castCount': len(cast_ids),
    }
    return doc


def project_knowledge_for_capability(
    world_doc: dict[str, Any],
    character_id: str,
    *,
    capability: Any = None,
) -> dict[str, Any]:
    """Secrets only when capability frontier authorizes (operator/GM scopes or self actor)."""
    role = str(getattr(capability, 'role', '') or '')
    actor_id = str(getattr(capability, 'actor_id', '') or getattr(capability, 'actorId', '') or '')
    scopes = set(getattr(capability, 'scopes', ()) or [])
    is_operator = role == 'operator' or '*' in scopes or 'view:canonical' in scopes and role in {'operator', 'human_gm', 'gm'}
    # Player tokens with only view:player must not read others' secrets even if they pass character_id.
    if role in {'player', ''} and 'view:canonical' not in scopes and '*' not in scopes:
        return actor_knowledge_slice(
            world_doc, character_id,
            viewer_actor_id=actor_id,
            viewer_role='player',
            include_gm_secrets=False,
        )
    if is_operator or role in {'operator', 'human_gm', 'gm', 'gm_presenter'}:
        return actor_knowledge_slice(
            world_doc, character_id,
            viewer_role='gm_presenter',
            include_gm_secrets=True,
        )
    return actor_knowledge_slice(
        world_doc, character_id,
        viewer_actor_id=actor_id,
        viewer_role=role,
        include_gm_secrets=False,
    )


def _default_world_choice_fields(setting: str, intent: dict[str, Any]) -> dict[str, str]:
    """Resolved table defaults for physical world laws (not player activity)."""
    from branch_demo.launch_game_generation import (
        DEFAULT_MAGIC_BY_SETTING,
        DEFAULT_TECH_BY_SETTING,
        ERA_DEFAULTS,
        SETTING_TO_WORLD_GENRE,
    )
    setting_key = str(setting or 'unspecified')
    game_types = set(intent.get('gameTypes') or [])
    horror = 'psychological' if 'horror' in game_types else 'none'
    if 'horror' in game_types:
        tone = 'paranoid'
    elif setting_key == 'fantasy':
        tone = 'mystic'
    elif setting_key in {'unspecified', ''}:
        tone = 'unspecified'
    else:
        tone = 'heroic'
    secrecy = 'hidden_orders' if {'investigation', 'horror'} & game_types else 'open'
    return {
        'genre': SETTING_TO_WORLD_GENRE.get(setting_key, setting_key),
        'era': str(intent.get('era') or ERA_DEFAULTS.get(setting_key) or 'unspecified'),
        'techLevel': DEFAULT_TECH_BY_SETTING.get(setting_key, 'unspecified'),
        'magicLevel': DEFAULT_MAGIC_BY_SETTING.get(setting_key, 'unspecified'),
        'tone': tone,
        'horrorMode': horror,
        'secrecy': secrecy,
    }


def _merge_missing_frame_fields(frame: dict[str, Any], defaults: dict[str, str]) -> dict[str, Any]:
    """Complete only absent frame fields; never overwrite authored World Studio values."""
    out = dict(frame or {})
    for key, value in defaults.items():
        if not str(out.get(key) or '').strip():
            out[key] = value
    return out


def _authored_geography_names(game: dict[str, Any], foundry: dict[str, Any]) -> set[str]:
    names: set[str] = set()
    for row in list(game.get('places') or []) + list(game.get('locations') or []) + list(foundry.get('regions') or []):
        if isinstance(row, dict):
            label = str(row.get('name') or row.get('label') or '').strip()
            if label:
                names.add(label.casefold())
    for label in list(game.get('startingLocations') or []):
        token = str(label or '').strip()
        if token:
            names.add(token.casefold())
    return names


def _geography_seed_count(game: dict[str, Any], foundry: dict[str, Any]) -> int:
    """Approximate distinct geography seeds already supplied by the pack."""
    return len(_authored_geography_names(game, foundry))


def _authored_factions(game: dict[str, Any], foundry: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for src in (foundry.get('factions'), game.get('factions'), game.get('institutions')):
        for row in list(src or []):
            if isinstance(row, dict) and str(row.get('name') or '').strip():
                rows.append(row)
    return rows


def _pack_sections_complete(game: dict[str, Any], foundry: dict[str, Any], *, extent: str) -> bool:
    """True only when structural geography + society sections are already present.

    A summary or a few startingLocations alone never counts as a complete studio pack.
    """
    needed = int((COMPLEXITY_BLUEPRINTS.get(extent) or COMPLEXITY_BLUEPRINTS['medium']).get('regions') or 4)
    return _geography_seed_count(game, foundry) >= needed and len(_authored_factions(game, foundry)) >= 1


def _frame_result_from_selected_pack(
    world_snap: dict[str, Any],
    game: dict[str, Any],
    *,
    resolved: dict[str, str],
    extent: str,
    seed: int,
) -> dict[str, Any]:
    """Reuse authored pack data; generate only sections that are truly missing."""
    game = deepcopy(game) if isinstance(game, dict) else {}
    foundry = game.get('worldFoundry') if isinstance(game.get('worldFoundry'), dict) else {}
    if not foundry and isinstance(world_snap.get('worldFoundry'), dict):
        foundry = deepcopy(world_snap['worldFoundry'])
        game['worldFoundry'] = foundry
    pack_frame = game.get('frame') if isinstance(game.get('frame'), dict) else {}
    frame = _merge_missing_frame_fields(pack_frame, resolved)
    game['frame'] = frame
    title = str(world_snap.get('title') or game.get('title') or f"Prepared world ({resolved['genre']}/{extent})")
    pack_id = str(world_snap.get('id') or game.get('id') or f'generated_world_{seed}')
    authored_regions = [r for r in list(foundry.get('regions') or []) if isinstance(r, dict)]
    authored_factions = _authored_factions(game, foundry)
    sections_complete = _pack_sections_complete(game, foundry, extent=extent)

    if sections_complete:
        if not str(game.get('summary') or '').strip() and foundry.get('premise'):
            game['summary'] = str(foundry.get('premise'))
        return {
            'record': {
                'id': pack_id,
                'title': title,
                'game': game,
            },
            'preview': {
                'title': title,
                'genre': resolved['genre'],
                'premise': str(foundry.get('premise') or game.get('summary') or world_snap.get('summary') or ''),
                'regions': list(authored_regions),
                'factions': list(authored_factions),
                'worldTimeline': list(foundry.get('worldTimeline') or []),
                'adventureSeeds': list(foundry.get('adventureSeeds') or []),
                'pillars': list(foundry.get('pillars') or []),
                'invariants': list(foundry.get('invariants') or []),
            },
            'completion': {'generatedSections': [], 'preserved': ['places', 'factions', 'frame', 'npcs', 'context']},
        }

    # Partial library / author pack: generate missing geography/society under pack+table constraints.
    generated = generate_world_frame({
        'seed': seed,
        'complexityLevel': str(frame.get('complexityLevel') or extent),
        'genre': resolved['genre'],
        'era': resolved['era'],
        'tone': resolved['tone'],
        'magicLevel': resolved['magicLevel'],
        'techLevel': resolved['techLevel'],
        'horrorMode': resolved['horrorMode'],
        'secrecy': resolved['secrecy'],
        'detailDepth': str(frame.get('detailDepth') or 'table_ready'),
        'title': title,
        'description': str(game.get('summary') or world_snap.get('summary') or world_snap.get('description') or ''),
        'language': str(frame.get('language') or world_snap.get('language') or 'fr'),
    })
    gen_record = generated.get('record') if isinstance(generated.get('record'), dict) else {}
    gen_game = gen_record.get('game') if isinstance(gen_record.get('game'), dict) else {}
    gen_preview = generated.get('preview') if isinstance(generated.get('preview'), dict) else {}
    gen_foundry = gen_game.get('worldFoundry') if isinstance(gen_game.get('worldFoundry'), dict) else {}

    merged_game = deepcopy(gen_game) if gen_game else {}
    merged_frame = _merge_missing_frame_fields(
        merged_game.get('frame') if isinstance(merged_game.get('frame'), dict) else {},
        resolved,
    )
    for key, value in pack_frame.items():
        if str(value or '').strip():
            merged_frame[key] = value
    merged_game['frame'] = merged_frame

    # Preserve authored fragments (never overwrite with generated copies).
    for key in ('places', 'locations', 'startingLocations', 'npcs', 'locationAliases', 'hooks', 'sceneTags', 'startingInventory', 'characterOptions', 'milieuFacts', 'generationParams'):
        if game.get(key):
            merged_game[key] = deepcopy(game.get(key))
    if game.get('summary'):
        merged_game['summary'] = game.get('summary')

    known_names = _authored_geography_names(game, foundry)
    needed_regions = int((COMPLEXITY_BLUEPRINTS.get(extent) or COMPLEXITY_BLUEPRINTS['medium']).get('regions') or 4)
    merged_regions: list[dict[str, Any]] = list(authored_regions)
    generated_region_names: list[str] = []
    for row in list(gen_preview.get('regions') or gen_foundry.get('regions') or []):
        if not isinstance(row, dict):
            continue
        name = str(row.get('name') or '').strip()
        if not name or name.casefold() in known_names:
            continue
        # Anchor generated regions to existing society/places when the pack already has starts.
        if game.get('startingLocations') and not row.get('anchor'):
            anchor = str((game.get('startingLocations') or [''])[len(merged_regions) % max(1, len(game.get('startingLocations') or []))] or '')
            if anchor:
                row = dict(row)
                row['anchor'] = anchor
                summary_bits = [str(row.get('function') or ''), str(row.get('pressure') or '')]
                row['function'] = str(row.get('function') or f'pressure around {anchor}')
                if not row.get('landmark'):
                    row['landmark'] = f'Approach from {anchor}'
        merged_regions.append(row)
        known_names.add(name.casefold())
        generated_region_names.append(name)
        if len(known_names) >= needed_regions and len(merged_regions) >= needed_regions:
            break
    # Ensure starting locations appear as region seeds when foundry had none.
    for label in list(game.get('startingLocations') or []):
        token = str(label or '').strip()
        if not token:
            continue
        if token.casefold() in {str(r.get('name') or '').casefold() for r in merged_regions if isinstance(r, dict)}:
            continue
        # startingLocations become places in build_world_document_from_frame; keep regions for fill only.

    merged_factions: list[dict[str, Any]] = list(authored_factions)
    known_faction_names = {str(f.get('name') or '').casefold() for f in merged_factions}
    generated_faction_names: list[str] = []
    for row in list(gen_preview.get('factions') or gen_foundry.get('factions') or []):
        if not isinstance(row, dict):
            continue
        name = str(row.get('name') or '').strip()
        if not name or name.casefold() in known_faction_names:
            continue
        row = dict(row)
        # Anchor institutions to an authored starting place when available.
        starts = [str(x) for x in (game.get('startingLocations') or []) if str(x).strip()]
        if starts and not row.get('placeId') and not row.get('signatureLocation'):
            row['signatureLocation'] = starts[len(merged_factions) % len(starts)]
        merged_factions.append(row)
        known_faction_names.add(name.casefold())
        generated_faction_names.append(name)
        if len(merged_factions) >= max(1, int((COMPLEXITY_BLUEPRINTS.get(extent) or {}).get('factions') or 1)):
            break

    base_foundry = merged_game.get('worldFoundry') if isinstance(merged_game.get('worldFoundry'), dict) else {}
    merged_foundry = {**base_foundry, **deepcopy(foundry)}
    merged_foundry['regions'] = merged_regions
    merged_foundry['factions'] = merged_factions
    if game.get('summary') and not merged_foundry.get('premise'):
        merged_foundry['premise'] = str(game.get('summary'))
    # Keep authored pillars/invariants/hooks context when present.
    for key in ('pillars', 'invariants', 'adventureSeeds', 'worldTimeline', 'gmTruths', 'guardrails'):
        if foundry.get(key):
            merged_foundry[key] = deepcopy(foundry.get(key))
    merged_game['worldFoundry'] = merged_foundry

    generated_sections: list[str] = []
    if generated_region_names or (_geography_seed_count(game, foundry) < needed_regions and merged_regions):
        generated_sections.append('geography')
    if generated_faction_names or not authored_factions:
        generated_sections.append('institutions')
    if not pack_frame:
        generated_sections.append('frame_defaults')

    preview = {
        'title': title,
        'genre': resolved['genre'],
        'premise': str(
            foundry.get('premise')
            or game.get('summary')
            or world_snap.get('summary')
            or gen_preview.get('premise')
            or ''
        ),
        'regions': merged_regions,
        'factions': merged_factions,
        'worldTimeline': list(foundry.get('worldTimeline') or gen_preview.get('worldTimeline') or [])[:12],
        'adventureSeeds': list(foundry.get('adventureSeeds') or gen_preview.get('adventureSeeds') or [])[:8],
        'pillars': list(foundry.get('pillars') or gen_preview.get('pillars') or []),
        'invariants': list(foundry.get('invariants') or gen_preview.get('invariants') or []),
    }
    return {
        'record': {
            'id': pack_id,
            'title': title,
            'game': merged_game,
        },
        'preview': preview,
        'completion': {
            'generatedSections': generated_sections,
            'generatedRegionNames': generated_region_names[:12],
            'generatedFactionNames': generated_faction_names[:12],
            'preservedStartingLocations': list(game.get('startingLocations') or [])[:8],
            'preservedNpcNames': [
                str(n.get('name') or '') for n in (game.get('npcs') or []) if isinstance(n, dict)
            ][:12],
        },
    }


def _world_doc_from_session_content(state: dict[str, Any], *, seed: int) -> dict[str, Any]:
    """Build a durable world document from the selected pack + resolved table choices.

    Uses World Studio data already present in ``content.world.gameSnapshot`` so the
    accepted world matches the launch pack (era / tech / magic / places). Partial
    packs are completed from known constraints without discarding authored ids.
    """
    content = state.get('content') if isinstance(state.get('content'), dict) else {}
    world_snap = content.get('world') if isinstance(content.get('world'), dict) else {}
    game = world_snap.get('gameSnapshot') if isinstance(world_snap.get('gameSnapshot'), dict) else {}
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    intent = config.get('launchIntent') if isinstance(config.get('launchIntent'), dict) else {}
    pack_frame = game.get('frame') if isinstance(game.get('frame'), dict) else {}
    genre = str(
        pack_frame.get('genre')
        or intent.get('settingGenre')
        or game.get('genre')
        or world_snap.get('genre')
        or 'unspecified'
    )
    extent = str(
        pack_frame.get('complexityLevel')
        or config.get('worldComplexity')
        or (state.get('meta') or {}).get('worldComplexity')
        or 'medium'
    ) or 'medium'
    # Studio complexityLevel values (major/extended/…) are valid blueprint keys when present.
    extent_for_doc = extent if extent in COMPLEXITY_BLUEPRINTS else 'medium'
    from branch_demo.historical_dossier import request_from_state, build_documented_world
    historical, dossier = request_from_state(state)
    if historical:
        return build_documented_world(dossier, extent=extent_for_doc,
                                      language=str(config.get('language') or 'fr'),
                                      title=str(world_snap.get('title') or ''))
    resolved = _default_world_choice_fields(str(intent.get('settingGenre') or genre), intent)
    # Pack frame wins for physical laws already baked by World Studio / author.
    for key in ('genre', 'era', 'techLevel', 'magicLevel', 'tone', 'horrorMode', 'secrecy'):
        if str(pack_frame.get(key) or '').strip():
            resolved[key] = str(pack_frame.get(key))
    resolved['genre'] = str(resolved.get('genre') or genre)
    frame_result = _frame_result_from_selected_pack(
        world_snap, game, resolved=resolved, extent=extent_for_doc, seed=seed,
    )
    world_doc = build_world_document_from_frame(
        frame_result, extent=extent_for_doc, seed=seed, genre=resolved['genre'],
    )
    completion = frame_result.get('completion') if isinstance(frame_result.get('completion'), dict) else {}
    if completion:
        world_doc['packCompletion'] = deepcopy(completion)
    # Ensure constraints carry the table/pack physical choices explicitly.
    constraints = world_doc.get('constraints') if isinstance(world_doc.get('constraints'), dict) else {}
    constraints.update({
        'genre': resolved['genre'],
        'era': resolved['era'],
        'techLevel': resolved['techLevel'],
        'magicLevel': resolved['magicLevel'],
        'tone': resolved['tone'],
        'secrecy': resolved['secrecy'],
        'extent': extent_for_doc,
        # Activity is recorded for scenario prep but does not rewrite physical laws.
        'activityTypes': list(intent.get('gameTypes') or []),
    })
    world_doc['constraints'] = constraints
    tech_block = (world_doc.get('categories') or {}).get('technologies') if isinstance(world_doc.get('categories'), dict) else None
    if isinstance(tech_block, dict):
        tech_block['summary'] = (
            f"Tech/magic posture: tech={resolved['techLevel']}, "
            f"magic={resolved['magicLevel']}, era={resolved['era']}."
        )
    # Preserve authored NPC population from the pack when larger than generated cast.
    pack_npcs = [n for n in (game.get('npcs') or []) if isinstance(n, dict)]
    if len(pack_npcs) > len(world_doc.get('characters') or []):
        places = world_doc.get('places') or []
        characters = []
        for idx, npc in enumerate(pack_npcs):
            name = str(npc.get('name') or f'Character {idx + 1}')
            place_id, place_issue = _resolve_entity_place_id(npc, places, fallback_index=idx)
            characters.append({
                'id': str(npc.get('id') or stable_id('char', world_doc['worldId'], name, digest=f'{seed + 120 + idx:x}')),
                'name': name,
                'role': str(npc.get('role') or 'witness'),
                'summary': str(npc.get('summary') or npc.get('biography') or '')[:800],
                'placeId': place_id,
                'secrets': list(npc.get('secrets') or [])[:6],
                'knownInfo': list(npc.get('knownInfo') or npc.get('known_info') or [])[:8],
                'genre': resolved['genre'],
                **({'placeRefUnresolved': True} if place_issue else {}),
            })
        world_doc['characters'] = characters
        world_doc['categories']['characters'] = {
            'summary': f'{len(characters)} characterized figures retained from session pack.',
            'entries': [{'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')} for c in characters],
        }
    # Also fold session actors that are NPCs into the world cast without truncating.
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    existing_ids = {str(c.get('id')) for c in (world_doc.get('characters') or []) if isinstance(c, dict)}
    places = world_doc.get('places') or []
    for idx, npc in enumerate(actors.get('npcs') or []):
        if not isinstance(npc, dict):
            continue
        nid = str(npc.get('id') or '')
        name = str(npc.get('name') or '')
        if nid and nid in existing_ids:
            continue
        place_id, place_issue = _resolve_entity_place_id(npc, places, fallback_index=idx)
        world_doc['characters'].append({
            'id': nid or stable_id('char', world_doc['worldId'], name or f'npc-{idx}', digest=f'{seed + 500 + idx:x}'),
            'name': name or f'NPC {idx + 1}',
            'role': str(npc.get('role') or 'witness'),
            'summary': str(npc.get('biography') or npc.get('summary') or '')[:800],
            'placeId': place_id,
            'secrets': [str(npc.get('secret') or '')] if npc.get('secret') else list(npc.get('secrets') or [])[:6],
            'knownInfo': list(npc.get('knownInfo') or [])[:8],
            'genre': resolved['genre'],
            **({'placeRefUnresolved': True} if place_issue else {}),
        })
        existing_ids.add(str(world_doc['characters'][-1]['id']))
    world_doc['categories']['characters']['entries'] = [
        {'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')}
        for c in world_doc['characters'] if isinstance(c, dict)
    ]
    world_doc['categories']['characters']['summary'] = f"{len(world_doc['characters'])} characterized figures; prompt batches select subsets without truncating storage."
    return world_doc


def _faction_agenda(fac: dict[str, Any]) -> str:
    """Read faction purpose from agenda or legacy aim."""
    return str(fac.get('agenda') or fac.get('aim') or fac.get('goal') or '').strip()


def normalize_and_validate_place_routes(world_doc: dict[str, Any]) -> dict[str, Any]:
    """Normalize route destinations; distinguish resolved / unexplored / broken."""
    doc = world_doc if isinstance(world_doc, dict) else {}
    places = [p for p in (doc.get('places') or []) if isinstance(p, dict)]
    by_id = {str(p.get('id') or ''): p for p in places if p.get('id')}
    by_name = {str(p.get('name') or '').casefold(): p for p in places if p.get('name')}
    issues: list[dict[str, str]] = []
    for place in places:
        routes = place.get('routes') if isinstance(place.get('routes'), list) else []
        normalized = []
        for route in routes:
            if not isinstance(route, dict):
                continue
            row = dict(route)
            dest = str(row.get('toPlaceId') or row.get('to') or row.get('placeId') or row.get('destination') or '').strip()
            explicit_unexplored = bool(row.get('unexplored')) or str(row.get('destinationStatus') or '') == 'unexplored'
            if not dest:
                row['destinationStatus'] = 'broken'
                issues.append({
                    'kind': 'route_missing_destination',
                    'placeId': str(place.get('id') or ''),
                    'detail': 'route has no destination token',
                })
            elif dest in by_id:
                row['toPlaceId'] = dest
                row['to'] = str(by_id[dest].get('name') or dest)
                row['destinationStatus'] = 'resolved'
            elif dest.casefold() in by_name:
                target = by_name[dest.casefold()]
                row['toPlaceId'] = str(target.get('id') or '')
                row['to'] = str(target.get('name') or dest)
                row['destinationStatus'] = 'resolved'
            elif explicit_unexplored:
                row['destinationStatus'] = 'unexplored'
                row['to'] = dest
            else:
                row['destinationStatus'] = 'broken'
                row['to'] = dest
                issues.append({
                    'kind': 'route_broken_destination',
                    'placeId': str(place.get('id') or ''),
                    'destination': dest,
                    'detail': 'destination is neither an accepted place nor marked unexplored',
                })
            normalized.append(row)
        place['routes'] = normalized
    doc['routeValidation'] = {
        'ok': not issues,
        'issues': issues[:24],
        'validatedAt': _utc(),
    }
    return doc


def _playable_region_templates(genre: str) -> dict[str, str]:
    """Frame defaults; names and places come from accepted world facts."""
    g = str(genre or 'unspecified')
    if g in {'hard_science', 'science_fiction', 'cyberpunk', 'transhuman_scifi', 'grim_scifi'}:
        return {
            'duration': 'one pressurization window (about twelve minutes)',
            'access': 'only while the local airlock cycle is green',
            'ordinaryUse': 'crew relief, hand-offs and scheduled deliveries during the cycle',
            'routine': 'works the cycle board and logs who passes during their shift',
            'factReason': 'stood the duty board for that cycle window',
            'factPattern': (
                'On {link}, {witness} keeps the cycle board between {from_place} and {to_place}: '
                'who used the passage on their shift is logged and can be asked for a meeting, a delivery, or a missing hand-off.'
            ),
        }
    if g in {'realistic', 'steampunk', 'unspecified', 'none', 'unknown', ''}:
        return {
            'duration': 'one scheduled crossing (about twenty minutes)',
            'access': 'only while the passage window is open',
            'ordinaryUse': 'workers, messengers and deliveries on the posted timetable',
            'routine': 'keeps the crossing register and watches the approach',
            'factReason': 'kept the crossing register for that window',
            'factPattern': (
                'On {link}, {witness} keeps the crossing register between {from_place} and {to_place}: '
                'who passed on their window is written down and can be used to find someone, set a rendezvous, or confirm a delivery.'
            ),
        }
    return {
        'duration': 'half a watch on foot',
        'access': 'only while the ford / gate remains passable',
        'ordinaryUse': 'porters, watch relief and parcels moving between the two sites',
        'routine': 'watches the approach and notes who uses the crossing',
        'factReason': 'stood watch over the crossing for that half-watch',
        'factPattern': (
            'On {link}, {witness} watches the crossing between {from_place} and {to_place}: '
            'who used it on their watch is known locally and can help locate someone, arrange a meeting, or track a delivery.'
        ),
    }


def _place_indexes(world_doc: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict)]
    by_id = {str(p.get('id') or ''): p for p in places if p.get('id')}
    by_name = {str(p.get('name') or '').casefold(): p for p in places if p.get('name')}
    return by_id, by_name


def _resolve_place_ref(
    token: str,
    by_id: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    raw = str(token or '').strip()
    if not raw:
        return None
    if raw in by_id:
        return by_id[raw]
    return by_name.get(raw.casefold())


def _route_endpoints_resolved(
    *,
    origin_place: dict[str, Any],
    route: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    by_name: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str]:
    """Resolve both ends by id/name before reading duration or access."""
    dest_token = str(
        route.get('toPlaceId') or route.get('to') or route.get('placeId') or route.get('destination') or ''
    ).strip()
    origin = origin_place if origin_place.get('id') else None
    if not origin:
        origin_token = str(route.get('fromPlaceId') or route.get('from') or '').strip()
        origin = _resolve_place_ref(origin_token, by_id, by_name)
    dest = _resolve_place_ref(dest_token, by_id, by_name)
    explicit_unexplored = bool(route.get('unexplored')) or str(route.get('destinationStatus') or '') == 'unexplored'
    if origin and dest:
        status = 'resolved'
    elif origin and explicit_unexplored and dest_token:
        status = 'unexplored'
    elif origin and dest_token:
        status = 'broken'
    else:
        status = 'broken'
    return origin, dest, status


def _pair_ids(a: dict[str, Any] | None, b: dict[str, Any] | None) -> frozenset[str]:
    return frozenset(str(x.get('id') or '') for x in (a, b) if isinstance(x, dict) and x.get('id'))


def _iter_established_routes(
    world_doc: dict[str, Any],
    *,
    foundry: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Author/place routes first, then foundry proposals — each with resolved endpoints."""
    by_id, by_name = _place_indexes(world_doc)
    rows: list[dict[str, Any]] = []
    for place in world_doc.get('places') or []:
        if not isinstance(place, dict):
            continue
        for route in place.get('routes') or []:
            if not isinstance(route, dict):
                continue
            origin, dest, status = _route_endpoints_resolved(
                origin_place=place, route=route, by_id=by_id, by_name=by_name,
            )
            route_authored = bool(
                route.get('authorProvided')
                or str(route.get('source') or '') in {'author', 'pack', 'authored'}
            )
            route_foundry = str(route.get('source') or '') in {
                'provider_world_foundry', 'foundry', 'world_foundry',
            }
            if route_authored:
                priority, source = 0, 'author'
            elif route_foundry:
                priority, source = 2, 'foundry'
            else:
                priority, source = 1, 'place'
            rows.append({
                'origin': origin,
                'destination': dest,
                'status': status,
                'distance': route.get('distance') or route.get('duration'),
                'accessCondition': route.get('accessCondition') or route.get('access'),
                'ordinaryUse': route.get('ordinaryUse'),
                'priority': priority,
                'source': source,
                'raw': route,
            })
    if isinstance(foundry, dict):
        for geo in list(foundry.get('geography') or []):
            if not isinstance(geo, dict):
                continue
            origin = _resolve_place_ref(str(geo.get('name') or geo.get('id') or ''), by_id, by_name)
            if origin is None:
                # Origin itself unknown — keep proposal reparable, do not invent a place.
                continue
            for route in list(geo.get('routes') or []):
                if not isinstance(route, dict):
                    continue
                _origin, dest, status = _route_endpoints_resolved(
                    origin_place=origin, route=route, by_id=by_id, by_name=by_name,
                )
                rows.append({
                    'origin': origin,
                    'destination': dest,
                    'status': status,
                    'distance': route.get('distance') or route.get('duration'),
                    'accessCondition': route.get('accessCondition') or route.get('access'),
                    'ordinaryUse': route.get('ordinaryUse'),
                    'priority': 2,
                    'source': 'foundry',
                    'raw': route,
                })
    # Priority 0 is author — must not fall through `or 99` (0 is falsy).
    rows.sort(key=lambda r: int(r['priority']) if r.get('priority') is not None else 99)
    return rows


def _travel_from_resolved_route(route_row: dict[str, Any], tmpl: dict[str, str]) -> dict[str, str]:
    return {
        'duration': str(route_row.get('distance') or tmpl['duration']),
        'accessCondition': str(route_row.get('accessCondition') or tmpl['access']),
        'ordinaryUse': str(route_row.get('ordinaryUse') or tmpl['ordinaryUse']),
    }


def _explicit_travel_token(value: Any) -> str:
    return str(value or '').strip()


def _merge_travel_for_pair(
    *,
    world_doc: dict[str, Any],
    foundry: dict[str, Any] | None,
    pair: frozenset[str],
    tmpl: dict[str, str],
) -> tuple[dict[str, str], str, dict[str, str]]:
    """Preserve explicit higher-priority fields; fill gaps from lower sources.

    Priority order is already encoded in ``_iter_established_routes``
    (author → place → foundry). Genre defaults fill only still-empty fields.
    """
    travel = {
        'duration': tmpl['duration'],
        'accessCondition': tmpl['access'],
        'ordinaryUse': tmpl['ordinaryUse'],
    }
    provenance = {
        'duration': 'genre_default',
        'accessCondition': 'genre_default',
        'ordinaryUse': 'genre_default',
    }
    for row in _iter_established_routes(world_doc, foundry=foundry):
        if row.get('status') != 'resolved':
            continue
        if _pair_ids(row.get('origin'), row.get('destination')) != pair:
            continue
        source = str(row.get('source') or 'resolved_route')
        candidates = {
            'duration': _explicit_travel_token(row.get('distance')),
            'accessCondition': _explicit_travel_token(row.get('accessCondition')),
            'ordinaryUse': _explicit_travel_token(row.get('ordinaryUse')),
        }
        for field, explicit in candidates.items():
            if not explicit:
                continue
            if provenance[field] != 'genre_default':
                # Higher-priority source already set this field.
                continue
            travel[field] = explicit
            provenance[field] = source
    # Primary travelSource: first non-genre field source, else genre_default.
    primary = next(
        (provenance[f] for f in ('duration', 'accessCondition', 'ordinaryUse') if provenance[f] != 'genre_default'),
        'genre_default',
    )
    return travel, primary, provenance


def _usage_witness_profile(ordinary_use: str, tmpl: dict[str, str]) -> dict[str, Any]:
    """Derive routine / fact framing from accepted ordinary use (not genre alone)."""
    use = str(ordinary_use or '').casefold()
    # Specific practice phrases first — an institution named « Conseil … » must not
    # reclassify a ledger/allotment/mess usage as a council invitation.
    if any(token in use for token in (
        'ledger', 'account', 'facture', 'invoice', 'market', 'marché', 'wage', 'pay window',
        'spare-part', 'spare part', 'cargo book', 'compte', 'settlement',
    )):
        return {
            'routine': 'posts the economic ledger and notes who settled accounts during the pay window',
            'factReason': 'kept the ledger for that pay window',
            'factPattern': (
                'On {link}, {witness} keeps the ledger between {from_place} and {to_place}: '
                'who settled, owed or collected on their window is recorded and can clear a debt, '
                'confirm a payment, or find who still holds a credit.'
            ),
            'roleHints': ('clerk', 'bookkeeper', 'merchant', 'trader', 'cashier', 'factor', 'compt'),
            'institutionHints': ('guild', 'market', 'bureau', 'comptoir', 'syndicate', 'dock', 'company'),
            'initiativeHints': ('clear a debt', 'confirm a payment', 'find who holds a credit'),
            'usageKind': 'economic_ledger',
            'practiceKind': 'economic',
        }
    if any(token in use for token in (
        'ration', 'water allotment', 'allotment', 'garden shift', 'jardin', 'recycling',
        'chore', 'domestic', 'laundry', 'lessive', 'hearth', 'foyer',
    )):
        return {
            'routine': 'records the household allotment and who traded chores during the domestic window',
            'factReason': 'kept the allotment slate for that domestic turn',
            'factPattern': (
                'On {link}, {witness} keeps the allotment slate between {from_place} and {to_place}: '
                'who traded water, garden time or chores on their turn is written down and can settle a share, '
                'confirm a swap, or find who still owes a domestic duty.'
            ),
            'roleHints': ('steward', 'gardener', 'caretaker', 'house', 'domestic', 'allotment', 'warden'),
            'institutionHints': ('household', 'allotment', 'garden', 'ward', 'commune', 'foyer'),
            'initiativeHints': ('settle a share', 'confirm a chore swap', 'find who owes a domestic duty'),
            'usageKind': 'domestic_allotment',
            'practiceKind': 'domestic',
        }
    if any(token in use for token in (
        'mess', 'canteen', 'réfectoire', 'refectory', 'shared meal', 'repas partagé',
        'shared sitting', 'neighbor', 'voisin', 'watch circle', 'cercle de veille', 'gossip',
    )):
        return {
            'routine': 'hosts the shared table and notes who sat together during the social window',
            'factReason': 'kept the mess roster for that shared sitting',
            'factPattern': (
                'On {link}, {witness} keeps the mess roster between {from_place} and {to_place}: '
                'who shared the table on their sitting is known and can introduce a neighbour, '
                'confirm who was present, or arrange a quiet word.'
            ),
            'roleHints': ('host', 'cook', 'steward', 'mess', 'canteen', 'neighbour', 'neighbor', 'keeper'),
            'institutionHints': ('mess', 'canteen', 'ward', 'quartier', 'assembly', 'kitchen'),
            'initiativeHints': ('ask for an introduction', 'confirm who sat together', 'arrange a quiet word'),
            'usageKind': 'shared_mess',
            'practiceKind': 'social',
        }
    if any(token in use for token in (
        'audience', 'invitation', 'hearing', 'summons', 'summoned',
    )) or (
        ('council' in use or 'conseil' in use)
        and any(t in use for t in ('invitation', 'audience', 'summons', 'roster', 'hearing'))
    ):
        return {
            'routine': 'holds the invitation list and ushers summoned parties for the council window',
            'factReason': 'kept the invitation roster for that audience window',
            'factPattern': (
                'On {link}, {witness} keeps the invitation roster between {from_place} and {to_place}: '
                'who was summoned on their window is known and can arrange an audience, confirm a summons, '
                'or find who answered the council.'
            ),
            'roleHints': ('clerk', 'herald', 'usher', 'secretary', 'mediator', 'council', 'conseil', 'chancellor'),
            'institutionHints': ('council', 'conseil', 'assembly', 'board', 'chamber'),
            'initiativeHints': ('request an audience', 'confirm a summons', 'find who answered the council'),
            'usageKind': 'council_invitation',
            'practiceKind': 'social',
        }
    # Avoid bare "relief" — fantasy watch-relief defaults must keep crossing language.
    if any(token in use for token in (
        'technical relief', 'crew relief', 'relève technique', 'hand-off', 'handoff',
        'technical', 'crew', 'airlock', 'cycle board', 'pressurization',
        'delivery', 'deliveries', 'maintenance shift',
    )) or ('cycle' in use and any(t in use for t in ('board', 'lock', 'crew', 'airlock'))):
        return {
            'routine': 'works the cycle board and logs who passes during their technical relief shift',
            'factReason': 'stood the duty board for that technical relief window',
            'factPattern': (
                'On {link}, {witness} keeps the cycle board between {from_place} and {to_place}: '
                'who used the passage on their relief shift is logged and can be asked for a meeting, '
                'a delivery, or a missing hand-off.'
            ),
            'roleHints': ('engineer', 'tech', 'technician', 'dock', 'lock', 'crew', 'mechanic', 'ops'),
            'institutionHints': ('dock', 'ops', 'maintenance', 'engineering', 'airlock'),
            'initiativeHints': ('ask for a meeting', 'trace a delivery', 'find a missing hand-off'),
            'usageKind': 'technical_relief',
            'practiceKind': 'economic',
        }
    return {
        'routine': tmpl['routine'],
        'factReason': tmpl['factReason'],
        'factPattern': tmpl['factPattern'],
        'roleHints': (),
        'institutionHints': (),
        'initiativeHints': ('find someone', 'arrange a meeting', 'confirm a delivery'),
        'usageKind': 'genre_default',
        'practiceKind': 'economic',
    }


_PRACTICE_SEED_TEMPLATES = (
    {
        'kind': 'social',
        'pressureTokens': (
            'council', 'conseil', 'audience', 'assembly', 'gossip', 'neighbor', 'voisin', 'mess',
            'political', 'hinge', 'surveillance', 'public scandal', 'assembly window',
        ),
        'ordinaryUse': 'shared mess sittings and neighbour introductions during the social window',
        'duration': 'one shared sitting (about twenty minutes)',
        'access': 'only while the mess / assembly window is open',
    },
    {
        'kind': 'domestic',
        'pressureTokens': (
            'ration', 'water', 'garden', 'jardin', 'allotment', 'recycling', 'chore', 'foyer', 'hearth',
            'life support', 'disease', 'quarantine', 'habitat care', 'domestic',
        ),
        'ordinaryUse': 'water allotment trades and garden chore swaps during the domestic turn',
        'duration': 'one allotment turn (about fifteen minutes)',
        'access': 'only while the household allotment board is open',
    },
    {
        'kind': 'economic',
        'pressureTokens': (
            'ledger', 'market', 'marché', 'cargo', 'wage', 'spare', 'delivery', 'facture',
            'trade', 'debt', 'monetize', 'artery', 'pay window', 'invoice',
        ),
        'ordinaryUse': 'ledger settlements and spare-part hand-offs during the pay window',
        'duration': 'one pay window (about eighteen minutes)',
        'access': 'only while the ledger desk accepts settlements',
    },
)


def _local_pressure_candidates(world_doc: dict[str, Any], place_a: dict[str, Any], place_b: dict[str, Any]) -> list[dict[str, Any]]:
    """Gather already-prepared local constraints / events tied to the playable places."""
    candidates: list[dict[str, Any]] = []
    place_ids = {str(place_a.get('id') or ''), str(place_b.get('id') or '')}
    place_names = {
        str(place_a.get('name') or '').casefold(),
        str(place_b.get('name') or '').casefold(),
    }
    for place in (place_a, place_b):
        blob = ' '.join(
            str(place.get(k) or '') for k in ('summary', 'landmark', 'kind')
        ) + ' ' + ' '.join(str(t) for t in (place.get('tags') or []))
        if blob.strip():
            candidates.append({
                'text': blob.strip()[:240],
                'placeId': str(place.get('id') or ''),
                'source': 'place',
            })
    for key in ('eventLog',):
        for row in list(world_doc.get(key) or [])[:12]:
            if not isinstance(row, dict):
                continue
            text = str(row.get('summary') or row.get('text') or row.get('pressure') or '').strip()
            if not text:
                continue
            pid = str(row.get('placeId') or '')
            if pid and pid not in place_ids:
                continue
            candidates.append({'text': text[:240], 'placeId': pid, 'source': 'event'})
    history = (world_doc.get('categories') or {}).get('history') if isinstance(world_doc.get('categories'), dict) else {}
    for row in list((history or {}).get('entries') or [])[:8]:
        if isinstance(row, dict):
            text = str(row.get('summary') or row.get('pressure') or row.get('text') or row.get('title') or '').strip()
        else:
            text = str(row or '').strip()
        if text:
            candidates.append({'text': text[:240], 'placeId': '', 'source': 'timeline'})
    constraints = world_doc.get('constraints') if isinstance(world_doc.get('constraints'), dict) else {}
    for pillar in list(constraints.get('pillars') or [])[:6]:
        text = str(pillar or '').strip()
        if text:
            candidates.append({'text': text[:240], 'placeId': '', 'source': 'constraint'})
    # Prefer pressures that mention the chosen places when possible.
    ranked = sorted(
        candidates,
        key=lambda c: (
            0 if str(c.get('placeId') or '') in place_ids else 1,
            0 if any(n and n in str(c.get('text') or '').casefold() for n in place_names) else 1,
        ),
    )
    return ranked[:12]


def _derive_local_practice_from_facts(
    *,
    world_doc: dict[str, Any],
    place_a: dict[str, Any],
    place_b: dict[str, Any],
    characters: list[dict[str, Any]],
    institutions: list[dict[str, Any]],
    seed: int,
    tmpl: dict[str, str],
) -> dict[str, Any]:
    """Without an author route: choose place + pressure + institution + dependent inhabitant."""
    pressures = _local_pressure_candidates(world_doc, place_a, place_b)
    if not pressures:
        pressures = [{
            'text': str(place_a.get('summary') or place_a.get('landmark') or place_a.get('name') or 'local pressure'),
            'placeId': str(place_a.get('id') or ''),
            'source': 'place',
        }]
    # Prefer place / event / timeline pressures; skip global genre pillars unless nothing else hits.
    place_tied = [
        p for p in pressures
        if p.get('source') in {'place', 'event', 'timeline'} or p.get('placeId')
    ]
    scan_rows = place_tied or [p for p in pressures if p.get('source') != 'constraint'] or pressures

    matched_template = None
    pressure = scan_rows[0]
    for tmpl_row in _PRACTICE_SEED_TEMPLATES:
        # Match on place / timeline / event pressure only — not bare institution names
        # (e.g. a "Dock Ops" label must not flip every SF link into an economic ledger).
        for row in scan_rows:
            blob = str(row.get('text') or '').casefold()
            if any(tok in blob for tok in tmpl_row['pressureTokens']):
                matched_template = tmpl_row
                pressure = row
                break
        if matched_template:
            break
    if matched_template is None:
        # No local social/domestic/economic signal → keep genre defaults (Lot 25 contracts).
        return {}

    # Institution that answers the pressure (hint match, else first local / first listed).
    inst_hints = tuple(matched_template['pressureTokens'])
    institution = None
    for inst in institutions:
        blob = ' '.join(str(inst.get(k) or '') for k in ('name', 'role', 'summary', 'kind')).casefold()
        if any(h in blob for h in inst_hints):
            institution = inst
            break
    if institution is None and institutions:
        institution = institutions[int(seed) % len(institutions)]

    place_ids = {str(place_a.get('id') or ''), str(place_b.get('id') or '')}
    local_chars = [
        c for c in characters
        if str(c.get('placeId') or '') in place_ids or not place_ids
    ] or list(characters)
    # Prefer an inhabitant whose activity mentions the institution or pressure.
    inst_name = str((institution or {}).get('name') or '').casefold()
    witness = None
    for char in local_chars:
        blob = ' '.join(str(char.get(k) or '') for k in ('role', 'summary', 'name')).casefold()
        if inst_name and inst_name.split()[0] in blob:
            witness = char
            break
        if any(tok in blob for tok in matched_template['pressureTokens']):
            witness = char
            break
    if witness is None and local_chars:
        witness = local_chars[int(seed) % len(local_chars)]

    ordinary_use = str(matched_template['ordinaryUse'])
    # Soft-bind institution name into usage so players see the responding body.
    if institution and institution.get('name'):
        if matched_template['kind'] == 'social':
            ordinary_use = f"shared sittings under {institution['name']} during the social window"
        elif matched_template['kind'] == 'domestic':
            ordinary_use = f"allotment trades overseen by {institution['name']} during the domestic turn"
        else:
            ordinary_use = f"ledger settlements through {institution['name']} during the pay window"

    return {
        'duration': str(matched_template.get('duration') or tmpl['duration']),
        'accessCondition': str(matched_template.get('access') or tmpl['access']),
        'ordinaryUse': ordinary_use,
        'practiceKind': matched_template['kind'],
        'pressure': {
            'text': str(pressure.get('text') or '')[:240],
            'source': str(pressure.get('source') or 'prepared'),
            'placeId': str(pressure.get('placeId') or ''),
        },
        'institutionId': str((institution or {}).get('id') or ''),
        'institutionName': str((institution or {}).get('name') or ''),
        'characterId': str((witness or {}).get('id') or ''),
        'characterName': str((witness or {}).get('name') or ''),
        'provenance': 'prepared_facts',
    }


def _pick_witness_for_usage(
    *,
    characters: list[dict[str, Any]],
    institutions: list[dict[str, Any]],
    place_ids: set[str],
    profile: dict[str, Any],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Prefer inhabitants / institutions that actually serve the accepted usage at the places."""
    role_hints = tuple(str(x).casefold() for x in (profile.get('roleHints') or ()))
    inst_hints = tuple(str(x).casefold() for x in (profile.get('institutionHints') or ()))

    def _role_blob(row: dict[str, Any]) -> str:
        return ' '.join(
            str(row.get(k) or '') for k in ('role', 'title', 'summary', 'name', 'temperament')
        ).casefold()

    local_chars = [
        c for c in characters
        if str(c.get('placeId') or '') in place_ids or not place_ids
    ] or list(characters)
    witness = None
    if role_hints:
        for char in local_chars:
            blob = _role_blob(char)
            if any(h in blob for h in role_hints):
                witness = char
                break
    if witness is None and local_chars:
        witness = local_chars[0]

    institution = None
    if inst_hints:
        for inst in institutions:
            blob = _role_blob(inst)
            if any(h in blob for h in inst_hints):
                institution = inst
                break
    if institution is None and institutions:
        institution = institutions[0]
    return witness, institution


def build_playable_region(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    foundry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a minimal playable region: two places, one conditioned link, a dependent actor, one witness fact."""
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    characters = [c for c in (world_doc.get('characters') or []) if isinstance(c, dict) and c.get('id')]
    institutions = [i for i in (world_doc.get('institutions') or []) if isinstance(i, dict) and i.get('id')]
    if len(places) < 2:
        return {
            'version': 'playable_region_v1',
            'ready': False,
            'missing': ['need_two_places'],
        }
    # Prefer authored / starting places when present.
    preferred = [p for p in places if p.get('authorProvided') or 'starting' in list(p.get('tags') or [])]
    ordered = preferred + [p for p in places if p not in preferred]
    place_a = ordered[0]
    place_b = ordered[1]
    genre = str((world_doc.get('constraints') or {}).get('genre') or world_doc.get('genre') or 'unspecified')
    tmpl = _playable_region_templates(genre)
    world_id = str(world_doc.get('worldId') or 'world')
    link_id = stable_id('link', world_id, str(place_a['id']), str(place_b['id']), digest=f'{seed + 17:x}')
    link_label = f"{place_a.get('name')} ↔ {place_b.get('name')}"
    pair = _pair_ids(place_a, place_b)

    # Inherit field-by-field only after BOTH ends resolve to this link pair.
    # Broken or unexplored proposals never overwrite the playable link travel.
    travel_full, travel_source, travel_provenance = _merge_travel_for_pair(
        world_doc=world_doc, foundry=foundry, pair=pair, tmpl=tmpl,
    )
    derived_practice: dict[str, Any] | None = None
    # No author/place/foundry ordinaryUse → derive a local practice only when prepared
    # facts carry a social / domestic / economic signal; otherwise keep genre defaults.
    if travel_provenance.get('ordinaryUse') == 'genre_default':
        candidate = _derive_local_practice_from_facts(
            world_doc=world_doc,
            place_a=place_a,
            place_b=place_b,
            characters=characters,
            institutions=institutions,
            seed=seed,
            tmpl=tmpl,
        )
        if candidate and candidate.get('ordinaryUse'):
            derived_practice = candidate
            for field, key in (
                ('duration', 'duration'),
                ('accessCondition', 'accessCondition'),
                ('ordinaryUse', 'ordinaryUse'),
            ):
                if travel_provenance.get(field) != 'genre_default':
                    continue
                explicit = str(derived_practice.get(key) or '').strip()
                if not explicit:
                    continue
                travel_full[field] = explicit
                travel_provenance[field] = 'prepared_facts'
            travel_source = next(
                (
                    travel_provenance[f]
                    for f in ('duration', 'accessCondition', 'ordinaryUse')
                    if travel_provenance[f] != 'genre_default'
                ),
                travel_source,
            )
    travel = {
        'duration': travel_full['duration'],
        'accessCondition': travel_full['accessCondition'],
    }
    ordinary_use = travel_full['ordinaryUse']
    usage_profile = _usage_witness_profile(ordinary_use, tmpl)

    place_ids = {str(place_a.get('id') or ''), str(place_b.get('id') or '')}
    witness, institution = _pick_witness_for_usage(
        characters=characters,
        institutions=institutions,
        place_ids=place_ids,
        profile=usage_profile,
    )
    # Prepared-fact derivation may already name the dependent inhabitant / institution.
    if derived_practice:
        if derived_practice.get('characterId'):
            for char in characters:
                if str(char.get('id') or '') == str(derived_practice.get('characterId')):
                    witness = char
                    break
        if derived_practice.get('institutionId'):
            for inst in institutions:
                if str(inst.get('id') or '') == str(derived_practice.get('institutionId')):
                    institution = inst
                    break
        if derived_practice.get('practiceKind') and not usage_profile.get('practiceKind'):
            usage_profile['practiceKind'] = derived_practice['practiceKind']
    dependent = {
        'characterId': str((witness or {}).get('id') or ''),
        'characterName': str((witness or {}).get('name') or ''),
        'institutionId': str((institution or {}).get('id') or ''),
        'institutionName': str((institution or {}).get('name') or ''),
        'routine': str(usage_profile.get('routine') or tmpl['routine']),
        'dependsOnLinkId': link_id,
        'usageKind': str(usage_profile.get('usageKind') or ''),
        'practiceKind': str(usage_profile.get('practiceKind') or (derived_practice or {}).get('practiceKind') or ''),
        'initiativeHints': list(usage_profile.get('initiativeHints') or [])[:4],
    }
    fact_id = stable_id('fact', link_id, 'witness', digest=f'{seed + 23:x}')
    fact_pattern = str(usage_profile.get('factPattern') or tmpl['factPattern'])
    fact_text = fact_pattern.format(
        link=link_label,
        witness=str((witness or {}).get('name') or 'the local keeper'),
        from_place=str(place_a.get('name') or 'the first site'),
        to_place=str(place_b.get('name') or 'the second site'),
    )
    fact = {
        'id': fact_id,
        'text': fact_text,
        'knownByCharacterId': str((witness or {}).get('id') or ''),
        'reason': str(usage_profile.get('factReason') or tmpl['factReason']),
        'linkId': link_id,
        'fromPlaceId': str(place_a.get('id') or ''),
        'toPlaceId': str(place_b.get('id') or ''),
        'usefulWithoutScenarioHook': True,
        'usageKind': str(usage_profile.get('usageKind') or ''),
        'practiceKind': str(usage_profile.get('practiceKind') or (derived_practice or {}).get('practiceKind') or ''),
    }
    region = {
        'version': 'playable_region_v1',
        'ready': True,
        'worldId': world_id,
        'placeIds': [str(place_a.get('id') or ''), str(place_b.get('id') or '')],
        'places': [
            {'id': place_a.get('id'), 'name': place_a.get('name')},
            {'id': place_b.get('id'), 'name': place_b.get('name')},
        ],
        'link': {
            'id': link_id,
            'label': link_label,
            'fromPlaceId': str(place_a.get('id') or ''),
            'toPlaceId': str(place_b.get('id') or ''),
            'travel': travel,
            'ordinaryUse': ordinary_use,
            'travelSource': travel_source,
            'travelProvenance': travel_provenance,
        },
        'dependentActor': dependent,
        'witnessFact': fact,
        'source': 'procedural_with_optional_foundry' if foundry else 'procedural',
    }
    if derived_practice:
        region['localPractice'] = {
            'practiceKind': derived_practice.get('practiceKind'),
            'pressure': deepcopy(derived_practice.get('pressure') or {}),
            'institutionId': derived_practice.get('institutionId'),
            'institutionName': derived_practice.get('institutionName'),
            'characterId': derived_practice.get('characterId'),
            'characterName': derived_practice.get('characterName'),
            'provenance': 'prepared_facts',
        }
    return region


def attach_playable_region_to_world(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    foundry: dict[str, Any] | None = None,
    language: str = '',
) -> dict[str, Any]:
    """Install inhabited population (pre-scenario), then playable region + routes."""
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    from branch_demo.historical_dossier import requested, attach_documented_region
    if requested(doc):
        return attach_documented_region(doc, seed=seed, language=language or doc.get('language') or 'fr')
    lang = str(
        language
        or ((doc.get('constraints') or {}).get('language') if isinstance(doc.get('constraints'), dict) else '')
        or 'fr'
    )
    from branch_demo.inhabited_region import (
        INHABITED_REGION_VERSION,
        build_inhabited_region,
        merge_inhabited_into_world,
    )
    from branch_demo.milieu_sketch import MILIEU_SKETCH_VERSION, fold_foundry_milieu_facts
    from branch_demo.world_naming import WorldNameLedger
    naming_raw = doc.get('namingLedger') if isinstance(doc.get('namingLedger'), dict) else {}
    naming = WorldNameLedger.from_snapshot(naming_raw) if naming_raw else None
    # Fold validated foundry cues into the same place/milieuFacts representation first.
    doc = fold_foundry_milieu_facts(doc, foundry)
    from branch_demo.local_ecology import attach_local_ecology
    doc = attach_local_ecology(doc, seed=seed)
    existing = doc.get('inhabitedRegion') if isinstance(doc.get('inhabitedRegion'), dict) else {}
    existing_algo = str(existing.get('algorithmVersion') or existing.get('version') or '')
    # Ready artefacts are preserved across algorithm bumps (no silent retroactive regen).
    # Rebuild only when absent/unready, or when the same current algorithm receives new foundry facts.
    if existing.get('ready') and existing_algo and existing_algo != INHABITED_REGION_VERSION:
        inhabited = existing
    elif existing.get('ready') and not existing_algo:
        inhabited = existing
    elif (
        existing.get('ready')
        and existing_algo == INHABITED_REGION_VERSION
        and str((existing.get('milieu') or {}).get('version') or existing.get('milieuAlgorithmVersion') or '')
        == MILIEU_SKETCH_VERSION
        and not foundry
    ):
        inhabited = existing
    else:
        inhabited = build_inhabited_region(doc, seed=seed, language=lang, naming=naming)
    doc = merge_inhabited_into_world(doc, inhabited)
    region = build_playable_region(doc, seed=seed, foundry=foundry)
    if region.get('ready') and inhabited.get('ready'):
        region['inhabitedRef'] = {
            'ready': True,
            'inhabitantCount': len(inhabited.get('inhabitants') or []),
            'milieuKind': ((inhabited.get('milieu') or {}) if isinstance(inhabited.get('milieu'), dict) else {}).get('kind'),
        }
    doc['playableRegion'] = region
    if not region.get('ready'):
        return normalize_and_validate_place_routes(doc)
    link = region.get('link') if isinstance(region.get('link'), dict) else {}
    from_id = str(link.get('fromPlaceId') or '')
    to_id = str(link.get('toPlaceId') or '')
    travel = link.get('travel') if isinstance(link.get('travel'), dict) else {}
    for place in doc.get('places') or []:
        if not isinstance(place, dict):
            continue
        pid = str(place.get('id') or '')
        provenance = link.get('travelProvenance') if isinstance(link.get('travelProvenance'), dict) else {}
        authored_route = (
            str(link.get('travelSource') or '') == 'author'
            or any(str(provenance.get(f) or '') == 'author' for f in ('duration', 'accessCondition', 'ordinaryUse'))
        )
        route_stamp = {
            'distance': travel.get('duration'),
            'accessCondition': travel.get('accessCondition'),
            'ordinaryUse': link.get('ordinaryUse'),
            'linkId': link.get('id'),
            'destinationStatus': 'resolved',
            'travelSource': link.get('travelSource'),
            'travelProvenance': deepcopy(provenance),
            **({'authorProvided': True, 'source': 'author'} if authored_route else {}),
        }
        if pid == from_id:
            routes = [r for r in (place.get('routes') or []) if isinstance(r, dict)]
            routes = [r for r in routes if str(r.get('toPlaceId') or r.get('to') or '') not in {to_id, str(link.get('label') or '')}]
            routes.insert(0, {
                'toPlaceId': to_id,
                'to': next((p.get('name') for p in (doc.get('places') or []) if str(p.get('id')) == to_id), to_id),
                **route_stamp,
            })
            place['routes'] = routes
        elif pid == to_id:
            routes = [r for r in (place.get('routes') or []) if isinstance(r, dict)]
            routes = [r for r in routes if str(r.get('toPlaceId') or r.get('to') or '') not in {from_id}]
            routes.insert(0, {
                'toPlaceId': from_id,
                'to': next((p.get('name') for p in (doc.get('places') or []) if str(p.get('id')) == from_id), from_id),
                **route_stamp,
            })
            place['routes'] = routes
    # Witness-only knowledge: do not broadcast the fact to the whole cast.
    fact = region.get('witnessFact') if isinstance(region.get('witnessFact'), dict) else {}
    witness_id = str(fact.get('knownByCharacterId') or '')
    if witness_id and fact.get('text'):
        for char in doc.get('characters') or []:
            if not isinstance(char, dict):
                continue
            if str(char.get('id') or '') != witness_id:
                # Strip accidental copies of this fact from other characters.
                known = [k for k in list(char.get('knownInfo') or []) if str(k) != str(fact.get('text'))]
                char['knownInfo'] = known
                continue
            known = list(char.get('knownInfo') or [])
            known.append(str(fact.get('text')))
            char['knownInfo'] = list(dict.fromkeys(str(x) for x in known if str(x).strip()))
            secrets = list(char.get('secrets') or [])
            reason = str(fact.get('reason') or '').strip()
            if reason:
                secrets.append(f"Region duty: {reason}")
            char['secrets'] = list(dict.fromkeys(str(x) for x in secrets if str(x).strip()))
            char['regionLinkId'] = link.get('id')
    doc = normalize_and_validate_place_routes(doc)
    # Lot37 + WorldForge: producers selected from structured facts.
    from branch_demo.world_producers import apply_world_producers
    doc = apply_world_producers(doc, seed=seed or 0, language=lang, force=False,
                                fresh_regional_network=not existing.get('ready'))
    # Only a fresh preparation may introduce new local geography.
    if not existing.get('ready'):
        from branch_demo.geographic_depth import attach_geographic_depth
        doc = attach_geographic_depth(doc, seed=seed, language=lang)
    return normalize_and_validate_place_routes(doc) if doc.get('geographicDepth') else doc


def playable_region_for_prompt(world_doc: dict[str, Any] | None) -> dict[str, Any]:
    """Compact playable-region projection for scenario / GM / NPC prompts."""
    if not isinstance(world_doc, dict):
        return {}
    region = world_doc.get('playableRegion') if isinstance(world_doc.get('playableRegion'), dict) else {}
    if not region.get('ready'):
        return {}
    link = region.get('link') if isinstance(region.get('link'), dict) else {}
    fact = region.get('witnessFact') if isinstance(region.get('witnessFact'), dict) else {}
    dependent = region.get('dependentActor') if isinstance(region.get('dependentActor'), dict) else {}
    return {
        'placeIds': list(region.get('placeIds') or []),
        'places': list(region.get('places') or [])[:2],
        'link': {
            'id': link.get('id'),
            'label': link.get('label'),
            'fromPlaceId': link.get('fromPlaceId'),
            'toPlaceId': link.get('toPlaceId'),
            'travel': deepcopy(link.get('travel') or {}),
            'ordinaryUse': link.get('ordinaryUse'),
            'travelSource': link.get('travelSource'),
            'travelProvenance': deepcopy(link.get('travelProvenance') or {}),
        },
        'dependentActor': {
            'characterId': dependent.get('characterId'),
            'characterName': dependent.get('characterName'),
            'institutionId': dependent.get('institutionId'),
            'institutionName': dependent.get('institutionName'),
            'routine': dependent.get('routine'),
            'usageKind': dependent.get('usageKind'),
            'practiceKind': dependent.get('practiceKind'),
            'initiativeHints': list(dependent.get('initiativeHints') or [])[:4],
        },
        'witnessFact': {
            'id': fact.get('id'),
            'text': fact.get('text'),
            'knownByCharacterId': fact.get('knownByCharacterId'),
            'reason': fact.get('reason'),
            'usefulWithoutScenarioHook': True,
            'usageKind': fact.get('usageKind'),
            'practiceKind': fact.get('practiceKind'),
        },
        'localPractice': deepcopy(region.get('localPractice') or {}) or None,
    }


def _link_consequence_matches(value: dict[str, Any], *, link_id: str, place_ids: set[str]) -> bool:
    if str(value.get('regionLinkId') or value.get('linkId') or '') == link_id:
        return True
    loc = str(value.get('locationId') or '')
    if loc and loc == link_id:
        return True
    if loc in place_ids and str(value.get('regionLinkId') or value.get('linkId') or ''):
        return str(value.get('regionLinkId') or value.get('linkId') or '') == link_id
    return False


def effective_link_access(
    state: dict[str, Any] | None,
    world_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Baseline playable-link routine + current access from matching location_state consequences.

    Closing one passage affects only that linkId. Other routes from the same place stay available.
    Witness routine knowledge is separate and does not inherit later changes automatically.
    """
    from branch_demo.canonical_consequences import consequence_summary

    if world_doc is None and isinstance(state, dict):
        world_doc = accepted_world_document(state)
    region = playable_region_for_prompt(world_doc)
    link = region.get('link') if isinstance(region.get('link'), dict) else {}
    link_id = str(link.get('id') or '')
    if not link_id:
        return {'ready': False, 'accessible': True, 'condition': 'no_playable_link'}
    place_ids = {str(x) for x in (region.get('placeIds') or []) if str(x)}
    travel = link.get('travel') if isinstance(link.get('travel'), dict) else {}
    baseline = {
        'ready': True,
        'linkId': link_id,
        'label': link.get('label'),
        'fromPlaceId': link.get('fromPlaceId'),
        'toPlaceId': link.get('toPlaceId'),
        'ordinaryTravel': deepcopy(travel),
        'ordinaryUse': link.get('ordinaryUse'),
        'accessible': True,
        'condition': 'ordinary',
        'blockedReason': '',
        'source': 'playable_region_baseline',
        'consequenceId': '',
    }
    if not isinstance(state, dict):
        return baseline
    matching: list[dict[str, Any]] = []
    for row in consequence_summary(state, actor_id='').get('records') or []:
        if not isinstance(row, dict) or str(row.get('family') or '') != 'location_state':
            continue
        value = row.get('value') if isinstance(row.get('value'), dict) else {}
        cid = str(row.get('consequenceId') or '')
        if _link_consequence_matches(value, link_id=link_id, place_ids=place_ids) or (link_id and link_id in cid):
            matching.append(row)
    if not matching:
        return baseline
    # consequence_summary orders records newest-first; never resurrect a superseded closure.
    latest = max(matching, key=lambda row: int(row.get('eventSeq') or 0))
    value = latest.get('value') if isinstance(latest.get('value'), dict) else {}
    accessible = value.get('accessible')
    if accessible is None:
        accessible = str(value.get('condition') or '').casefold() not in {
            'sealed', 'sealed_during_cycle', 'closed', 'blocked', 'collapsed',
        }
    accessible = bool(accessible)
    condition = str(value.get('condition') or ('open' if accessible else 'sealed'))
    return {
        **baseline,
        'accessible': accessible,
        'condition': condition,
        'blockedReason': '' if accessible else f'link condition is {condition}',
        'source': 'canonical_location_state',
        'consequenceId': str(latest.get('consequenceId') or ''),
        'effectiveTravel': {
            'duration': travel.get('duration'),
            'accessCondition': (
                travel.get('accessCondition') if accessible
                else f"blocked ({condition}); ordinary rule was: {travel.get('accessCondition') or ''}"
            ),
        },
    }


def place_routes_with_effective_access(
    world_doc: dict[str, Any] | None,
    state: dict[str, Any] | None = None,
    *,
    place_id: str = '',
) -> list[dict[str, Any]]:
    """List routes from a place; the playable link reflects effective access, others stay as prepared."""
    if not isinstance(world_doc, dict):
        return []
    access = effective_link_access(state, world_doc)
    link_id = str(access.get('linkId') or '')
    out: list[dict[str, Any]] = []
    for place in world_doc.get('places') or []:
        if not isinstance(place, dict):
            continue
        if place_id and str(place.get('id') or '') != str(place_id):
            continue
        for route in place.get('routes') or []:
            if not isinstance(route, dict):
                continue
            row = dict(route)
            if link_id and str(row.get('linkId') or '') == link_id:
                row['effectiveAccessible'] = bool(access.get('accessible', True))
                row['effectiveCondition'] = access.get('condition')
                eff = access.get('effectiveTravel') if isinstance(access.get('effectiveTravel'), dict) else {}
                row['effectiveAccessCondition'] = eff.get('accessCondition') or row.get('accessCondition')
            else:
                row.setdefault('effectiveAccessible', row.get('destinationStatus', 'resolved') == 'resolved')
                row.setdefault('effectiveCondition', 'ordinary')
            out.append(row)
    return out


def witness_region_knowledge_for_character(world_doc: dict[str, Any] | None, character_id: str) -> dict[str, Any]:
    """Return the playable-region fact only if this character is the stamped witness.

    Does not include later link-access changes — those require a separate observation.
    """
    region = playable_region_for_prompt(world_doc)
    fact = region.get('witnessFact') if isinstance(region.get('witnessFact'), dict) else {}
    if not fact or str(fact.get('knownByCharacterId') or '') != str(character_id or ''):
        return {'hasWitnessFact': False, 'fact': None, 'link': None, 'knowsLaterAccessChange': False}
    return {
        'hasWitnessFact': True,
        'fact': deepcopy(fact),
        'link': deepcopy(region.get('link') or {}),
        'routine': ((region.get('dependentActor') or {}) if isinstance(region.get('dependentActor'), dict) else {}).get('routine'),
        'knowsLaterAccessChange': False,
    }


def materialize_world_artifacts_for_session(state: dict[str, Any], *, seed: int = 0) -> dict[str, Any]:
    """Accept distinct world artefacts into state['worldPrep'] during world_context."""
    store = ensure_world_prep_store(state)
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else empty_artifact_plan()
    steps = plan.setdefault('steps', {})
    from branch_demo.world_library import published_world_from_state
    published = published_world_from_state(state)
    from branch_demo.historical_dossier import request_from_state, requested, validate_dossier
    historical, raw_dossier = request_from_state(state)
    prior = store.get('reusableWorld') or store.get('acceptedWorld') or published
    if historical and isinstance(prior, dict):
        try:
            if not requested(prior) or validate_dossier(raw_dossier) != prior.get('historicalDossier'):
                raise ValueError('historical_request_conflicts_with_existing_world')
        except ValueError as exc:
            return {'worldReady': False, 'readiness': {'ready': False, 'missing': [str(exc)]}}
    if published is not None and not isinstance(store.get('reusableWorld'), dict):
        from branch_demo.world_campaign_layers import seal_reusable_world
        plan['extent'] = str(published.get('extent') or 'medium')
        plan['genre'] = str(published.get('genre') or (published.get('constraints') or {}).get('genre') or 'unspecified')
        readiness = world_readiness(published, extent=plan['extent'])
        if not readiness['ready']:
            return {'worldReady': False, 'readiness': readiness}
        for step_id in ('choices_constraints','physical_world','history_societies','establishments_characters','present_state'):
            _accept_step(plan, step_id, {'worldId': published.get('worldId'), 'source': 'published_world',
                'worldDocument': published} if step_id == 'present_state' else
                {'worldId': published.get('worldId'), 'source': 'published_world'})
        store['plan'] = plan
        seal_reusable_world(state, published)
        store = ensure_world_prep_store(state)
    # Resume: never rebuild over a sealed reusable world (historical algorithm stamps stay).
    present = steps.get('present_state') if isinstance(steps.get('present_state'), dict) else {}
    sealed = (
        isinstance(store.get('reusableWorld'), dict)
        and bool(store.get('worldVersionId') or store.get('worldContentFingerprint'))
    )
    if sealed or (present.get('accepted') and isinstance(store.get('acceptedWorld'), dict)):
        from branch_demo.world_campaign_layers import (
            reusable_world_document,
            seal_reusable_world,
            ensure_campaign_continuity,
            effective_world_document,
        )
        if not isinstance(store.get('reusableWorld'), dict):
            seal_reusable_world(state, store['acceptedWorld'])
            store = ensure_world_prep_store(state)
        world_doc = deepcopy(reusable_world_document(state) or store['acceptedWorld'])
        region = world_doc.get('playableRegion') if isinstance(world_doc.get('playableRegion'), dict) else {}
        inhabited = world_doc.get('inhabitedRegion') if isinstance(world_doc.get('inhabitedRegion'), dict) else {}
        # Only fill missing playable attachment; never regenerate a ready inhabited region.
        if published is not None or requested(world_doc):
            # Publication and documented dossiers are immutable; no generic completion.
            pass
        elif not region.get('ready') and not inhabited.get('ready'):
            world_doc = attach_playable_region_to_world(
                world_doc, seed=seed or int(state.get('seed') or 0),
            )
            seal_reusable_world(state, world_doc)
            store = ensure_world_prep_store(state)
        elif not region.get('ready') and inhabited.get('ready'):
            # Preserve stamped inhabited/milieu versions while completing the playable link.
            world_doc = attach_playable_region_to_world(
                world_doc, seed=seed or int(state.get('seed') or 0),
            )
            seal_reusable_world(state, world_doc)
            store = ensure_world_prep_store(state)
        # Keep plan steps coherent with the sealed baseline without rewriting content.
        if not present.get('accepted'):
            _accept_step(plan, 'present_state', {
                'worldId': world_doc.get('worldId'),
                'technologies': (world_doc.get('categories') or {}).get('technologies'),
                'fauna_flora': (world_doc.get('categories') or {}).get('fauna_flora'),
                'presentState': world_doc.get('presentState') or {},
                'worldDocument': world_doc,
                'resumedFromSeal': True,
            })
            store['plan'] = plan
            store['acceptedWorld'] = deepcopy(world_doc)
            store['updatedAt'] = _utc()
            state['worldPrep'] = store
        cfg = state.get('config') or {}
        if not cfg.get('worldWorkshop'):
            ensure_campaign_continuity(state, mode=cfg.get('campaignMode') or 'autonomous_scenario', campaign_name=cfg.get('campaignName') or '', seed=seed or int(state.get('seed') or 0))
        ready = world_readiness(world_doc, extent=str(plan.get('extent') or 'medium'))
        return {
            'worldReady': ready['ready'],
            'world': effective_world_document(state) or world_doc,
            'reusableWorld': reusable_world_document(state),
            'readiness': ready,
            'acceptedSteps': [k for k, v in steps.items() if isinstance(v, dict) and v.get('accepted')],
            'resumed': True,
        }
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    foundry = prepared.get('providerWorldFoundry') if isinstance(prepared.get('providerWorldFoundry'), dict) else None
    critique = prepared.get('providerCreativeCritique') if isinstance(prepared.get('providerCreativeCritique'), dict) else None
    if historical:
        try:
            world_doc = _world_doc_from_session_content(state, seed=seed or int(state.get('seed') or 0))
            world_doc = attach_playable_region_to_world(world_doc, seed=seed or int(state.get('seed') or 0))
            from branch_demo.historical_dossier import guard_location
            guard_location(world_doc, state)
            ready = world_readiness(world_doc, extent=world_doc.get('extent') or 'medium')
            if not ready['ready']:
                raise ValueError('; '.join(ready['missing']))
        except ValueError as exc:
            _accept_step(plan, 'history_societies', {}, missing=[str(exc)])
            store['acceptedWorld'] = None
            store['plan'] = plan
            return {'worldReady': False, 'readiness': {'ready': False, 'missing': [str(exc)]}}
        foundry, critique = None, None
        plan['extent'], plan['genre'] = world_doc['extent'], world_doc['genre']
    else:
        world_doc = _world_doc_from_session_content(state, seed=seed or int(state.get('seed') or 0))
        # Creative productions must land in accepted entities (not only preparedScenario.*).
        world_doc = enrich_world_from_provider_foundry(world_doc, foundry, critique, seed=seed or int(state.get('seed') or 0))
        from branch_demo.milieu_sketch import fold_foundry_milieu_facts
        world_doc = fold_foundry_milieu_facts(world_doc, foundry)
        world_doc = enrich_world_from_session_actors(world_doc, state, seed=seed or int(state.get('seed') or 0))
        world_doc = attach_playable_region_to_world(world_doc, seed=seed or int(state.get('seed') or 0), foundry=foundry)
    store['provisional']['worldDocument'] = deepcopy(world_doc)
    choices = {
        'extent': plan.get('extent'),
        'genre': plan.get('genre'),
        'seed': seed,
        'launchIntent': deepcopy(((state.get('config') or {}).get('launchIntent') or {})),
        'constraints': deepcopy(world_doc.get('constraints') or {}),
    }
    _accept_step(plan, 'choices_constraints', choices)
    _accept_step(plan, 'physical_world', {
        'places': world_doc['places'],
        'geography': world_doc['categories']['geography'],
        'resources': [p.get('resources') for p in world_doc['places'] if isinstance(p, dict) and p.get('resources')],
        'routes': [p.get('routes') for p in world_doc['places'] if isinstance(p, dict) and p.get('routes')],
        'playableRegion': deepcopy(world_doc.get('playableRegion') or {}),
        'routeValidation': deepcopy(world_doc.get('routeValidation') or {}),
        'creativeSource': bool(foundry),
    })
    _accept_step(plan, 'history_societies', {
        'history': world_doc['categories']['history'],
        'civilizations': world_doc['categories']['civilizations'],
        'constraints': world_doc['constraints'],
        'creativeSource': bool(foundry),
    })
    _accept_step(plan, 'establishments_characters', {
        'institutions': world_doc['institutions'],
        'characters': world_doc['characters'],
        'establishments': world_doc['categories']['establishments'],
        'creativeSource': bool(foundry),
    })
    _accept_step(plan, 'present_state', {
        'worldId': world_doc['worldId'],
        'technologies': world_doc['categories']['technologies'],
        'fauna_flora': world_doc['categories']['fauna_flora'],
        'presentState': world_doc.get('presentState') or {},
        'worldDocument': world_doc,
        'creativeSource': bool(foundry or critique),
    })
    ready = world_readiness(world_doc, extent=str(plan.get('extent') or 'medium'))
    if ready['ready']:
        store['acceptedWorld'] = deepcopy(world_doc)
        store['provisional'].pop('worldDocument', None)
        # Seal reusable baseline — play must not mutate this document.
        from branch_demo.world_campaign_layers import seal_reusable_world, ensure_campaign_continuity
        seal_info = seal_reusable_world(state, world_doc)
        store = ensure_world_prep_store(state)
        mode = 'autonomous_scenario'
        cfg = state.get('config') if isinstance(state.get('config'), dict) else {}
        if str(cfg.get('campaignMode') or '').casefold() == 'campaign' or str(cfg.get('campaignId') or '').strip():
            mode = 'campaign'
        if not cfg.get('worldWorkshop'):
            ensure_campaign_continuity(
                state,
                mode=mode,
                campaign_name=str(cfg.get('campaignName') or ''),
                seed=seed or int(state.get('seed') or 0),
            )
    else:
        store['acceptedWorld'] = None
        seal_info = None
    store['plan'] = plan
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    return {
        'worldReady': ready['ready'],
        'world': world_doc,
        'readiness': ready,
        'acceptedSteps': [k for k, v in steps.items() if isinstance(v, dict) and v.get('accepted')],
        'creativeIntegrated': bool(foundry or critique),
        'resumed': False,
        'reusableWorld': seal_info,
    }


def materialize_scenario_artifact_for_session(state: dict[str, Any], *, seed: int = 0, title_override: str = '') -> dict[str, Any]:
    """Accept scenario dossier into state['worldPrep'] during scenario_plan.

    Reads the world *as it became for this campaign* (effective world). Writes only
    the scenario artefact — prepare/regenerate never fires scenario events.
    """
    store = ensure_world_prep_store(state)
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else empty_artifact_plan()
    steps = plan.setdefault('steps', {})
    from branch_demo.world_campaign_layers import (
        effective_world_document,
        ensure_campaign_continuity,
        bind_scenario_to_layers,
        reusable_world_document,
    )
    ensure_campaign_continuity(state, seed=seed or int(state.get('seed') or 0))
    world_doc = effective_world_document(state)
    if not isinstance(world_doc, dict):
        world_doc = store.get('acceptedWorld') if isinstance(store.get('acceptedWorld'), dict) else None
    if not isinstance(world_doc, dict):
        # World must already be accepted via world_context; do not invent a parallel path.
        return {
            'scenarioReady': False,
            'scenario': None,
            'readiness': {'ready': False, 'missing': ['accepted_world_required']},
        }
    local = steps.get('local_scenario') if isinstance(steps.get('local_scenario'), dict) else {}
    if local.get('accepted') and isinstance(store.get('acceptedScenario'), dict):
        scenario_doc = deepcopy(store['acceptedScenario'])
        ready = scenario_readiness(scenario_doc, world_doc)
        return {
            'scenarioReady': ready['ready'],
            'scenario': scenario_doc,
            'readiness': ready,
            'resumed': True,
            'sourceWorldVersionId': scenario_doc.get('sourceWorldVersionId'),
            'reusableFingerprint': (reusable_world_document(state) or {}).get('worldId'),
        }
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    pc_ids = [str(a.get('id')) for a in (actors.get('humans') or []) if isinstance(a, dict) and a.get('id')]
    # Attachments: NPCs explicitly linked to a PC via relationship or attachment field.
    attach_ids: list[str] = []
    for npc in actors.get('npcs') or []:
        if not isinstance(npc, dict):
            continue
        linked = str(npc.get('attachedToActorId') or npc.get('attachmentActorId') or '')
        if linked and linked in pc_ids:
            attach_ids.append(str(npc.get('id')))
    content = state.get('content') if isinstance(state.get('content'), dict) else {}
    scenario_snap = content.get('scenario') if isinstance(content.get('scenario'), dict) else {}
    campaign_pack = {
        'title': str(scenario_snap.get('title') or 'Local scenario'),
        'game': scenario_snap.get('gameSnapshot') if isinstance(scenario_snap.get('gameSnapshot'), dict) else {},
        'preview': {},
        'record': {'title': scenario_snap.get('title'), 'game': scenario_snap.get('gameSnapshot') if isinstance(scenario_snap.get('gameSnapshot'), dict) else {}},
    }
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    provider_plan = prepared.get('providerScenarioPlan') if isinstance(prepared.get('providerScenarioPlan'), dict) else {}
    if provider_plan:
        campaign_pack['preview'] = {
            'visibleHook': str(provider_plan.get('openingPressure') or provider_plan.get('summary') or ''),
            'entryFrames': list(provider_plan.get('beats') or [])[:6],
        }
        campaign_pack['title'] = str(provider_plan.get('title') or campaign_pack['title'])
    if str(title_override or '').strip():
        title = str(title_override).strip()[:120]
        campaign_pack['title'] = title
        campaign_pack['record']['title'] = title
        # The enrichment stage must not overwrite an explicitly selected title.
        if provider_plan:
            provider_plan = {**provider_plan, 'title': title}
    scenario_doc = build_scenario_document(
        world_doc=world_doc,
        campaign_pack=campaign_pack,
        seed=seed or int(state.get('seed') or 0) + 17,
        player_character_ids=pc_ids,
        attachment_character_ids=attach_ids,
    )
    npc_cast = prepared.get('providerNpcCast') if isinstance(prepared.get('providerNpcCast'), dict) else None
    scenario_doc = enrich_scenario_from_provider_plan(
        scenario_doc,
        world_doc,
        provider_plan,
        player_rows=list(actors.get('humans') or []),
        npc_cast=npc_cast,
    )
    # Scenario readiness requires causal situation when provider plan existed or always for dossier depth.
    if not str((scenario_doc.get('causalSituation') or {}).get('summary') or '').strip():
        scenario_doc['causalSituation'] = {
            'summary': str(scenario_doc.get('title') or 'Situation locale') + ' — pression initiale sur les lieux persistants.',
            'source': 'local_bootstrap',
        }
    store['provisional']['scenarioDocument'] = deepcopy(scenario_doc)
    ready = scenario_readiness(scenario_doc, world_doc)
    _accept_step(plan, 'local_scenario', {'scenarioDocument': scenario_doc}, missing=ready['missing'])
    missing = list(world_readiness(world_doc, extent=str(plan.get('extent') or 'medium'))['missing'])
    missing.extend([f'scenario:{m}' for m in ready['missing']])
    _accept_step(plan, 'verify_publish', {
        'worldId': world_doc.get('worldId'),
        'scenarioId': scenario_doc.get('scenarioId'),
        'publishedAt': _utc() if not missing else '',
    }, missing=missing)
    bind_info = None
    if ready['ready'] and not missing:
        store['acceptedScenario'] = deepcopy(scenario_doc)
        store['provisional'].pop('scenarioDocument', None)
        bind_info = bind_scenario_to_layers(state, scenario_doc, prepared=True)
        store = ensure_world_prep_store(state)
    else:
        store['acceptedScenario'] = None
    store['plan'] = plan
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    # Mirror into preparedScenario for GM consultation without a second orchestrator.
    prepared['acceptedWorldPrep'] = {
        'worldId': world_doc.get('worldId'),
        'scenarioId': scenario_doc.get('scenarioId'),
        'acceptedAt': store.get('updatedAt'),
        'sourceWorldVersionId': (bind_info or {}).get('sourceWorldVersionId'),
        'campaignId': (bind_info or {}).get('campaignId'),
    }
    state['preparedScenario'] = prepared
    return {
        'scenarioReady': ready['ready'] and not missing,
        'scenario': scenario_doc,
        'readiness': ready,
        'resumed': False,
        'layerBind': bind_info,
        'eventsFired': False,
    }


def _sim_token(genre: str, kind: str, seed: int, index: int = 0) -> str:
    """Opaque procedural label — not a proper name, not a pre-written scenario title."""
    g = _SAFE.sub('-', str(genre or 'genre').casefold()).strip('-') or 'genre'
    return f'{g}-{kind}-{int(seed) % 997}-{index}'


def simulate_llm_world_foundry_response(
    *,
    genre: str = 'fantasy',
    seed: int = 0,
    choice_tags: list[str] | None = None,
) -> dict[str, Any]:
    """Generic free fixture. Labels are procedural from genre/seed/choices — no proper nouns."""
    tags = [str(t) for t in (choice_tags or []) if str(t).strip()][:4]
    tag_note = f" (choices: {', '.join(tags)})" if tags else ''
    primary = _sim_token(genre, 'region', seed, 0)
    secondary = _sim_token(genre, 'region', seed, 1)
    faction_a = _sim_token(genre, 'faction', seed, 0)
    faction_b = _sim_token(genre, 'faction', seed, 1)
    return {
        'pillars': [f'{genre} coherence pillar', f'{genre} travel constraint'],
        'invariants': ['No silent truncation of stored cast', 'Genre constraints bind improvisation'],
        'factions': [
            {'name': faction_a, 'agenda': f'Hold a local access point{tag_note}'},
            {'name': faction_b, 'agenda': f'Conceal a contested resource{tag_note}'},
        ],
        'geography': [
            {
                'name': primary,
                'pressure': f'environmental clock on the primary site{tag_note}',
                'resources': [f'{genre}-resource-a', f'{genre}-resource-b'],
                'routes': [{'to': secondary, 'distance': 'half day'}],
            },
            {
                'name': secondary,
                'pressure': f'secondary corridor under contested access{tag_note}',
                'resources': [f'{genre}-resource-c'],
                'routes': [{'to': primary, 'distance': 'short crawl'}],
            },
        ],
        'historyBeats': [f'A prior settlement failure reshaped {primary}'],
        'improvisationHooks': [f'A courier refuses a sealed pouch near {primary}'],
        'contradictionsToWatch': [f'Official records omit a path between {primary} and {secondary}'],
    }


def simulate_llm_creative_critique_response(
    *,
    subject: str = 'world_foundry',
    genre: str = 'fantasy',
    seed: int = 0,
) -> dict[str, Any]:
    """Generic critique fixture — revises structure, does not invent named scenarios."""
    primary = _sim_token(genre, 'region', seed, 0)
    return {
        'revisedSummary': f'Revised {subject}: keep {primary} and its corridor as playable geography under {genre} constraints.',
        'strengths': ['Concrete places', 'Distinct approaches'],
        'risks': ['Cast density may overwhelm opening'],
        'revisedHooks': [
            f'Inspect the contested record at {primary} before the clock advances',
            f'Offer safe passage along the secondary corridor without revealing the omitted path',
        ],
        'keepInvariants': ['Genre constraints', 'Stable entity ids'],
    }


def simulate_llm_scenario_plan_response(
    *,
    genre: str = 'fantasy',
    seed: int = 0,
    choice_tags: list[str] | None = None,
) -> dict[str, Any]:
    """Generic scenario-plan fixture with fields required by replace_generated_plan."""
    tags = [str(t) for t in (choice_tags or []) if str(t).strip()][:4]
    tag_note = f" informed by {', '.join(tags)}" if tags else ''
    primary = _sim_token(genre, 'region', seed, 0)
    secondary = _sim_token(genre, 'region', seed, 1)
    situation = _sim_token(genre, 'situation', seed, 0)
    return {
        'title': situation,
        'summary': f'A local pressure at {primary} forces a choice between public and covert approaches{tag_note}.',
        'tone': f'{genre}-table tension',
        'openingPressure': f'The clock at {primary} advances while evidence can still be secured or lost.',
        'openingLocation': primary,
        'regionPlaceRefs': [primary, secondary],
        'fronts': [{
            'name': _sim_token(genre, 'front', seed, 0),
            'pressure': 'evidence fades if ignored for a day',
            'ifPlayersAct': 'Evidence is secured or contested in public, slowing the fade.',
            'ifPlayersIgnore': 'evidence fades if ignored for a day',
            'factionInitiative': f'{_sim_token(genre, "faction", seed, 0)} keeps moving the contested access',
        }],
        'beats': [{
            'label': _sim_token(genre, 'beat', seed, 0),
            'purpose': 'force a visible public or covert choice',
            'consequence': {
                'kind': 'possible',
                'text': 'A prepared possibility shifts who holds the contested access.',
            },
        }],
        'openApproaches': [
            {
                'label': f'Approche publique à {primary}',
                'consequence': {
                    'kind': 'cost_or_risk',
                    'text': 'Engagement visible qui attire une faction locale.',
                },
            },
            {
                'label': f'Approche discrète via {secondary}',
                'consequence': {
                    'kind': 'possible',
                    'text': 'Préserve la discrétion au prix d’un risque sur la preuve.',
                },
            },
        ],
        'npcHooks': [f'A local witness knows which access point was altered near {primary}.'],
        'memorySeeds': [f'A path around {primary} is missing from official records.'],
        # Required by narrative_focus.replace_generated_plan for generate mode:
        'hiddenTruth': f'The omitted path around {primary} is deliberate{tag_note}.',
        'objective': f'Secure or expose the contested access at {primary} before the clock closes.',
        'leadWeb': [
            {'playerView': f'Public rumor points to {primary} as the immediate site.', 'placeRef': primary},
            {'playerView': f'A quieter corridor offers another approach without committing the table.', 'placeRef': secondary},
        ],
    }


def simulate_llm_npc_cast_response(*, genre: str = 'fantasy', seed: int = 0) -> dict[str, Any]:
    """Generic cast fixture: update roster roles; optional extra figure uses procedural label only."""
    extra = _sim_token(genre, 'figure', seed, 9)
    return {
        'npcUpdates': [
            {
                'name': 'Figure 0',
                'role': 'local access keeper',
                'voice': 'measured, guarded',
                'hook': 'Saw the access point altered at first light',
                'agenda': 'Keep the keepers blameless',
                'secret': 'Accepted a quiet favor to look away',
            }
        ],
        'newNpcs': [
            {
                'name': extra,
                'role': 'corridor guide',
                'voice': 'soft, precise',
                'hook': 'Offers a route map for protection',
                'agenda': 'Trade the omitted route once',
                'secret': 'Still holds the original omitted sketch',
                'importance': 'secondary',
            }
        ],
        'castNotes': ['Local pressure links the keeper and the corridor guide.'],
        'memorySeeds': [f'{extra} stays near the secondary corridor between shifts.'],
    }


def gm_accepted_prep_context(state: dict[str, Any]) -> dict[str, Any]:
    """Projection for MJ consultation of accepted artefacts and their evolutions."""
    world = accepted_world_document(state)
    scenario = accepted_scenario_document(state)
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    return {
        'version': WORLD_PREP_CONTRACT_VERSION,
        'world': {
            'worldId': (world or {}).get('worldId'),
            'title': (world or {}).get('title'),
            'placeCount': len((world or {}).get('places') or []),
            'characterCount': len((world or {}).get('characters') or []),
            'eventLog': list((world or {}).get('eventLog') or [])[-8:],
            'playableRegion': playable_region_for_prompt(world),
            'routeValidation': deepcopy((world or {}).get('routeValidation') or {}),
        } if world else None,
        'scenario': {
            'scenarioId': (scenario or {}).get('scenarioId'),
            'title': (scenario or {}).get('title'),
            'regionPlaceIds': list((scenario or {}).get('regionPlaceIds') or []),
            'personalStakes': list((scenario or {}).get('personalStakes') or [])[:6],
            'openApproaches': list((scenario or {}).get('openApproaches') or [])[:6],
            'optionalThreads': list((scenario or {}).get('optionalThreads') or [])[:4],
        } if scenario else None,
        'plan': deepcopy(store.get('plan') or {}),
        'provisionalKeys': list((store.get('provisional') or {}).keys()),
        'openingBlockers': world_prep_opening_blockers(state),
    }
