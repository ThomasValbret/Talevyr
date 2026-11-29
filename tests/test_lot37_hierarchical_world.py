"""Lot37 — hierarchical multi-scale world prep + corrective invariants."""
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
    LINK_PROPOSED,
    WORLD_HIERARCHY_VERSION,
    apply_constraint_change,
    build_hierarchical_bench_world,
    effective_hierarchy_document,
    ensure_regional_structure,
    expand_playable_detail,
    gm_hierarchy_view,
    hierarchy_document,
    hierarchy_nodes,
    organization_signature,
    practicable_links,
    prepare_global_structure,
    rename_node_only,
    validate_hierarchy,
)
from branch_demo.world_prep_contract import (
    attach_playable_region_to_world,
    build_world_document_from_frame,
)
from branch_demo.world_studio import generate_world_frame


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
    assert validate_hierarchy(world)['ok'] is True

    nodes = hierarchy_nodes(world)
    assert any(n.get('granularity') == 'world_scope' for n in nodes)
    assert any(n.get('granularity') == 'major_region' for n in nodes)
    leaves = _leaf_nodes(world)
    assert len(leaves) >= 2

    sample = leaves[0]
    assert 'spatialMembership' in sample
    assert 'politicalMembership' in sample
    assert 'culturalMembership' in sample
    assert sample.get('parentSpatialId')

    # Synthetic links are proposed, not practicable travel.
    for node in leaves:
        for link in node.get('links') or []:
            if link.get('synthetic'):
                assert link.get('status') == LINK_PROPOSED
                assert link.get('practicable') is False
        for link in practicable_links(node):
            assert link.get('status') != LINK_PROPOSED
            assert link.get('synthetic') is not True

    major = _major(world)
    world = ensure_regional_structure(world, major['id'], seed=seed)
    major2 = next(n for n in hierarchy_nodes(world) if n.get('id') == major['id'])
    assert major2.get('detailLevel') == DETAIL_REGIONAL
    assert isinstance(major2.get('regionalFacts'), dict)

    a, b = leaves[0], leaves[1]
    world = expand_playable_detail(world, a['id'], seed=seed)
    world = expand_playable_detail(world, b['id'], seed=seed)
    a2 = next(n for n in hierarchy_nodes(world) if n.get('id') == a['id'])
    b2 = next(n for n in hierarchy_nodes(world) if n.get('id') == b['id'])
    assert a2.get('detailLevel') == DETAIL_PLAYABLE
    assert b2.get('detailLevel') == DETAIL_PLAYABLE
    assert a2.get('playableFacts', {}).get('placeId') == a.get('entityId')
    assert 'proposedTravel' in (a2.get('playableFacts') or {})

    c = leaves[2] if len(leaves) >= 3 else next(
        n for n in hierarchy_nodes(world)
        if n.get('detailLevel') != DETAIL_PLAYABLE and n.get('granularity') != 'world_scope'
    )
    world = expand_playable_detail(world, c['id'], seed=seed)
    c2 = next(n for n in hierarchy_nodes(world) if n.get('id') == c['id'])
    assert c2.get('detailLevel') == DETAIL_PLAYABLE

    before = deepcopy(a2)
    fp_before = world_content_fingerprint(world)
    world = expand_playable_detail(world, a['id'], seed=seed)
    a3 = next(n for n in hierarchy_nodes(world) if n.get('id') == a['id'])
    assert a3.get('id') == before.get('id')
    assert a3.get('localSeed') == before.get('localSeed')
    assert world_content_fingerprint(world) == fp_before

    state = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': f'Lot37 {profile_id}'}}
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name=f'Lot37 {profile_id}', seed=seed)
    fp0 = world_content_fingerprint(reusable_world_document(state))
    rw = reusable_world_document(state)
    rw2 = expand_playable_detail(rw, a['id'], seed=seed)
    assert world_content_fingerprint(rw2) == fp0
    a4 = next(n for n in hierarchy_nodes(rw2) if n.get('id') == a['id'])
    assert a4.get('localSeed') == a3.get('localSeed')
    assert a4.get('entityId') == a3.get('entityId')

    view = gm_hierarchy_view(world, c['id'])
    assert view.get('focus', {}).get('id') == c['id']
    assert view.get('nodeCount', 0) >= 3
    assert view.get('spatialValidation', {}).get('ok') is True


def test_genre_alone_does_not_force_orbital():
    """hard_science + terrestrial explicit fact must not become orbital via profile."""
    seed = 3710
    frame = generate_world_frame({
        'seed': seed, 'genre': 'hard_science', 'era': 'far_future',
        'language': 'fr', 'tone': 'heroic', 'complexityLevel': 'medium',
    })
    doc = build_world_document_from_frame(frame, extent='medium', seed=seed, genre='hard_science')
    doc['milieuFacts'] = {
        'physicalEnvironment': 'terrestrial_breathable',
        'source': 'author',
        'fieldProvenance': {'physicalEnvironment': 'author'},
    }
    for place in doc.get('places') or []:
        if isinstance(place, dict):
            place['physicalEnvironment'] = 'terrestrial_breathable'
    doc = attach_playable_region_to_world(doc, seed=seed, language='fr')
    doc = prepare_global_structure(doc, seed=seed, force=True)
    hier = hierarchy_document(doc)
    assert hier.get('profile') != 'orbital_habitat_cluster'
    assert hier.get('organization') != 'habitat_volumes'
    envs = {
        str((n.get('physicalConstraints') or {}).get('environment') or '')
        for n in hierarchy_nodes(doc)
    }
    assert 'terrestrial_breathable' in envs
    assert not any('orbital' in e or 'vacuum' in e for e in envs)


def test_masked_organization_differs_across_profiles():
    worlds = {
        pid: build_hierarchical_bench_world(pid, seed=SEEDS[pid])
        for pid in FRAME_PROFILES
    }
    sigs = {pid: organization_signature(w) for pid, w in worlds.items()}
    orgs = {s['organization'] for s in sigs.values()}
    assert len(orgs) == 3
    envs = {frozenset(s['physicalEnvs']) for s in sigs.values()}
    assert len(envs) >= 2
    orbital = sigs['orbital_habitat_cluster']
    assert any(
        'orbital' in e or 'vacuum' in e or 'habitat' in e or 'pressurized' in e
        for e in orbital['physicalEnvs']
    )
    metro = sigs['contemporary_metropolis']
    fantasy = sigs['fantasy_linked_settlements']
    assert metro['organization'] != fantasy['organization']


def test_constraint_change_stales_descendants_and_playable():
    seed = SEEDS['orbital_habitat_cluster']
    world = build_hierarchical_bench_world('orbital_habitat_cluster', seed=seed)
    leaves = _leaf_nodes(world)
    parent = _major(world)
    # Expand a child under major region.
    child = next(n for n in leaves if n.get('parentSpatialId') == parent['id'])
    world = expand_playable_detail(world, child['id'], seed=seed)
    node = next(n for n in hierarchy_nodes(world) if n.get('id') == child['id'])
    assert node.get('validationStatus') == 'accepted'
    assert node.get('playableFacts', {}).get('staleBecauseConstraintChange') is not True

    changed = apply_constraint_change(
        world, parent['id'],
        physical={'environment': 'toxic_atmosphere_filter', 'requiresFiltration': True},
        social={'accessRegime': 'permit_only'},
        seed=seed,
    )
    parent2 = next(n for n in hierarchy_nodes(changed) if n.get('id') == parent['id'])
    child2 = next(n for n in hierarchy_nodes(changed) if n.get('id') == child['id'])
    assert parent2.get('validationStatus') == 'stale'
    assert child2.get('validationStatus') == 'stale'
    assert child2.get('playableFacts', {}).get('staleBecauseConstraintChange') is True
    assert child2.get('playableFacts', {}).get('validForPlay') is False
    assert child2['physicalConstraints'].get('environment') == 'toxic_atmosphere_filter'
    # Outbound / inbound practicable links note pending revision.
    for link in parent2.get('links') or []:
        if link.get('status') in {'existing', 'validated'}:
            assert link.get('constraintRevisionPending') is True

    # Rename remains cosmetic on a different leaf.
    other = next(n for n in leaves if n.get('id') != child['id'])
    id0, seed0 = other['id'], other['localSeed']
    renamed = rename_node_only(changed, other['id'], 'Baie-Renommée-Test', seed=seed)
    node3 = next(n for n in hierarchy_nodes(renamed) if n.get('id') == id0)
    assert node3['name'] == 'Baie-Renommée-Test'
    assert node3['localSeed'] == seed0


def test_campaign_expansion_not_in_baseline_nor_in_b_content():
    seed = SEEDS['fantasy_linked_settlements']
    world = build_hierarchical_bench_world('fantasy_linked_settlements', seed=seed)
    leaves = _leaf_nodes(world)
    a, detour = leaves[0], leaves[-1]
    baseline_detour_detail = detour.get('detailLevel')
    fp_baseline = world_content_fingerprint(world)

    state_a = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': 'Lot37-A'}}
    seal_reusable_world(state_a, world)
    ensure_campaign_continuity(state_a, mode='campaign', campaign_name='Lot37-A', seed=seed)
    # Campaign expand must not mutate sealed baseline document.
    returned = expand_playable_detail(
        reusable_world_document(state_a) or world, detour['id'], seed=seed, state=state_a,
    )
    assert world_content_fingerprint(returned) == fp_baseline
    baseline_node = next(n for n in hierarchy_nodes(returned) if n.get('id') == detour['id'])
    assert baseline_node.get('detailLevel') == baseline_detour_detail
    assert baseline_node.get('conservation') != 'campaign_overlay'

    expansions_a = (
        ((state_a.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('hierarchyExpansions') or {}
    )
    assert detour['id'] in expansions_a or any(
        str(v.get('nodeId')) == detour['id'] for v in expansions_a.values() if isinstance(v, dict)
    )

    # Effective A view shows playable; sealed reusable does not.
    eff_a = effective_hierarchy_document(returned, state_a)
    eff_a_node = next(n for n in (eff_a or {}).get('nodes') or [] if n.get('id') == detour['id'])
    assert eff_a_node.get('detailLevel') == DETAIL_PLAYABLE
    assert eff_a_node.get('conservation') == 'campaign_overlay'
    sealed = reusable_world_document(state_a)
    sealed_node = next(n for n in hierarchy_nodes(sealed) if n.get('id') == detour['id'])
    assert sealed_node.get('detailLevel') != DETAIL_PLAYABLE or sealed_node.get('detailLevel') == baseline_detour_detail

    state_b = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': 'Lot37-B'}}
    seal_reusable_world(state_b, deepcopy(world))
    ensure_campaign_continuity(state_b, mode='campaign', campaign_name='Lot37-B', seed=seed)
    expansions_b = (
        ((state_b.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('hierarchyExpansions') or {}
    )
    assert not expansions_b
    # Effective content of B: detour not playable via campaign.
    eff_b = effective_hierarchy_document(reusable_world_document(state_b), state_b)
    eff_b_node = next(n for n in (eff_b or {}).get('nodes') or [] if n.get('id') == detour['id'])
    assert eff_b_node.get('detailLevel') != DETAIL_PLAYABLE
    assert eff_b_node.get('conservation') != 'campaign_overlay'
    assert not (eff_b_node.get('playableFacts') or {}).get('placeId') or eff_b_node.get('detailLevel') != DETAIL_PLAYABLE

    # First place still addressable after detour on A (prep-time expand on working copy).
    again = expand_playable_detail(deepcopy(world), a['id'], seed=seed)
    node_a = next(n for n in hierarchy_nodes(again) if n.get('id') == a['id'])
    assert node_a.get('detailLevel') == DETAIL_PLAYABLE
    assert node_a.get('localSeed')


def test_prepare_is_idempotent_on_accepted_hierarchy():
    seed = 3799
    world = build_hierarchical_bench_world('fantasy_linked_settlements', seed=seed)
    fp = world_content_fingerprint(world)
    again = prepare_global_structure(world, seed=seed)
    assert world_content_fingerprint(again) == fp
    assert hierarchy_document(again).get('version') == WORLD_HIERARCHY_VERSION
    assert validate_hierarchy(again)['ok'] is True


def test_legacy_world_without_hierarchy_remains_readable():
    """Old sealed worlds without worldHierarchy stay valid; hierarchy is additive."""
    seed = 3720
    frame = generate_world_frame({
        'seed': seed, 'genre': 'fantasy', 'era': 'medieval',
        'language': 'fr', 'tone': 'grim', 'complexityLevel': 'medium',
    })
    doc = build_world_document_from_frame(frame, extent='medium', seed=seed, genre='fantasy')
    doc = attach_playable_region_to_world(doc, seed=seed, language='fr')
    doc.pop('worldHierarchy', None)
    state = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': 'Legacy'}}
    seal_reusable_world(state, doc)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Legacy', seed=seed)
    rw = reusable_world_document(state)
    assert rw.get('worldId')
    assert rw.get('places')
    # Additive prepare does not destroy places / inhabited.
    prepared = prepare_global_structure(rw, seed=seed)
    assert len(prepared.get('places') or []) >= len(rw.get('places') or [])
    assert validate_hierarchy(prepared)['ok'] is True
