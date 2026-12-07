"""Lot38 / 38bis — playable causal geography slice.

Chain (interrogable):
  physical milieu → constraints/resources → infrastructure need/proposal/existence →
  access → activity → player action → persistent campaign consequence

38bis invariants:
- Structured accepted physical facts outrank names/summaries/lexical cues.
- Distinguish infrastructure need / proposed / existing / practicable.
- Negation, question, hypothesis, citation do not trigger crossing.
- ``crossed`` moves the actor (or is refused); commandId is idempotent.
- Durable historical journal is never truncated; consultation cache may be.
"""
from __future__ import annotations

import hashlib
import re
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from branch_demo.world_prep_contract import stable_id


CAUSAL_GEOGRAPHY_VERSION = 'causal_geography_v1'

INFRA_NEED = 'need'
INFRA_PROPOSED = 'proposed'
INFRA_EXISTING = 'existing'
INFRA_ABSENT = 'absent'

# Structured physical environment tokens (not free-text summaries).
_PRESSURE_ENVS = {
    'orbital_habitat', 'pressurized_habitat', 'vacuum_exposed_dock',
    'vacuum', 'microgravity_habitat',
}
_HYDRO_KEYS = ('waterLevel', 'riverAccess', 'hydrology')


def _norm(value: Any) -> str:
    return str(value or '').casefold().strip()


def _utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _local_seed(*parts: str, base: int = 0) -> int:
    material = '|'.join([*(str(p) for p in parts), str(base), CAUSAL_GEOGRAPHY_VERSION])
    return int(hashlib.sha256(material.encode('utf-8')).hexdigest()[:8], 16)


def _structured_physical(place: dict[str, Any], world_doc: dict[str, Any]) -> dict[str, Any]:
    """Collect only structured accepted physical fields — never name/summary lexical text."""
    milieu = world_doc.get('milieuFacts') if isinstance(world_doc.get('milieuFacts'), dict) else {}
    env = str(
        place.get('physicalEnvironment')
        or place.get('environment')
        or milieu.get('physicalEnvironment')
        or milieu.get('environment')
        or ''
    ).strip()
    hier = world_doc.get('worldHierarchy') if isinstance(world_doc.get('worldHierarchy'), dict) else {}
    node_phys: dict[str, Any] = {}
    for node in hier.get('nodes') or []:
        if not isinstance(node, dict):
            continue
        if str(node.get('entityId') or '') == str(place.get('id') or ''):
            node_phys = node.get('physicalConstraints') if isinstance(node.get('physicalConstraints'), dict) else {}
            if not env:
                env = str(node_phys.get('environment') or '').strip()
            break
    hydro: dict[str, Any] = {}
    for key in _HYDRO_KEYS:
        if place.get(key) not in (None, '', []):
            hydro[key] = deepcopy(place.get(key))
    if isinstance(place.get('hydrology'), dict):
        hydro.update({k: v for k, v in place['hydrology'].items() if k not in hydro})
    pressure = {}
    if place.get('pressureStatus') not in (None, ''):
        pressure['pressureStatus'] = place.get('pressureStatus')
    if place.get('pressureDifferential') not in (None, ''):
        pressure['pressureDifferential'] = place.get('pressureDifferential')
    if node_phys.get('pressureDifferential'):
        pressure['pressureDifferential'] = node_phys.get('pressureDifferential')
    crossing = place.get('crossingInfrastructure') if isinstance(place.get('crossingInfrastructure'), dict) else {}
    return {
        'environment': env,
        'environmentNorm': _norm(env),
        'hydro': hydro,
        'pressure': pressure,
        'crossingInfrastructure': crossing,
        'source': 'structured_place_or_milieu',
    }


def _is_pressurized_env(env_norm: str) -> bool:
    if env_norm in {_norm(x) for x in _PRESSURE_ENVS}:
        return True
    # Structured compound tokens only (not free prose).
    return any(tok in env_norm for tok in (
        'orbital_habitat', 'pressurized_habitat', 'vacuum_exposed', 'vacuum_', 'microgravity',
    )) or env_norm in {'vacuum', 'orbital', 'pressurized'}


def _is_vacuum_side(env_norm: str) -> bool:
    return 'vacuum' in env_norm or 'exposed_dock' in env_norm


def _is_pressurized_side(env_norm: str) -> bool:
    return 'pressurized' in env_norm or env_norm in {'orbital_habitat', 'orbital'}


def select_mechanism_ids(
    place_a: dict[str, Any],
    place_b: dict[str, Any],
    world_doc: dict[str, Any],
) -> list[str]:
    """Choose mechanisms from structured physical facts only — not genre, names, or summaries."""
    a = _structured_physical(place_a, world_doc)
    b = _structured_physical(place_b, world_doc)
    chosen: list[str] = []
    # Pressure barrier: structured envs / pressure fields — ignore lexical summaries.
    if (
        (_is_pressurized_env(a['environmentNorm']) and _is_pressurized_env(b['environmentNorm']))
        or a['pressure'] or b['pressure']
    ):
        # Require an actual differential situation, not merely the word "habitat" in a name.
        if (
            (_is_vacuum_side(a['environmentNorm']) and _is_pressurized_side(b['environmentNorm']))
            or (_is_vacuum_side(b['environmentNorm']) and _is_pressurized_side(a['environmentNorm']))
            or a['pressure'].get('pressureDifferential')
            or b['pressure'].get('pressureDifferential')
            or a['pressure'].get('pressureStatus')
            or b['pressure'].get('pressureStatus')
            or (
                _is_pressurized_env(a['environmentNorm'])
                and _is_pressurized_env(b['environmentNorm'])
                and a['environmentNorm'] != b['environmentNorm']
            )
        ):
            chosen.append('pressure_barrier')
    # Hydrology: structured keys only (waterLevel / hydrology.present), not "river" in a name.
    hydro_present = False
    for side in (a, b):
        if side['hydro'].get('waterLevel') not in (None, ''):
            hydro_present = True
        hyd = side['hydro'].get('hydrology') if isinstance(side['hydro'].get('hydrology'), dict) else side['hydro']
        if isinstance(hyd, dict) and hyd.get('present') is True:
            hydro_present = True
        if side['hydro'].get('riverAccess') not in (None, '', False):
            hydro_present = True
    if hydro_present:
        chosen.append('hydrological_crossing')
    return chosen


def _edge(
    *,
    world_id: str,
    kind: str,
    from_ref: str,
    to_ref: str,
    explanation: str,
    seed: int,
    depends_on: list[str] | None = None,
    provenance: str = 'procedural',
    mechanism: str = '',
) -> dict[str, Any]:
    eid = stable_id('cedge', world_id, kind, from_ref, to_ref, digest=f'{seed:x}')
    return {
        'id': eid,
        'kind': kind,
        'from': from_ref,
        'to': to_ref,
        'explanation': explanation[:480],
        'dependsOn': list(depends_on or []),
        'localSeed': _local_seed(eid, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': provenance,
        'mechanism': mechanism,
        'validationStatus': 'accepted',
    }


def _resolve_infrastructure_existence(
    place_a: dict[str, Any],
    place_b: dict[str, Any],
    *,
    mechanism: str,
) -> dict[str, Any]:
    """Distinguish need vs proposed vs existing. A river does not prove a ford exists."""
    for place in (place_a, place_b):
        row = place.get('crossingInfrastructure') if isinstance(place.get('crossingInfrastructure'), dict) else {}
        if not row:
            continue
        existence = _norm(row.get('existence') or row.get('status') or '')
        if existence in {INFRA_EXISTING, 'accepted', 'built', 'present'}:
            return {
                'existence': INFRA_EXISTING,
                'kind': str(row.get('kind') or (
                    'airlock_or_dock' if mechanism == 'pressure_barrier' else 'ford_or_ferry'
                )),
                'provenance': str(row.get('source') or row.get('provenance') or 'accepted_place'),
                'warrantedByBarrier': True,
            }
        if existence in {INFRA_PROPOSED, 'planned', 'suggested'}:
            return {
                'existence': INFRA_PROPOSED,
                'kind': str(row.get('kind') or (
                    'airlock_or_dock' if mechanism == 'pressure_barrier' else 'ford_or_ferry'
                )),
                'provenance': str(row.get('source') or 'accepted_place'),
                'warrantedByBarrier': True,
            }
        if existence in {INFRA_ABSENT, 'none', 'destroyed'}:
            return {
                'existence': INFRA_ABSENT,
                'kind': str(row.get('kind') or ''),
                'provenance': str(row.get('source') or 'accepted_place'),
                'warrantedByBarrier': True,
            }
    # No accepted infrastructure fact: barrier creates a need and a procedural proposal only.
    return {
        'existence': INFRA_PROPOSED,
        'kind': 'airlock_or_dock' if mechanism == 'pressure_barrier' else 'ford_or_ferry',
        'provenance': 'procedural_proposal',
        'warrantedByBarrier': True,
        'note': 'Barrier creates a need; proposal is not an existing practicable crossing.',
    }


def _access_practicable(
    mechanism: str,
    constraint_value: Any,
    *,
    infrastructure_existence: str,
) -> tuple[bool, str]:
    existence = _norm(infrastructure_existence)
    if existence in {INFRA_ABSENT, 'none', 'destroyed'}:
        return False, 'infrastructure_absent'
    if existence in {INFRA_PROPOSED, INFRA_NEED, 'planned', 'suggested', ''}:
        return False, 'infrastructure_proposed_not_existing'
    if existence not in {INFRA_EXISTING, 'accepted', 'built', 'present'}:
        return False, f'infrastructure_existence_unknown:{existence}'

    if mechanism == 'pressure_barrier':
        value = _norm(constraint_value)
        if value in {'equalized', 'safe', 'matched', 'ok'}:
            return True, 'pressure_equalized_airlock_usable'
        if value in {'differential', 'unsafe', 'breach', 'critical'}:
            return False, 'pressure_differential_blocks_crossing'
        if value in {'', 'unknown', 'unset'}:
            return False, 'pressure_state_unknown_treat_as_blocked'
        return False, f'pressure_state:{value}'
    if mechanism == 'hydrological_crossing':
        value = _norm(constraint_value)
        if value in {'low', 'passable', 'fordable', 'calm', 'medium', 'moderate'}:
            return True, 'water_level_allows_crossing'
        if value in {'high', 'flood', 'impassable', 'spate'}:
            return False, 'water_level_blocks_crossing'
        if value in {'', 'unknown', 'unset', 'normal'}:
            return True, 'water_level_allows_ferry'
        return False, f'water_level_unhandled:{value}'
    return False, 'unknown_mechanism'


def build_causal_geography_for_pair(
    world_doc: dict[str, Any],
    place_a_id: str,
    place_b_id: str,
    *,
    seed: int = 0,
    force: bool = False,
) -> dict[str, Any]:
    """Attach a causal geography slice for one place pair onto the world document."""
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    existing = doc.get('causalGeography') if isinstance(doc.get('causalGeography'), dict) else {}
    pair_key = f'{place_a_id}|{place_b_id}'
    if (
        existing.get('ready')
        and existing.get('version') == CAUSAL_GEOGRAPHY_VERSION
        and str(existing.get('pairKey') or '') == pair_key
        and not force
    ):
        return doc

    places = {str(p.get('id') or ''): p for p in (doc.get('places') or []) if isinstance(p, dict)}
    place_a = places.get(str(place_a_id)) or {}
    place_b = places.get(str(place_b_id)) or {}
    if not place_a or not place_b:
        doc['causalGeography'] = {
            'version': CAUSAL_GEOGRAPHY_VERSION,
            'ready': False,
            'reason': 'missing_places',
            'pairKey': pair_key,
        }
        return doc

    world_id = str(doc.get('worldId') or 'world')
    mechanisms = select_mechanism_ids(place_a, place_b, doc)
    if not mechanisms:
        doc['causalGeography'] = {
            'version': CAUSAL_GEOGRAPHY_VERSION,
            'ready': False,
            'reason': 'no_physical_barrier_mechanism',
            'pairKey': pair_key,
            'note': 'Structured physical facts required; names/summaries are ignored.',
        }
        return doc

    mechanism = mechanisms[0]
    infra_resolution = _resolve_infrastructure_existence(place_a, place_b, mechanism=mechanism)
    infra_existence = str(infra_resolution.get('existence') or INFRA_PROPOSED)

    accepted_constraint = None
    for bag in (place_a, place_b):
        if mechanism == 'hydrological_crossing' and bag.get('waterLevel') not in (None, ''):
            accepted_constraint = {
                'key': 'waterLevel',
                'value': bag.get('waterLevel'),
                'provenance': 'accepted_place',
            }
            break
        if mechanism == 'pressure_barrier' and bag.get('pressureStatus') not in (None, ''):
            accepted_constraint = {
                'key': 'pressureStatus',
                'value': bag.get('pressureStatus'),
                'provenance': 'accepted_place',
            }
            break

    if mechanism == 'pressure_barrier':
        constraint_key = 'pressureStatus'
        default_value = (accepted_constraint or {}).get('value') or 'differential'
        infra_kind = str(infra_resolution.get('kind') or 'airlock_or_dock')
        resource_kind = 'pressurized_atmosphere'
        activity_kind = 'cycle_airlock_crossing'
        activity_label = 'franchir le sas pressurisé'
    else:
        constraint_key = 'waterLevel'
        default_value = (accepted_constraint or {}).get('value') or 'normal'
        infra_kind = str(infra_resolution.get('kind') or 'ford_or_ferry')
        resource_kind = 'surface_water'
        activity_kind = 'ford_or_ferry_crossing'
        activity_label = 'franchir le passage fluvial'

    provenance = str((accepted_constraint or {}).get('provenance') or 'procedural')
    constraint_id = stable_id('cconst', world_id, place_a_id, constraint_key, digest=f'{seed:x}')
    resource_id = stable_id('cres', world_id, place_a_id, resource_kind, digest=f'{seed + 1:x}')
    need_id = stable_id('cneed', world_id, place_a_id, place_b_id, digest=f'{seed + 5:x}')
    infra_id = stable_id('cinfra', world_id, place_a_id, place_b_id, infra_kind, digest=f'{seed + 2:x}')
    access_id = stable_id('caccess', world_id, place_a_id, place_b_id, digest=f'{seed + 3:x}')
    activity_id = stable_id('cact', world_id, place_a_id, activity_kind, digest=f'{seed + 4:x}')

    constraint = {
        'id': constraint_id,
        'key': constraint_key,
        'value': default_value,
        'placeIds': [place_a_id, place_b_id],
        'mechanism': mechanism,
        'localSeed': _local_seed(constraint_id, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': provenance,
        'validationStatus': 'accepted',
        'dependsOn': [f'milieu:{place_a_id}', f'milieu:{place_b_id}'],
    }
    resource = {
        'id': resource_id,
        'kind': resource_kind,
        'placeIds': [place_a_id],
        'summary': (
            'Atmosphère et différentiel de pression entre volumes.'
            if mechanism == 'pressure_barrier'
            else 'Ressource hydrique conditionnant le passage.'
        ),
        'localSeed': _local_seed(resource_id, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': provenance if provenance == 'accepted_place' else 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [constraint_id],
    }
    infrastructure_need = {
        'id': need_id,
        'kind': 'crossing_need',
        'mechanism': mechanism,
        'fromPlaceId': place_a_id,
        'toPlaceId': place_b_id,
        'explanation': (
            'Barrière physique structurée : un franchissement nécessiterait une infrastructure adaptée. '
            'Le besoin n’établit pas l’existence d’un gué, bac ou sas.'
        ),
        'localSeed': _local_seed(need_id, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [constraint_id, resource_id],
    }
    infrastructure = {
        'id': infra_id,
        'kind': infra_kind,
        'fromPlaceId': place_a_id,
        'toPlaceId': place_b_id,
        'existence': infra_existence,
        'existenceLadder': [INFRA_NEED, INFRA_PROPOSED, INFRA_EXISTING],
        'summary': (
            'Sas / dock reliant deux milieux à pressions distinctes.'
            if mechanism == 'pressure_barrier'
            else 'Gué ou bac reliant deux rives selon le niveau d’eau.'
        ),
        'warrantedByBarrier': True,
        'localSeed': _local_seed(infra_id, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': str(infra_resolution.get('provenance') or 'procedural_proposal'),
        'validationStatus': 'accepted',
        'dependsOn': [need_id, constraint_id, resource_id],
        'note': infra_resolution.get('note') or '',
    }

    practicable, reason = _access_practicable(
        mechanism, default_value, infrastructure_existence=infra_existence,
    )
    access = {
        'id': access_id,
        'fromPlaceId': place_a_id,
        'toPlaceId': place_b_id,
        'status': 'validated' if practicable else 'existing',
        'practicable': practicable,
        'reason': reason,
        'linkStatus': 'validated' if practicable else 'existing',
        'mechanism': mechanism,
        'infrastructureId': infra_id,
        'infrastructureExistence': infra_existence,
        'constraintId': constraint_id,
        'localSeed': _local_seed(access_id, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [infra_id, constraint_id],
        'explanation': (
            f"Accès {'ouvert' if practicable else 'bloqué'} parce que {reason} "
            f"(contrainte {constraint_key}={default_value}; infra={infra_existence})."
        ),
    }
    activity = {
        'id': activity_id,
        'kind': activity_kind,
        'label': activity_label,
        'placeId': place_a_id,
        'requiresAccessId': access_id,
        'enabled': practicable,
        'disabledReason': None if practicable else reason,
        'playerAffordances': (
            ['cross_now', 'observe_barrier'] if practicable
            else ['wait_or_prepare', 'observe_barrier', 'seek_alternate']
        ),
        'localSeed': _local_seed(activity_id, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [access_id],
        'explanation': (
            f"Activité « {activity_label} » "
            f"{'disponible' if practicable else 'indisponible'} : {reason}."
        ),
    }

    edges = [
        _edge(
            world_id=world_id, kind='milieu_to_constraint',
            from_ref=f'milieu:{place_a_id}', to_ref=constraint_id,
            explanation=f'Le milieu physique structuré impose la contrainte {constraint_key}.',
            seed=seed, mechanism=mechanism, provenance=provenance,
        ),
        _edge(
            world_id=world_id, kind='constraint_to_resource',
            from_ref=constraint_id, to_ref=resource_id,
            explanation='La contrainte structure la ressource locale exploitable ou dangereuse.',
            seed=seed + 1, depends_on=[constraint_id], mechanism=mechanism,
        ),
        _edge(
            world_id=world_id, kind='resource_to_infrastructure_need',
            from_ref=resource_id, to_ref=need_id,
            explanation='La barrière crée un besoin de franchissement, sans prouver qu’une infrastructure existe.',
            seed=seed + 5, depends_on=[resource_id, constraint_id], mechanism=mechanism,
        ),
        _edge(
            world_id=world_id, kind='need_to_infrastructure',
            from_ref=need_id, to_ref=infra_id,
            explanation=(
                f"Infrastructure {infra_existence}: "
                f"{'fait accepté' if infra_existence == INFRA_EXISTING else 'proposition procédurale non praticable seule'}."
            ),
            seed=seed + 2, depends_on=[need_id], mechanism=mechanism,
            provenance=str(infra_resolution.get('provenance') or 'procedural_proposal'),
        ),
        _edge(
            world_id=world_id, kind='infrastructure_to_access',
            from_ref=infra_id, to_ref=access_id,
            explanation=access['explanation'],
            seed=seed + 3, depends_on=[infra_id, constraint_id], mechanism=mechanism,
        ),
        _edge(
            world_id=world_id, kind='access_to_activity',
            from_ref=access_id, to_ref=activity_id,
            explanation=activity['explanation'],
            seed=seed + 4, depends_on=[access_id], mechanism=mechanism,
        ),
    ]

    from branch_demo.world_hierarchy import (
        prepare_global_structure, LINK_EXISTING, LINK_VALIDATED, LINK_PROPOSED,
    )
    doc = prepare_global_structure(doc, seed=seed)
    hier = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
    nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    by_entity = {str(n.get('entityId') or ''): n for n in nodes}
    src = by_entity.get(place_a_id)
    dst = by_entity.get(place_b_id)
    if src and dst:
        links = [
            l for l in list(src.get('links') or [])
            if not (
                isinstance(l, dict)
                and str(l.get('toNodeId') or '') == str(dst.get('id') or '')
                and (l.get('synthetic') or l.get('causalAccessId'))
            )
        ]
        if infra_existence == INFRA_EXISTING:
            status = LINK_VALIDATED if practicable else LINK_EXISTING
            practicable_flag = practicable
            synthetic = False
        else:
            status = LINK_PROPOSED
            practicable_flag = False
            synthetic = infra_existence == INFRA_PROPOSED
        links.append({
            'toNodeId': dst.get('id'),
            'toEntityId': place_b_id,
            'mode': infra_kind,
            'accessCondition': reason,
            'physicalConstraint': {'constraintId': constraint_id, 'value': default_value},
            'kind': 'causal_travel_link',
            'status': status,
            'practicable': practicable_flag,
            'synthetic': synthetic,
            'infrastructureExistence': infra_existence,
            'causalAccessId': access_id,
            'infrastructureId': infra_id,
        })
        src['links'] = links
        hier['nodes'] = nodes
        doc['worldHierarchy'] = hier

    doc['causalGeography'] = {
        'version': CAUSAL_GEOGRAPHY_VERSION,
        'ready': True,
        'pairKey': pair_key,
        'placeIds': [place_a_id, place_b_id],
        'mechanism': mechanism,
        'mechanismsAvailable': mechanisms,
        'constraints': [constraint],
        'resources': [resource],
        'infrastructureNeeds': [infrastructure_need],
        'infrastructures': [infrastructure],
        'accessRules': [access],
        'activities': [activity],
        'edges': edges,
        'seed': int(seed),
    }
    return doc


def causal_geography_document(world_doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(world_doc, dict):
        return None
    geo = world_doc.get('causalGeography')
    return deepcopy(geo) if isinstance(geo, dict) else None


def explain_causal_chain(
    world_doc: dict[str, Any],
    *,
    target_id: str = '',
) -> dict[str, Any]:
    geo = causal_geography_document(world_doc) or {}
    if not geo.get('ready'):
        return {'ok': False, 'reason': geo.get('reason') or 'not_ready', 'steps': []}
    edges = [e for e in (geo.get('edges') or []) if isinstance(e, dict)]
    if target_id:
        by_to: dict[str, list] = {}
        for e in edges:
            by_to.setdefault(str(e.get('to') or ''), []).append(e)
        ordered: list[dict[str, Any]] = []
        seen: set[str] = set()

        def walk(nid: str) -> None:
            if nid in seen:
                return
            seen.add(nid)
            for e in by_to.get(nid, []):
                walk(str(e.get('from') or ''))
                ordered.append(e)

        walk(str(target_id))
        steps = ordered
    else:
        order = [
            'milieu_to_constraint', 'constraint_to_resource', 'resource_to_infrastructure_need',
            'need_to_infrastructure', 'infrastructure_to_access', 'access_to_activity',
            # legacy kind from pre-38bis traces
            'resource_to_infrastructure',
        ]
        rank = {k: i for i, k in enumerate(order)}
        steps = sorted(edges, key=lambda e: rank.get(str(e.get('kind') or ''), 99))
    return {
        'ok': True,
        'mechanism': geo.get('mechanism'),
        'steps': [
            {
                'id': s.get('id'),
                'kind': s.get('kind'),
                'from': s.get('from'),
                'to': s.get('to'),
                'explanation': s.get('explanation'),
                'dependsOn': s.get('dependsOn'),
                'validationStatus': s.get('validationStatus'),
            }
            for s in steps
        ],
        'access': deepcopy((geo.get('accessRules') or [None])[0]),
        'activity': deepcopy((geo.get('activities') or [None])[0]),
        'infrastructure': deepcopy((geo.get('infrastructures') or [None])[0]),
    }


def _campaign_causal_overlay(state: dict[str, Any]) -> dict[str, Any]:
    from branch_demo.world_campaign_layers import ensure_campaign_continuity, campaign_continuity_document
    ensure_campaign_continuity(state, seed=int(state.get('seed') or 0))
    cont = campaign_continuity_document(state) or {}
    overlays = cont.setdefault('populationOverlays', {})
    causal = overlays.setdefault('causalGeography', {})
    if not isinstance(causal, dict):
        causal = {}
        overlays['causalGeography'] = causal
    causal.setdefault('constraintOverrides', {})
    causal.setdefault('accessState', {})
    # Consultation cache (may be trimmed) vs durable append-only journal (never truncated).
    causal.setdefault('consequencesCache', [])
    causal.setdefault('historicalJournal', [])
    # Backward-compatible aliases.
    if 'historicalConsequences' in causal and not causal.get('historicalJournal'):
        causal['historicalJournal'] = list(causal.get('historicalConsequences') or [])
    if 'consequences' in causal and not causal.get('consequencesCache'):
        causal['consequencesCache'] = list(causal.get('consequences') or [])
    state['campaignContinuity'] = cont
    return causal


def _infra_existence_from_geo(geo: dict[str, Any]) -> str:
    infra = (geo.get('infrastructures') or [{}])[0] if isinstance(geo.get('infrastructures'), list) else {}
    return str((infra or {}).get('existence') or INFRA_PROPOSED)


def effective_causal_geography(
    world_doc: dict[str, Any] | None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    geo = causal_geography_document(world_doc)
    if not geo or not geo.get('ready'):
        return geo
    out = deepcopy(geo)
    infra_existence = _infra_existence_from_geo(out)
    if not isinstance(state, dict):
        # Recompute practicable from existence + constraint even without campaign.
        for access in out.get('accessRules') or []:
            if not isinstance(access, dict):
                continue
            constraint = next(
                (c for c in (out.get('constraints') or []) if str(c.get('id') or '') == str(access.get('constraintId') or '')),
                {},
            )
            practicable, reason = _access_practicable(
                str(out.get('mechanism') or ''), constraint.get('value'),
                infrastructure_existence=infra_existence,
            )
            access['practicable'] = practicable
            access['reason'] = reason
            access['infrastructureExistence'] = infra_existence
        for activity in out.get('activities') or []:
            if not isinstance(activity, dict):
                continue
            access = next(
                (a for a in (out.get('accessRules') or []) if str(a.get('id') or '') == str(activity.get('requiresAccessId') or '')),
                {},
            )
            activity['enabled'] = bool(access.get('practicable'))
            activity['disabledReason'] = None if activity['enabled'] else access.get('reason')
        return out

    from branch_demo.world_campaign_layers import campaign_continuity_document
    cont = campaign_continuity_document(state) or {}
    overlay = ((cont.get('populationOverlays') or {}).get('causalGeography') or {})
    if not isinstance(overlay, dict):
        overlay = {}
    overrides = overlay.get('constraintOverrides') if isinstance(overlay.get('constraintOverrides'), dict) else {}
    access_state = overlay.get('accessState') if isinstance(overlay.get('accessState'), dict) else {}
    for constraint in out.get('constraints') or []:
        if not isinstance(constraint, dict):
            continue
        cid = str(constraint.get('id') or '')
        if cid in overrides:
            row = overrides[cid]
            constraint['value'] = row.get('value') if isinstance(row, dict) else row
            constraint['overrideSource'] = 'campaign'
    for access in out.get('accessRules') or []:
        if not isinstance(access, dict):
            continue
        aid = str(access.get('id') or '')
        constraint = next(
            (c for c in (out.get('constraints') or []) if str(c.get('id') or '') == str(access.get('constraintId') or '')),
            {},
        )
        value = constraint.get('value')
        practicable, reason = _access_practicable(
            str(out.get('mechanism') or ''), value,
            infrastructure_existence=infra_existence,
        )
        if aid in access_state and isinstance(access_state[aid], dict):
            stamp = access_state[aid]
            if stamp.get('validationStatus') != 'stale':
                access['practicable'] = bool(stamp.get('practicable'))
                access['reason'] = stamp.get('reason') or reason
                access['validationStatus'] = stamp.get('validationStatus') or access.get('validationStatus')
                access['infrastructureExistence'] = infra_existence
                continue
        access['practicable'] = practicable
        access['reason'] = reason
        access['infrastructureExistence'] = infra_existence
        access['explanation'] = (
            f"Accès {'ouvert' if practicable else 'bloqué'} parce que {reason} "
            f"(contrainte {constraint.get('key')}={value}; infra={infra_existence})."
        )
    for activity in out.get('activities') or []:
        if not isinstance(activity, dict):
            continue
        access = next(
            (a for a in (out.get('accessRules') or []) if str(a.get('id') or '') == str(activity.get('requiresAccessId') or '')),
            {},
        )
        enabled = bool(access.get('practicable'))
        activity['enabled'] = enabled
        activity['disabledReason'] = None if enabled else access.get('reason')
        activity['playerAffordances'] = (
            ['cross_now', 'observe_barrier'] if enabled
            else ['wait_or_prepare', 'observe_barrier', 'seek_alternate']
        )
        activity['explanation'] = (
            f"Activité « {activity.get('label')} » "
            f"{'disponible' if enabled else 'indisponible'} : {access.get('reason')}."
        )
    out['campaignOverlayApplied'] = True
    journal = list(overlay.get('historicalJournal') or overlay.get('historicalConsequences') or [])
    cache = list(overlay.get('consequencesCache') or overlay.get('consequences') or [])
    out['historicalJournal'] = journal
    out['historicalConsequences'] = journal  # alias
    out['consequencesCache'] = cache
    out['consequences'] = cache
    return out


def apply_causal_constraint_change(
    world_doc: dict[str, Any],
    *,
    constraint_key: str,
    new_value: Any,
    state: dict[str, Any] | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    geo = causal_geography_document(doc) or {}
    if not geo.get('ready'):
        return {'ok': False, 'reason': 'causal_geography_not_ready'}
    constraint = next(
        (c for c in (geo.get('constraints') or []) if isinstance(c, dict) and str(c.get('key') or '') == str(constraint_key)),
        None,
    )
    if not constraint:
        return {'ok': False, 'reason': 'constraint_not_found', 'key': constraint_key}
    old_value = constraint.get('value')
    constraint_id = str(constraint.get('id') or '')
    infra_existence = _infra_existence_from_geo(geo)

    if isinstance(state, dict):
        overlay = _campaign_causal_overlay(state)
        overlay['constraintOverrides'][constraint_id] = {
            'value': new_value,
            'previousValue': old_value,
            'changedAt': _utc(),
            'seed': int(seed),
        }
        for access in geo.get('accessRules') or []:
            if not isinstance(access, dict):
                continue
            if str(access.get('constraintId') or '') != constraint_id:
                continue
            practicable, reason = _access_practicable(
                str(geo.get('mechanism') or ''), new_value,
                infrastructure_existence=infra_existence,
            )
            overlay['accessState'][str(access.get('id') or '')] = {
                'practicable': practicable,
                'reason': reason,
                'validationStatus': 'accepted',
                'revisedFrom': 'constraint_change',
                'previousValue': old_value,
                'value': new_value,
                'infrastructureExistence': infra_existence,
                'updatedAt': _utc(),
            }
        return {
            'ok': True,
            'constraintId': constraint_id,
            'previousValue': old_value,
            'value': new_value,
            'writtenTo': 'campaignContinuity.populationOverlays.causalGeography',
            'world': doc,
            'effective': effective_causal_geography(doc, state),
        }

    for c in geo.get('constraints') or []:
        if isinstance(c, dict) and str(c.get('id') or '') == constraint_id:
            c['value'] = new_value
            c['previousValue'] = old_value
    for access in geo.get('accessRules') or []:
        if not isinstance(access, dict) or str(access.get('constraintId') or '') != constraint_id:
            continue
        practicable, reason = _access_practicable(
            str(geo.get('mechanism') or ''), new_value,
            infrastructure_existence=infra_existence,
        )
        access['practicable'] = practicable
        access['reason'] = reason
        access['infrastructureExistence'] = infra_existence
        access['explanation'] = (
            f"Accès {'ouvert' if practicable else 'bloqué'} parce que {reason} "
            f"(contrainte {constraint_key}={new_value}; infra={infra_existence})."
        )
    for activity in geo.get('activities') or []:
        if not isinstance(activity, dict):
            continue
        access = next(
            (a for a in (geo.get('accessRules') or []) if str(a.get('id') or '') == str(activity.get('requiresAccessId') or '')),
            {},
        )
        activity['enabled'] = bool(access.get('practicable'))
        activity['disabledReason'] = None if activity['enabled'] else access.get('reason')
    doc['causalGeography'] = geo
    return {
        'ok': True,
        'constraintId': constraint_id,
        'previousValue': old_value,
        'value': new_value,
        'writtenTo': 'world.causalGeography',
        'world': doc,
        'effective': geo,
    }


def classify_crossing_utterance(text: str) -> dict[str, Any]:
    """Classify player text: only affirmative declared intent may trigger a crossing."""
    raw = str(text or '').strip()
    low = _norm(raw)
    if not raw:
        return {'kind': 'empty', 'isAffirmativeCrossing': False}

    # Citation / reported speech.
    if raw.startswith(('«', '"', '“', "'")) or ' a dit' in low or 'dit que' in low or 'selon ' in low[:12]:
        return {'kind': 'citation', 'isAffirmativeCrossing': False}
    # Hypothesis / conditional.
    if any(tok in low for tok in (
        'si je ', 'si j’', "si j'", 'je pourrais', 'je pourrai', 'au cas où',
        'hypothèse', 'suppose que', 'imaginer que', 'if i ',
    )):
        return {'kind': 'hypothesis', 'isAffirmativeCrossing': False}
    # Question.
    if raw.endswith('?') or any(tok in low for tok in (
        'puis-je', 'est-ce que', 'est ce que', 'est-il possible', 'can i ', 'could i ',
        'dois-je', 'faut-il',
    )):
        return {'kind': 'question', 'isAffirmativeCrossing': False}
    # Negation / refusal of crossing.
    if any(tok in low for tok in (
        'je ne traverse', 'je ne franchis', 'je ne passe pas', 'ne pas traverser',
        'ne pas franchir', 'pas traverser', 'pas franchir', 'refuse de traverser',
        'i do not cross', "don't cross", 'do not cross',
    )):
        return {'kind': 'negation', 'isAffirmativeCrossing': False}

    crossing_tokens = (
        'je traverse', 'je franchis', 'je passe par', 'je passe le', 'je passe la',
        'traverser ', 'franchir ', 'cycle le sas', 'utiliser le sas', 'prendre le bac',
        'passer le gué', 'passer le sas', 'i cross', 'i traverse',
    )
    if any(tok in low for tok in crossing_tokens):
        return {'kind': 'affirmative_crossing', 'isAffirmativeCrossing': True}
    # Lone topic words without first-person intent are not enough.
    if any(tok in low for tok in ('gué', 'sas', 'airlock', 'bac', 'traverse', 'franchir')):
        return {'kind': 'topic_mention', 'isAffirmativeCrossing': False}
    return {'kind': 'other', 'isAffirmativeCrossing': False}


def _is_crossing_intent(text: str) -> bool:
    return bool(classify_crossing_utterance(text).get('isAffirmativeCrossing'))


def _move_actor_to_place(state: dict[str, Any], *, actor_id: str, place_id: str, place_name: str = '') -> dict[str, Any]:
    """Apply the same location fields the travel/presence path uses."""
    moved = False
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        rows = actors.get(bucket) if isinstance(actors.get(bucket), list) else []
        for row in rows:
            if not isinstance(row, dict):
                continue
            if str(row.get('id') or '') != str(actor_id or ''):
                continue
            row['currentLocation'] = place_id or place_name
            if place_id:
                row['currentLocationId'] = place_id
            moved = True
    scene = state.setdefault('scene', {})
    if isinstance(scene, dict) and moved:
        # Scene locus follows the acting PC when they were the scene focus or alone.
        scene['locationId'] = place_id or scene.get('locationId')
        if place_name:
            scene['location'] = place_name
        elif place_id:
            scene['location'] = place_id
    return {'moved': moved, 'toPlaceId': place_id, 'toPlaceName': place_name}


def _select_crossing_slice(world_doc, state, actor_id, text):
    """Select an adjacent canonical route, never teleport to the primary pair."""
    import re
    primary = causal_geography_document(world_doc) or {}
    network = world_doc.get('causalGeographyNetwork') or {}
    routes = network.get('routes') or []
    places = {str(p['id']): p for p in world_doc.get('places') or []
              if isinstance(p, dict) and p.get('id')}
    actor = next((a for bucket in ('humans', 'aiPlayers', 'npcs')
                  for a in (state.get('actors') or {}).get(bucket, [])
                  if isinstance(a, dict) and str(a.get('id')) == str(actor_id)), {})
    location = str(actor.get('currentLocationId') or actor.get('currentLocation') or
                   (state.get('scene') or {}).get('locationId') or '')
    location = next((pid for pid, p in places.items()
                     if _norm(p.get('name')) == _norm(location)), location)
    if world_doc.get('geographicDepth'):
        from branch_demo.local_travel import _resolve
        try:
            display = _resolve(places,actor.get('currentLocation'))
            identity = _resolve(places,actor.get('currentLocationId'))
        except ValueError:
            return None,False,'unknown_actor_location'
        if ((display and identity and display!=identity) or
                (actor.get('currentLocation') and not display)):
            return None,False,'unknown_actor_location'
        location=display or identity
        if not location:
            return None,False,'unknown_actor_location'
    if not routes:
        if world_doc.get('geographicDepth'):
            access = (primary.get('accessRules') or [{}])[0]
            a,b=access.get('fromPlaceId'),access.get('toPlaceId')
            if not location or location not in (a,b):
                return None,False,'no_adjacent_route'
            target=a if location==b else b
            low=_norm(text)
            named={pid for pid,p in places.items() if pid!=location and
                   any(token and re.search(r'(?<!\w)'+re.escape(token)+r'(?!\w)',low)
                       for token in (_norm(p.get('name')),_norm(pid)))}
            if named and target not in named:
                return None,False,'no_adjacent_route'
            return world_doc,location==b,None
        return world_doc, False, None
    if not location or location not in places:
        return None, False, 'unknown_actor_location'
    candidates = []
    for route in routes:
        origin, dest = str(route.get('fromPlaceId') or ''), str(route.get('toPlaceId') or '')
        if location not in (origin, dest):
            continue
        reverse = location == dest
        target = origin if reverse else dest
        if target in places:
            candidates.append((route, reverse, target))
    low = _norm(text)
    named = {pid for pid, p in places.items() if pid != location and
             any(token and re.search(r'(?<!\w)' + re.escape(token) + r'(?!\w)', low)
                 for token in (_norm(p.get('name')), _norm(pid)))}
    if named:
        candidates = [item for item in candidates if item[2] in named]
    if len(candidates) != 1:
        return None, False, 'ambiguous_route' if candidates else 'no_adjacent_route'
    route, reverse, _ = candidates[0]
    if (primary.get('accessRules') or [{}])[0].get('id') == route.get('accessId'):
        return world_doc, reverse, None
    # New networks retain the exact accepted slice. Legacy summaries alone
    # cannot prove the identity of the underlying constraint and access.
    slice_doc = route.get('causalSlice')
    if not isinstance(slice_doc, dict) or not slice_doc.get('ready'):
        return None, False, 'route_slice_unavailable'
    return {**world_doc, 'causalGeography': slice_doc}, reverse, None


def attempt_causal_crossing(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    text: str,
    actor_id: str = '',
    command_id: str = '',
    seed: int = 0,
) -> dict[str, Any]:
    """Player attempts crossing; idempotent on commandId; crossed implies location change."""
    if not world_doc.get('geographicDepth'):
        return _attempt_causal_crossing(state,world_doc,text=text,actor_id=actor_id,
                                        command_id=command_id,seed=seed)
    # An arrival plus its clock and durable receipt are one mutation. If the
    # clock/economy refuses the advance, the caller retains its original state.
    trial=deepcopy(state)
    result=_attempt_causal_crossing(trial,world_doc,text=text,actor_id=actor_id,
                                    command_id=command_id,seed=seed)
    if trial==state:
        return result
    for key,value in trial.items():
        if key in state and value==state[key]:
            continue
        if key=='actors' and isinstance(state.get(key),dict):
            for bucket,rows in value.items():
                if not isinstance(rows,list):
                    state[key][bucket]=rows
                    continue
                prior={p.get('id'):p for p in state[key].get(bucket,[]) if isinstance(p,dict)}
                merged=[]
                for person in rows:
                    original=prior.get(person.get('id')) if isinstance(person,dict) else None
                    if original is not None:
                        original.clear()
                        original.update(person)
                        merged.append(original)
                    else:
                        merged.append(person)
                state[key][bucket]=merged
        elif key=='scene' and isinstance(state.get(key),dict):
            state[key].clear()
            state[key].update(value)
        else:
            state[key]=value
    # The population index is an intentional live alias of campaign continuity.
    if isinstance(state.get('campaignContinuity'),dict) and isinstance(state.get('populationContinuity'),dict):
        state['campaignContinuity']['populationContinuity']=state['populationContinuity']
    return result

def _attempt_causal_crossing(state,world_doc,*,text,actor_id='',command_id='',seed=0):
    utterance = classify_crossing_utterance(text)
    if not utterance.get('isAffirmativeCrossing'):
        return {
            'ok': False,
            'outcome': 'not_crossing_intent',
            'utteranceKind': utterance.get('kind'),
        }

    overlay = _campaign_causal_overlay(state)
    cmd = str(command_id or '').strip()
    if cmd:
        for prior in list(overlay.get('historicalJournal') or []):
            if isinstance(prior, dict) and str(prior.get('commandId') or '') == cmd:
                packet = {
                    'ok': True,
                    'kind': 'causal_crossing',
                    'outcome': prior.get('outcome'),
                    'consequence': deepcopy(prior),
                    'idempotentReplay': True,
                    'writtenTo': 'campaignContinuity.populationOverlays.causalGeography.historicalJournal',
                    'publicHint': prior.get('publicHint'),
                    'actorId': actor_id,
                    'commandId': cmd,
                }
                state['lastCausalGeographyAct'] = packet
                return packet

    selected_world, reverse, selection_error = _select_crossing_slice(world_doc, state, actor_id, text)
    if selection_error:
        hints = {
            'unknown_actor_location': 'Votre position doit être précisée avant de pouvoir franchir le passage.',
            'ambiguous_route': 'Plusieurs passages sont possibles. Lequel souhaitez-vous emprunter ?',
            'no_adjacent_route': 'Aucun passage direct établi ne mène à cette destination depuis votre position.',
            'route_slice_unavailable': 'Les conditions de ce passage ne sont pas suffisamment établies pour confirmer le franchissement.',
        }
        packet = {
            'ok': True, 'kind': 'causal_crossing', 'outcome': 'blocked',
            'reason': selection_error, 'actorId': actor_id, 'commandId': cmd,
            'requestText': str(text or ''), 'publicHint': hints[selection_error],
            'movement': {'moved': False},
        }
        state['lastCausalGeographyAct'] = packet
        return packet
    effective = effective_causal_geography(selected_world, state)
    if not effective or not effective.get('ready'):
        return {'ok': False, 'outcome': 'no_causal_geography'}
    access = (effective.get('accessRules') or [None])[0]
    activity = (effective.get('activities') or [None])[0]
    if not isinstance(access, dict) or not isinstance(activity, dict):
        return {'ok': False, 'outcome': 'incomplete_slice'}

    practicable = bool(access.get('practicable'))
    to_place = str(access.get('toPlaceId') or '')
    from_place = str(access.get('fromPlaceId') or '')
    if reverse:
        from_place, to_place = to_place, from_place
    place_name = ''
    for p in (world_doc.get('places') or []):
        if isinstance(p, dict) and str(p.get('id') or '') == to_place:
            place_name = str(p.get('name') or '')
            break

    consequence = {
        'id': stable_id(
            'ccons', str((world_doc or {}).get('worldId') or 'world'),
            str(access.get('id') or ''), cmd or str(actor_id or 'act'),
            digest=f'{seed:x}',
        ),
        'kind': 'crossing_attempt',
        'actorId': actor_id,
        'commandId': cmd,
        'requestText': str(text or '')[:400],
        'accessId': access.get('id'),
        'activityId': activity.get('id'),
        'mechanism': effective.get('mechanism'),
        'practicableAtAttempt': practicable,
        'infrastructureExistence': access.get('infrastructureExistence') or _infra_existence_from_geo(effective),
        'reason': access.get('reason'),
        'explanation': access.get('explanation') or activity.get('explanation'),
        'fromPlaceId': from_place,
        'toPlaceId': to_place,
        'at': _utc(),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'dependsOn': [access.get('id'), activity.get('id'), access.get('constraintId')],
    }

    movement = {'moved': False}
    regional_leg=None
    if practicable and world_doc.get('geographicDepth'):
        from branch_demo.regional_travel import direct_causal_leg
        regional_leg=direct_causal_leg(world_doc,state,from_place,to_place,access.get('id'))
        if regional_leg is None:
            practicable=False
            consequence['practicableAtAttempt']=False
            consequence['reason']='regional_route_unavailable'
    if practicable:
        movement = _move_actor_to_place(
            state, actor_id=actor_id, place_id=to_place, place_name=place_name,
        )
        if not movement.get('moved') and not actor_id:
            # No actor to move: treat as blocked consistency failure rather than false success.
            consequence['outcome'] = 'blocked'
            consequence['reason'] = 'no_actor_to_move'
            consequence['publicHint'] = (
                'Le passage est praticable, mais aucun personnage n’a été déplacé '
                '(acteur manquant).'
            )
            consequence['worldChanged'] = False
        elif not movement.get('moved'):
            consequence['outcome'] = 'blocked'
            consequence['reason'] = 'actor_not_found_for_move'
            consequence['publicHint'] = (
                f"Le passage est praticable, mais l’acteur {actor_id} n’a pas pu être déplacé."
            )
            consequence['worldChanged'] = False
        else:
            consequence['outcome'] = 'crossed'
            if regional_leg:
                movement.update(durationMinutes=regional_leg['durationMinutes'],route=deepcopy(regional_leg))
            consequence['movement'] = movement
            consequence['publicHint'] = (
                f"Vous franchissez via l’infrastructure existante ({activity.get('label')}) "
                f"et rejoignez {place_name or to_place}. Raison : {access.get('reason')}."
            )
            consequence['worldChanged'] = True
    else:
        consequence['outcome'] = 'blocked'
        consequence['publicHint'] = (
            f"Le passage est impraticable pour l’instant ({consequence.get('reason')}). "
            f"Activité « {activity.get('label')} » indisponible."
        )
        consequence['worldChanged'] = False

    # Durable journal: append-only, never truncated.
    journal = list(overlay.get('historicalJournal') or [])
    journal.append(deepcopy(consequence))
    overlay['historicalJournal'] = journal
    overlay['historicalConsequences'] = journal  # alias for readers
    # Consultation cache may be trimmed.
    cache = list(overlay.get('consequencesCache') or [])
    cache.append(deepcopy(consequence))
    overlay['consequencesCache'] = cache[-40:]
    overlay['consequences'] = overlay['consequencesCache']

    packet = {
        'ok': True,
        'kind': 'causal_crossing',
        'outcome': consequence['outcome'],
        'consequence': consequence,
        'movement': movement,
        'access': deepcopy(access),
        'activity': deepcopy(activity),
        'chain': explain_causal_chain(selected_world, target_id=str(activity.get('id') or '')),
        'writtenTo': 'campaignContinuity.populationOverlays.causalGeography.historicalJournal',
        'publicHint': consequence['publicHint'],
        'actorId': actor_id,
        'commandId': cmd,
        'idempotentReplay': False,
        'requestText': str(text or ''),
    }
    state['lastCausalGeographyAct'] = packet
    if movement.get('moved') and regional_leg:
        from branch_demo.temporal_memory import append_canonical_event
        from branch_demo.world_continuity import advance_world_time
        append_canonical_event(state,kind='movement',summary=consequence['publicHint'],
            actor_id=actor_id,visibility='actors',visible_actor_ids=[actor_id],source='regional_causal_crossing',
            facts=[{'key':f'actor.{actor_id}.location','value':place_name or to_place,
                    'visibility':'actors','visibleActorIds':[actor_id]}],
            details={'regionalLeg':regional_leg})
        advance_world_time(state,minutes=regional_leg['durationMinutes'],
                           reason='franchissement de passage',source='player_action')
    return packet


def mask_proper_names(text: str) -> str:
    return re.sub(r'\b([A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][\w’\'-]{2,})\b', '«N»', str(text or ''))


def mechanical_signature(world_doc: dict[str, Any], state: dict[str, Any] | None = None) -> dict[str, Any]:
    geo = effective_causal_geography(world_doc, state) or causal_geography_document(world_doc) or {}
    access = (geo.get('accessRules') or [{}])[0] if isinstance(geo.get('accessRules'), list) else {}
    activity = (geo.get('activities') or [{}])[0] if isinstance(geo.get('activities'), list) else {}
    constraint = (geo.get('constraints') or [{}])[0] if isinstance(geo.get('constraints'), list) else {}
    infra = (geo.get('infrastructures') or [{}])[0] if isinstance(geo.get('infrastructures'), list) else {}
    return {
        'mechanism': geo.get('mechanism'),
        'constraintKey': constraint.get('key'),
        'constraintValue': constraint.get('value'),
        'infrastructureKind': infra.get('kind'),
        'infrastructureExistence': infra.get('existence'),
        'accessPracticable': access.get('practicable'),
        'accessReason': mask_proper_names(str(access.get('reason') or '')),
        'activityKind': activity.get('kind'),
        'activityEnabled': activity.get('enabled'),
        'affordances': list(activity.get('playerAffordances') or []),
        'edgeKinds': [str(e.get('kind') or '') for e in (geo.get('edges') or []) if isinstance(e, dict)],
    }


def build_causal_bench_pair(
    *,
    physical_profile: str,
    seed: int,
    infrastructure_existence: str = INFRA_EXISTING,
) -> dict[str, Any]:
    """Bench with structured physical facts. Infrastructure existence is explicit."""
    from branch_demo.world_hierarchy import prepare_global_structure

    if physical_profile == 'pressurized_pair':
        places = [
            {
                'id': stable_id('place', 'bench', 'press-a', digest=f'{seed:x}'),
                'name': 'Volume Alpha',
                'kind': 'volume',
                'summary': 'Habitat pressurisé. Autrefois on racontait un sas mythique.',
                'physicalEnvironment': 'pressurized_habitat',
                'pressureStatus': 'differential',
                'crossingInfrastructure': {
                    'kind': 'airlock_or_dock',
                    'existence': infrastructure_existence,
                    'source': 'bench_explicit',
                },
            },
            {
                'id': stable_id('place', 'bench', 'press-b', digest=f'{seed + 1:x}'),
                'name': 'Dock Exposé',
                'kind': 'volume',
                'summary': 'Dock exposé au vide. Pas de marché fluvial ici.',
                'physicalEnvironment': 'vacuum_exposed_dock',
            },
        ]
        milieu = {'physicalEnvironment': 'orbital_habitat', 'source': 'bench_explicit'}
    elif physical_profile == 'hydrological_pair':
        places = [
            {
                'id': stable_id('place', 'bench', 'hydro-a', digest=f'{seed:x}'),
                'name': 'Rive du Gué',  # name must NOT drive mechanism alone
                'kind': 'settlement',
                'summary': 'Autrefois une rivière passait ici ; plus maintenant dans le récit.',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'high',
                'hydrology': {'present': True},
                'crossingInfrastructure': {
                    'kind': 'ford_or_ferry',
                    'existence': infrastructure_existence,
                    'source': 'bench_explicit',
                },
            },
            {
                'id': stable_id('place', 'bench', 'hydro-b', digest=f'{seed + 1:x}'),
                'name': 'Rive Marchande',
                'kind': 'settlement',
                'summary': 'On parle encore du vieux bac détruit.',
                'physicalEnvironment': 'terrestrial_breathable',
            },
        ]
        milieu = {'physicalEnvironment': 'terrestrial_breathable', 'source': 'bench_explicit'}
    else:
        raise ValueError(f'unknown physical_profile {physical_profile}')

    world = {
        'worldId': stable_id('world', 'causal-bench', physical_profile, digest=f'{seed:x}'),
        'title': f'Banc causal {physical_profile}',
        'places': places,
        'institutions': [],
        'characters': [],
        'constraints': {},
        'milieuFacts': milieu,
        'categories': {},
    }
    world = prepare_global_structure(world, seed=seed, force=True)
    world = build_causal_geography_for_pair(
        world, places[0]['id'], places[1]['id'], seed=seed, force=True,
    )
    return world


# --- WorldForge WF2: multi-place network + settlement foundations ---

CAUSAL_NETWORK_VERSION = 'causal_geography_network_v1'


def _travel_duration_hours(mechanism: str, practicable: bool, constraint_value: str) -> float:
    base = 0.5 if mechanism == 'pressure_barrier' else 1.0
    if not practicable:
        return base * 4.0
    low = _norm(constraint_value)
    if low in {'high', 'flood', 'differential', 'hostile'}:
        return base * 1.5
    if low in {'low', 'safe', 'equalized', 'open'}:
        return base * 0.75
    return base


def attach_settlement_foundations(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
) -> dict[str, Any]:
    """Causal whyHere for settlements — resources / crossing / defense, not tavern templates."""
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    world_id = str(doc.get('worldId') or 'world')
    geo = causal_geography_document(doc) or {}
    network = doc.get('causalGeographyNetwork') if isinstance(doc.get('causalGeographyNetwork'), dict) else {}
    routes = list(network.get('routes') or [])
    foundations: list[dict[str, Any]] = []
    for place in doc.get('places') or []:
        if not isinstance(place, dict) or not place.get('id'):
            continue
        pid = str(place['id'])
        factors: list[dict[str, Any]] = []
        depends: list[str] = []
        # Resource / hydrology / pressure as material reasons.
        if place.get('waterLevel') not in (None, '') or (
            isinstance(place.get('hydrology'), dict) and place['hydrology'].get('present')
        ):
            factors.append({
                'kind': 'resource',
                'ref': 'surface_water',
                'explanation': 'Présence d’eau structurée : point d’eau et passage potentiels.',
            })
        if place.get('pressureStatus') not in (None, '') or _norm(
            place.get('physicalEnvironment') or ''
        ) in {_norm(x) for x in _PRESSURE_ENVS}:
            factors.append({
                'kind': 'life_support',
                'ref': 'pressure_envelope',
                'explanation': 'Envelope pressurisée : l’habitation dépend du maintien des conditions.',
            })
        # Crossing role if on a causal route.
        on_route = any(
            isinstance(r, dict) and pid in {str(r.get('fromPlaceId') or ''), str(r.get('toPlaceId') or '')}
            for r in routes
        )
        if on_route or (geo.get('ready') and pid in str(geo.get('pairKey') or '')):
            factors.append({
                'kind': 'crossing',
                'ref': str(geo.get('pairKey') or 'network_route'),
                'explanation': 'Le lieu contrôle ou dessert un franchissement matériel.',
            })
            if geo.get('infrastructures'):
                depends.append(str((geo['infrastructures'][0] or {}).get('id') or ''))
        if not factors:
            factors.append({
                'kind': 'habitation',
                'ref': 'local_occupation',
                'explanation': 'Occupation locale sans facteur de passage dominant encore attesté.',
            })
        fid = stable_id('cfound', world_id, pid, digest=f'{seed:x}')
        row = {
            'id': fid,
            'placeId': pid,
            'layer': 'material_existence',
            'whyHere': factors,
            'localSeed': _local_seed(fid, base=seed),
            'producerVersion': CAUSAL_NETWORK_VERSION,
            'provenance': 'procedural',
            'validationStatus': 'accepted',
            'dependsOn': [d for d in depends if d],
            'validFrom': 'world_baseline',
            'validTo': None,
        }
        foundations.append(row)
        place['settlementFoundation'] = deepcopy(row)
    doc['settlementFoundations'] = foundations
    return doc


def build_causal_geography_network(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    force: bool = False,
    max_pairs: int | None = None,
) -> dict[str, Any]:
    """Build causal slices for consecutive place pairs; keep primary pair in causalGeography."""
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    existing = doc.get('causalGeographyNetwork') if isinstance(doc.get('causalGeographyNetwork'), dict) else {}
    if existing.get('ready') and existing.get('version') == CAUSAL_NETWORK_VERSION and not force:
        return doc

    places = [p for p in (doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    if len(places) < 2:
        doc['causalGeographyNetwork'] = {
            'version': CAUSAL_NETWORK_VERSION,
            'ready': False,
            'reason': 'need_two_places',
        }
        return doc

    # Prefer playable link as first pair, then chain remaining places.
    region = doc.get('playableRegion') if isinstance(doc.get('playableRegion'), dict) else {}
    link = region.get('link') if isinstance(region.get('link'), dict) else {}
    ordered_ids: list[str] = []
    a = str(link.get('fromPlaceId') or '')
    b = str(link.get('toPlaceId') or '')
    if a and b:
        ordered_ids.extend([a, b])
    for p in places:
        pid = str(p['id'])
        if pid not in ordered_ids:
            ordered_ids.append(pid)

    pair_summaries: list[dict[str, Any]] = []
    routes: list[dict[str, Any]] = []
    primary_geo: dict[str, Any] | None = None

    pair_count = len(ordered_ids) - 1
    if max_pairs is not None:
        pair_count = min(max(0, int(max_pairs)), pair_count)
    for i in range(pair_count):
        pa, pb = ordered_ids[i], ordered_ids[i + 1]
        probe = deepcopy(doc)
        probe = build_causal_geography_for_pair(probe, pa, pb, seed=seed + i * 17, force=True)
        geo = causal_geography_document(probe) or {}
        if not geo.get('ready'):
            pair_summaries.append({
                'fromPlaceId': pa, 'toPlaceId': pb, 'ready': False,
                'reason': geo.get('reason') or 'not_ready',
            })
            continue
        constraint = (geo.get('constraints') or [{}])[0]
        access = (geo.get('accessRules') or [{}])[0]
        duration = _travel_duration_hours(
            str(geo.get('mechanism') or ''),
            bool(access.get('practicable')),
            str(constraint.get('value') or ''),
        )
        route = {
            'id': stable_id('croute', str(doc.get('worldId') or 'w'), pa, pb, digest=f'{seed + i:x}'),
            'fromPlaceId': pa,
            'toPlaceId': pb,
            'mechanism': geo.get('mechanism'),
            'practicable': bool(access.get('practicable')),
            'reason': access.get('reason'),
            'durationHours': duration,
            'causalSlice': deepcopy(geo),
            'infrastructureExistence': (geo.get('infrastructures') or [{}])[0].get('existence'),
            'constraintId': constraint.get('id'),
            'accessId': access.get('id'),
            'dependsOn': [constraint.get('id') or '', access.get('id') or ''],
            'producerVersion': CAUSAL_NETWORK_VERSION,
            'provenance': 'procedural',
            'validationStatus': 'accepted',
        }
        routes.append(route)
        pair_summaries.append({
            'fromPlaceId': pa, 'toPlaceId': pb, 'ready': True,
            'mechanism': geo.get('mechanism'),
            'pairKey': geo.get('pairKey'),
            'routeId': route['id'],
        })
        if primary_geo is None:
            primary_geo = deepcopy(geo)
            doc = probe  # keep hierarchy/links from first successful pair

    if primary_geo is not None:
        doc['causalGeography'] = primary_geo

    doc['causalGeographyNetwork'] = {
        'version': CAUSAL_NETWORK_VERSION,
        'ready': bool(routes),
        'pairCount': len(pair_summaries),
        'pairs': pair_summaries,
        'routes': routes,
        'localSeed': _local_seed(str(doc.get('worldId') or 'w'), 'network', base=seed),
        'producerVersion': CAUSAL_NETWORK_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted' if routes else 'incomplete',
    }
    doc = attach_settlement_foundations(doc, seed=seed)
    return doc


def seed_baseline_geography_event(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
) -> dict[str, Any]:
    """Optional baseline historical note with material trace (not a campaign event)."""
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    geo = causal_geography_document(doc) or {}
    if not geo.get('ready'):
        return doc
    constraint = (geo.get('constraints') or [None])[0]
    if not isinstance(constraint, dict):
        return doc
    # Mild past fluctuation that left a trace without auto-crisis.
    event = {
        'id': stable_id('cgevt', str(doc.get('worldId') or 'w'), 'baseline', digest=f'{seed:x}'),
        'layer': 'historical_events',
        'kind': 'constraint_fluctuation',
        'occurredAt': 'world_baseline_past',
        'cause': {
            'kind': 'environmental_variation',
            'ref': constraint.get('id'),
            'verificationStatus': 'unverified',
            'verificationReason': 'baseline_seed_without_resolved_campaign_evidence',
        },
        'effects': {
            'trace': f"Les habitants se souviennent d’une variation de {constraint.get('key')}.",
            'materialTrace': {
                'constraintKey': constraint.get('key'),
                'rememberedValue': constraint.get('value'),
            },
        },
        'dependsOn': [constraint.get('id') or ''],
        'producerVersion': CAUSAL_NETWORK_VERSION,
        'provenance': 'procedural_baseline',
        'validationStatus': 'accepted',
    }
    geo = deepcopy(geo)
    hist = list(geo.get('baselineHistoricalEvents') or [])
    if hist:
        return doc  # baseline history is not a new event on each preparation tick
    hist.append(event)
    geo['baselineHistoricalEvents'] = hist
    doc['causalGeography'] = geo
    return doc


def build_wf2_bench(*, profile: str, seed: int) -> dict[str, Any]:
    """Multi-place benches: fantasy_non_feudal (hydro network) or habitat_artificial (pressure)."""
    from branch_demo.world_hierarchy import prepare_global_structure

    if profile == 'fantasy_non_feudal':
        places = [
            {
                'id': stable_id('place', 'wf2', 'a', digest=f'{seed:x}'),
                'name': 'Assemblage de la Rive',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'high',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_EXISTING},
                'summary': 'Collectivité sans roi ; le passage compte plus que le titre.',
            },
            {
                'id': stable_id('place', 'wf2', 'b', digest=f'{seed+1:x}'),
                'name': 'Ateliers du Gué',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'medium',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf2', 'c', digest=f'{seed+2:x}'),
                'name': 'Hautes Berges',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'low',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_PROPOSED},
            },
        ]
        milieu = {'physicalEnvironment': 'terrestrial_breathable'}
        title = 'Banc WF2 fantasy non féodal'
    elif profile == 'habitat_artificial':
        places = [
            {
                'id': stable_id('place', 'wf2', 'h1', digest=f'{seed:x}'),
                'name': 'Module Respiration',
                'kind': 'volume',
                'physicalEnvironment': 'pressurized_habitat',
                'pressureStatus': 'differential',
                'crossingInfrastructure': {'kind': 'airlock_or_dock', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf2', 'h2', digest=f'{seed+1:x}'),
                'name': 'Sas de Service',
                'kind': 'volume',
                'physicalEnvironment': 'pressurized_habitat',
                'pressureStatus': 'differential',
                'crossingInfrastructure': {'kind': 'airlock_or_dock', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf2', 'h3', digest=f'{seed+2:x}'),
                'name': 'Dock Exposé',
                'kind': 'volume',
                'physicalEnvironment': 'vacuum_exposed_dock',
            },
        ]
        milieu = {'physicalEnvironment': 'orbital_habitat'}
        title = 'Banc WF2 habitat artificiel'
    else:
        raise ValueError(f'unknown wf2 profile {profile}')

    world = {
        'worldId': stable_id('world', 'wf2', profile, digest=f'{seed:x}'),
        'title': title,
        'places': places,
        'institutions': [],
        'characters': [],
        'constraints': {},
        'milieuFacts': milieu,
        'categories': {},
        'playableRegion': {
            'ready': True,
            'link': {'fromPlaceId': places[0]['id'], 'toPlaceId': places[1]['id']},
        },
    }
    world = prepare_global_structure(world, seed=seed, force=True)
    world = build_causal_geography_network(world, seed=seed, force=True)
    world = seed_baseline_geography_event(world, seed=seed)
    return world


def network_mechanical_signature(world_doc: dict[str, Any]) -> dict[str, Any]:
    net = world_doc.get('causalGeographyNetwork') if isinstance(world_doc.get('causalGeographyNetwork'), dict) else {}
    foundations = world_doc.get('settlementFoundations') or []
    return {
        'networkReady': bool(net.get('ready')),
        'routeCount': len(net.get('routes') or []),
        'mechanisms': sorted({
            str(r.get('mechanism') or '') for r in (net.get('routes') or []) if isinstance(r, dict)
        }),
        'durations': [
            r.get('durationHours') for r in (net.get('routes') or []) if isinstance(r, dict)
        ],
        'foundationFactorKinds': sorted({
            str(f.get('kind') or '')
            for row in foundations if isinstance(row, dict)
            for f in (row.get('whyHere') or []) if isinstance(f, dict)
        }),
        'baselineEvents': len((causal_geography_document(world_doc) or {}).get('baselineHistoricalEvents') or []),
    }
