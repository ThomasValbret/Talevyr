"""Regression tests for the cumulative WorldForge integration (no provider calls)."""
from copy import deepcopy

from branch_demo.causal_geography import (
    build_causal_geography_network, build_wf2_bench, seed_baseline_geography_event,
)
from branch_demo.milieu_sketch import fold_foundry_milieu_facts
from branch_demo.world_campaign_layers import world_content_fingerprint
from branch_demo.world_prep_contract import build_world_document_from_frame
from branch_demo.world_producers import select_producer_ids


def test_author_physical_facts_survive_normalization_and_foundry():
    row = {'id': 'a', 'name': 'Rive', 'physicalEnvironment': 'terrestrial_breathable',
           'waterLevel': 'low', 'hydrology': {'present': True},
           'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': 'existing'}}
    frame = {'record': {'id': 'pack', 'title': 'Test', 'game': {
        'frame': {'genre': 'realistic'}, 'places': [row, {'id': 'b', 'name': 'Autre rive'}]}}}
    doc = build_world_document_from_frame(frame, extent='medium', seed=53)
    a = next(p for p in doc['places'] if p['id'] == 'a')
    assert a['waterLevel'] == 'low'
    assert a['hydrology']['present'] is True
    assert a['crossingInfrastructure']['existence'] == 'existing'
    assert 'causal_geography' in select_producer_ids(doc)
    fold_foundry_milieu_facts(doc, {'geography': [{'id': 'a', 'name': 'Rive', 'waterLevel': 'high'},
        {'id': 'b', 'name': 'Autre rive', 'pressureStatus': 'differential'}]})
    assert a['waterLevel'] == 'low'
    b = next(p for p in doc['places'] if p['id'] == 'b')
    assert b['pressureStatus'] == 'differential'
    assert b['physicalFactProvenance']['pressureStatus'] == 'accepted_foundry'
    assert doc['generationParams']['genre']['value'] == 'realistic'


def test_world_version_covers_new_network_history_and_physical_facts():
    world = build_wf2_bench(profile='fantasy_non_feudal', seed=5302)
    fp = world_content_fingerprint(world)
    changed = deepcopy(world)
    changed['causalGeographyNetwork']['routes'][-1]['durationHours'] += 2
    assert world_content_fingerprint(changed) != fp
    changed = deepcopy(world)
    changed['causalGeography']['baselineHistoricalEvents'][0]['effects']['trace'] = 'Different history'
    assert world_content_fingerprint(changed) != fp
    changed = deepcopy(world)
    changed['places'][0]['waterLevel'] = 'different'
    assert world_content_fingerprint(changed) != fp


def test_geography_history_is_not_appended_on_reattach():
    world = build_wf2_bench(profile='fantasy_non_feudal', seed=5303)
    result = seed_baseline_geography_event(world, seed=999)
    assert result['causalGeography']['baselineHistoricalEvents'] == world['causalGeography']['baselineHistoricalEvents']


def test_network_has_no_implicit_four_pair_ceiling():
    world = {'worldId': 'wf53', 'title': 'River', 'places': [
        {'id': f'p{i}', 'name': f'Site {i}', 'kind': 'settlement', 'waterLevel': 'low',
         'hydrology': {'present': True}, 'physicalEnvironment': 'terrestrial_breathable',
         'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': 'existing'}}
        for i in range(7)], 'institutions': [], 'characters': [], 'constraints': {}, 'categories': {}}
    result = build_causal_geography_network(world, seed=53)
    assert result['causalGeographyNetwork']['pairCount'] == 6
    assert len(result['causalGeographyNetwork']['routes']) == 6
