"""Lot39 — causal societies / local history playable slice."""
from __future__ import annotations

import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path

os.environ['DB_PATH'] = str(Path(tempfile.mkdtemp(prefix='talevyr-lot39-')) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(tempfile.mkdtemp(prefix='talevyr-lot39-r-')) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.causal_societies import (
    CAUSAL_SOCIETIES_VERSION,
    LAYER_BELIEF,
    LAYER_EVENT,
    LAYER_INSTITUTION,
    LAYER_MATERIAL,
    REGIME_COLLECTIVE,
    REGIME_CONTRACTUAL,
    SIMULATED_PROVIDER,
    ask_inhabitant_about_event,
    build_causal_societies,
    build_societies_bench,
    causal_societies_document,
    community_structural_signature,
    explain_society_chain,
    inhabitant_event_knowledge,
    mechanical_society_signature,
    present_situation_trace,
    record_unplanned_initiative,
    societies_differ_structurally,
    trigger_local_society_event,
)
from branch_demo.inhabited_region import apply_player_population_act
from branch_demo.world_campaign_layers import (
    ensure_campaign_continuity,
    reusable_world_document,
    seal_reusable_world,
    world_content_fingerprint,
)


SEED = 3901


def _state(seed: int, name: str, place_id: str, members: list[dict]) -> dict:
    return {
        'seed': seed,
        'config': {'campaignMode': 'campaign', 'campaignName': name, 'language': 'fr'},
        'scene': {'locationId': place_id, 'location': place_id, 'status': 'active'},
        'actors': {
            'humans': [{
                'id': 'actor.p1',
                'name': 'Voyageur',
                'currentLocation': place_id,
                'currentLocationId': place_id,
            }],
            'npcs': [
                {
                    'id': m['id'],
                    'name': m['name'],
                    'currentLocation': m.get('placeId') or place_id,
                    'currentLocationId': m.get('placeId') or place_id,
                    'knownInfo': list(m.get('baselineKnowledge') or []),
                }
                for m in members
            ],
            'aiPlayers': [],
        },
    }


def test_version_and_provider():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    assert doc['version'] == CAUSAL_SOCIETIES_VERSION
    assert doc['provider'] == SIMULATED_PROVIDER
    assert doc['ready'] is True


def test_two_communities_structurally_distinct_same_environment():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    assert len(doc['communities']) == 2
    assert societies_differ_structurally(doc)
    env_id = doc['sharedEnvironment']['id']
    assert all(c['sharedEnvironmentId'] == env_id for c in doc['communities'])
    regimes = {c['organizationRegime'] for c in doc['communities']}
    assert regimes == {REGIME_COLLECTIVE, REGIME_CONTRACTUAL}
    sigs = [community_structural_signature(c) for c in doc['communities']]
    assert sigs[0]['allocationRule'] != sigs[1]['allocationRule']
    assert sigs[0]['institutionForm'] != sigs[1]['institutionForm']
    assert sigs[0]['responsibilityKind'] != sigs[1]['responsibilityKind']
    assert sigs[0]['affordanceVerbs'] != sigs[1]['affordanceVerbs']
    # No automatic king / war / hostile faction.
    blob = json.dumps(doc, ensure_ascii=False).casefold()
    for forbidden in ('roi', 'king', 'guerre', 'war ', 'hostile', 'antagonist', 'crisis'):
        assert forbidden not in blob


def test_relations_have_identity_provenance_temporal_causal():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    assert doc['relations']
    layers = {r['layer'] for r in doc['relations']}
    assert LAYER_MATERIAL in layers
    assert LAYER_INSTITUTION in layers
    for r in doc['relations']:
        assert r['id']
        assert r['provenance']
        assert r['validFrom']
        assert 'validTo' in r
        assert isinstance(r['dependsOn'], list)
        assert r['producerVersion'] == CAUSAL_SOCIETIES_VERSION


def test_layers_distinguish_material_institution_event_belief():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    assert doc['sharedEnvironment']['layer'] == LAYER_MATERIAL
    assert doc['communities'][0]['institution']['layer'] == LAYER_INSTITUTION
    members = []
    for c in doc['communities']:
        members.extend(c['members'])
    state = _state(SEED, 'Lot39-A', doc['communities'][0]['placeId'], members)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Lot39-A', seed=SEED)
    result = trigger_local_society_event(
        state, world,
        cause={'kind': 'ford_scour', 'ref': 'constraint.waterLevel', 'detail': 'crue vérifiable'},
        seed=SEED,
        command_id='lot39-evt-01',
        occurred_at='1042-03-14T00:00:00Z',
    )
    assert result['ok'] is True
    event = result['event']
    assert event['layer'] == LAYER_EVENT
    assert event['cause']['verifiable'] is True
    assert event['occurredAt'] == '1042-03-14T00:00:00Z'
    assert event['effects']['activity']['effect'] == 'disrupted'
    assert event['effects']['practiceShift']['layer'] == LAYER_INSTITUTION
    knowledge = event['knowledgeByActor']
    assert knowledge
    for row in knowledge.values():
        assert row['layer'] == LAYER_BELIEF


def test_recipe_event_uneven_knowledge_initiative_save_isolation():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    primary = doc['communities'][0]
    members = []
    for c in doc['communities']:
        members.extend(c['members'])
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    peripheral = next(m for m in primary['members'] if m['position'] == 'peripheral_member')

    state_a = _state(SEED, 'Lot39-A', primary['placeId'], members)
    seal_reusable_world(state_a, world)
    ensure_campaign_continuity(state_a, mode='campaign', campaign_name='Lot39-A', seed=SEED)
    fp0 = world_content_fingerprint(world)
    assert world_content_fingerprint(reusable_world_document(state_a)) == fp0

    # 3–4. Trigger verifiable event; record date/cause/effects/witnesses.
    fired = trigger_local_society_event(
        state_a, world,
        cause={'kind': 'player_damaged_ford_marker', 'ref': 'act.cross-damage', 'by': 'actor.p1'},
        seed=SEED,
        command_id='lot39-evt-01',
        occurred_at='1042-03-14T12:00:00Z',
        witness_ids=[steward['id']],
    )
    assert fired['ok'] and not fired.get('idempotentReplay')
    event = fired['event']
    assert event['witnessIds'] == [steward['id']]
    assert event['effects']['practiceShift']['communityId'] == primary['id']

    # Idempotence.
    again = trigger_local_society_event(
        state_a, world,
        cause={'kind': 'player_damaged_ford_marker', 'ref': 'act.cross-damage'},
        seed=SEED,
        command_id='lot39-evt-01',
    )
    assert again.get('idempotentReplay') is True
    journal = (
        ((state_a.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalSocieties', {}).get('historicalJournal') or []
    )
    assert len(journal) == 1

    # 5–6. Interrogate two NPCs — uneven knowledge.
    k_steward = inhabitant_event_knowledge(state_a, character_id=steward['id'])
    k_peri = inhabitant_event_knowledge(state_a, character_id=peripheral['id'])
    assert k_steward['knowsCause'] is True
    assert k_peri['knowsCause'] is False
    assert k_peri['knowsEffects'] is True
    a1 = ask_inhabitant_about_event(
        state_a, world, character_id=steward['id'], text=f"Je demande à {steward['name']} l’incident du passage.",
        actor_id='actor.p1', command_id='ask-1',
    )
    a2 = ask_inhabitant_about_event(
        state_a, world, character_id=peripheral['id'], text=f"Je demande à {peripheral['name']} l’événement.",
        actor_id='actor.p1', command_id='ask-2',
    )
    assert a1['outcome'] == 'full_witness'
    assert a2['outcome'] == 'partial_rumour'
    assert a1['answer'] != a2['answer']

    # Population-act path for ask.
    via_act = apply_player_population_act(
        state_a,
        text=f"Je demande à {steward['name']} ce qu’il sait de l’incident du passage.",
        actor_id='actor.p1',
        command_id='ask-act-1',
    )
    assert via_act and via_act.get('kind') == 'society_ask_event'
    assert via_act.get('outcome') == 'full_witness'

    # 7. Unplanned initiative (not scenario-prescribed).
    if primary['organizationRegime'] == REGIME_COLLECTIVE:
        init_text = 'Je propose un tour de garde pour le passage.'
    else:
        init_text = 'Je propose un nouveau contrat de passage.'
    init = record_unplanned_initiative(
        state_a, world, text=init_text, actor_id='actor.p1',
        community_id=primary['id'], command_id='init-1', seed=SEED,
    )
    assert init['ok'] is True
    assert init['initiative']['scenarioPrescribed'] is False
    assert init['organizationRegime'] == primary['organizationRegime']

    via_init = apply_player_population_act(
        state_a, text=init_text, actor_id='actor.p1', command_id='init-act-1',
    )
    assert via_init and via_init.get('kind') == 'society_initiative'

    # GM trace.
    trace = present_situation_trace(state_a, world)
    assert trace['events'] and trace['events'][0]['cause']['kind'] == 'player_damaged_ford_marker'
    assert trace['practiceShifts']
    assert trace['baselineChain']['ok'] is True
    assert explain_society_chain(world, community_id=primary['id'])['ok'] is True

    # 8. Save / resume.
    blob = json.dumps(state_a)
    resumed = json.loads(blob)
    journal_r = (
        ((resumed.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalSocieties', {}).get('historicalJournal') or []
    )
    assert len(journal_r) == 1
    assert journal_r[0]['id'] == event['id']
    assert inhabitant_event_knowledge(resumed, character_id=steward['id'])['knowsCause'] is True
    assert world_content_fingerprint(reusable_world_document(resumed)) == fp0

    # 9. Campaign B isolation.
    state_b = _state(SEED, 'Lot39-B', primary['placeId'], members)
    seal_reusable_world(state_b, deepcopy(world))
    ensure_campaign_continuity(state_b, mode='campaign', campaign_name='Lot39-B', seed=SEED)
    ov_b = ((state_b.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalSocieties') or {}
    assert not (ov_b.get('historicalJournal') or [])
    assert not (ov_b.get('knowledgeByActor') or {})
    assert world_content_fingerprint(reusable_world_document(state_b)) == fp0


def test_no_forced_population_quotas():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    for c in doc['communities']:
        assert 'targetPopulation' not in c
        assert 'quota' not in c
        assert len(c['members']) == 2  # minimal named positions, not a census


def test_mechanical_signature_stable():
    a = mechanical_society_signature(build_societies_bench(seed=SEED))
    b = mechanical_society_signature(build_societies_bench(seed=SEED))
    assert a == b
    assert a['structurallyDistinct'] is True
    assert LAYER_MATERIAL in a['relationLayers']
