"""Lot38 / 38bis — causal geography slice + reception invariants."""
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
    INFRA_EXISTING,
    INFRA_PROPOSED,
    apply_causal_constraint_change,
    attempt_causal_crossing,
    build_causal_bench_pair,
    build_causal_geography_for_pair,
    causal_geography_document,
    classify_crossing_utterance,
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
from branch_demo.world_hierarchy import practicable_links, validate_hierarchy, prepare_global_structure
from branch_demo.world_prep_contract import stable_id


SEED_PRESS = 3801
SEED_HYDRO = 3802


def _state_with_actor(seed: int, name: str, place_id: str) -> dict:
    return {
        'seed': seed,
        'config': {'campaignMode': 'campaign', 'campaignName': name, 'language': 'fr'},
        'scene': {'locationId': place_id, 'location': place_id, 'status': 'active'},
        'actors': {
            'humans': [{
                'id': 'actor.p1',
                'name': 'Pilot',
                'currentLocation': place_id,
                'currentLocationId': place_id,
            }],
            'npcs': [],
            'aiPlayers': [],
        },
    }


def test_sha_preconditions_documented():
    from branch_demo import world_hierarchy
    assert world_hierarchy.WORLD_HIERARCHY_VERSION == 'world_hierarchy_v1'
    assert CAUSAL_GEOGRAPHY_VERSION == 'causal_geography_v1'


def test_mechanism_from_structured_facts_not_lexical():
    press = build_causal_bench_pair(physical_profile='pressurized_pair', seed=SEED_PRESS)
    hydro = build_causal_bench_pair(physical_profile='hydrological_pair', seed=SEED_HYDRO)
    assert causal_geography_document(press).get('mechanism') == 'pressure_barrier'
    assert causal_geography_document(hydro).get('mechanism') == 'hydrological_crossing'

    # Lexical river/sas in summary+name without structured facts → no mechanism.
    decoy = {
        'worldId': 'world.decoy',
        'title': 'Leurres',
        'places': [
            {
                'id': 'place.a',
                'name': 'Gué des Anciens et Habitat Orbital',
                'kind': 'site',
                'summary': 'Autrefois une rivière ; on parlait d’un sas. Pas de pression ici.',
                'physicalEnvironment': 'terrestrial_breathable',
            },
            {
                'id': 'place.b',
                'name': 'Quai du Bac',
                'kind': 'site',
                'summary': 'Récits de ferry et d’airlock détruits.',
                'physicalEnvironment': 'terrestrial_breathable',
            },
        ],
        'milieuFacts': {'physicalEnvironment': 'terrestrial_breathable'},
        'institutions': [], 'characters': [], 'constraints': {}, 'categories': {},
    }
    decoy = prepare_global_structure(decoy, seed=1, force=True)
    assert select_mechanism_ids(decoy['places'][0], decoy['places'][1], decoy) == []
    out = build_causal_geography_for_pair(decoy, 'place.a', 'place.b', seed=1, force=True)
    assert causal_geography_document(out).get('ready') is False

    # Negative historical structured hydrology.present=false must not select hydro.
    neg = deepcopy(decoy)
    neg['places'][0]['hydrology'] = {'present': False}
    neg['places'][0]['summary'] = 'Rivière mentionnée négativement.'
    assert 'hydrological_crossing' not in select_mechanism_ids(neg['places'][0], neg['places'][1], neg)


def test_river_need_does_not_imply_existing_ford():
    world = {
        'worldId': 'world.river',
        'title': 'Rives',
        'places': [
            {
                'id': 'place.a', 'name': 'Nord', 'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'low',
                'hydrology': {'present': True},
                # No crossingInfrastructure → proposal only.
            },
            {
                'id': 'place.b', 'name': 'Sud', 'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
            },
        ],
        'milieuFacts': {'physicalEnvironment': 'terrestrial_breathable'},
        'institutions': [], 'characters': [], 'constraints': {}, 'categories': {},
    }
    world = prepare_global_structure(world, seed=7, force=True)
    world = build_causal_geography_for_pair(world, 'place.a', 'place.b', seed=7, force=True)
    geo = causal_geography_document(world)
    assert geo.get('ready') is True
    infra = geo['infrastructures'][0]
    assert infra['existence'] == INFRA_PROPOSED
    assert geo['infrastructureNeeds']
    assert geo['accessRules'][0]['practicable'] is False
    assert geo['accessRules'][0]['reason'] == 'infrastructure_proposed_not_existing'
    assert geo['activities'][0]['enabled'] is False


def test_utterance_classification_rejects_non_intent():
    cases = [
        ('Je ne traverse pas le sas.', 'negation'),
        ('Puis-je franchir le gué ?', 'question'),
        ('Si je traversais, que se passerait-il ?', 'hypothesis'),
        ('« Il traverse le sas », dit le témoin.', 'citation'),
        ('Je traverse le sas maintenant.', 'affirmative_crossing'),
        ('Je franchis le gué.', 'affirmative_crossing'),
    ]
    for text, kind in cases:
        row = classify_crossing_utterance(text)
        assert row['kind'] == kind, (text, row)
        assert row['isAffirmativeCrossing'] is (kind == 'affirmative_crossing')


@pytest.mark.parametrize('profile,seed,blocked_value,open_value,cross_text', [
    ('pressurized_pair', SEED_PRESS, 'differential', 'equalized', 'Je franchis le sas vers le dock.'),
    ('hydrological_pair', SEED_HYDRO, 'high', 'low', 'Je franchis le gué vers l’autre rive.'),
])
def test_end_to_end_constraint_changes_action_and_persists(profile, seed, blocked_value, open_value, cross_text):
    world = build_causal_bench_pair(
        physical_profile=profile, seed=seed, infrastructure_existence=INFRA_EXISTING,
    )
    geo = causal_geography_document(world)
    assert geo and geo.get('ready')
    assert geo['infrastructures'][0]['existence'] == INFRA_EXISTING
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
    assert 'milieu_to_constraint' in kinds
    assert 'need_to_infrastructure' in kinds or 'resource_to_infrastructure_need' in kinds
    assert 'access_to_activity' in kinds
    for step in chain['steps']:
        assert step['explanation']

    from branch_demo.world_hierarchy import hierarchy_nodes
    src = next(n for n in hierarchy_nodes(world) if n.get('entityId') == place_a)
    causal_links = [
        l for l in (src.get('links') or [])
        if isinstance(l, dict) and l.get('causalAccessId') == access['id']
    ]
    assert causal_links
    assert causal_links[0].get('practicable') is False
    assert all(l.get('practicable') for l in practicable_links(src)) or not practicable_links(src)

    ids_before = {
        'constraint': constraint['id'],
        'infra': geo['infrastructures'][0]['id'],
        'access': access['id'],
        'activity': activity['id'],
        'localSeed': constraint['localSeed'],
    }
    fp0 = world_content_fingerprint(world)

    state_a = _state_with_actor(seed, 'Lot38-A', place_a)
    seal_reusable_world(state_a, world)
    ensure_campaign_continuity(state_a, mode='campaign', campaign_name='Lot38-A', seed=seed)
    assert world_content_fingerprint(reusable_world_document(state_a)) == fp0

    # Non-intent must not cross.
    for text in (
        'Je ne franchis pas le passage.',
        'Puis-je franchir ?',
        'Si je franchissais…',
        '« Il franchit », dit-on.',
    ):
        refused = apply_player_population_act(
            state_a, text=text, actor_id='actor.p1', command_id=f'refuse-{hash(text) & 0xffff:x}',
        )
        # Either None (no population kind) or explicit not_crossing_intent from causal hook.
        if isinstance(refused, dict) and refused.get('kind') == 'causal_crossing':
            assert refused.get('outcome') != 'crossed'

    changed = apply_causal_constraint_change(
        reusable_world_document(state_a) or world,
        constraint_key=constraint['key'],
        new_value=open_value,
        state=state_a,
        seed=seed,
    )
    assert changed['ok'] is True
    assert world_content_fingerprint(reusable_world_document(state_a)) == fp0

    eff = effective_causal_geography(reusable_world_document(state_a), state_a)
    assert eff['constraints'][0]['value'] == open_value
    assert eff['accessRules'][0]['practicable'] is True
    assert eff['activities'][0]['enabled'] is True
    assert ids_before['constraint'] == eff['constraints'][0]['id']
    assert ids_before['localSeed'] == eff['constraints'][0]['localSeed']

    packet = apply_player_population_act(
        state_a, text=cross_text, actor_id='actor.p1', command_id='lot38-cross-01',
    )
    assert packet and packet.get('ok') is True
    assert packet.get('outcome') == 'crossed'
    # Effective displacement.
    actor = state_a['actors']['humans'][0]
    assert actor.get('currentLocationId') == place_b or actor.get('currentLocation') == place_b
    assert state_a['scene'].get('locationId') == place_b

    hist_before = deepcopy(
        ((state_a.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalJournal')
        or ((state_a.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalConsequences')
        or []
    )
    assert hist_before and hist_before[-1]['outcome'] == 'crossed'

    # Idempotence: same commandId does not duplicate journal entries.
    again_same = attempt_causal_crossing(
        state_a, reusable_world_document(state_a) or world,
        text=cross_text, actor_id='actor.p1', command_id='lot38-cross-01', seed=seed,
    )
    assert again_same.get('idempotentReplay') is True
    hist_idem = (
        ((state_a.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalJournal') or []
    )
    assert len(hist_idem) == len(hist_before)

    # Serialize / resume.
    blob = json.dumps(state_a)
    state_resumed = json.loads(blob)
    eff2 = effective_causal_geography(reusable_world_document(state_resumed), state_resumed)
    assert eff2['accessRules'][0]['practicable'] is True
    hist_after = (
        ((state_resumed.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalJournal') or []
    )
    assert len(hist_after) == len(hist_before)
    assert hist_after[-1]['id'] == hist_before[-1]['id']
    assert state_resumed['actors']['humans'][0].get('currentLocationId') == place_b

    # New command adds history; durable journal not truncated by cache policy.
    again = attempt_causal_crossing(
        state_resumed, reusable_world_document(state_resumed) or world,
        text=cross_text, actor_id='actor.p1', command_id='lot38-cross-02', seed=seed,
    )
    assert again['outcome'] == 'crossed'
    hist2 = (
        ((state_resumed.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalJournal') or []
    )
    assert len(hist2) == len(hist_after) + 1

    # Stress: many cache writes must not shrink the durable journal.
    overlay = ((state_resumed.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalGeography')
    for i in range(50):
        attempt_causal_crossing(
            state_resumed, reusable_world_document(state_resumed) or world,
            text=cross_text, actor_id='actor.p1', command_id=f'lot38-flood-{i}', seed=seed,
        )
    overlay = ((state_resumed.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalGeography')
    assert len(overlay.get('historicalJournal') or []) >= len(hist2) + 50
    assert len(overlay.get('consequencesCache') or []) <= 40

    apply_causal_constraint_change(
        reusable_world_document(state_resumed) or world,
        constraint_key=constraint['key'],
        new_value=blocked_value,
        state=state_resumed,
        seed=seed,
    )
    hist3 = (
        ((state_resumed.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalGeography', {}).get('historicalJournal') or []
    )
    assert len(hist3) >= len(hist2)
    assert any(c.get('outcome') == 'crossed' for c in hist3)
    blocked_packet = attempt_causal_crossing(
        state_resumed, reusable_world_document(state_resumed) or world,
        text=cross_text, actor_id='actor.p1', command_id='lot38-cross-03', seed=seed,
    )
    assert blocked_packet['outcome'] == 'blocked'

    state_b = _state_with_actor(seed, 'Lot38-B', place_a)
    seal_reusable_world(state_b, deepcopy(world))
    ensure_campaign_continuity(state_b, mode='campaign', campaign_name='Lot38-B', seed=seed)
    ov_b = ((state_b.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalGeography') or {}
    assert not ov_b.get('constraintOverrides')
    assert not (ov_b.get('historicalJournal') or ov_b.get('historicalConsequences'))
    eff_b = effective_causal_geography(reusable_world_document(state_b), state_b)
    assert eff_b['constraints'][0]['value'] == blocked_value
    assert eff_b['accessRules'][0]['practicable'] is False
    assert state_b['actors']['humans'][0].get('currentLocationId') == place_a


def test_masked_mechanical_diversity_across_physical_profiles():
    press = build_causal_bench_pair(physical_profile='pressurized_pair', seed=SEED_PRESS)
    hydro = build_causal_bench_pair(physical_profile='hydrological_pair', seed=SEED_HYDRO)
    sig_p = mechanical_signature(press)
    sig_h = mechanical_signature(hydro)
    assert sig_p['mechanism'] != sig_h['mechanism']
    assert sig_p['infrastructureKind'] != sig_h['infrastructureKind']
    assert sig_p['constraintKey'] != sig_h['constraintKey']
    assert sig_p['infrastructureExistence'] == INFRA_EXISTING
    assert 'milieu_to_constraint' in sig_p['edgeKinds']
    assert 'need_to_infrastructure' in sig_p['edgeKinds']


def test_accepted_place_constraint_priority_over_procedural_default():
    world = build_causal_bench_pair(physical_profile='hydrological_pair', seed=3810)
    world['places'][0]['waterLevel'] = 'low'
    world = build_causal_geography_for_pair(
        world, world['places'][0]['id'], world['places'][1]['id'], seed=3810, force=True,
    )
    geo = causal_geography_document(world)
    assert geo['constraints'][0]['value'] == 'low'
    assert geo['constraints'][0]['provenance'] == 'accepted_place'
    assert geo['infrastructures'][0]['existence'] == INFRA_EXISTING
    assert geo['accessRules'][0]['practicable'] is True
