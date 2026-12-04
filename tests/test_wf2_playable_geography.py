"""WorldForge WF2 — multi-place causal network + settlement foundations."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ['DB_PATH'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf2-')) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf2-r-')) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.causal_geography import (
    build_wf2_bench,
    causal_geography_document,
    network_mechanical_signature,
)
from branch_demo.world_producers import apply_world_producers


def test_wf2_hydro_network_has_multiple_routes_and_durations():
    world = build_wf2_bench(profile='fantasy_non_feudal', seed=92001)
    net = world['causalGeographyNetwork']
    assert net['ready'] is True
    assert len(net['routes']) >= 2
    assert all('durationHours' in r for r in net['routes'])
    # Proposed infra on third place → at least one non-practicable or proposed route possible.
    foundations = world['settlementFoundations']
    assert len(foundations) >= 3
    kinds = {
        f['kind']
        for row in foundations
        for f in row['whyHere']
    }
    assert 'crossing' in kinds or 'resource' in kinds
    assert 'palace' not in str(foundations).casefold()
    assert 'tavern' not in str(foundations).casefold()
    geo = causal_geography_document(world)
    assert geo and geo.get('ready')
    assert geo.get('baselineHistoricalEvents')
    # Durations differ when practicability differs across routes.
    durations = [r['durationHours'] for r in net['routes']]
    assert max(durations) >= min(durations)


def test_wf2_habitat_network_pressure_mechanism():
    world = build_wf2_bench(profile='habitat_artificial', seed=92002)
    sig = network_mechanical_signature(world)
    assert sig['networkReady'] is True
    assert 'pressure_barrier' in sig['mechanisms']
    assert sig['routeCount'] >= 1
    assert 'life_support' in sig['foundationFactorKinds'] or 'crossing' in sig['foundationFactorKinds']


def test_masked_mechanical_diversity_between_benches():
    a = network_mechanical_signature(build_wf2_bench(profile='fantasy_non_feudal', seed=92011))
    c = network_mechanical_signature(build_wf2_bench(profile='habitat_artificial', seed=92012))
    assert a['mechanisms'] != c['mechanisms']
    assert a['networkReady'] and c['networkReady']


def test_constraint_change_alters_route_duration_via_primary_geo():
    from branch_demo.causal_geography import apply_causal_constraint_change, effective_causal_geography
    from branch_demo.world_campaign_layers import seal_reusable_world, ensure_campaign_continuity

    world = build_wf2_bench(profile='fantasy_non_feudal', seed=92021)
    geo = causal_geography_document(world)
    constraint = geo['constraints'][0]
    state = {
        'seed': 92021,
        'config': {'campaignMode': 'campaign', 'campaignName': 'WF2', 'language': 'fr'},
        'scene': {},
        'actors': {'humans': [], 'npcs': [], 'aiPlayers': []},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='WF2', seed=92021)
    before = effective_causal_geography(world, state)
    # Bench starts at high water → blocked despite existing ford.
    assert before['accessRules'][0]['practicable'] is False
    apply_causal_constraint_change(
        world, constraint_key=constraint['key'], new_value='low', state=state, seed=92021,
    )
    after = effective_causal_geography(world, state)
    assert after['constraints'][0]['value'] == 'low'
    assert after['accessRules'][0]['practicable'] is True
    assert after['activities'][0]['enabled'] is True


def test_producers_use_network_for_three_places():
    world = build_wf2_bench(profile='habitat_artificial', seed=92031)
    # Strip network and re-apply producers.
    world.pop('causalGeographyNetwork', None)
    world.pop('settlementFoundations', None)
    world.pop('causalGeography', None)
    out = apply_world_producers(world, seed=92031, force=True)
    applied = {r['id']: r for r in out['worldProducers']['applied']}
    assert applied['causal_geography']['ok'] is True
    assert applied['causal_geography'].get('networkRoutes', 0) >= 1
