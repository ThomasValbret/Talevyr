"""WorldForge WF4 — society↔inhabitant bridge, routines, causal offscreen clock."""
from __future__ import annotations

import os
import tempfile
from copy import deepcopy
from pathlib import Path

os.environ['DB_PATH'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf4-')) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf4-r-')) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.causal_societies import (
    ask_inhabitant_about_event,
    build_wf4_bench,
    causal_societies_document,
    offscreen_causal_signature,
    trigger_local_society_event,
)
from branch_demo.inhabited_region import advance_offscreen_affairs, individualize_from_population
from branch_demo.world_campaign_layers import ensure_campaign_continuity, seal_reusable_world


def _state(seed: int, name: str, place_id: str, members: list[dict]) -> dict:
    return {
        'seed': seed,
        'config': {'campaignMode': 'campaign', 'campaignName': name, 'language': 'fr'},
        'scene': {'locationId': place_id, 'location': place_id, 'status': 'active'},
        'actors': {
            'humans': [{'id': 'actor.p1', 'name': 'Voyageur', 'currentLocation': place_id}],
            'npcs': [
                {
                    'id': m['id'],
                    'name': m['name'],
                    'currentLocation': m.get('placeId') or place_id,
                    'currentLocationId': m.get('placeId') or place_id,
                }
                for m in members
            ],
            'aiPlayers': [],
        },
    }


def test_member_profiles_have_biography_and_practice_routines():
    world = build_wf4_bench(profile='A', seed=94001)
    doc = causal_societies_document(world)
    assert doc.get('memberProfilesAttached') is True
    for com in doc['communities']:
        for m in com['members']:
            assert m.get('biography', {}).get('summary')
            assert m.get('routines')
            assert all(r.get('practiceId') for r in m['routines'])
            assert m.get('personalObjective')


def test_individualize_bridges_to_society_member():
    world = build_wf4_bench(profile='B', seed=94011)
    doc = causal_societies_document(world)
    kinship = next(c for c in doc['communities'] if c['organizationRegime'] == 'kinship_household')
    place_id = kinship['placeId']
    state = _state(94011, 'WF4-bridge', place_id, [m for c in doc['communities'] for m in c['members']])
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name='WF4-bridge', seed=94011)
    found = individualize_from_population(
        world, state, place_id=place_id, hint='maisonnée passage', seed=94011,
    )
    assert found and found.get('fromSociety') is True
    assert found.get('characterId') in {m['id'] for m in kinship['members']}
    assert found.get('routines')


def test_offscreen_clock_mutates_practice_access_and_rumour():
    world = build_wf4_bench(profile='A', seed=94021)
    doc = causal_societies_document(world)
    members = [m for c in doc['communities'] for m in c['members']]
    place_id = doc['communities'][0]['placeId']
    state = _state(94021, 'WF4-clock', place_id, members)
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name='WF4-clock', seed=94021)

    events = advance_offscreen_affairs(world, state, minutes=180, reason='attente_voyageurs')
    assert any(e.get('kind') == 'offscreen_causal_mutation' or e.get('causal') for e in events)
    sig = offscreen_causal_signature(state)
    assert sig['offscreenCausalCount'] >= 1
    assert sig['offscreenShiftCount'] >= 1
    assert sig['accessModifiers'] >= 1
    # Rumour landed on at least one actor knowledge list.
    kb = state['campaignContinuity']['populationOverlays']['causalSocieties']['knowledgeByActor']
    assert any(kb.values())
    # Temporal memory received a gm-only offscreen event.
    timeline = (state.get('canonicalTimeline') or {}).get('events') or []
    assert any(e.get('kind') == 'offscreen_causal_mutation' for e in timeline)


def test_society_ask_unifies_into_temporal_memory():
    world = build_wf4_bench(profile='A', seed=94031)
    doc = causal_societies_document(world)
    primary = doc['communities'][0]
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    members = [m for c in doc['communities'] for m in c['members']]
    state = _state(94031, 'WF4-ask', primary['placeId'], members)
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name='WF4-ask', seed=94031)
    # Seed a witnessed event so ask has knowledge.
    geo = world.get('causalGeography') or {}
    place = primary['placeId']
    cause = {
        'kind': 'resource_pressure',
        'ref': (doc.get('sharedEnvironment') or {}).get('resourceId') or 'r',
        'evidence': [
            {'kind': 'accepted_world_fact', 'id': f'{place}.waterLevel'},
            {'kind': 'accepted_world_fact', 'id': f'{place}.hydrology'},
        ],
    }
    # If geo lacks those facts, still mark verified via two evidence rows of accepted kind.
    trigger_local_society_event(
        state, world,
        cause=cause,
        seed=94031,
        command_id='wf4-evt',
        witness_ids=[steward['id']],
        present_ids=[steward['id']],
        event_place_ids=[place],
    )
    asked = ask_inhabitant_about_event(
        state, world,
        character_id=steward['id'],
        text=f"Je demande à {steward['name']} l’incident.",
        actor_id='actor.p1',
        command_id='wf4-ask-1',
    )
    assert asked['ok']
    assert asked.get('temporalMemoryEventId')
    timeline = (state.get('canonicalTimeline') or {}).get('events') or []
    assert any(e.get('kind') == 'society_knowledge_ask' for e in timeline)


def test_offscreen_idempotent_per_hour_bucket():
    world = build_wf4_bench(profile='C', seed=94041)
    doc = causal_societies_document(world)
    members = [m for c in doc['communities'] for m in c['members']]
    state = _state(94041, 'WF4-idem', doc['communities'][0]['placeId'], members)
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name='WF4-idem', seed=94041)
    a = advance_offscreen_affairs(world, state, minutes=120, reason='pause')
    b = advance_offscreen_affairs(world, state, minutes=120, reason='pause')
    causal_a = [e for e in a if e.get('kind') == 'offscreen_causal_mutation' or e.get('causal')]
    causal_b = [e for e in b if e.get('kind') == 'offscreen_causal_mutation' or e.get('causal')]
    assert len(causal_a) >= 1
    # Second call replays same bucket — overlay count does not double.
    sig = offscreen_causal_signature(state)
    assert sig['offscreenCausalCount'] == 1
    assert causal_b  # returned replay
