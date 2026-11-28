"""Lot38 — first playable causal geography slice (vertical recipe)."""
from __future__ import annotations

import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot38-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.causal_geography import (
    CAUSAL_GEOGRAPHY_VERSION,
    apply_causal_constraint_change,
    attempt_causal_crossing,
    build_causal_bench_pair,
    build_causal_geography_for_pair,
    causal_geography_document,
    effective_causal_geography,
    explain_causal_chain,
    mechanical_signature,
    select_mechanism_ids,
)
from branch_demo.inhabited_region import apply_player_population_act
from branch_demo.world_campaign_layers import (
    ensure_campaign_continuity,
    reusable_world_document,
    seal_reusable_world,
    world_content_fingerprint,
)
from branch_demo.world_hierarchy import practicable_links, validate_hierarchy


SEED_PRESS = 3801
SEED_HYDRO = 3802


def test_sha_preconditions_documented():
    """Documented lot37/41 refs remain the dependency floor for this branch tip."""
    # Runtime check that we built atop hierarchy invariants module.
    from branch_demo import world_hierarchy
    assert world_hierarchy.WORLD_HIERARCHY_VERSION == 'world_hierarchy_v1'
    assert CAUSAL_GEOGRAPHY_VERSION == 'causal_geography_v1'


def test_mechanism_from_physical_facts_not_genre():
    press = build_causal_bench_pair(physical_profile='pressurized_pair', seed=SEED_PRESS)
    hydro = build_causal_bench_pair(physical_profile='hydrological_pair', seed=SEED_HYDRO)
    # Same contracts; different mechanisms from physical facts.
    assert causal_geography_document(press).get('mechanism') == 'pressure_barrier'
    assert causal_geography_document(hydro).get('mechanism') == 'hydrological_crossing'
    # Genre fields absent / irrelevant — selection uses place facts.
    a, b = press['places'][0], press['places'][1]
    assert select_mechanism_ids(a, b, press) == ['pressure_barrier']
    ha, hb = hydro['places'][0], hydro['places'][1]
    assert select_mechanism_ids(ha, hb, hydro) == ['hydrological_crossing']


def test_no_infrastructure_without_barrier():
    world = {
        'worldId': 'world.plain',
        'title': 'Plain',
        'places': [
            {
                'id': 'place.a', 'name': 'A', 'kind': 'site',
                'physicalEnvironment': 'terrestrial_breathable', 'summary': 'Colline sèche.',
            },
            {
                'id': 'place.b', 'name': 'B', 'kind': 'site',
                'physicalEnvironment': 'terrestrial_breathable', 'summary': 'Autre colline.',
            },
        ],
        'milieuFacts': {'physicalEnvironment': 'terrestrial_breathable'},
        'institutions': [], 'characters': [], 'constraints': {}, 'categories': {},
    }
    out = build_causal_geography_for_pair(world, 'place.a', 'place.b', seed=99, force=True)
    geo = causal_geography_document(out)
    assert geo.get('ready') is False
    assert geo.get('reason') in {'no_physical_barrier_mechanism', 'no_barrier_despite_selector'}


@pytest.mark.parametrize('profile,seed,blocked_value,open_value,cross_text', [
    ('pressurized_pair', SEED_PRESS, 'differential', 'equalized', 'Je franchis le sas vers le dock.'),
    ('hydrological_pair', SEED_HYDRO, 'high', 'low', 'Je franchis le gué vers l’autre rive.'),
])
def test_end_to_end_constraint_changes_action_and_persists(profile, seed, blocked_value, open_value, cross_text):
    world = build_causal_bench_pair(physical_profile=profile, seed=seed)
    geo = causal_geography_document(world)
    assert geo and geo.get('ready')
    assert validate_hierarchy(world)['ok'] is True

    place_a, place_b = world['places'][0]['id'], world['places'][1]['id']
    constraint = geo['constraints'][0]
    assert constraint['value'] == blocked_value
    access = geo['accessRules'][0]
    activity = geo['activities'][0]
    assert access['practicable'] is False
    assert activity['enabled'] is False

    chain = explain_causal_chain(world, target_id=activity['id'])
    assert chain['ok'] is True
    kinds = [s['kind'] for s in chain['steps']]
    assert kinds == [
        'milieu_to_constraint', 'constraint_to_resource', 'resource_to_infrastructure',
        'infrastructure_to_access', 'access_to_activity',
    ]
    for step in chain['steps']:
        assert step['explanation']

    # Hierarchy causal link is not a silent synthetic practicable while blocked.
    from branch_demo.world_hierarchy import hierarchy_nodes
    src = next(n for n in hierarchy_nodes(world) if n.get('entityId') == place_a)
    causal_links = [
        l for l in (src.get('links') or [])
        if isinstance(l, dict) and l.get('causalAccessId') == access['id']
    ]
    assert causal_links
    assert causal_links[0].get('practicable') is False
    assert causal_links[0].get('synthetic') is not True
    assert all(l.get('practicable') for l in practicable_links(src)) or not practicable_links(src)

    ids_before = {
        'constraint': constraint['id'],
        'infra': geo['infrastructures'][0]['id'],
        'access': access['id'],
        'activity': activity['id'],
        'localSeed': constraint['localSeed'],
    }
    fp0 = world_content_fingerprint(world)

    # Campaign A: change one constraint (overlay only).
    state_a = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': 'Lot38-A'}}
    seal_reusable_world(state_a, world)
    ensure_campaign_continuity(state_a, mode='campaign', campaign_name='Lot38-A', seed=seed)
    assert world_content_fingerprint(reusable_world_document(state_a)) == fp0

    changed = apply_causal_constraint_change(
        reusable_world_document(state_a) or world,
        constraint_key=constraint['key'],
        new_value=open_value,
        state=state_a,
        seed=seed,
    )
    assert changed['ok'] is True
    # Baseline reusable fingerprint unchanged (overlay-only write).
    assert world_content_fingerprint(reusable_world_document(state_a)) == fp0

    eff = effective_causal_geography(reusable_world_document(state_a), state_a)
    assert eff['constraints'][0]['value'] == open_value
    assert eff['accessRules'][0]['practicable'] is True
    assert eff['activities'][0]['enabled'] is True
    assert ids_before['constraint'] == eff['constraints'][0]['id']
    assert ids_before['localSeed'] == eff['constraints'][0]['localSeed']
    assert 'equalized' in str(eff['accessRules'][0]['reason']) or 'water_level_allows' in str(eff['accessRules'][0]['reason'])

    # Player acts under new situation (via population-act seam).
    packet = apply_player_population_act(
        state_a, text=cross_text, actor_id='actor.p1', command_id='lot38-cross-01',
    )
    assert packet and packet.get('ok') is True
    assert packet.get('outcome') == 'crossed'
    assert packet.get('writtenTo', '').startswith('campaignContinuity')
    hist_before = deepcopy(
        ((state_a.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalConsequences') or []
    )
    assert hist_before and hist_before[-1]['outcome'] == 'crossed'

    # Serialize / resume.
    blob = json.dumps(state_a)
    state_resumed = json.loads(blob)
    eff2 = effective_causal_geography(reusable_world_document(state_resumed), state_resumed)
    assert eff2['accessRules'][0]['practicable'] is True
    hist_after = (
        ((state_resumed.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalConsequences') or []
    )
    assert len(hist_after) == len(hist_before)
    assert hist_after[-1]['id'] == hist_before[-1]['id']

    # Return / re-attempt still coherent.
    again = attempt_causal_crossing(
        state_resumed, reusable_world_document(state_resumed) or world,
        text=cross_text, actor_id='actor.p1', command_id='lot38-cross-02', seed=seed,
    )
    assert again['outcome'] == 'crossed'
    # Historical log grows; never wiped.
    hist2 = (
        ((state_resumed.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalConsequences') or []
    )
    assert len(hist2) >= len(hist_after) + 1

    # Later constraint change invalidates access view but keeps history.
    apply_causal_constraint_change(
        reusable_world_document(state_resumed) or world,
        constraint_key=constraint['key'],
        new_value=blocked_value,
        state=state_resumed,
        seed=seed,
    )
    hist3 = (
        ((state_resumed.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalConsequences') or []
    )
    assert len(hist3) == len(hist2)
    assert any(c.get('outcome') == 'crossed' for c in hist3)
    blocked_packet = attempt_causal_crossing(
        state_resumed, reusable_world_document(state_resumed) or world,
        text=cross_text, actor_id='actor.p1', command_id='lot38-cross-03', seed=seed,
    )
    assert blocked_packet['outcome'] == 'blocked'

    # Campaign B: same sealed world, no A consequences / overrides.
    state_b = {'seed': seed, 'config': {'campaignMode': 'campaign', 'campaignName': 'Lot38-B'}}
    seal_reusable_world(state_b, deepcopy(world))
    ensure_campaign_continuity(state_b, mode='campaign', campaign_name='Lot38-B', seed=seed)
    ov_b = ((state_b.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalGeography') or {}
    assert not ov_b.get('constraintOverrides')
    assert not ov_b.get('historicalConsequences')
    eff_b = effective_causal_geography(reusable_world_document(state_b), state_b)
    assert eff_b['constraints'][0]['value'] == blocked_value
    assert eff_b['accessRules'][0]['practicable'] is False


def test_masked_mechanical_diversity_across_physical_profiles():
    press = build_causal_bench_pair(physical_profile='pressurized_pair', seed=SEED_PRESS)
    hydro = build_causal_bench_pair(physical_profile='hydrological_pair', seed=SEED_HYDRO)
    sig_p = mechanical_signature(press)
    sig_h = mechanical_signature(hydro)
    assert sig_p['mechanism'] != sig_h['mechanism']
    assert sig_p['infrastructureKind'] != sig_h['infrastructureKind']
    assert sig_p['constraintKey'] != sig_h['constraintKey']
    assert sig_p['edgeKinds'] == sig_h['edgeKinds']  # same causal contracts
    # Affordances differ while blocked vs would differ after open — both start blocked.
    assert sig_p['accessPracticable'] is False
    assert sig_h['accessPracticable'] is False
    assert 'wait_or_prepare' in sig_p['affordances']
    assert 'wait_or_prepare' in sig_h['affordances']


def test_accepted_place_constraint_priority_over_procedural_default():
    world = build_causal_bench_pair(physical_profile='hydrological_pair', seed=3810)
    # Authoritative low water already on place → access should open from accepted fact.
    world['places'][0]['waterLevel'] = 'low'
    world = build_causal_geography_for_pair(
        world, world['places'][0]['id'], world['places'][1]['id'], seed=3810, force=True,
    )
    geo = causal_geography_document(world)
    assert geo['constraints'][0]['value'] == 'low'
    assert geo['constraints'][0]['provenance'] == 'accepted_place'
    assert geo['accessRules'][0]['practicable'] is True
