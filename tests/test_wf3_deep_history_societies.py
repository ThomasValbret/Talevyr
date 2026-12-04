"""WorldForge WF3 — seeded history, composable regimes, initiative→effect."""
from __future__ import annotations

import os
import tempfile
from copy import deepcopy
from pathlib import Path

os.environ['DB_PATH'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf3-')) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf3-r-')) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.causal_societies import (
    REGIME_COLLECTIVE,
    REGIME_CONTRACTUAL,
    REGIME_KINSHIP,
    build_societies_bench,
    build_wf3_bench,
    causal_societies_document,
    community_structural_signature,
    mechanical_society_signature,
    record_unplanned_initiative,
    society_history_signature,
)
from branch_demo.world_campaign_layers import ensure_campaign_continuity, seal_reusable_world
from branch_demo.world_producers import apply_world_producers


def _campaign_state(seed: int, name: str, place_id: str, members: list[dict]) -> dict:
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


def test_wf3_seeded_history_has_traces_and_divergence():
    world = build_wf3_bench(profile='A', seed=93001)
    sig = society_history_signature(world)
    assert sig['ready'] is True
    assert 2 <= sig['eventCount'] <= 4
    assert sig['divergentInterpretations'] is True
    assert sig['campaignIsolated'] is True
    assert all(sig['materialTraces'])
    assert REGIME_KINSHIP in sig['regimes']
    blob = str(causal_societies_document(world)).casefold()
    assert ' king' not in blob and 'warlord' not in blob and 'kingdom' not in blob


def test_wf3_social_composition_differs_across_regimes():
    world = build_wf3_bench(profile='E', seed=93011)
    doc = causal_societies_document(world)
    sigs = [community_structural_signature(c) for c in doc['communities']]
    assert len({s['organizationRegime'] for s in sigs}) >= 3
    assert len({s['decisionAxis'] for s in sigs}) >= 3
    assert len({s['kinshipAxis'] for s in sigs}) >= 2
    assert len({s['allocationRule'] for s in sigs}) >= 3


def test_initiative_with_position_rewrites_practice_and_access():
    world = build_wf3_bench(profile='B', seed=93021)
    doc = causal_societies_document(world)
    kinship = next(c for c in doc['communities'] if c['organizationRegime'] == REGIME_KINSHIP)
    elder = next(m for m in kinship['members'] if m['position'] == 'household_elder')
    state = _campaign_state(93021, 'WF3-init', kinship['placeId'], kinship['members'])
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name='WF3-init', seed=93021)

    ok = record_unplanned_initiative(
        state, world,
        text='Je convoque le conseil de maisonnée.',
        actor_id=elder['id'],
        community_id=kinship['id'],
        command_id='wf3-init-ok',
        seed=93021,
    )
    assert ok['ok'] is True
    assert ok['effect']['applied'] is True
    assert ok['effect']['accessModifier'] == 'kin_sponsor_required'
    assert ok['effect']['practiceShift']['after']['status'] == 'duty_share_revised'
    overlay = state['campaignContinuity']['populationOverlays']['causalSocieties']
    assert any(s.get('kind') == 'initiative_effect' for s in overlay['practiceShifts'])
    assert overlay['accessModifiers']


def test_initiative_refused_without_required_position():
    world = build_wf3_bench(profile='B', seed=93022)
    doc = causal_societies_document(world)
    kinship = next(c for c in doc['communities'] if c['organizationRegime'] == REGIME_KINSHIP)
    peri = next(m for m in kinship['members'] if m['position'] == 'peripheral_member')
    state = _campaign_state(93022, 'WF3-refuse', kinship['placeId'], kinship['members'])
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name='WF3-refuse', seed=93022)

    refused = record_unplanned_initiative(
        state, world,
        text='Je convoque le conseil de maisonnée.',
        actor_id=peri['id'],
        community_id=kinship['id'],
        command_id='wf3-init-refuse',
        seed=93022,
    )
    assert refused['ok'] is True  # initiative still logged
    assert refused['effect']['applied'] is False
    assert refused['effect']['reason'] == 'position_refused'
    overlay = state['campaignContinuity']['populationOverlays']['causalSocieties']
    assert not any(s.get('kind') == 'initiative_effect' for s in overlay.get('practiceShifts') or [])


def test_campaign_journal_isolated_from_world_baseline():
    world = build_wf3_bench(profile='A', seed=93031)
    baseline_n = len((causal_societies_document(world) or {}).get('historicalEvents') or [])
    assert baseline_n >= 2
    doc = causal_societies_document(world)
    members = [m for c in doc['communities'] for m in c['members']]
    state = _campaign_state(93031, 'WF3-iso', doc['communities'][0]['placeId'], members)
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name='WF3-iso', seed=93031)
    from branch_demo.causal_societies import _campaign_societies_overlay
    ov = _campaign_societies_overlay(state)
    assert not (ov.get('historicalJournal') or [])
    # World baseline unchanged and not copied into campaign journal.
    assert len((causal_societies_document(world) or {}).get('historicalEvents') or []) == baseline_n


def test_lot39_default_still_two_regimes():
    world = build_societies_bench(seed=3901)
    doc = causal_societies_document(world)
    assert {c['organizationRegime'] for c in doc['communities']} == {
        REGIME_COLLECTIVE, REGIME_CONTRACTUAL,
    }


def test_masked_bench_diversity_and_producers_compose():
    a = mechanical_society_signature(build_wf3_bench(profile='A', seed=93041))
    c = mechanical_society_signature(build_wf3_bench(profile='C', seed=93042))
    assert a['ready'] and c['ready']
    assert a['baselineEventCount'] >= 2 and c['baselineEventCount'] >= 2
    assert set(a['regimes']) != set(c['regimes']) or a['decisionAxes'] != c['decisionAxes']

    from branch_demo.causal_geography import build_wf2_bench
    base = build_wf2_bench(profile='fantasy_non_feudal', seed=93050)
    produced = apply_world_producers(base, seed=93050, force=True, language='fr')
    soc = causal_societies_document(produced) or {}
    assert soc.get('ready')
    assert len(soc.get('historicalEvents') or []) >= 2
    assert REGIME_KINSHIP in (soc.get('composedRegimes') or [])
