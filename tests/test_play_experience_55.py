"""Regression coverage for narrative geography, GM retrieval and fiction time."""
from copy import deepcopy

from branch_demo.causal_geography import (
    _select_crossing_slice, attempt_causal_crossing, build_wf2_bench,
)
from branch_demo.causal_societies import advance_causal_offscreen, build_wf4_bench
from branch_demo.role_context import _relevant_world_rows
from branch_demo.world_campaign_layers import seal_reusable_world, ensure_campaign_continuity


def _state(world, location):
    state = {
        'seed': 55,
        'config': {'campaignMode': 'campaign', 'campaignName': 'PR55', 'language': 'fr'},
        'scene': {'locationId': location, 'location': location},
        'actors': {'humans': [{'id': 'p1', 'currentLocationId': location}], 'npcs': [], 'aiPlayers': []},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='PR55', seed=55)
    return state


def test_query_ranks_late_entity_before_prompt_limit():
    rows = [{'id': str(i), 'name': 'Ordinaire'} for i in range(30)]
    rows.append({'id': 'target', 'name': 'Éléonore', 'summary': 'Gardienne'})
    original = deepcopy(rows)
    assert _relevant_world_rows(rows, 'Je cherche Eleonore', limit=1)[0]['id'] == 'target'
    assert rows == original


def test_secondary_route_uses_accepted_slice_in_both_directions():
    world = build_wf2_bench(profile='fantasy_non_feudal', seed=92001)
    route = world['causalGeographyNetwork']['routes'][1]
    places = {p['id']: p for p in world['places']}
    for origin, target, reversed_expected in (
        (route['fromPlaceId'], route['toPlaceId'], False),
        (route['toPlaceId'], route['fromPlaceId'], True),
    ):
        state = _state(world, origin)
        selected, reverse, error = _select_crossing_slice(
            world, state, 'p1', 'Je franchis vers ' + places[target]['name'],
        )
        assert error is None
        assert reverse is reversed_expected
        assert selected['causalGeography']['accessRules'][0]['id'] == route['accessId']


def test_nonadjacent_destination_does_not_move_actor():
    world = build_wf2_bench(profile='fantasy_non_feudal', seed=92001)
    routes = world['causalGeographyNetwork']['routes']
    origin = routes[0]['fromPlaceId']
    target = routes[1]['toPlaceId']
    state = _state(world, origin)
    name = next(p['name'] for p in world['places'] if p['id'] == target)
    result = attempt_causal_crossing(state, world, actor_id='p1', text='Je franchis vers ' + name)
    assert result['outcome'] == 'blocked'
    assert state['actors']['humans'][0]['currentLocationId'] == origin


def test_equal_duration_offscreen_periods_are_distinct():
    world = build_wf4_bench(profile='A', seed=94021)
    state = _state(world, world['places'][0]['id'])
    state['worldContinuityRuntime'] = {'clock': {'elapsedMinutes': 60}}
    first = advance_causal_offscreen(state, world, minutes=60, reason='attente')
    state['worldContinuityRuntime']['clock']['elapsedMinutes'] = 120
    second = advance_causal_offscreen(state, world, minutes=60, reason='attente')
    assert first and second
    assert first[0]['commandId'] != second[0]['commandId']
    replay = advance_causal_offscreen(state, world, minutes=60, reason='attente')
    assert replay[0]['commandId'] == second[0]['commandId']
