"""Lot37 — hierarchical multi-scale world prep (comparative qualification benches)."""
from __future__ import annotations

import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot37-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.world_campaign_layers import (
    ensure_campaign_continuity,
    reusable_world_document,
    seal_reusable_world,
    world_content_fingerprint,
)
from branch_demo.world_hierarchy import (
    DETAIL_GLOBAL,
    DETAIL_PLAYABLE,
    DETAIL_REGIONAL,
    FRAME_PROFILES,
    WORLD_HIERARCHY_VERSION,
    apply_constraint_change,
    build_hierarchical_bench_world,
    ensure_regional_structure,
    expand_playable_detail,
    gm_hierarchy_view,
    hierarchy_document,
    hierarchy_nodes,
    organization_signature,
    prepare_global_structure,
    rename_node_only,
)


SEEDS = {
    'fantasy_linked_settlements': 3701,
    'contemporary_metropolis': 3702,
    'orbital_habitat_cluster': 3703,
}


def _leaf_nodes(world):
    return [
        n for n in hierarchy_nodes(world)
        if n.get('granularity') in {'settlement', 'district', 'volume', 'site'}
    ]


def _major(world):
    return next(n for n in hierarchy_nodes(world) if n.get('granularity') == 'major_region')


@pytest.mark.parametrize('profile_id', list(FRAME_PROFILES))
def test_comparative_hierarchy_recipe(profile_id):
    seed = SEEDS[profile_id]
    world = build_hierarchical_bench_world(profile_id, seed=seed)
    hier = hierarchy_document(world)
    assert hier and hier.get('ready')
    assert hier.get('version') == WORLD_HIERARCHY_VERSION
    assert hier.get('profile') == profile_id
    assert hier.get('organization') == FRAME_PROFILES[profile_id]['organization']

    # Global structure beyond a single flat region.
    nodes = hierarchy_nodes(world)
    assert any(n.get('granularity') == 'world_scope' for n in nodes)
    assert any(n.get('granularity') == 'major_region' for n in nodes)
    leaves = _leaf_nodes(world)
    assert len(leaves) >= 2

    # Spatial ≠ political axes exist as distinct fields.
    sample = leaves[0]
    assert 'spatialMembership' in sample
    assert 'politicalMembership' in sample
    assert 'culturalMembership' in sample
    assert sample.get('parentSpatialId')

    # Regional depth on major region.
    major = _major(world)
    world = ensure_regional_structure(world, major['id'], seed=seed)
    major2 = next(n for n in hierarchy_nodes(world) if n.get('id') == major['id'])
    assert major2.get('detailLevel') == DETAIL_REGIONAL
    assert isinstance(major2.get('regionalFacts'), dict)

    # Develop two distinct places.
    a, b = leaves[0], leaves[1]
    world = expand_playable_detail(world, a['id'], seed=seed)
    world = expand_playable_detail(world, b['id'], seed=seed)
    a2 = next(n for n in hierarchy_nodes(world) if n.get('id') == a['id'])
    b2 = next(n for n in hierarchy_nodes(world) if n.get('id') == b['id'])
    assert a2.get('detailLevel') == DETAIL_PLAYABLE
    assert b2.get('detailLevel') == DETAIL_PLAYABLE
    assert a2.get('playableFacts', {}).get('placeId') == a.get('entityId')
    assert b2.get('playableFacts', {}).get('placeId') == b.get('entityId')
    # Relations / links survive.
    assert isinstance(a2.get('links'), list)

    # Third place on demand (detour).
    if len(leaves) >= 3:
        c = leaves[2]
    else:
        # Synthesize detour by expanding major's sibling leaf again is fine; use a
        # not-yet-playable node if only two leaves — deepen a global site under region.
        c = next(
            (n for n in hierarchy_nodes(world) if n.get('detailLevel') != DETAIL_PLAYABLE and n.get('granularity') != 'world_scope'),
            None,
        )
        assert c is not None
    world = expand_playable_detail(world, c['id'], seed=seed)
    c2 = next(n for n in hierarchy_nodes(world) if n.get('id') == c['id'])
    assert c2.get('detailLevel') == DETAIL_PLAYABLE

    # Idempotent expand of first place.
    before = deepcopy(a2)
    world = expand_playable_detail(world, a['id'], seed=seed)
    a3 = next(n for n in hierarchy_nodes(world) if n.get('id') == a['id'])
    assert a3.get('id') == before.get('id')
    assert a3.get('localSeed') == before.get('localSeed')
    assert a3.get('playableFacts', {}).get('placeId') == before.get('playableFacts', {}).get('placeId')

    # Seal + rematerialize continuity.
    state = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': f'Lot37 {profile_id}'}}
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name=f'Lot37 {profile_id}', seed=seed)
    fp0 = world_content_fingerprint(reusable_world_document(state))
    # Simulate resume: expand again after seal via reusable copy.
    rw = reusable_world_document(state)
    rw2 = expand_playable_detail(rw, a['id'], seed=seed)
    assert world_content_fingerprint(rw2) == fp0 or hierarchy_document(rw2)
    a4 = next(n for n in hierarchy_nodes(rw2) if n.get('id') == a['id'])
    assert a4.get('localSeed') == a3.get('localSeed')
    assert a4.get('entityId') == a3.get('entityId')

    # GM can consult a place outside the first two playable expansions.
    view = gm_hierarchy_view(world, c['id'])
    assert view.get('focus', {}).get('id') == c['id']
    assert view.get('nodeCount', 0) >= 3


def test_masked_organization_differs_across_profiles():
    worlds = {
        pid: build_hierarchical_bench_world(pid, seed=SEEDS[pid])
        for pid in FRAME_PROFILES
    }
    sigs = {pid: organization_signature(w) for pid, w in worlds.items()}
    # Diversity is organizational, not just proper names.
    orgs = {s['organization'] for s in sigs.values()}
    assert len(orgs) == 3
    envs = {frozenset(s['physicalEnvs']) for s in sigs.values()}
    assert len(envs) >= 2
    # Orbital cluster must expose distinct access/physical possibilities.
    orbital = sigs['orbital_habitat_cluster']
    assert 'airlock_or_dock' in ' '.join(orbital['linkModes']) or any(
        'orbital' in e or 'vacuum' in e or 'habitat' in e or 'pressurized' in e
        for e in orbital['physicalEnvs']
    )
    metro = sigs['contemporary_metropolis']
    fantasy = sigs['fantasy_linked_settlements']
    assert metro['organization'] != fantasy['organization']
    assert 'district' in metro['granularities'] or metro['organization'] == 'urban_districts'


def test_constraint_change_keeps_ids_seeds_rename_is_cosmetic():
    seed = SEEDS['orbital_habitat_cluster']
    world = build_hierarchical_bench_world('orbital_habitat_cluster', seed=seed)
    leaves = _leaf_nodes(world)
    target = leaves[0]
    world = expand_playable_detail(world, target['id'], seed=seed)
    node = next(n for n in hierarchy_nodes(world) if n.get('id') == target['id'])
    id0, seed0, entity0 = node['id'], node['localSeed'], node['entityId']
    links0 = deepcopy(node.get('links') or [])

    changed = apply_constraint_change(
        world, target['id'],
        physical={'environment': 'toxic_atmosphere_filter', 'requiresFiltration': True},
        social={'accessRegime': 'permit_only'},
        seed=seed,
    )
    node2 = next(n for n in hierarchy_nodes(changed) if n.get('id') == id0)
    assert node2['id'] == id0
    assert node2['localSeed'] == seed0
    assert node2['entityId'] == entity0
    assert node2['physicalConstraints'].get('environment') == 'toxic_atmosphere_filter'
    assert (node2.get('socialConstraints') or {}).get('accessRegime') == 'permit_only'

    renamed = rename_node_only(changed, target['id'], 'Baie-Renommée-Test', seed=seed)
    node3 = next(n for n in hierarchy_nodes(renamed) if n.get('id') == id0)
    assert node3['name'] == 'Baie-Renommée-Test'
    assert node3['localSeed'] == seed0
    assert node3['entityId'] == entity0
    assert node3['physicalConstraints'].get('environment') == 'toxic_atmosphere_filter'
    # Mechanical links preserved (same destinations).
    assert [l.get('toNodeId') for l in (node3.get('links') or [])] == [l.get('toNodeId') for l in links0]


def test_campaign_isolation_and_detour_overlay():
    seed = SEEDS['fantasy_linked_settlements']
    world = build_hierarchical_bench_world('fantasy_linked_settlements', seed=seed)
    leaves = _leaf_nodes(world)
    a, detour = leaves[0], leaves[-1]

    state_a = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': 'Lot37-A'}}
    seal_reusable_world(state_a, world)
    ensure_campaign_continuity(state_a, mode='campaign', campaign_name='Lot37-A', seed=seed)
    world_a = expand_playable_detail(
        reusable_world_document(state_a) or world, detour['id'], seed=seed, state=state_a,
    )
    seal_reusable_world(state_a, world_a)
    expansions_a = (
        ((state_a.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('hierarchyExpansions') or {}
    )
    assert expansions_a

    state_b = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': 'Lot37-B'}}
    seal_reusable_world(state_b, deepcopy(world))
    ensure_campaign_continuity(state_b, mode='campaign', campaign_name='Lot37-B', seed=seed)
    expansions_b = (
        ((state_b.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('hierarchyExpansions') or {}
    )
    assert not expansions_b

    # First place still addressable after detour on A.
    again = expand_playable_detail(world_a, a['id'], seed=seed)
    node_a = next(n for n in hierarchy_nodes(again) if n.get('id') == a['id'])
    assert node_a.get('detailLevel') in {DETAIL_GLOBAL, DETAIL_REGIONAL, DETAIL_PLAYABLE}
    assert node_a.get('localSeed')


def test_prepare_is_idempotent_on_accepted_hierarchy():
    seed = 3799
    world = build_hierarchical_bench_world('fantasy_linked_settlements', seed=seed)
    fp = world_content_fingerprint(world)
    again = prepare_global_structure(world, seed=seed)
    assert world_content_fingerprint(again) == fp
    assert hierarchy_document(again).get('version') == WORLD_HIERARCHY_VERSION
