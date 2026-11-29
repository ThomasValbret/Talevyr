"""Lot39 / 39bis — causal societies, local history, reception counter-tests."""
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
    CAUSE_DISPUTED,
    CAUSE_UNVERIFIED,
    CAUSE_VERIFIED,
    CURRENCY_DIRECT,
    CURRENCY_RUMOUR,
    LAYER_BELIEF,
    LAYER_EVENT,
    LAYER_INSTITUTION,
    LAYER_MATERIAL,
    REGIME_COLLECTIVE,
    REGIME_CONTRACTUAL,
    SIMULATED_PROVIDER,
    ask_inhabitant_about_event,
    build_societies_bench,
    causal_societies_document,
    community_structural_signature,
    explain_society_chain,
    inhabitant_event_knowledge,
    inhabitant_memories,
    mark_character_departure,
    mechanical_society_signature,
    present_situation_trace,
    project_society_knowledge_for_reader,
    record_unplanned_initiative,
    replace_community_practice,
    resolve_cause_status,
    societies_differ_structurally,
    society_knowledge_prompt_frame,
    transmit_rumour,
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


def _state(seed: int, name: str, place_id: str, members: list[dict], *, relocate: dict[str, str] | None = None) -> dict:
    relocate = relocate or {}
    npcs = []
    for m in members:
        loc = relocate.get(m['id'], m.get('placeId') or place_id)
        npcs.append({
            'id': m['id'],
            'name': m['name'],
            'currentLocation': loc,
            'currentLocationId': loc,
            'knownInfo': list(m.get('baselineKnowledge') or []),
        })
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
            'npcs': npcs,
            'aiPlayers': [],
        },
    }


def _verified_cause(kind: str, ref: str, place_id: str) -> dict:
    return {
        'kind': kind,
        'ref': ref,
        'evidence': [
            {'kind': 'accepted_world_fact', 'id': f'{place_id}.waterLevel'},
            {'kind': 'accepted_world_fact', 'id': f'{place_id}.hydrology'},
        ],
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
    blob = json.dumps(doc, ensure_ascii=False).casefold()
    for forbidden in ('roi', 'king', 'guerre', 'war ', 'hostile', 'antagonist', 'crisis'):
        assert forbidden not in blob


def test_relations_have_identity_provenance_temporal_causal():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    layers = {r['layer'] for r in doc['relations']}
    assert LAYER_MATERIAL in layers and LAYER_INSTITUTION in layers
    for r in doc['relations']:
        assert r['id'] and r['provenance'] and r['validFrom'] and isinstance(r['dependsOn'], list)


def test_cause_status_not_auto_verified_from_filled_fields():
    world = build_societies_bench(seed=SEED)
    state = {'seed': SEED, 'campaignContinuity': {'populationOverlays': {}}}
    # Filled kind+ref alone → unverified.
    bare = resolve_cause_status({'kind': 'ford_scour', 'ref': 'constraint.waterLevel'}, state, world)
    assert bare['status'] == CAUSE_UNVERIFIED
    assert bare['reason'] == 'no_resolved_evidence'
    # Explicit verified without evidence → still unverified.
    fake = resolve_cause_status(
        {'kind': 'ford_scour', 'ref': 'x', 'verificationStatus': 'verified'},
        state, world,
    )
    assert fake['status'] == CAUSE_UNVERIFIED
    # Disputed.
    disp = resolve_cause_status(
        {'kind': 'sabotage', 'ref': 'rumour', 'disputed': True, 'conflictingClaims': ['crue', 'sabotage']},
        state, world,
    )
    assert disp['status'] == CAUSE_DISPUTED
    # Verified with accepted world fact evidence.
    place = world['places'][0]['id']
    ok = resolve_cause_status(_verified_cause('ford_scour', 'constraint.waterLevel', place), state, world)
    assert ok['status'] == CAUSE_VERIFIED
    assert any(e.get('resolved') for e in ok['evidence'])


def test_absent_witness_does_not_get_direct_knowledge():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    primary = doc['communities'][0]
    members = [m for c in doc['communities'] for m in c['members']]
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    # Steward relocated away from event places.
    elsewhere = 'place.far-away'
    state = _state(SEED, 'Lot39-abs', primary['placeId'], members, relocate={steward['id']: elsewhere})
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Lot39-abs', seed=SEED)
    place = world['places'][0]['id']
    fired = trigger_local_society_event(
        state, world,
        cause=_verified_cause('ford_scour', 'constraint.waterLevel', place),
        seed=SEED,
        command_id='abs-1',
        witness_ids=[steward['id']],
        present_ids=[],  # nobody present
        auto_rumour=False,
    )
    assert fired['ok']
    assert fired['event']['witnessIds'] == []
    assert fired['event']['rejectedWitnessClaims']
    assert fired['event']['cause']['verificationStatus'] == CAUSE_VERIFIED
    k = inhabitant_event_knowledge(state, character_id=steward['id'])
    assert k['knowsEvent'] is False


def test_false_cause_stays_unverified():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    members = [m for c in doc['communities'] for m in c['members']]
    primary = doc['communities'][0]
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    state = _state(SEED, 'Lot39-false', primary['placeId'], members)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Lot39-false', seed=SEED)
    fired = trigger_local_society_event(
        state, world,
        cause={'kind': 'dragon_sneeze', 'ref': 'myth.only', 'detail': 'inventé'},
        seed=SEED,
        command_id='false-1',
        witness_ids=[steward['id']],
        present_ids=[steward['id']],
        auto_rumour=False,
    )
    assert fired['causeResolution']['status'] == CAUSE_UNVERIFIED
    assert fired['event']['cause']['verificationStatus'] == CAUSE_UNVERIFIED
    assert fired['event']['cause']['verifiable'] is False


def test_contradictory_rumour_channel_and_disputed_cause():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    primary = doc['communities'][0]
    members = [m for c in doc['communities'] for m in c['members']]
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    peri = next(m for m in primary['members'] if m['position'] == 'peripheral_member')
    state = _state(SEED, 'Lot39-rum', primary['placeId'], members)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Lot39-rum', seed=SEED)
    place = world['places'][0]['id']
    fired = trigger_local_society_event(
        state, world,
        cause={
            **_verified_cause('ford_scour', 'constraint.waterLevel', place),
            'disputed': True,
            'conflictingClaims': ['crue', 'sabotage rituel'],
        },
        seed=SEED,
        command_id='rum-1',
        witness_ids=[steward['id']],
        present_ids=[steward['id']],
        auto_rumour=False,
    )
    assert fired['causeResolution']['status'] == CAUSE_DISPUTED
    # Contradictory rumour with high uncertainty.
    rum_a = transmit_rumour(
        state, event_id=fired['event']['id'], from_actor_id=steward['id'], to_actor_id=peri['id'],
        channel='oral_neighbour', summary='C’était la crue.', transmitted_at='1042-03-14T13:00:00Z',
        deformation='cause_asserted_without_proof', uncertainty=0.6, knows_cause=True, knows_effects=True,
        seed=1, command_id='rum-tx-a',
    )
    rum_b = transmit_rumour(
        state, event_id=fired['event']['id'], from_actor_id=steward['id'], to_actor_id=peri['id'],
        channel='market_gossip', summary='Non : sabotage rituel.', transmitted_at='1042-03-14T14:00:00Z',
        deformation='rival_cause', uncertainty=0.8, knows_cause=True, knows_effects=True,
        seed=2, command_id='rum-tx-b',
    )
    assert rum_a['ok'] and rum_b['ok']
    assert rum_a['transmission']['channel'] != rum_b['transmission']['channel']
    assert 'uncertainty' in rum_a['transmission'] and rum_a['transmission']['deformation']
    mems = inhabitant_memories(state, character_id=peri['id'], event_id=fired['event']['id'])
    assert len(mems) >= 2
    assert all(m.get('currency') == CURRENCY_RUMOUR for m in mems)


def test_two_successive_events_accumulate_memories():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    primary = doc['communities'][0]
    members = [m for c in doc['communities'] for m in c['members']]
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    state = _state(SEED, 'Lot39-two', primary['placeId'], members)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Lot39-two', seed=SEED)
    place = world['places'][0]['id']
    e1 = trigger_local_society_event(
        state, world, cause=_verified_cause('ford_scour', 'c1', place),
        seed=SEED, command_id='e1', witness_ids=[steward['id']], present_ids=[steward['id']],
        occurred_at='1042-03-14T12:00:00Z', auto_rumour=False,
    )
    e2 = trigger_local_society_event(
        state, world, cause=_verified_cause('ford_repair_failed', 'c2', place),
        seed=SEED + 1, command_id='e2', witness_ids=[steward['id']], present_ids=[steward['id']],
        occurred_at='1042-03-20T12:00:00Z', auto_rumour=False,
    )
    assert e1['event']['id'] != e2['event']['id']
    mems = inhabitant_memories(state, character_id=steward['id'])
    assert len(mems) >= 2
    ids = {m['eventId'] for m in mems}
    assert e1['event']['id'] in ids and e2['event']['id'] in ids
    journal = (
        ((state.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalSocieties', {}).get('historicalJournal') or []
    )
    assert len(journal) == 2


def test_practice_replace_and_departure_keep_history():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    primary = doc['communities'][0]
    members = [m for c in doc['communities'] for m in c['members']]
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    state = _state(SEED, 'Lot39-persist', primary['placeId'], members)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Lot39-persist', seed=SEED)
    place = world['places'][0]['id']
    fired = trigger_local_society_event(
        state, world, cause=_verified_cause('ford_scour', 'c1', place),
        seed=SEED, command_id='p1', witness_ids=[steward['id']], present_ids=[steward['id']],
        auto_rumour=False,
    )
    journal_n = len(
        ((state.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalSocieties', {}).get('historicalJournal') or []
    )
    repl = replace_community_practice(
        state, world, community_id=primary['id'], new_allocation_rule='emergency_rota', seed=SEED,
    )
    assert repl['ok'] and repl['historicalJournalCount'] == journal_n
    dep = mark_character_departure(state, character_id=steward['id'], command_id='leave-1')
    assert dep['ok'] and dep['historicalJournalCount'] == journal_n
    assert dep['memories']
    assert inhabitant_memories(state, character_id=steward['id'])
    journal_after = (
        ((state.get('campaignContinuity') or {}).get('populationOverlays') or {})
        .get('causalSocieties', {}).get('historicalJournal') or []
    )
    assert len(journal_after) == journal_n
    assert journal_after[0]['id'] == fired['event']['id']


def test_reader_rights_filter_gm_vs_other():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    primary = doc['communities'][0]
    members = [m for c in doc['communities'] for m in c['members']]
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    state = _state(SEED, 'Lot39-rights', primary['placeId'], members)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Lot39-rights', seed=SEED)
    place = world['places'][0]['id']
    trigger_local_society_event(
        state, world, cause=_verified_cause('ford_scour', 'c1', place),
        seed=SEED, command_id='r1', witness_ids=[steward['id']], present_ids=[steward['id']],
        auto_rumour=False,
    )
    gm = project_society_knowledge_for_reader(state, world, viewer_role='gm', character_id=steward['id'])
    assert gm['authorization'] == 'gm_role'
    assert gm['events'] and gm['events'][0]['cause']['verificationStatus'] == CAUSE_VERIFIED
    other = project_society_knowledge_for_reader(
        state, world, character_id=steward['id'], viewer_actor_id='actor.p1', viewer_role='player',
    )
    assert other['authorization'] == 'denied'
    assert other['memories'] == []
    self_view = project_society_knowledge_for_reader(
        state, world, character_id=steward['id'], viewer_actor_id=steward['id'], viewer_role='self',
    )
    assert self_view['authorization'] == 'self'
    assert self_view['memories']
    frame_gm = society_knowledge_prompt_frame(state, world, viewer_role='gm')
    assert 'EVENT' in frame_gm and 'status=verified' in frame_gm
    frame_npc = society_knowledge_prompt_frame(state, world, character_id=steward['id'], viewer_role='self')
    assert 'I recall' in frame_npc


def test_recipe_event_uneven_knowledge_initiative_save_isolation():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    primary = doc['communities'][0]
    members = [m for c in doc['communities'] for m in c['members']]
    steward = next(m for m in primary['members'] if m['position'] != 'peripheral_member')
    peripheral = next(m for m in primary['members'] if m['position'] == 'peripheral_member')
    place = world['places'][0]['id']

    state_a = _state(SEED, 'Lot39-A', primary['placeId'], members)
    seal_reusable_world(state_a, world)
    ensure_campaign_continuity(state_a, mode='campaign', campaign_name='Lot39-A', seed=SEED)
    fp0 = world_content_fingerprint(world)

    fired = trigger_local_society_event(
        state_a, world,
        cause=_verified_cause('player_damaged_ford_marker', 'act.cross-damage', place),
        seed=SEED,
        command_id='lot39-evt-01',
        occurred_at='1042-03-14T12:00:00Z',
        witness_ids=[steward['id']],
        present_ids=[steward['id']],
        auto_rumour=True,
    )
    assert fired['ok'] and not fired.get('idempotentReplay')
    assert fired['event']['cause']['verificationStatus'] == CAUSE_VERIFIED
    assert fired['event']['witnessIds'] == [steward['id']]
    assert fired['rumourTransmissions']

    again = trigger_local_society_event(
        state_a, world,
        cause=_verified_cause('player_damaged_ford_marker', 'act.cross-damage', place),
        seed=SEED, command_id='lot39-evt-01', present_ids=[steward['id']],
    )
    assert again.get('idempotentReplay') is True

    k_steward = inhabitant_event_knowledge(state_a, character_id=steward['id'])
    k_peri = inhabitant_event_knowledge(state_a, character_id=peripheral['id'])
    assert k_steward['currency'] == CURRENCY_DIRECT and k_steward['knowsCause'] is True
    assert k_peri['currency'] == CURRENCY_RUMOUR and k_peri['knowsCause'] is False
    assert k_peri['knowsEffects'] is True

    a1 = ask_inhabitant_about_event(
        state_a, world, character_id=steward['id'], text=f"Je demande à {steward['name']} l’incident.",
        actor_id='actor.p1', command_id='ask-1',
    )
    a2 = ask_inhabitant_about_event(
        state_a, world, character_id=peripheral['id'], text=f"Je demande à {peripheral['name']} l’événement.",
        actor_id='actor.p1', command_id='ask-2',
    )
    assert a1['outcome'] == 'full_witness'
    assert a2['outcome'] == 'partial_rumour'
    assert a1['npcFrameUsesMemory'] is True

    via_act = apply_player_population_act(
        state_a,
        text=f"Je demande à {steward['name']} ce qu’il sait de l’incident du passage.",
        actor_id='actor.p1', command_id='ask-act-1',
    )
    assert via_act and via_act.get('kind') == 'society_ask_event'

    init_text = (
        'Je propose un tour de garde pour le passage.'
        if primary['organizationRegime'] == REGIME_COLLECTIVE
        else 'Je propose un nouveau contrat de passage.'
    )
    init = record_unplanned_initiative(
        state_a, world, text=init_text, actor_id='actor.p1',
        community_id=primary['id'], command_id='init-1', seed=SEED,
    )
    assert init['ok'] and init['initiative']['scenarioPrescribed'] is False

    via_init = apply_player_population_act(
        state_a, text=init_text, actor_id='actor.p1', command_id='init-act-1',
    )
    assert via_init and via_init.get('kind') == 'society_initiative'

    trace = present_situation_trace(state_a, world)
    assert trace['authorization'] == 'gm_role'
    assert 'EVENT' in (trace.get('gmPromptFrame') or '')
    assert explain_society_chain(world, community_id=primary['id'])['ok'] is True

    blob = json.dumps(state_a)
    resumed = json.loads(blob)
    assert len(inhabitant_memories(resumed, character_id=steward['id'])) >= 1
    assert world_content_fingerprint(reusable_world_document(resumed)) == fp0

    state_b = _state(SEED, 'Lot39-B', primary['placeId'], members)
    seal_reusable_world(state_b, deepcopy(world))
    ensure_campaign_continuity(state_b, mode='campaign', campaign_name='Lot39-B', seed=SEED)
    ov_b = ((state_b.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalSocieties') or {}
    assert not (ov_b.get('historicalJournal') or [])
    assert not (ov_b.get('knowledgeByActor') or {})


def test_no_forced_population_quotas():
    world = build_societies_bench(seed=SEED)
    doc = causal_societies_document(world)
    for c in doc['communities']:
        assert 'targetPopulation' not in c and 'quota' not in c


def test_mechanical_signature_stable():
    a = mechanical_society_signature(build_societies_bench(seed=SEED))
    b = mechanical_society_signature(build_societies_bench(seed=SEED))
    assert a == b and a['structurallyDistinct'] is True
