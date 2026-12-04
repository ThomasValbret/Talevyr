"""Integrated offline receipts for world time, role boundaries and campaign persistence."""
from copy import deepcopy
import json

from branch_demo.causal_societies import advance_causal_offscreen, build_wf4_bench
from branch_demo.inhabited_region import record_population_interaction
from branch_demo.role_context import _campaign_commitment_rows
from branch_demo.world_campaign_layers import (
    seal_reusable_world, ensure_campaign_continuity, reusable_world_document,
    world_content_fingerprint,
)


def _state(world, name):
    state = {
        'seed': 94021,
        'config': {'campaignMode': 'campaign', 'campaignName': name, 'language': 'fr'},
        'scene': {'locationId': world['places'][0]['id']},
        'actors': {'humans': [], 'npcs': [], 'aiPlayers': []},
        'worldContinuityRuntime': {'clock': {'elapsedMinutes': 0}},
    }
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name=name, seed=94021)
    return state


def _advance(state, world, minutes):
    state['worldContinuityRuntime']['clock']['elapsedMinutes'] += minutes
    return advance_causal_offscreen(state, world, minutes=minutes, reason='attente', seed=94021)


def _signature(state):
    rows = state['campaignContinuity']['populationOverlays']['causalSocieties']['offscreenCausal']
    return [(e['id'], e['commandId'], e['communityId'], e['practiceShiftId'], e['accessModifier']) for e in rows]


def test_clock_partition_and_serialization_preserve_causal_events():
    world = build_wf4_bench(profile='A', seed=94021)
    one = _state(world, 'A')
    split = _state(world, 'B')
    original = world_content_fingerprint(reusable_world_document(one))
    assert len(_advance(one, world, 120)) == 2
    assert _advance(split, world, 30) == []
    assert len(_advance(split, world, 30)) == 1
    split = json.loads(json.dumps(split))
    assert len(_advance(split, world, 60)) == 1
    assert _signature(one) == _signature(split)
    assert world_content_fingerprint(reusable_world_document(split)) == original
    before = _signature(split)
    advance_causal_offscreen(split, world, minutes=60, reason='replay', seed=94021)
    assert _signature(split) == before


def test_private_commitments_survive_serialization_and_do_not_cross_campaigns():
    world = build_wf4_bench(profile='A', seed=94021)
    a = _state(world, 'A')
    b = _state(world, 'B')
    record_population_interaction(
        a, character_id='npc1', kind='promise', text='remettre le registre azur',
        toward_actor_id='p1', recipients=['p1'], act_key='lot57-commitment',
    )
    restored = json.loads(json.dumps(a))
    own = _campaign_commitment_rows(restored, 'registre azur', actor_id='p1')
    assert own[0]['record']['executed'] is False
    assert own[0]['record']['actKey'] == 'lot57-commitment'
    assert _campaign_commitment_rows(restored, 'registre azur', actor_id='p2') == []
    assert _campaign_commitment_rows(b, 'registre azur', gm=True) == []
    assert world_content_fingerprint(reusable_world_document(a)) == world_content_fingerprint(reusable_world_document(b))
