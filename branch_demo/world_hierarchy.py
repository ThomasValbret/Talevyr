"""Lot37 — multi-scale world hierarchy on top of existing world contracts.

Reuses places, routes, milieu, inhabited/playable regions, seal/fingerprint IDs.
Does not invent a second world engine. Detail depths are preparation regimes,
not hard caps on what a world may eventually represent.

Corrective invariants (reception):
- Explicit physical facts outrank example profiles / genre heuristics.
- Links are existing | proposed | validated; synthetic ≠ practicable travel.
- Spatial graph is validated (no cycles, dangling parents, contradictions).
- Campaign expansions stay in overlays — never silently sealed into reusable baseline.
"""
from __future__ import annotations

import hashlib
import re
from copy import deepcopy
from typing import Any

from branch_demo.world_prep_contract import stable_id


WORLD_HIERARCHY_VERSION = 'world_hierarchy_v1'

DETAIL_GLOBAL = 'global_structure'
DETAIL_REGIONAL = 'regional_structure'
DETAIL_PLAYABLE = 'playable_detail'

LINK_EXISTING = 'existing'
LINK_PROPOSED = 'proposed'
LINK_VALIDATED = 'validated'

# Spatial granularities are organizational, not terrestrial assumptions.
GRANULARITIES = (
    'world_scope',
    'major_region',
    'settlement',
    'district',
    'site',
    'volume',
)

# Qualification benches only — not narrative templates for every world.
FRAME_PROFILES: dict[str, dict[str, Any]] = {
    'fantasy_linked_settlements': {
        'label': 'Fantasy multi-settlement region',
        'organization': 'linked_settlements',
        'genre': 'fantasy',
        'era': 'medieval',
        'defaultPhysical': 'terrestrial_breathable',
        'majorRegions': 1,
        'settlements': 3,
        'linkMode': 'road_or_path',
        'politicalSeparateFromSpatial': True,
    },
    'contemporary_metropolis': {
        'label': 'Contemporary metropolis districts',
        'organization': 'urban_districts',
        'genre': 'realistic',
        'era': 'contemporary',
        'defaultPhysical': 'urban_indoor_outdoor',
        'majorRegions': 1,
        'settlements': 1,
        'districts': 4,
        'linkMode': 'transit_corridor',
        'politicalSeparateFromSpatial': True,
    },
    'orbital_habitat_cluster': {
        'label': 'Orbital habitat cluster',
        'organization': 'habitat_volumes',
        'genre': 'hard_science',
        'era': 'far_future',
        'defaultPhysical': 'orbital_habitat',
        'majorRegions': 1,
        'settlements': 0,
        'volumes': 3,
        'linkMode': 'airlock_or_dock',
        'politicalSeparateFromSpatial': True,
        'physicalVariesByNode': True,
    },
}


def derive_local_seed(world_id: str, node_id: str, *, base_seed: int = 0) -> int:
    material = f'{world_id}|{node_id}|{int(base_seed)}|{WORLD_HIERARCHY_VERSION}'
    digest = hashlib.sha256(material.encode('utf-8')).hexdigest()
    return int(digest[:8], 16)


def hierarchy_document(world_doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(world_doc, dict):
        return None
    hier = world_doc.get('worldHierarchy')
    return deepcopy(hier) if isinstance(hier, dict) else None


def hierarchy_nodes(world_doc: dict[str, Any] | None) -> list[dict[str, Any]]:
    hier = hierarchy_document(world_doc) or {}
    return [deepcopy(n) for n in (hier.get('nodes') or []) if isinstance(n, dict)]


def get_node(world_doc: dict[str, Any], node_id: str) -> dict[str, Any] | None:
    needle = str(node_id or '')
    for node in hierarchy_nodes(world_doc):
        if str(node.get('id') or '') == needle or str(node.get('entityId') or '') == needle:
            return node
    return None


def _explicit_world_physical(world_doc: dict[str, Any]) -> str:
    """Author / accepted physical facts on the world or its places — never genre."""
    milieu = world_doc.get('milieuFacts') if isinstance(world_doc.get('milieuFacts'), dict) else {}
    for key in ('physicalEnvironment', 'environment'):
        value = str(milieu.get(key) or '').strip()
        if value:
            return value
    for place in world_doc.get('places') or []:
        if not isinstance(place, dict):
            continue
        for key in ('physicalEnvironment', 'environment'):
            value = str(place.get(key) or '').strip()
            if value:
                return value
    constraints = world_doc.get('constraints') if isinstance(world_doc.get('constraints'), dict) else {}
    return str(constraints.get('physicalEnvironment') or '').strip()


def _is_orbital_physical(value: str) -> bool:
    low = str(value or '').casefold()
    return any(tok in low for tok in (
        'orbital', 'vacuum', 'habitat', 'pressurized_habitat', 'airlock', 'microgravity',
    ))


def _is_urban_physical(value: str) -> bool:
    low = str(value or '').casefold()
    return any(tok in low for tok in ('urban', 'indoor_outdoor', 'metro', 'district'))


def _infer_profile(world_doc: dict[str, Any], explicit: str = '') -> str:
    """Organization profile from explicit profile or physical facts — genre never forces orbital."""
    if explicit and explicit in FRAME_PROFILES:
        return explicit
    physical = _explicit_world_physical(world_doc)
    if _is_orbital_physical(physical):
        return 'orbital_habitat_cluster'
    if _is_urban_physical(physical):
        return 'contemporary_metropolis'
    constraints = world_doc.get('constraints') if isinstance(world_doc.get('constraints'), dict) else {}
    genre = str(constraints.get('genre') or world_doc.get('genre') or '').casefold()
    # Genre may select among terrestrial-compatible organizations only.
    if genre in {'modern', 'contemporary', 'thriller', 'noir', 'realistic'}:
        return 'contemporary_metropolis'
    # hard_science / sf without explicit orbital facts stay non-orbital.
    return 'fantasy_linked_settlements'


def _place_has_explicit_physical(place: dict[str, Any]) -> bool:
    return bool(str(place.get('physicalEnvironment') or place.get('environment') or '').strip())


def _place_physical(
    place: dict[str, Any],
    world_doc: dict[str, Any],
    profile: dict[str, Any],
) -> dict[str, Any]:
    place_explicit = str(place.get('physicalEnvironment') or place.get('environment') or '').strip()
    world_explicit = _explicit_world_physical(world_doc)
    # Explicit place > explicit world > profile default (bench only).
    explicit = place_explicit or world_explicit or str(profile.get('defaultPhysical') or '')
    access = str(profile.get('linkMode') or 'open')
    if place_explicit:
        # Do not let profile accessMode overwrite an authored terrestrial site.
        if _is_orbital_physical(place_explicit):
            access = str(profile.get('linkMode') or 'airlock_or_dock')
        elif _is_urban_physical(place_explicit):
            access = 'transit_corridor'
        else:
            access = 'road_or_path' if 'road' in str(profile.get('linkMode') or '') else 'open'
    return {
        'environment': explicit,
        'accessMode': access,
        'requiresSpecialAccess': _is_orbital_physical(explicit),
        'source': (
            'place_explicit' if place_explicit
            else 'world_explicit' if world_explicit
            else 'profile_default'
        ),
    }


def _node_shell(
    *,
    node_id: str,
    entity_id: str,
    name: str,
    granularity: str,
    detail_level: str,
    parent_spatial_id: str = '',
    local_seed: int,
    physical: dict[str, Any] | None = None,
    cultural: list[str] | None = None,
    political: list[str] | None = None,
    links: list[dict[str, Any]] | None = None,
    constraints_summary: str = '',
    provenance: str = 'structure',
    profile: str = '',
) -> dict[str, Any]:
    spatial_membership = [parent_spatial_id] if parent_spatial_id else []
    return {
        'id': node_id,
        'entityId': entity_id,
        'name': name,
        'kind': 'spatial_node',
        'granularity': granularity if granularity in GRANULARITIES else 'site',
        'detailLevel': detail_level,
        'parentSpatialId': parent_spatial_id,
        'spatialMembership': spatial_membership,
        'culturalMembership': list(cultural or []),
        'politicalMembership': list(political or []),
        'links': list(links or []),
        'physicalConstraints': deepcopy(physical or {}),
        'localSeed': int(local_seed),
        'producerVersion': WORLD_HIERARCHY_VERSION,
        'provenance': provenance,
        'validationStatus': 'accepted',
        'conservation': 'sealed_baseline',
        'constraintsSummary': str(constraints_summary or '')[:480],
        'profileHint': str(profile or ''),
        'expandedAtDetail': detail_level,
    }


def _make_link(
    *,
    to_node_id: str,
    to_entity_id: str,
    mode: str,
    access_condition: str = '',
    physical_constraint: dict[str, Any] | None = None,
    status: str,
    kind: str,
    synthetic: bool = False,
) -> dict[str, Any]:
    status = status if status in {LINK_EXISTING, LINK_PROPOSED, LINK_VALIDATED} else LINK_PROPOSED
    practicable = status in {LINK_EXISTING, LINK_VALIDATED}
    return {
        'toNodeId': to_node_id,
        'toEntityId': to_entity_id,
        'mode': mode,
        'accessCondition': access_condition,
        'physicalConstraint': deepcopy(physical_constraint or {}),
        'kind': kind,
        'status': status,
        'practicable': practicable,
        'synthetic': bool(synthetic),
    }


def practicable_links(node: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Only existing/validated links are usable travel — proposed stay non-practicable."""
    if not isinstance(node, dict):
        return []
    out = []
    for link in node.get('links') or []:
        if not isinstance(link, dict):
            continue
        status = str(link.get('status') or '')
        if status == LINK_PROPOSED or link.get('practicable') is False:
            continue
        if status in {LINK_EXISTING, LINK_VALIDATED} or (
            not status and not link.get('synthetic') and link.get('practicable', True)
        ):
            out.append(deepcopy(link))
    return out


def validate_hierarchy(world_doc: dict[str, Any] | None) -> dict[str, Any]:
    """Detect cycles, dangling parents, contradictory parents, invalid link targets."""
    issues: list[dict[str, str]] = []
    hier = hierarchy_document(world_doc) or {}
    nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    by_id = {str(n.get('id') or ''): n for n in nodes if n.get('id')}
    root_id = str(hier.get('rootId') or '')

    for node in nodes:
        nid = str(node.get('id') or '')
        parent = str(node.get('parentSpatialId') or '')
        if parent and parent not in by_id:
            issues.append({'code': 'invalid_parent_ref', 'nodeId': nid, 'parentSpatialId': parent})
        membership = [str(x) for x in (node.get('spatialMembership') or [])]
        if parent and membership and parent not in membership:
            issues.append({
                'code': 'contradictory_spatial_membership',
                'nodeId': nid,
                'parentSpatialId': parent,
            })
        # Walk parents for cycles.
        seen: set[str] = set()
        cursor = parent
        while cursor:
            if cursor == nid or cursor in seen:
                issues.append({'code': 'parent_cycle', 'nodeId': nid, 'via': cursor})
                break
            seen.add(cursor)
            nxt = by_id.get(cursor)
            if not nxt:
                break
            cursor = str(nxt.get('parentSpatialId') or '')
        for link in node.get('links') or []:
            if not isinstance(link, dict):
                continue
            dest = str(link.get('toNodeId') or '')
            if dest and dest not in by_id:
                issues.append({'code': 'invalid_link_target', 'nodeId': nid, 'toNodeId': dest})
            status = str(link.get('status') or '')
            if link.get('synthetic') and status != LINK_PROPOSED and link.get('practicable') is True:
                issues.append({'code': 'synthetic_marked_practicable', 'nodeId': nid, 'toNodeId': dest})

    if root_id and root_id not in by_id:
        issues.append({'code': 'missing_root', 'rootId': root_id})

    return {
        'ok': not issues,
        'issueCount': len(issues),
        'issues': issues[:40],
    }


def prepare_global_structure(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    profile: str = '',
    force: bool = False,
) -> dict[str, Any]:
    """Build world_scope + major regions + shallow settlement/site nodes from existing places.

    Idempotent: accepted hierarchy is kept unless force=True.
    Legacy worlds without hierarchy receive an additive structure (compatible).
    """
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    existing = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
    if existing.get('ready') and existing.get('version') == WORLD_HIERARCHY_VERSION and not force:
        # Re-validate only; do not rebuild accepted structure.
        existing = deepcopy(existing)
        existing['spatialValidation'] = validate_hierarchy({'worldHierarchy': existing})
        doc['worldHierarchy'] = existing
        return doc

    profile_id = _infer_profile(doc, profile)
    profile_row = FRAME_PROFILES[profile_id]
    world_id = str(doc.get('worldId') or 'world')
    title = str(doc.get('title') or 'World')
    places = [p for p in (doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    institutions = [i for i in (doc.get('institutions') or []) if isinstance(i, dict)]
    world_physical = _explicit_world_physical(doc) or str(profile_row.get('defaultPhysical') or '')

    root_id = stable_id('hier', world_id, 'scope', digest=f'{seed:x}')
    root_seed = derive_local_seed(world_id, root_id, base_seed=seed)
    nodes: list[dict[str, Any]] = [
        _node_shell(
            node_id=root_id,
            entity_id=world_id,
            name=title,
            granularity='world_scope',
            detail_level=DETAIL_GLOBAL,
            local_seed=root_seed,
            physical={
                'environment': world_physical,
                'frameLaws': True,
                'source': 'world_explicit' if _explicit_world_physical(doc) else 'profile_default',
            },
            constraints_summary=(
                f"Organization={profile_row.get('organization')}; "
                f"physical={world_physical}; "
                f"genre={profile_row.get('genre')} (organization hint only)."
            ),
            provenance='global_structure',
            profile=profile_id,
        )
    ]

    region_places = [p for p in places if str(p.get('kind') or '') == 'region']
    if not region_places:
        synth_entity = stable_id('place', world_id, 'major-region', digest=f'{seed + 7:x}')
        region_places = [{
            'id': synth_entity,
            'name': f"Région de {title}"[:80],
            'kind': 'region',
            'summary': 'Major spatial region synthesized for hierarchical prep.',
            'synthetic': True,
            'physicalEnvironment': world_physical or profile_row.get('defaultPhysical'),
        }]
        if not any(str(p.get('id')) == synth_entity for p in places):
            places = list(places) + [region_places[0]]
            doc['places'] = places

    major_ids: list[str] = []
    for idx, region in enumerate(region_places):
        entity_id = str(region.get('id') or '')
        node_id = stable_id('hier', world_id, 'major', entity_id, digest=f'{seed + 20 + idx:x}')
        local = derive_local_seed(world_id, node_id, base_seed=seed)
        phys = _place_physical(region, doc, profile_row)
        political = [
            str(i.get('id') or '')
            for i in institutions
            if str(i.get('placeId') or '') == entity_id
        ][:4]
        nodes.append(_node_shell(
            node_id=node_id,
            entity_id=entity_id,
            name=str(region.get('name') or f'Region {idx + 1}'),
            granularity='major_region',
            detail_level=DETAIL_GLOBAL,
            parent_spatial_id=root_id,
            local_seed=local,
            physical=phys,
            political=political,
            constraints_summary=str(region.get('summary') or '')[:480] or (
                f"Major region under {title}; org={profile_row.get('organization')}."
            ),
            provenance='global_structure',
            profile=profile_id,
        ))
        major_ids.append(node_id)
        for place in doc.get('places') or []:
            if isinstance(place, dict) and str(place.get('id') or '') == entity_id:
                place['parentRegionId'] = place.get('parentRegionId') or entity_id
                place['spatialParentHierarchyId'] = node_id

    default_major = major_ids[0] if major_ids else root_id
    site_places = [p for p in places if str(p.get('kind') or '') != 'region']
    if not site_places:
        site_places = [p for p in places if str(p.get('id') or '') not in {
            str(r.get('id') or '') for r in region_places
        }]

    org = str(profile_row.get('organization') or '')
    desired = int(
        profile_row.get('districts')
        or profile_row.get('volumes')
        or profile_row.get('settlements')
        or 3
    )
    desired = max(2, desired)
    if len(site_places) < desired:
        parent_entity = str(region_places[0].get('id') or '') if region_places else world_id
        for extra_i in range(desired - len(site_places)):
            idx = len(site_places) + extra_i
            if org == 'urban_districts':
                label = f'Quartier {idx + 1}'
                kind = 'district'
            elif org == 'habitat_volumes':
                label = f'Volume habité {idx + 1}'
                kind = 'volume'
            else:
                label = f'Établissement {idx + 1}'
                kind = 'settlement'
            entity_id = stable_id('place', world_id, 'hier-leaf', label, digest=f'{seed + 300 + idx:x}')
            # Synthetic leaves inherit explicit world physical when present.
            leaf_physical = world_physical or profile_row.get('defaultPhysical')
            if org == 'habitat_volumes' and _is_orbital_physical(str(leaf_physical or '')):
                leaf_physical = (
                    'vacuum_exposed_dock' if idx == 1
                    else 'pressurized_habitat' if idx >= 2
                    else 'orbital_habitat'
                )
            row = {
                'id': entity_id,
                'name': label,
                'kind': kind,
                'summary': (
                    f'{label} préparé pour la structure {org}; '
                    f'contraintes héritées du cadre physique accepté.'
                ),
                'parentRegionId': parent_entity,
                'tags': [org, kind],
                'physicalEnvironment': leaf_physical,
                'syntheticHierarchical': True,
            }
            site_places.append(row)
            places.append(row)
        doc['places'] = places

    for idx, place in enumerate(site_places):
        entity_id = str(place.get('id') or '')
        parent_region_entity = str(place.get('parentRegionId') or '')
        parent_node = next(
            (
                n for n in nodes
                if str(n.get('entityId') or '') == parent_region_entity
                and n.get('granularity') == 'major_region'
            ),
            None,
        )
        parent_spatial = str((parent_node or {}).get('id') or default_major)
        if org == 'urban_districts':
            granularity = 'district' if idx > 0 else 'settlement'
        elif org == 'habitat_volumes':
            granularity = 'volume'
        else:
            granularity = 'settlement' if str(place.get('kind') or '') in {'location', 'settlement', ''} else 'site'
        node_id = stable_id('hier', world_id, granularity, entity_id, digest=f'{seed + 100 + idx:x}')
        local = derive_local_seed(world_id, node_id, base_seed=seed)
        phys = _place_physical(place, doc, profile_row)
        # Profile variation only when the place has no explicit physical fact.
        if (
            profile_row.get('physicalVariesByNode')
            and not _place_has_explicit_physical(place)
            and _is_orbital_physical(str(phys.get('environment') or ''))
        ):
            if idx == 1:
                phys = {
                    **phys,
                    'environment': 'vacuum_exposed_dock',
                    'pressureDifferential': True,
                    'accessMode': 'airlock_or_dock',
                }
            elif idx >= 2:
                phys = {
                    **phys,
                    'environment': 'pressurized_habitat',
                    'accessMode': 'spoke_corridor',
                }
        political = [
            str(i.get('id') or '')
            for i in institutions
            if str(i.get('placeId') or '') == entity_id
        ][:4]
        cultural = [str(t) for t in (place.get('tags') or []) if str(t).strip()][:4]
        nodes.append(_node_shell(
            node_id=node_id,
            entity_id=entity_id,
            name=str(place.get('name') or f'Place {idx + 1}'),
            granularity=granularity,
            detail_level=DETAIL_GLOBAL,
            parent_spatial_id=parent_spatial,
            local_seed=local,
            physical=phys,
            cultural=cultural,
            political=political,
            constraints_summary=(
                str(place.get('summary') or '')[:480]
                or f"{granularity} under hierarchy; physical={phys.get('environment')}."
            ),
            provenance='global_structure',
            profile=profile_id,
        ))
        for row in doc.get('places') or []:
            if isinstance(row, dict) and str(row.get('id') or '') == entity_id:
                row['spatialParentHierarchyId'] = node_id
                if not row.get('parentRegionId') and parent_region_entity:
                    row['parentRegionId'] = parent_region_entity
                elif not row.get('parentRegionId') and region_places:
                    row['parentRegionId'] = str(region_places[0].get('id') or '')

    by_entity = {str(n.get('entityId') or ''): n for n in nodes if n.get('entityId')}
    for place in places:
        src_entity = str(place.get('id') or '')
        src_node = by_entity.get(src_entity)
        if not src_node:
            continue
        for route in list(place.get('routes') or []):
            if not isinstance(route, dict):
                continue
            dest = str(route.get('toPlaceId') or route.get('to') or '')
            dest_node = by_entity.get(dest)
            if not dest_node:
                continue
            # Author / foundry routes are existing (practicable). Foundry-validated stay validated.
            src = str(route.get('source') or '')
            status = LINK_VALIDATED if src in {'provider_world_foundry', 'foundry', 'world_foundry', 'author'} or route.get('authorProvided') else LINK_EXISTING
            if route.get('authorProvided') or src in {'author', 'provider_world_foundry', 'foundry', 'world_foundry'}:
                status = LINK_VALIDATED if route.get('authorProvided') or src == 'author' else LINK_EXISTING
            # Default: a concrete route on a place is an existing travel fact.
            status = LINK_EXISTING
            if route.get('authorProvided') or src == 'author':
                status = LINK_VALIDATED
            link = _make_link(
                to_node_id=str(dest_node['id']),
                to_entity_id=dest,
                mode=str(route.get('ordinaryUse') or profile_row.get('linkMode') or 'travel'),
                access_condition=str(route.get('accessCondition') or ''),
                physical_constraint=src_node.get('physicalConstraints') or {},
                status=status,
                kind='travel_link',
                synthetic=False,
            )
            links = list(src_node.get('links') or [])
            if not any(str(l.get('toNodeId')) == link['toNodeId'] for l in links if isinstance(l, dict)):
                links.append(link)
                src_node['links'] = links

    # Synthetic sibling suggestions are proposed only — never silently practicable.
    leaf_nodes = [
        n for n in nodes
        if n.get('granularity') in {'settlement', 'district', 'volume', 'site'}
    ]
    if len(leaf_nodes) >= 2:
        for i, left in enumerate(leaf_nodes):
            right = leaf_nodes[(i + 1) % len(leaf_nodes)]
            links = list(left.get('links') or [])
            if any(str(l.get('toNodeId')) == right['id'] for l in links if isinstance(l, dict)):
                continue
            links.append(_make_link(
                to_node_id=str(right['id']),
                to_entity_id=str(right.get('entityId') or ''),
                mode=str(profile_row.get('linkMode') or 'travel'),
                access_condition='ordinary_passage' if org != 'habitat_volumes' else 'dock_or_airlock',
                physical_constraint=left.get('physicalConstraints') or {},
                status=LINK_PROPOSED,
                kind='proposed_structural_link',
                synthetic=True,
            ))
            left['links'] = links

    hier = {
        'version': WORLD_HIERARCHY_VERSION,
        'ready': True,
        'profile': profile_id,
        'organization': profile_row.get('organization'),
        'detailRegimes': [DETAIL_GLOBAL, DETAIL_REGIONAL, DETAIL_PLAYABLE],
        'rootId': root_id,
        'nodes': nodes,
        'seed': int(seed),
        'notes': [
            'Spatial membership ≠ political membership.',
            'Links: existing/validated are practicable; proposed/synthetic are not.',
            'Detail regimes are preparation depths, not hard world caps.',
            'Explicit physical facts outrank genre and bench profiles.',
        ],
    }
    hier['spatialValidation'] = validate_hierarchy({'worldHierarchy': hier})
    doc['worldHierarchy'] = hier
    return doc


def ensure_regional_structure(
    world_doc: dict[str, Any],
    region_node_id: str,
    *,
    seed: int = 0,
) -> dict[str, Any]:
    """Raise a major region (and its children) to regional_structure depth."""
    doc = prepare_global_structure(world_doc, seed=seed)
    hier = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
    nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    target = next(
        (
            n for n in nodes
            if str(n.get('id') or '') == str(region_node_id)
            or str(n.get('entityId') or '') == str(region_node_id)
        ),
        None,
    )
    if not target:
        return doc
    if target.get('granularity') == 'world_scope' and nodes:
        target = next((n for n in nodes if n.get('granularity') == 'major_region'), target)

    target_id = str(target.get('id') or '')
    for node in nodes:
        if str(node.get('id') or '') == target_id or str(node.get('parentSpatialId') or '') == target_id:
            if node.get('detailLevel') == DETAIL_PLAYABLE and node.get('validationStatus') == 'accepted':
                continue
            if node.get('validationStatus') == 'accepted' and node.get('detailLevel') == DETAIL_REGIONAL:
                continue
            if node.get('validationStatus') == 'stale':
                # Regional refresh after constraint change is allowed.
                pass
            node['detailLevel'] = DETAIL_REGIONAL
            node['expandedAtDetail'] = DETAIL_REGIONAL
            inst_ids = list(node.get('politicalMembership') or [])
            node['regionalFacts'] = {
                'aggregatedPopulation': 'present_or_sparse',
                'institutionIds': inst_ids,
                'accessSummary': [
                    {
                        'to': l.get('toEntityId'),
                        'mode': l.get('mode'),
                        'accessCondition': l.get('accessCondition'),
                        'status': l.get('status'),
                        'practicable': l.get('practicable'),
                    }
                    for l in practicable_links(node)
                ][:6],
                'proposedLinks': [
                    {'to': l.get('toEntityId'), 'status': LINK_PROPOSED}
                    for l in (node.get('links') or [])
                    if isinstance(l, dict) and str(l.get('status') or '') == LINK_PROPOSED
                ][:6],
                'derivedFrom': node.get('constraintsSummary'),
            }
            if node.get('provenance') != 'expanded_playable':
                node['provenance'] = 'regional_structure'
            if node.get('validationStatus') != 'stale':
                node['validationStatus'] = 'accepted'
    hier['nodes'] = nodes
    hier['spatialValidation'] = validate_hierarchy({'worldHierarchy': hier})
    doc['worldHierarchy'] = hier
    return doc


def _build_playable_facts(
    target: dict[str, Any],
    doc: dict[str, Any],
    nodes: list[dict[str, Any]],
) -> dict[str, Any]:
    entity_id = str(target.get('entityId') or '')
    place = next(
        (p for p in (doc.get('places') or []) if isinstance(p, dict) and str(p.get('id') or '') == entity_id),
        {},
    )
    inhabited = doc.get('inhabitedRegion') if isinstance(doc.get('inhabitedRegion'), dict) else {}
    practices = [
        p for p in (inhabited.get('ordinaryPractices') or [])
        if isinstance(p, dict) and str(p.get('placeId') or '') == entity_id
    ]
    inhabitants = [
        p for p in (inhabited.get('inhabitants') or [])
        if isinstance(p, dict) and str(p.get('placeId') or '') == entity_id
    ]
    parent_id = str(target.get('parentSpatialId') or '')
    parent = next((n for n in nodes if str(n.get('id') or '') == parent_id), None)
    return {
        'placeId': entity_id,
        'placeName': target.get('name'),
        'physicalConstraints': deepcopy(target.get('physicalConstraints') or {}),
        'inheritedRegionConstraints': str((parent or {}).get('constraintsSummary') or '')[:320],
        'localSeed': target.get('localSeed'),
        'practiceIds': [str(p.get('id') or '') for p in practices][:8],
        'inhabitantIds': [str(p.get('id') or '') for p in inhabitants][:12],
        'resources': list(place.get('resources') or [])[:8] if isinstance(place, dict) else [],
        'practicableTravel': [
            {
                'toNodeId': l.get('toNodeId'),
                'toEntityId': l.get('toEntityId'),
                'mode': l.get('mode'),
                'status': l.get('status'),
            }
            for l in practicable_links(target)
        ][:8],
        'proposedTravel': [
            {
                'toNodeId': l.get('toNodeId'),
                'status': LINK_PROPOSED,
                'practicable': False,
            }
            for l in (target.get('links') or [])
            if isinstance(l, dict) and str(l.get('status') or '') == LINK_PROPOSED
        ][:8],
        'manipulable': True,
        'knownToGm': True,
        'playerKnowledgeDefault': 'none_until_observed',
        'staleBecauseConstraintChange': False,
    }


def expand_playable_detail(
    world_doc: dict[str, Any],
    place_ref: str,
    *,
    seed: int = 0,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deepen one place to playable_detail using accepted constraints — idempotent.

    When ``state`` is provided (campaign exploration), the expansion is written to
    campaign overlays only. The returned world document keeps the sealed baseline
    hierarchy unchanged so a later seal cannot absorb campaign-only detail.
    """
    doc = prepare_global_structure(world_doc, seed=seed)
    hier = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
    nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    target = next(
        (
            n for n in nodes
            if str(n.get('id') or '') == str(place_ref)
            or str(n.get('entityId') or '') == str(place_ref)
            or str(n.get('name') or '').casefold() == str(place_ref or '').casefold()
        ),
        None,
    )
    if not target:
        return doc

    parent_id = str(target.get('parentSpatialId') or '')
    if parent_id and state is None:
        doc = ensure_regional_structure(doc, parent_id, seed=seed)
        hier = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
        nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
        target = next(n for n in nodes if str(n.get('id') or '') == str(target.get('id') or ''))

    playable_facts = _build_playable_facts(target, doc, nodes)
    entity_id = str(target.get('entityId') or '')

    # Campaign path: overlay only — baseline hierarchy untouched.
    if isinstance(state, dict):
        from branch_demo.world_campaign_layers import ensure_campaign_continuity, campaign_continuity_document
        ensure_campaign_continuity(state, seed=seed or int(state.get('seed') or 0))
        cont = campaign_continuity_document(state) or {}
        overlays = cont.setdefault('populationOverlays', {})
        expansions = overlays.setdefault('hierarchyExpansions', {})
        if not isinstance(expansions, dict):
            expansions = {}
            overlays['hierarchyExpansions'] = expansions
        expansions[str(target.get('id') or '')] = {
            'nodeId': target.get('id'),
            'entityId': entity_id,
            'detailLevel': DETAIL_PLAYABLE,
            'localSeed': target.get('localSeed'),
            'producerVersion': WORLD_HIERARCHY_VERSION,
            'playableFacts': playable_facts,
            'validationStatus': 'accepted',
            'conservation': 'campaign_overlay',
            'baselineDetailLevel': target.get('detailLevel'),
        }
        state['campaignContinuity'] = cont
        # Return baseline doc unchanged (no playable stamp on sealed hierarchy).
        return doc

    facts = target.get('playableFacts') if isinstance(target.get('playableFacts'), dict) else {}
    if (
        target.get('detailLevel') == DETAIL_PLAYABLE
        and target.get('validationStatus') == 'accepted'
        and facts
        and not facts.get('staleBecauseConstraintChange')
    ):
        return doc  # idempotent conservation of accepted playable detail

    target['detailLevel'] = DETAIL_PLAYABLE
    target['expandedAtDetail'] = DETAIL_PLAYABLE
    target['playableFacts'] = playable_facts
    target['provenance'] = 'expanded_playable'
    target['validationStatus'] = 'accepted'
    target['conservation'] = 'sealed_baseline'

    for i, node in enumerate(nodes):
        if str(node.get('id') or '') == str(target.get('id') or ''):
            nodes[i] = target
            break
    hier['nodes'] = nodes
    hier['spatialValidation'] = validate_hierarchy({'worldHierarchy': hier})
    doc['worldHierarchy'] = hier
    return doc


def effective_hierarchy_document(
    world_doc: dict[str, Any] | None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Baseline hierarchy plus campaign expansion overlays (read model)."""
    base = hierarchy_document(world_doc)
    if not base:
        return None
    if not isinstance(state, dict):
        return base
    from branch_demo.world_campaign_layers import campaign_continuity_document
    cont = campaign_continuity_document(state) or {}
    expansions = (
        ((cont.get('populationOverlays') or {}).get('hierarchyExpansions') or {})
        if isinstance(cont.get('populationOverlays'), dict) else {}
    )
    if not isinstance(expansions, dict) or not expansions:
        return base
    nodes = [deepcopy(n) for n in (base.get('nodes') or []) if isinstance(n, dict)]
    by_id = {str(n.get('id') or ''): i for i, n in enumerate(nodes)}
    for node_id, exp in expansions.items():
        if not isinstance(exp, dict):
            continue
        idx = by_id.get(str(exp.get('nodeId') or node_id))
        if idx is None:
            continue
        nodes[idx] = {
            **nodes[idx],
            'detailLevel': exp.get('detailLevel') or DETAIL_PLAYABLE,
            'playableFacts': deepcopy(exp.get('playableFacts') or {}),
            'validationStatus': exp.get('validationStatus') or 'accepted',
            'conservation': 'campaign_overlay',
            'provenance': 'campaign_expansion',
        }
    out = deepcopy(base)
    out['nodes'] = nodes
    out['hasCampaignExpansions'] = True
    return out


def apply_constraint_change(
    world_doc: dict[str, Any],
    node_ref: str,
    *,
    physical: dict[str, Any] | None = None,
    social: dict[str, Any] | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    """Change an explicit constraint; mark descendants / playable details stale."""
    doc = prepare_global_structure(world_doc, seed=seed)
    hier = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
    nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    target = next(
        (
            n for n in nodes
            if str(n.get('id') or '') == str(node_ref)
            or str(n.get('entityId') or '') == str(node_ref)
        ),
        None,
    )
    if not target:
        return doc
    target_id = str(target.get('id') or '')
    if physical:
        target['physicalConstraints'] = {
            **deepcopy(target.get('physicalConstraints') or {}),
            **deepcopy(physical),
        }
        env = target['physicalConstraints'].get('environment')
        target['constraintsSummary'] = (
            f"{target.get('constraintsSummary') or ''} | physical→{env}"
        )[:480]
        target['physicalConstraints']['source'] = 'constraint_change'
    if social:
        target['socialConstraints'] = {
            **deepcopy(target.get('socialConstraints') or {}),
            **deepcopy(social),
        }
        target['constraintsSummary'] = (
            f"{target.get('constraintsSummary') or ''} | social→{social}"
        )[:480]

    def _mark_stale(node: dict[str, Any], *, reason: str) -> None:
        node['validationStatus'] = 'stale'
        if isinstance(node.get('playableFacts'), dict):
            node['playableFacts'] = {
                **deepcopy(node.get('playableFacts') or {}),
                'physicalConstraints': deepcopy(node.get('physicalConstraints') or {}),
                'staleBecauseConstraintChange': True,
                'staleReason': reason,
                'validForPlay': False,
            }
        if isinstance(node.get('regionalFacts'), dict):
            node['regionalFacts'] = {
                **deepcopy(node.get('regionalFacts') or {}),
                'staleBecauseConstraintChange': True,
                'validForPlay': False,
            }

    _mark_stale(target, reason='self_constraint_change')

    # Descendants inherit staleness; links that cite this node refresh physical constraint.
    for node in nodes:
        if str(node.get('id') or '') == target_id:
            continue
        if str(node.get('parentSpatialId') or '') == target_id or target_id in [
            str(x) for x in (node.get('spatialMembership') or [])
        ]:
            # Propagate physical environment into child constraints when parent changed.
            if physical:
                child_phys = deepcopy(node.get('physicalConstraints') or {})
                for key, value in physical.items():
                    if key in {'environment', 'requiresFiltration', 'pressureDifferential', 'accessMode'}:
                        child_phys[key] = value
                child_phys['inheritedFrom'] = target_id
                child_phys['source'] = 'inherited_constraint_change'
                node['physicalConstraints'] = child_phys
            _mark_stale(node, reason=f'ancestor:{target_id}')
        # Refresh link payload that points at the changed node or originates from it.
        new_links = []
        for link in list(node.get('links') or []):
            if not isinstance(link, dict):
                continue
            link = deepcopy(link)
            if str(link.get('toNodeId') or '') == target_id or str(node.get('id') or '') == target_id:
                link['physicalConstraint'] = deepcopy(target.get('physicalConstraints') or {})
                if str(link.get('status') or '') in {LINK_EXISTING, LINK_VALIDATED}:
                    link['constraintRevisionPending'] = True
            new_links.append(link)
        if new_links:
            node['links'] = new_links

    # Also refresh outbound links on the target itself.
    refreshed = []
    for link in list(target.get('links') or []):
        if not isinstance(link, dict):
            continue
        link = deepcopy(link)
        link['physicalConstraint'] = deepcopy(target.get('physicalConstraints') or {})
        if str(link.get('status') or '') in {LINK_EXISTING, LINK_VALIDATED}:
            link['constraintRevisionPending'] = True
        refreshed.append(link)
    target['links'] = refreshed

    for i, node in enumerate(nodes):
        if str(node.get('id') or '') == target_id:
            nodes[i] = target
            break
    hier['nodes'] = nodes
    hier['spatialValidation'] = validate_hierarchy({'worldHierarchy': hier})
    doc['worldHierarchy'] = hier
    return doc


def rename_node_only(
    world_doc: dict[str, Any],
    node_ref: str,
    new_name: str,
    *,
    seed: int = 0,
) -> dict[str, Any]:
    """Rename without changing ids, seeds, links, or mechanical constraints."""
    doc = prepare_global_structure(world_doc, seed=seed)
    hier = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
    nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    target = next(
        (
            n for n in nodes
            if str(n.get('id') or '') == str(node_ref)
            or str(n.get('entityId') or '') == str(node_ref)
        ),
        None,
    )
    if not target:
        return doc
    old = str(target.get('name') or '')
    target['name'] = str(new_name or old)
    entity_id = str(target.get('entityId') or '')
    for place in doc.get('places') or []:
        if isinstance(place, dict) and str(place.get('id') or '') == entity_id:
            place['name'] = target['name']
    if isinstance(target.get('playableFacts'), dict):
        target['playableFacts']['placeName'] = target['name']
        target['playableFacts']['renameOnly'] = True
        target['playableFacts']['previousName'] = old
    hier['nodes'] = nodes
    doc['worldHierarchy'] = hier
    return doc


def hierarchy_fingerprint_slice(world_doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Compact hierarchy slice for reusable-world fingerprinting."""
    hier = hierarchy_document(world_doc)
    if not hier:
        return None
    return {
        'version': hier.get('version'),
        'profile': hier.get('profile'),
        'organization': hier.get('organization'),
        'rootId': hier.get('rootId'),
        'nodes': [
            {
                'id': n.get('id'),
                'entityId': n.get('entityId'),
                'name': n.get('name'),
                'granularity': n.get('granularity'),
                'detailLevel': n.get('detailLevel'),
                'parentSpatialId': n.get('parentSpatialId'),
                'spatialMembership': n.get('spatialMembership'),
                'culturalMembership': n.get('culturalMembership'),
                'politicalMembership': n.get('politicalMembership'),
                'localSeed': n.get('localSeed'),
                'physicalConstraints': n.get('physicalConstraints'),
                'socialConstraints': n.get('socialConstraints'),
                'links': [
                    {
                        'toNodeId': l.get('toNodeId'),
                        'mode': l.get('mode'),
                        'accessCondition': l.get('accessCondition'),
                        'status': l.get('status'),
                        'practicable': l.get('practicable'),
                        'synthetic': l.get('synthetic'),
                    }
                    for l in (n.get('links') or []) if isinstance(l, dict)
                ],
                'validationStatus': n.get('validationStatus'),
            }
            for n in (hier.get('nodes') or []) if isinstance(n, dict)
        ],
    }


def mask_proper_names(text: str) -> str:
    return re.sub(r'\b([A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][\w’\'-]{2,})\b', '«N»', str(text or ''))


def organization_signature(world_doc: dict[str, Any] | None) -> dict[str, Any]:
    """Compare worlds by organization/constraints with names masked."""
    hier = hierarchy_document(world_doc) or {}
    nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    return {
        'organization': hier.get('organization'),
        'profile': hier.get('profile'),
        'granularities': sorted({str(n.get('granularity')) for n in nodes}),
        'linkModes': sorted({
            str(l.get('mode') or '')
            for n in nodes for l in practicable_links(n)
        }),
        'proposedLinkModes': sorted({
            str(l.get('mode') or '')
            for n in nodes for l in (n.get('links') or [])
            if isinstance(l, dict) and str(l.get('status') or '') == LINK_PROPOSED
        }),
        'physicalEnvs': sorted({
            str((n.get('physicalConstraints') or {}).get('environment') or '')
            for n in nodes
        }),
        'detailLevels': sorted({str(n.get('detailLevel')) for n in nodes}),
        'maskedSummaries': [
            mask_proper_names(str(n.get('constraintsSummary') or ''))
            for n in nodes if n.get('granularity') != 'world_scope'
        ][:8],
    }


def gm_hierarchy_view(
    world_doc: dict[str, Any],
    focus_ref: str = '',
    *,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """GM may consult a place not in the initial scenario focus."""
    hier = effective_hierarchy_document(world_doc, state) or hierarchy_document(world_doc) or {}
    nodes = [deepcopy(n) for n in (hier.get('nodes') or []) if isinstance(n, dict)]
    focus = None
    if focus_ref:
        focus = next(
            (
                n for n in nodes
                if str(n.get('id') or '') == str(focus_ref)
                or str(n.get('entityId') or '') == str(focus_ref)
                or str(n.get('name') or '').casefold() == str(focus_ref).casefold()
            ),
            None,
        )
    return {
        'version': hier.get('version'),
        'profile': hier.get('profile'),
        'organization': hier.get('organization'),
        'rootId': hier.get('rootId'),
        'focus': deepcopy(focus) if focus else None,
        'nodeCount': len(nodes),
        'spatialValidation': hier.get('spatialValidation') or validate_hierarchy({'worldHierarchy': hier}),
        'nodes': [
            {
                'id': n.get('id'),
                'name': n.get('name'),
                'granularity': n.get('granularity'),
                'detailLevel': n.get('detailLevel'),
                'parentSpatialId': n.get('parentSpatialId'),
                'physicalConstraints': n.get('physicalConstraints'),
                'politicalMembership': n.get('politicalMembership'),
                'culturalMembership': n.get('culturalMembership'),
                'practicableLinkCount': len(practicable_links(n)),
                'proposedLinkCount': sum(
                    1 for l in (n.get('links') or [])
                    if isinstance(l, dict) and str(l.get('status') or '') == LINK_PROPOSED
                ),
                'validationStatus': n.get('validationStatus'),
                'conservation': n.get('conservation'),
            }
            for n in nodes
        ],
    }


def build_hierarchical_bench_world(
    profile_id: str,
    *,
    seed: int,
) -> dict[str, Any]:
    """Qualification bench: frame → world doc → playable attach → global hierarchy."""
    if profile_id not in FRAME_PROFILES:
        raise ValueError(f'unknown profile {profile_id}')
    profile = FRAME_PROFILES[profile_id]
    from branch_demo.world_studio import generate_world_frame
    from branch_demo.world_prep_contract import (
        build_world_document_from_frame,
        attach_playable_region_to_world,
    )
    frame = generate_world_frame({
        'seed': seed,
        'genre': profile.get('genre'),
        'era': profile.get('era'),
        'language': 'fr',
        'tone': 'heroic',
        'complexityLevel': 'medium',
    })
    doc = build_world_document_from_frame(
        frame, extent='medium', seed=seed, genre=str(profile.get('genre') or 'fantasy'),
    )
    # Bench stamps explicit physical facts on places (facts, not genre inference).
    for idx, place in enumerate(doc.get('places') or []):
        if not isinstance(place, dict):
            continue
        if not place.get('physicalEnvironment'):
            if profile_id == 'orbital_habitat_cluster':
                place['physicalEnvironment'] = (
                    'vacuum_exposed_dock' if idx == 1
                    else 'pressurized_habitat' if idx >= 2
                    else 'orbital_habitat'
                )
            else:
                place['physicalEnvironment'] = profile.get('defaultPhysical')
    if profile_id == 'orbital_habitat_cluster':
        doc.setdefault('milieuFacts', {})
        if isinstance(doc['milieuFacts'], dict) and not doc['milieuFacts'].get('physicalEnvironment'):
            doc['milieuFacts']['physicalEnvironment'] = 'orbital_habitat'
            doc['milieuFacts']['source'] = 'bench_explicit'
    doc = attach_playable_region_to_world(doc, seed=seed, language='fr')
    doc = prepare_global_structure(doc, seed=seed, profile=profile_id, force=True)
    return doc
