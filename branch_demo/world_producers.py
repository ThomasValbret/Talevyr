"""WorldForge WF1 — specialized world producers selected by structured facts.

Not a second orchestrateur: callers invoke ``apply_world_producers`` from the
existing prep attachment path. Selection never uses ``if genre == …``.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable


PRODUCERS_VERSION = 'world_producers_v1'


def _norm(value: Any) -> str:
    return str(value or '').casefold().strip()


def _has_hydro_facts(world_doc: dict[str, Any]) -> bool:
    for place in world_doc.get('places') or []:
        if not isinstance(place, dict):
            continue
        if place.get('waterLevel') not in (None, ''):
            return True
        hydro = place.get('hydrology')
        if isinstance(hydro, dict) and hydro.get('present') is True:
            return True
        if place.get('riverAccess') not in (None, '', False):
            return True
    milieu = world_doc.get('milieuFacts') if isinstance(world_doc.get('milieuFacts'), dict) else {}
    return bool(milieu.get('waterLevel') or milieu.get('hydrology'))


def _has_pressure_facts(world_doc: dict[str, Any]) -> bool:
    pressure_envs = {
        'orbital_habitat', 'pressurized_habitat', 'vacuum_exposed_dock',
        'vacuum', 'microgravity_habitat',
    }
    for place in world_doc.get('places') or []:
        if not isinstance(place, dict):
            continue
        env = _norm(place.get('physicalEnvironment') or place.get('environment') or '')
        if env in pressure_envs or 'vacuum' in env or 'pressurized' in env or 'orbital' in env:
            return True
        if place.get('pressureStatus') not in (None, '') or place.get('pressureDifferential') not in (None, ''):
            return True
    milieu = world_doc.get('milieuFacts') if isinstance(world_doc.get('milieuFacts'), dict) else {}
    env = _norm(milieu.get('physicalEnvironment') or milieu.get('environment') or '')
    return env in pressure_envs or 'vacuum' in env or 'orbital' in env


def producer_catalog() -> list[dict[str, Any]]:
    """Declared producers for inspection / GM tooling / cost estimates."""
    return [
        {
            'id': 'world_hierarchy',
            'version': 'world_hierarchy_v1',
            'capabilities': ['global_structure', 'spatial_links', 'granularity'],
            'preconditions': ['places_or_world_scope'],
            'inputs': ['world.places', 'world.worldId', 'seed'],
            'outputs': ['world.worldHierarchy'],
            'phenomena': ['spatial_membership', 'practicable_links'],
            'limits': ['not_a_climate_engine'],
            'estimatedCost': {'kind': 'cpu', 'units': 'low'},
            'validation': 'hierarchy_document.ready',
        },
        {
            'id': 'milieu_sketch',
            'version': 'milieu_sketch_v1',
            'capabilities': ['livelihood', 'exchange', 'local_practice_cues'],
            'preconditions': ['places'],
            'inputs': ['world.places', 'foundry', 'seed'],
            'outputs': ['world.milieuFacts', 'inhabitedRegion.milieu'],
            'phenomena': ['ordinary_material_life'],
            'limits': ['not_full_ecology'],
            'estimatedCost': {'kind': 'cpu', 'units': 'low'},
            'validation': 'milieu.ready_or_folded',
        },
        {
            'id': 'causal_geography',
            'version': 'causal_geography_v1',
            'capabilities': ['barrier_mechanism', 'infrastructure_ladder', 'access', 'activity'],
            'preconditions': ['structured_physical_barrier_facts', 'two_places'],
            'inputs': ['world.places.physicalEnvironment|hydrology|pressure*', 'seed'],
            'outputs': ['world.causalGeography'],
            'phenomena': ['hydrological_crossing', 'pressure_barrier'],
            'limits': ['network_of_consecutive_pairs', 'crossing_runtime_primary_pair'],
            'estimatedCost': {'kind': 'cpu', 'units': 'low'},
            'validation': 'causalGeography.ready',
        },
        {
            'id': 'causal_societies',
            'version': 'causal_societies_v1',
            'capabilities': ['communities', 'practices', 'epistemic_channels'],
            'preconditions': ['shared_functional_environment_or_geo_ready'],
            'inputs': ['world.causalGeography?', 'world.places', 'seed'],
            'outputs': ['world.causalSocieties'],
            'phenomena': [
                'collective_stewardship', 'contractual_exchange', 'kinship_household',
            ],
            'limits': ['compose_extra_requires_geography_network'],
            'estimatedCost': {'kind': 'cpu', 'units': 'low'},
            'validation': 'causalSocieties.ready',
        },
        {
            'id': 'material_economy',
            'version': 'material_economy_v1',
            'capabilities': ['resident_estimates', 'resource_accounts', 'production_inputs',
                             'bounded_exchange', 'historical_ledger', 'causal_openings'],
            'preconditions': ['resident_places_or_explicit_economy_inputs'],
            'inputs': ['inhabitedRegion.places', 'localEcology', 'causalGeography',
                       'causalSocieties', 'places.economyInputs', 'seed'],
            'outputs': ['economicModel', 'campaignContinuity.populationOverlays.materialEconomy'],
            'phenomena': ['daily_material_life', 'scarcity', 'supply_chain', 'aggregate_demography'],
            'limits': ['fictional_units', 'not_a_calibrated_market_or_census'],
            'estimatedCost': {'kind': 'cpu', 'units': 'low'},
            'validation': 'economicModel.ready_and_conservation',
        },
    ]


def select_producer_ids(world_doc: dict[str, Any]) -> list[str]:
    """Choose producers from structured world facts — never from genre labels."""
    if not isinstance(world_doc, dict):
        return []
    selected: list[str] = []
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    if places or world_doc.get('worldId'):
        selected.append('world_hierarchy')
    if places:
        selected.append('milieu_sketch')
    if len(places) >= 2 and (_has_hydro_facts(world_doc) or _has_pressure_facts(world_doc)):
        selected.append('causal_geography')
    # Societies: after geography ready, or when a shared playable link exists.
    geo = world_doc.get('causalGeography') if isinstance(world_doc.get('causalGeography'), dict) else {}
    region = world_doc.get('playableRegion') if isinstance(world_doc.get('playableRegion'), dict) else {}
    if geo.get('ready') or (region.get('ready') and len(places) >= 2):
        selected.append('causal_societies')
    return selected


def _places_with_barrier_facts(world_doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Places that carry structured physical/crossing facts (exclude hierarchy fillers)."""
    rows: list[dict[str, Any]] = []
    for place in world_doc.get('places') or []:
        if not isinstance(place, dict) or not place.get('id'):
            continue
        infra = place.get('crossingInfrastructure')
        has_infra = isinstance(infra, dict) and bool(infra.get('kind') or infra.get('existence'))
        has_hydro = (
            place.get('waterLevel') not in (None, '')
            or (isinstance(place.get('hydrology'), dict) and place['hydrology'].get('present') is True)
            or place.get('riverAccess') not in (None, '', False)
        )
        env = _norm(place.get('physicalEnvironment') or place.get('environment') or '')
        has_pressure = (
            place.get('pressureStatus') not in (None, '')
            or place.get('pressureDifferential') not in (None, '')
            or any(tok in env for tok in ('vacuum', 'pressurized', 'orbital', 'habitat'))
        )
        if has_infra or has_hydro or has_pressure:
            rows.append(place)
    return rows


def _place_pair(world_doc: dict[str, Any]) -> tuple[str, str] | None:
    region = world_doc.get('playableRegion') if isinstance(world_doc.get('playableRegion'), dict) else {}
    link = region.get('link') if isinstance(region.get('link'), dict) else {}
    a = str(link.get('fromPlaceId') or '')
    b = str(link.get('toPlaceId') or '')
    from branch_demo.causal_geography import select_mechanism_ids
    places = {str(p['id']): p for p in world_doc.get('places') or []
              if isinstance(p, dict) and p.get('id')}
    if a in places and b in places and a != b and select_mechanism_ids(places[a], places[b], world_doc):
        return a, b
    ids = list(places)
    # Search only candidate barrier sites first, not an arbitrary first pair.
    candidates = [str(p['id']) for p in _places_with_barrier_facts(world_doc)] or ids
    for first in candidates:
        for second in ids:
            if first != second and select_mechanism_ids(places[first], places[second], world_doc):
                return first, second
    return None


def apply_world_producers(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    language: str = 'fr',
    force: bool = False,
    fresh_regional_network: bool = False,
) -> dict[str, Any]:
    """Run selected specialized producers on an existing world document."""
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    from branch_demo.historical_dossier import requested, attach_documented_region
    if requested(doc):
        return attach_documented_region(doc, seed=seed, language=language)
    from branch_demo.local_ecology import attach_local_ecology, attach_ecological_links
    doc = attach_local_ecology(doc, seed=seed)
    selected = select_producer_ids(doc)
    applied: list[dict[str, Any]] = []
    if (doc.get('localEcology') or {}).get('ready'):
        applied.append({'id': 'local_ecology', 'ok': True, 'factCount': len(doc['localEcology']['facts'])})

    if 'world_hierarchy' in selected:
        try:
            from branch_demo.world_hierarchy import prepare_global_structure, hierarchy_document
            if force or not hierarchy_document(doc):
                doc = prepare_global_structure(doc, seed=seed or 0, force=force)
            applied.append({'id': 'world_hierarchy', 'ok': bool(hierarchy_document(doc))})
        except Exception as exc:
            applied.append({'id': 'world_hierarchy', 'ok': False, 'error': str(exc)[:200]})

    # milieu_sketch is already folded in attach_playable_region; record selection only.
    if 'milieu_sketch' in selected:
        applied.append({
            'id': 'milieu_sketch',
            'ok': bool(doc.get('milieuFacts') or (doc.get('inhabitedRegion') or {}).get('milieu')),
            'note': 'applied_upstream_in_attach_playable_region',
        })

    if 'causal_geography' in selected:
        barrier_places_n = len(_places_with_barrier_facts(doc))
        try:
            from branch_demo.causal_geography import (
                build_causal_geography_for_pair,
                build_causal_geography_network,
                causal_geography_document,
                seed_baseline_geography_event,
            )
            if barrier_places_n >= 3:
                doc = build_causal_geography_network(doc, seed=seed or 0, force=force)
                doc = seed_baseline_geography_event(doc, seed=seed or 0)
            else:
                pair = _place_pair(doc)
                if pair:
                    doc = build_causal_geography_for_pair(
                        doc, pair[0], pair[1], seed=seed or 0, force=force,
                    )
                    doc = seed_baseline_geography_event(doc, seed=seed or 0)
                else:
                    applied.append({'id': 'causal_geography', 'ok': False, 'reason': 'no_place_pair'})
            geo = causal_geography_document(doc) or {}
            net = doc.get('causalGeographyNetwork') if isinstance(doc.get('causalGeographyNetwork'), dict) else {}
            applied.append({
                'id': 'causal_geography',
                'ok': bool(geo.get('ready') or net.get('ready')),
                'pairKey': geo.get('pairKey'),
                'mechanism': geo.get('mechanism'),
                'reason': geo.get('reason'),
                'networkRoutes': len(net.get('routes') or []),
                'foundations': len(doc.get('settlementFoundations') or []),
            })
        except Exception as exc:
            applied.append({'id': 'causal_geography', 'ok': False, 'error': str(exc)[:200]})

    # Re-evaluate societies after geography may have become ready.
    selected_after = select_producer_ids(doc)
    if 'causal_societies' in selected_after:
        try:
            from branch_demo.causal_societies import (
                attach_society_member_profiles,
                build_causal_societies,
                causal_societies_document,
                seed_baseline_society_history,
            )
            net = doc.get('causalGeographyNetwork')
            compose_extra = isinstance(net, dict) and bool(net.get('ready'))
            doc = build_causal_societies(
                doc,
                seed=seed or 0,
                force=force,
                language=language or 'fr',
                compose_extra=compose_extra,
            )
            doc = seed_baseline_society_history(doc, seed=seed or 0, event_count=3)
            doc = attach_society_member_profiles(
                doc, seed=seed or 0, language=language or 'fr',
            )
            soc = causal_societies_document(doc) or {}
            members_with_routines = sum(
                1
                for c in (soc.get('communities') or []) if isinstance(c, dict)
                for m in (c.get('members') or []) if isinstance(m, dict) and m.get('routines')
            )
            applied.append({
                'id': 'causal_societies',
                'ok': bool(soc.get('ready')),
                'communityCount': len(soc.get('communities') or []),
                'baselineEvents': len(soc.get('historicalEvents') or []),
                'composedRegimes': list(soc.get('composedRegimes') or []),
                'membersWithRoutines': members_with_routines,
            })
        except Exception as exc:
            applied.append({'id': 'causal_societies', 'ok': False, 'error': str(exc)[:200]})

    if fresh_regional_network:
        from branch_demo.regional_network import attach_regional_network
        doc = attach_regional_network(doc, seed=seed)
        network = doc.get('regionalNetwork')
        if network:
            selected_after.append('regional_network')
            applied.append({'id':'regional_network','ok':True,'routeCount':len(network['routes']),
                            'eligibleAnchors':len(network['eligibleAnchorIds'])})
    doc = attach_ecological_links(doc)
    from branch_demo.material_economy import attach_economic_model
    doc = attach_economic_model(doc, seed=seed or 0)
    economy = doc.get('economicModel') or {}
    if economy.get('ready'):
        if 'material_economy' not in selected_after:
            selected_after.append('material_economy')
        applied.append({'id': 'material_economy', 'ok': True,
                        'accountCount': len(economy.get('accounts') or []),
                        'tradeLinkCount': len(economy.get('tradeLinks') or []),
                        'diagnostics': economy.get('issues') or []})
    # WF6: ignorable play hooks derived from accepted facts (does not mutate facts).
    try:
        from branch_demo.world_hooks import attach_play_hooks
        doc = attach_play_hooks(doc, seed=seed or 0, language=language or 'fr')
        hooks = doc.get('playHooks') if isinstance(doc.get('playHooks'), dict) else {}
        applied.append({
            'id': 'play_hooks',
            'ok': bool(hooks.get('ready')),
            'hookCount': int(hooks.get('hookCount') or 0),
            'factsUnchanged': bool(hooks.get('factsUnchanged')),
        })
    except Exception as exc:
        applied.append({'id': 'play_hooks', 'ok': False, 'error': str(exc)[:200]})

    doc['worldProducers'] = {
        'version': PRODUCERS_VERSION,
        'selected': selected_after,
        'applied': applied,
        'selectionBasis': 'structured_physical_and_spatial_facts',
        'genreUsed': False,
    }
    return doc
