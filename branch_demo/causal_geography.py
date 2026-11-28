"""Lot38 — first playable causal geography slice.

Chain (interrogable):
  physical milieu → constraints/resources → infrastructure → access →
  activity → player action → persistent campaign consequence

Mechanisms are selected from accepted physical facts, never from genre labels.
Synthetic convenience infrastructure is not invented merely to make a place reachable.
"""
from __future__ import annotations

import hashlib
import re
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Callable

from branch_demo.world_prep_contract import stable_id


CAUSAL_GEOGRAPHY_VERSION = 'causal_geography_v1'

# --- physical-fact selectors (no genre branching) ---------------------------------

def _norm(value: Any) -> str:
    return str(value or '').casefold().strip()


def _utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _local_seed(*parts: str, base: int = 0) -> int:
    material = '|'.join([*(str(p) for p in parts), str(base), CAUSAL_GEOGRAPHY_VERSION])
    return int(hashlib.sha256(material.encode('utf-8')).hexdigest()[:8], 16)


def _place_physical_blob(place: dict[str, Any], world_doc: dict[str, Any]) -> str:
    milieu = world_doc.get('milieuFacts') if isinstance(world_doc.get('milieuFacts'), dict) else {}
    bits = [
        place.get('physicalEnvironment'), place.get('environment'),
        milieu.get('physicalEnvironment'), milieu.get('environment'),
        place.get('summary'),
    ]
    hier = world_doc.get('worldHierarchy') if isinstance(world_doc.get('worldHierarchy'), dict) else {}
    for node in hier.get('nodes') or []:
        if not isinstance(node, dict):
            continue
        if str(node.get('entityId') or '') == str(place.get('id') or ''):
            phys = node.get('physicalConstraints') if isinstance(node.get('physicalConstraints'), dict) else {}
            bits.append(phys.get('environment'))
            bits.append(phys.get('accessMode'))
            if phys.get('pressureDifferential'):
                bits.append('pressureDifferential')
            break
    return ' '.join(_norm(b) for b in bits if b)


def _is_pressurized_barrier(blob: str) -> bool:
    return any(tok in blob for tok in (
        'orbital', 'vacuum', 'pressurized', 'habitat', 'airlock', 'microgravity', 'pressure',
    ))


def _is_hydrological_barrier(blob: str, place: dict[str, Any]) -> bool:
    if any(tok in blob for tok in ('river', 'flood', 'water_level', 'gué', 'gue', 'ferry', 'fluvial', 'rivage')):
        return True
    tags = ' '.join(_norm(t) for t in (place.get('tags') or []))
    if any(tok in tags for tok in ('river', 'flood', 'water', 'gué', 'quai')):
        return True
    # Explicit constraint bag on the place.
    for key in ('waterLevel', 'riverAccess', 'hydrology'):
        if place.get(key) not in (None, '', []):
            return True
    return False


def select_mechanism_ids(
    place_a: dict[str, Any],
    place_b: dict[str, Any],
    world_doc: dict[str, Any],
) -> list[str]:
    """Choose specialized mechanisms from physical facts of the pair — not from genre."""
    blob = _place_physical_blob(place_a, world_doc) + ' ' + _place_physical_blob(place_b, world_doc)
    chosen: list[str] = []
    if _is_pressurized_barrier(blob):
        chosen.append('pressure_barrier')
    if _is_hydrological_barrier(blob, place_a) or _is_hydrological_barrier(blob, place_b):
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


def _barrier_exists(place_a: dict[str, Any], place_b: dict[str, Any], world_doc: dict[str, Any], mechanism: str) -> bool:
    """Infrastructure is only warranted when a real physical barrier/need exists."""
    if mechanism == 'pressure_barrier':
        a = _place_physical_blob(place_a, world_doc)
        b = _place_physical_blob(place_b, world_doc)
        # Distinct pressure environments, or an explicit differential flag.
        a_vac = any(t in a for t in ('vacuum', 'dock', 'exposed'))
        b_vac = any(t in b for t in ('vacuum', 'dock', 'exposed'))
        a_press = any(t in a for t in ('pressurized', 'habitat', 'orbital'))
        b_press = any(t in b for t in ('pressurized', 'habitat', 'orbital'))
        if (a_vac and b_press) or (b_vac and a_press):
            return True
        if 'pressuredifferential' in a.replace('_', '') or 'pressuredifferential' in b.replace('_', ''):
            return True
        # Same orbital cluster still needs airlock between volumes when either side is habitat/orbital.
        return _is_pressurized_barrier(a) and _is_pressurized_barrier(b)
    if mechanism == 'hydrological_crossing':
        return True  # caller already detected hydrological facts
    return False


def _read_constraint_value(constraint: dict[str, Any], overrides: dict[str, Any] | None = None) -> Any:
    cid = str(constraint.get('id') or '')
    if isinstance(overrides, dict) and cid in overrides:
        row = overrides[cid]
        if isinstance(row, dict) and 'value' in row:
            return row.get('value')
        return row
    return constraint.get('value')


def _access_practicable(
    mechanism: str,
    constraint_value: Any,
    *,
    has_infrastructure: bool,
) -> tuple[bool, str]:
    if not has_infrastructure:
        return False, 'missing_required_infrastructure'
    if mechanism == 'pressure_barrier':
        value = _norm(constraint_value)
        if value in {'equalized', 'safe', 'matched', 'ok'}:
            return True, 'pressure_equalized_airlock_usable'
        if value in {'differential', 'unsafe', 'breach', 'critical'}:
            return False, 'pressure_differential_blocks_crossing'
        # Default for orbital pair without override: differential until equalized.
        if value in {'', 'unknown', 'unset'}:
            return False, 'pressure_state_unknown_treat_as_blocked'
        return value not in {'differential', 'unsafe'}, f'pressure_state:{value}'
    if mechanism == 'hydrological_crossing':
        value = _norm(constraint_value)
        if value in {'low', 'passable', 'fordable', 'calm'}:
            return True, 'water_level_allows_crossing'
        if value in {'high', 'flood', 'impassable', 'spate'}:
            return False, 'water_level_blocks_crossing'
        if value in {'', 'unknown', 'unset', 'normal'}:
            # Normal/mid level: ferry needed; ford not safe — still practicable via ferry infra.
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
    """Attach a causal geography slice for one place pair onto the world document.

    Does not invent infrastructure solely to make a place reachable: a physical
    barrier/need must be evidenced by accepted facts first.
    """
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
    # Prefer a single clear mechanism for the vertical slice; keep order stable.
    if not mechanisms:
        doc['causalGeography'] = {
            'version': CAUSAL_GEOGRAPHY_VERSION,
            'ready': False,
            'reason': 'no_physical_barrier_mechanism',
            'pairKey': pair_key,
            'note': 'No infrastructure invented without a physical need.',
        }
        return doc

    mechanism = mechanisms[0]
    if not _barrier_exists(place_a, place_b, doc, mechanism):
        doc['causalGeography'] = {
            'version': CAUSAL_GEOGRAPHY_VERSION,
            'ready': False,
            'reason': 'no_barrier_despite_selector',
            'pairKey': pair_key,
            'mechanismCandidate': mechanism,
        }
        return doc

    # Accepted place resources / constraints take priority when present.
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
        infra_kind = 'airlock_or_dock'
        resource_kind = 'pressurized_atmosphere'
        activity_kind = 'cycle_airlock_crossing'
        activity_label = 'franchir le sas pressurisé'
    else:
        constraint_key = 'waterLevel'
        default_value = (accepted_constraint or {}).get('value') or 'normal'
        infra_kind = 'ford_or_ferry'
        resource_kind = 'surface_water'
        activity_kind = 'ford_or_ferry_crossing'
        activity_label = 'franchir le passage fluvial'

    provenance = str((accepted_constraint or {}).get('provenance') or 'procedural')
    constraint_id = stable_id('cconst', world_id, place_a_id, constraint_key, digest=f'{seed:x}')
    resource_id = stable_id('cres', world_id, place_a_id, resource_kind, digest=f'{seed + 1:x}')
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
    infrastructure = {
        'id': infra_id,
        'kind': infra_kind,
        'fromPlaceId': place_a_id,
        'toPlaceId': place_b_id,
        'summary': (
            'Sas / dock reliant deux milieux à pressions distinctes.'
            if mechanism == 'pressure_barrier'
            else 'Gué ou bac reliant deux rives selon le niveau d’eau.'
        ),
        'warrantedByBarrier': True,
        'localSeed': _local_seed(infra_id, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [constraint_id, resource_id],
    }

    practicable, reason = _access_practicable(
        mechanism, default_value, has_infrastructure=True,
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
        'constraintId': constraint_id,
        'localSeed': _local_seed(access_id, base=seed),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [infra_id, constraint_id],
        'explanation': (
            f"Accès {'ouvert' if practicable else 'bloqué'} parce que {reason} "
            f"(contrainte {constraint_key}={default_value})."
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
            explanation=f'Le milieu physique impose la contrainte {constraint_key}.',
            seed=seed, mechanism=mechanism, provenance=provenance,
        ),
        _edge(
            world_id=world_id, kind='constraint_to_resource',
            from_ref=constraint_id, to_ref=resource_id,
            explanation='La contrainte structure la ressource locale exploitable ou dangereuse.',
            seed=seed + 1, depends_on=[constraint_id], mechanism=mechanism,
        ),
        _edge(
            world_id=world_id, kind='resource_to_infrastructure',
            from_ref=resource_id, to_ref=infra_id,
            explanation=(
                'Une barrière physique justifie une infrastructure de franchissement '
                '(pas une commodité inventée pour rendre le lieu accessible).'
            ),
            seed=seed + 2, depends_on=[resource_id, constraint_id], mechanism=mechanism,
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

    # Stamp a validated/existing hierarchy link only when access is defined — never a silent synthetic practicable.
    from branch_demo.world_hierarchy import (
        prepare_global_structure, LINK_EXISTING, LINK_VALIDATED, hierarchy_document,
    )
    doc = prepare_global_structure(doc, seed=seed)
    hier = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
    nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    by_entity = {str(n.get('entityId') or ''): n for n in nodes}
    src = by_entity.get(place_a_id)
    dst = by_entity.get(place_b_id)
    if src and dst:
        links = list(src.get('links') or [])
        # Remove prior proposed synthetic toward dest if we now have a causal access fact.
        links = [
            l for l in links
            if not (
                isinstance(l, dict)
                and str(l.get('toNodeId') or '') == str(dst.get('id') or '')
                and l.get('synthetic')
            )
        ]
        status = LINK_VALIDATED if practicable else LINK_EXISTING
        links.append({
            'toNodeId': dst.get('id'),
            'toEntityId': place_b_id,
            'mode': infra_kind,
            'accessCondition': reason,
            'physicalConstraint': {'constraintId': constraint_id, 'value': default_value},
            'kind': 'causal_travel_link',
            'status': status,
            'practicable': practicable,
            'synthetic': False,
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
    """Return an ordered, human-readable causal chain for interrogation."""
    geo = causal_geography_document(world_doc) or {}
    if not geo.get('ready'):
        return {'ok': False, 'reason': geo.get('reason') or 'not_ready', 'steps': []}
    edges = [e for e in (geo.get('edges') or []) if isinstance(e, dict)]
    if target_id:
        # Walk dependencies ending at target.
        by_to = {}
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
            'milieu_to_constraint', 'constraint_to_resource', 'resource_to_infrastructure',
            'infrastructure_to_access', 'access_to_activity',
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
    causal.setdefault('consequences', [])
    causal.setdefault('historicalConsequences', [])
    state['campaignContinuity'] = cont
    return causal


def effective_causal_geography(
    world_doc: dict[str, Any] | None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Baseline causal geography with campaign constraint overrides applied (read model)."""
    geo = causal_geography_document(world_doc)
    if not geo or not geo.get('ready'):
        return geo
    out = deepcopy(geo)
    if not isinstance(state, dict):
        return out
    from branch_demo.world_campaign_layers import campaign_continuity_document
    cont = campaign_continuity_document(state) or {}
    overlay = ((cont.get('populationOverlays') or {}).get('causalGeography') or {})
    if not isinstance(overlay, dict):
        return out
    overrides = overlay.get('constraintOverrides') if isinstance(overlay.get('constraintOverrides'), dict) else {}
    access_state = overlay.get('accessState') if isinstance(overlay.get('accessState'), dict) else {}
    for constraint in out.get('constraints') or []:
        if not isinstance(constraint, dict):
            continue
        cid = str(constraint.get('id') or '')
        if cid in overrides:
            constraint['value'] = _read_constraint_value(constraint, overrides)
            constraint['overrideSource'] = 'campaign'
    for access in out.get('accessRules') or []:
        if not isinstance(access, dict):
            continue
        aid = str(access.get('id') or '')
        constraint = next(
            (c for c in (out.get('constraints') or []) if str(c.get('id') or '') == str(access.get('constraintId') or '')),
            {},
        )
        value = _read_constraint_value(constraint, overrides)
        practicable, reason = _access_practicable(
            str(out.get('mechanism') or ''), value, has_infrastructure=True,
        )
        if aid in access_state and isinstance(access_state[aid], dict):
            # Explicit campaign access stamp wins when present and not stale.
            stamp = access_state[aid]
            if stamp.get('validationStatus') != 'stale':
                access['practicable'] = bool(stamp.get('practicable'))
                access['reason'] = stamp.get('reason') or reason
                access['validationStatus'] = stamp.get('validationStatus') or access.get('validationStatus')
                continue
        access['practicable'] = practicable
        access['reason'] = reason
        access['explanation'] = (
            f"Accès {'ouvert' if practicable else 'bloqué'} parce que {reason} "
            f"(contrainte {constraint.get('key')}={value})."
        )
        if constraint.get('validationStatus') == 'stale' or access.get('validationStatus') == 'stale':
            access['validationStatus'] = 'stale'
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
        if access.get('validationStatus') == 'stale':
            activity['validationStatus'] = 'stale'
    out['campaignOverlayApplied'] = True
    out['consequences'] = list(overlay.get('consequences') or [])
    out['historicalConsequences'] = list(overlay.get('historicalConsequences') or [])
    return out


def apply_causal_constraint_change(
    world_doc: dict[str, Any],
    *,
    constraint_key: str,
    new_value: Any,
    state: dict[str, Any] | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    """Change one constraint (ids/seeds stable). Campaign path uses overlays only.

    Invalidates derived access/activity views; never deletes historical consequences.
    """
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

    if isinstance(state, dict):
        overlay = _campaign_causal_overlay(state)
        overlay['constraintOverrides'][constraint_id] = {
            'value': new_value,
            'previousValue': old_value,
            'changedAt': _utc(),
            'seed': int(seed),
        }
        # Mark derived access stale then recompute into accessState.
        for access in geo.get('accessRules') or []:
            if not isinstance(access, dict):
                continue
            if str(access.get('constraintId') or '') != constraint_id:
                continue
            practicable, reason = _access_practicable(
                str(geo.get('mechanism') or ''), new_value, has_infrastructure=True,
            )
            overlay['accessState'][str(access.get('id') or '')] = {
                'practicable': practicable,
                'reason': reason,
                'validationStatus': 'accepted',
                'revisedFrom': 'constraint_change',
                'previousValue': old_value,
                'value': new_value,
                'updatedAt': _utc(),
            }
        # Historical consequences retained untouched.
        state_hist = list(overlay.get('historicalConsequences') or [])
        overlay['historicalConsequences'] = state_hist
        return {
            'ok': True,
            'constraintId': constraint_id,
            'previousValue': old_value,
            'value': new_value,
            'writtenTo': 'campaignContinuity.populationOverlays.causalGeography',
            'world': doc,
            'effective': effective_causal_geography(doc, state),
        }

    # Baseline authoring path: mutate world causal geography in place (prep-time).
    for c in geo.get('constraints') or []:
        if isinstance(c, dict) and str(c.get('id') or '') == constraint_id:
            c['value'] = new_value
            c['previousValue'] = old_value
    for access in geo.get('accessRules') or []:
        if not isinstance(access, dict):
            continue
        if str(access.get('constraintId') or '') != constraint_id:
            continue
        practicable, reason = _access_practicable(
            str(geo.get('mechanism') or ''), new_value, has_infrastructure=True,
        )
        access['practicable'] = practicable
        access['reason'] = reason
        access['explanation'] = (
            f"Accès {'ouvert' if practicable else 'bloqué'} parce que {reason} "
            f"(contrainte {constraint_key}={new_value})."
        )
        access['validationStatus'] = 'accepted'
    for activity in geo.get('activities') or []:
        if not isinstance(activity, dict):
            continue
        access = next(
            (a for a in (geo.get('accessRules') or []) if str(a.get('id') or '') == str(activity.get('requiresAccessId') or '')),
            {},
        )
        activity['enabled'] = bool(access.get('practicable'))
        activity['disabledReason'] = None if activity['enabled'] else access.get('reason')
        activity['playerAffordances'] = (
            ['cross_now', 'observe_barrier'] if activity['enabled']
            else ['wait_or_prepare', 'observe_barrier', 'seek_alternate']
        )
    # Keep edge records but annotate invalidation of derived kinds without wiping history.
    for edge in geo.get('edges') or []:
        if not isinstance(edge, dict):
            continue
        if str(edge.get('kind') or '') in {
            'infrastructure_to_access', 'access_to_activity',
        }:
            edge['lastInvalidatedBy'] = constraint_id
            edge['validationStatus'] = 'accepted'  # recomputed above; still explainable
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


def _is_crossing_intent(text: str) -> bool:
    low = _norm(text)
    return any(tok in low for tok in (
        'traverse', 'traverser', 'franchir', 'passer par', 'je passe', 'cross ',
        'cycle le sas', 'utiliser le sas', 'prendre le bac', 'passer le gué',
        'gué', 'airlock', 'sas',
    ))


def attempt_causal_crossing(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    text: str,
    actor_id: str = '',
    command_id: str = '',
    seed: int = 0,
) -> dict[str, Any]:
    """Player attempts the causal crossing activity; consequence persists on campaign only."""
    if not _is_crossing_intent(text):
        return {'ok': False, 'outcome': 'not_crossing_intent'}
    effective = effective_causal_geography(world_doc, state)
    if not effective or not effective.get('ready'):
        return {'ok': False, 'outcome': 'no_causal_geography'}
    access = (effective.get('accessRules') or [None])[0]
    activity = (effective.get('activities') or [None])[0]
    if not isinstance(access, dict) or not isinstance(activity, dict):
        return {'ok': False, 'outcome': 'incomplete_slice'}

    overlay = _campaign_causal_overlay(state)
    practicable = bool(access.get('practicable'))
    consequence = {
        'id': stable_id(
            'ccons', str((world_doc or {}).get('worldId') or 'world'),
            str(access.get('id') or ''), str(command_id or actor_id or 'act'),
            digest=f'{seed:x}',
        ),
        'kind': 'crossing_attempt',
        'actorId': actor_id,
        'commandId': str(command_id or ''),
        'requestText': str(text or '')[:400],
        'accessId': access.get('id'),
        'activityId': activity.get('id'),
        'mechanism': effective.get('mechanism'),
        'practicableAtAttempt': practicable,
        'reason': access.get('reason'),
        'explanation': access.get('explanation') or activity.get('explanation'),
        'fromPlaceId': access.get('fromPlaceId'),
        'toPlaceId': access.get('toPlaceId'),
        'at': _utc(),
        'producerVersion': CAUSAL_GEOGRAPHY_VERSION,
        'dependsOn': [access.get('id'), activity.get('id'), access.get('constraintId')],
    }
    if practicable:
        consequence['outcome'] = 'crossed'
        consequence['publicHint'] = (
            f"Vous franchissez via l’infrastructure requise ({activity.get('label')}). "
            f"Raison : {access.get('reason')}."
        )
        consequence['worldChanged'] = True
    else:
        consequence['outcome'] = 'blocked'
        consequence['publicHint'] = (
            f"Le passage est impraticable pour l’instant ({access.get('reason')}). "
            f"Activité « {activity.get('label')} » indisponible."
        )
        consequence['worldChanged'] = False

    # Live consequences + append-only historical log (never erased on later invalidation).
    consequences = list(overlay.get('consequences') or [])
    consequences.append(consequence)
    overlay['consequences'] = consequences[-40:]
    hist = list(overlay.get('historicalConsequences') or [])
    hist.append(deepcopy(consequence))
    overlay['historicalConsequences'] = hist[-80:]

    packet = {
        'ok': True,
        'kind': 'causal_crossing',
        'outcome': consequence['outcome'],
        'consequence': consequence,
        'access': deepcopy(access),
        'activity': deepcopy(activity),
        'chain': explain_causal_chain(world_doc, target_id=str(activity.get('id') or '')),
        'writtenTo': 'campaignContinuity.populationOverlays.causalGeography',
        'publicHint': consequence['publicHint'],
        'actorId': actor_id,
        'commandId': str(command_id or ''),
    }
    state['lastCausalGeographyAct'] = packet
    return packet


def mask_proper_names(text: str) -> str:
    return re.sub(r'\b([A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][\w’\'-]{2,})\b', '«N»', str(text or ''))


def mechanical_signature(world_doc: dict[str, Any], state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Structural comparison with names masked."""
    geo = effective_causal_geography(world_doc, state) or causal_geography_document(world_doc) or {}
    access = (geo.get('accessRules') or [{}])[0] if isinstance(geo.get('accessRules'), list) else {}
    activity = (geo.get('activities') or [{}])[0] if isinstance(geo.get('activities'), list) else {}
    constraint = (geo.get('constraints') or [{}])[0] if isinstance(geo.get('constraints'), list) else {}
    return {
        'mechanism': geo.get('mechanism'),
        'constraintKey': constraint.get('key'),
        'constraintValue': constraint.get('value'),
        'infrastructureKind': ((geo.get('infrastructures') or [{}])[0] or {}).get('kind'),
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
) -> dict[str, Any]:
    """Build two places with explicit physical facts and a ready causal slice.

    physical_profile selects facts, not genre: 'pressurized_pair' | 'hydrological_pair'.
    """
    from branch_demo.world_hierarchy import prepare_global_structure

    if physical_profile == 'pressurized_pair':
        places = [
            {
                'id': stable_id('place', 'bench', 'press-a', digest=f'{seed:x}'),
                'name': 'Volume Alpha',
                'kind': 'volume',
                'summary': 'Habitat pressurisé.',
                'physicalEnvironment': 'pressurized_habitat',
                'pressureStatus': 'differential',
                'tags': ['habitat', 'pressurized'],
            },
            {
                'id': stable_id('place', 'bench', 'press-b', digest=f'{seed + 1:x}'),
                'name': 'Dock Exposé',
                'kind': 'volume',
                'summary': 'Dock exposé au vide.',
                'physicalEnvironment': 'vacuum_exposed_dock',
                'tags': ['vacuum', 'dock'],
            },
        ]
        milieu = {'physicalEnvironment': 'orbital_habitat', 'source': 'bench_explicit'}
    elif physical_profile == 'hydrological_pair':
        places = [
            {
                'id': stable_id('place', 'bench', 'hydro-a', digest=f'{seed:x}'),
                'name': 'Rive du Gué',
                'kind': 'settlement',
                'summary': 'Établissement de rive ; passage fluvial.',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'high',
                'tags': ['river', 'gué'],
            },
            {
                'id': stable_id('place', 'bench', 'hydro-b', digest=f'{seed + 1:x}'),
                'name': 'Rive Marchande',
                'kind': 'settlement',
                'summary': 'Autre rive du même cours d’eau.',
                'physicalEnvironment': 'terrestrial_breathable',
                'tags': ['river', 'market'],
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
