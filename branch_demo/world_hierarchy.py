"""Lot37 — multi-scale world hierarchy on top of existing world contracts.

Reuses places, routes, milieu, inhabited/playable regions, seal/fingerprint IDs.
Does not invent a second world engine. Detail depths are preparation regimes,
not hard caps on what a world may eventually represent.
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
        # Belonging axes are explicit and distinct.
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


def _infer_profile(world_doc: dict[str, Any], explicit: str = '') -> str:
    if explicit and explicit in FRAME_PROFILES:
        return explicit
    constraints = world_doc.get('constraints') if isinstance(world_doc.get('constraints'), dict) else {}
    genre = str(constraints.get('genre') or world_doc.get('genre') or '').casefold()
    milieu = world_doc.get('milieuFacts') if isinstance(world_doc.get('milieuFacts'), dict) else {}
    physical = str(milieu.get('physicalEnvironment') or '').casefold()
    if 'orbital' in physical or 'habitat' in physical or genre in {'hard_science', 'science_fiction', 'sf'}:
        return 'orbital_habitat_cluster'
    if genre in {'modern', 'contemporary', 'thriller', 'noir'}:
        return 'contemporary_metropolis'
    return 'fantasy_linked_settlements'


def _place_physical(place: dict[str, Any], world_doc: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    explicit = str(
        place.get('physicalEnvironment')
        or place.get('environment')
        or ((world_doc.get('milieuFacts') or {}) if isinstance(world_doc.get('milieuFacts'), dict) else {}).get('physicalEnvironment')
        or profile.get('defaultPhysical')
        or ''
    )
    return {
        'environment': explicit,
        'accessMode': str(profile.get('linkMode') or 'open'),
        'requiresSpecialAccess': bool(profile.get('physicalVariesByNode')),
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
    """
    doc = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    existing = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
    if existing.get('ready') and existing.get('version') == WORLD_HIERARCHY_VERSION and not force:
        return doc

    profile_id = _infer_profile(doc, profile)
    profile_row = FRAME_PROFILES[profile_id]
    world_id = str(doc.get('worldId') or 'world')
    title = str(doc.get('title') or 'World')
    places = [p for p in (doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    institutions = [i for i in (doc.get('institutions') or []) if isinstance(i, dict)]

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
            physical={'environment': profile_row.get('defaultPhysical'), 'frameLaws': True},
            constraints_summary=(
                f"Organization={profile_row.get('organization')}; "
                f"default physical={profile_row.get('defaultPhysical')}; "
                f"genre={profile_row.get('genre')}."
            ),
            provenance='global_structure',
            profile=profile_id,
        )
    ]

    # Major regions: existing kind=region places, else a synthetic umbrella.
    region_places = [p for p in places if str(p.get('kind') or '') == 'region']
    if not region_places:
        synth_entity = stable_id('place', world_id, 'major-region', digest=f'{seed + 7:x}')
        region_places = [{
            'id': synth_entity,
            'name': f"Région de {title}"[:80],
            'kind': 'region',
            'summary': 'Major spatial region synthesized for hierarchical prep.',
            'synthetic': True,
        }]
        # Keep synthetic region addressable in the flat place list without dropping authored ones.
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
        # Persist spatial parent on the place without implying political control.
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
    # Ensure the profile can express multi-place structure (qualification benches
    # and free exploration need ≥2 detailable leaves). Quotas here are floors for
    # preparation, not world population caps.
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
            row = {
                'id': entity_id,
                'name': label,
                'kind': kind,
                'summary': (
                    f'{label} préparé pour la structure {org}; '
                    f'contraintes héritées du cadre {profile_id}.'
                ),
                'parentRegionId': parent_entity,
                'tags': [org, kind],
                'physicalEnvironment': profile_row.get('defaultPhysical'),
                'syntheticHierarchical': True,
            }
            if org == 'habitat_volumes':
                row['physicalEnvironment'] = (
                    'vacuum_exposed_dock' if idx == 1
                    else 'pressurized_habitat' if idx >= 2
                    else 'orbital_habitat'
                )
            site_places.append(row)
            places.append(row)
        doc['places'] = places

    for idx, place in enumerate(site_places):
        entity_id = str(place.get('id') or '')
        parent_region_entity = str(place.get('parentRegionId') or '')
        parent_node = next(
            (n for n in nodes if str(n.get('entityId') or '') == parent_region_entity and n.get('granularity') == 'major_region'),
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
        if profile_row.get('physicalVariesByNode') and idx == 1:
            phys = {
                **phys,
                'environment': 'vacuum_exposed_dock',
                'pressureDifferential': True,
                'accessMode': 'airlock_or_dock',
            }
        elif profile_row.get('physicalVariesByNode') and idx >= 2:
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
        # Cultural membership from tags — never equated to spatial parent.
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

    # Structural links from place routes + organization mode (travel ≠ belonging).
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
            link = {
                'toNodeId': dest_node['id'],
                'toEntityId': dest,
                'mode': str(route.get('ordinaryUse') or profile_row.get('linkMode') or 'travel'),
                'accessCondition': str(route.get('accessCondition') or ''),
                'physicalConstraint': deepcopy(src_node.get('physicalConstraints') or {}),
                'kind': 'travel_link',
            }
            links = list(src_node.get('links') or [])
            if not any(str(l.get('toNodeId')) == link['toNodeId'] for l in links if isinstance(l, dict)):
                links.append(link)
                src_node['links'] = links

    # Ensure sibling settlements/volumes are mutually reachable at global depth
    # when the organization implies a connected cluster and routes are sparse.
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
            links.append({
                'toNodeId': right['id'],
                'toEntityId': right.get('entityId'),
                'mode': str(profile_row.get('linkMode') or 'travel'),
                'accessCondition': 'ordinary_passage' if org != 'habitat_volumes' else 'dock_or_airlock',
                'physicalConstraint': deepcopy(left.get('physicalConstraints') or {}),
                'kind': 'structural_link',
                'synthetic': True,
            })
            left['links'] = links

    doc['worldHierarchy'] = {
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
            'Links describe travel possibility, not ownership.',
            'Detail regimes are preparation depths, not hard world caps.',
        ],
    }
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
        # Prefer first major region under the scope.
        target = next((n for n in nodes if n.get('granularity') == 'major_region'), target)

    target_id = str(target.get('id') or '')
    for node in nodes:
        if str(node.get('id') or '') == target_id or str(node.get('parentSpatialId') or '') == target_id:
            if node.get('detailLevel') == DETAIL_PLAYABLE:
                continue  # never downgrade
            if node.get('validationStatus') == 'accepted' and node.get('detailLevel') == DETAIL_REGIONAL:
                continue
            node['detailLevel'] = DETAIL_REGIONAL
            node['expandedAtDetail'] = DETAIL_REGIONAL
            # Regional facts: aggregated population / institution dependence hints.
            inst_ids = list(node.get('politicalMembership') or [])
            node['regionalFacts'] = {
                'aggregatedPopulation': 'present_or_sparse',
                'institutionIds': inst_ids,
                'accessSummary': [
                    {
                        'to': l.get('toEntityId'),
                        'mode': l.get('mode'),
                        'accessCondition': l.get('accessCondition'),
                    }
                    for l in (node.get('links') or []) if isinstance(l, dict)
                ][:6],
                'derivedFrom': node.get('constraintsSummary'),
            }
            node['provenance'] = node.get('provenance') if node.get('provenance') == 'expanded_playable' else 'regional_structure'
    hier['nodes'] = nodes
    doc['worldHierarchy'] = hier
    return doc


def expand_playable_detail(
    world_doc: dict[str, Any],
    place_ref: str,
    *,
    seed: int = 0,
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deepen one place to playable_detail using accepted constraints — idempotent.

    Does not silently regenerate an already accepted playable node.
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

    # Ensure parent region is at least regional before local detail.
    parent_id = str(target.get('parentSpatialId') or '')
    if parent_id:
        doc = ensure_regional_structure(doc, parent_id, seed=seed)
        hier = doc.get('worldHierarchy') if isinstance(doc.get('worldHierarchy'), dict) else {}
        nodes = [n for n in (hier.get('nodes') or []) if isinstance(n, dict)]
        target = next(n for n in nodes if str(n.get('id') or '') == str(target.get('id') or ''))

    if (
        target.get('detailLevel') == DETAIL_PLAYABLE
        and target.get('validationStatus') == 'accepted'
        and isinstance(target.get('playableFacts'), dict)
    ):
        return doc  # idempotent conservation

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
    parent = next((n for n in nodes if str(n.get('id') or '') == parent_id), None)
    playable_facts = {
        'placeId': entity_id,
        'placeName': target.get('name'),
        'physicalConstraints': deepcopy(target.get('physicalConstraints') or {}),
        'inheritedRegionConstraints': str((parent or {}).get('constraintsSummary') or '')[:320],
        'localSeed': target.get('localSeed'),
        'practiceIds': [str(p.get('id') or '') for p in practices][:8],
        'inhabitantIds': [str(p.get('id') or '') for p in inhabitants][:12],
        'resources': list(place.get('resources') or [])[:8] if isinstance(place, dict) else [],
        'manipulable': True,
        'knownToGm': True,
        'playerKnowledgeDefault': 'none_until_observed',
    }
    target['detailLevel'] = DETAIL_PLAYABLE
    target['expandedAtDetail'] = DETAIL_PLAYABLE
    target['playableFacts'] = playable_facts
    target['provenance'] = 'expanded_playable'
    target['validationStatus'] = 'accepted'
    target['conservation'] = 'sealed_baseline'
    # Record expansion in campaign overlay when a state is provided (exploration detour).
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
        }
        state['campaignContinuity'] = cont

    for i, node in enumerate(nodes):
        if str(node.get('id') or '') == str(target.get('id') or ''):
            nodes[i] = target
            break
    hier['nodes'] = nodes
    doc['worldHierarchy'] = hier
    return doc


def apply_constraint_change(
    world_doc: dict[str, Any],
    node_ref: str,
    *,
    physical: dict[str, Any] | None = None,
    social: dict[str, Any] | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    """Change an explicit physical/social constraint while keeping ids/seeds stable."""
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
    if physical:
        target['physicalConstraints'] = {
            **deepcopy(target.get('physicalConstraints') or {}),
            **deepcopy(physical),
        }
        # Mechanical change: bump constraints summary, keep id + localSeed.
        env = target['physicalConstraints'].get('environment')
        target['constraintsSummary'] = (
            f"{target.get('constraintsSummary') or ''} | physical→{env}"
        )[:480]
    if social:
        target['socialConstraints'] = {
            **deepcopy(target.get('socialConstraints') or {}),
            **deepcopy(social),
        }
        target['constraintsSummary'] = (
            f"{target.get('constraintsSummary') or ''} | social→{social}"
        )[:480]
    # Clear playable facts so a later expand re-reads new constraints (ids stay).
    if target.get('detailLevel') == DETAIL_PLAYABLE:
        target['playableFacts'] = {
            **deepcopy(target.get('playableFacts') or {}),
            'physicalConstraints': deepcopy(target.get('physicalConstraints') or {}),
            'staleBecauseConstraintChange': True,
        }
    hier['nodes'] = nodes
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
            for n in nodes for l in (n.get('links') or []) if isinstance(l, dict)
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


def gm_hierarchy_view(world_doc: dict[str, Any], focus_ref: str = '') -> dict[str, Any]:
    """GM may consult a place not in the initial scenario focus."""
    hier = hierarchy_document(world_doc) or {}
    nodes = hierarchy_nodes(world_doc)
    focus = None
    if focus_ref:
        focus = get_node(world_doc, focus_ref)
        if not focus:
            focus = next(
                (n for n in nodes if str(n.get('name') or '').casefold() == str(focus_ref).casefold()),
                None,
            )
    return {
        'version': hier.get('version'),
        'profile': hier.get('profile'),
        'organization': hier.get('organization'),
        'rootId': hier.get('rootId'),
        'focus': deepcopy(focus) if focus else None,
        'nodeCount': len(nodes),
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
                'linkCount': len(n.get('links') or []),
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
    # Stamp default physical on places for orbital/metropolis diversity before attach.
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
    doc = attach_playable_region_to_world(doc, seed=seed, language='fr')
    doc = prepare_global_structure(doc, seed=seed, profile=profile_id, force=True)
    return doc
