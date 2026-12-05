"""Offline comparison of launch choices and controlled causal play.

The controlled benches are not historical reconstructions or model playtests.
Only typed mechanical outcomes (not names or descriptive prose) enter receipts.
"""
from copy import deepcopy
import json

import pytest

from branch_demo.launch_game_generation import (
    normalize_launch_intent, generate_world_from_minimal_intent,
)
from branch_demo.world_prep_contract import _world_doc_from_session_content
from branch_demo.world_hooks import (
    build_wf6_bench, collect_accepted_facts, discard_hook, facet_hook_for_fact,
)
from branch_demo.causal_geography import (
    build_causal_geography_network, causal_geography_document,
    apply_causal_constraint_change, attempt_causal_crossing,
    effective_causal_geography,
)
from branch_demo.causal_societies import (
    causal_societies_document, mechanical_society_signature,
    trigger_local_society_event, inhabitant_event_knowledge,
    record_unplanned_initiative, CURRENCY_DIRECT, CAUSE_VERIFIED,
)
from branch_demo.world_campaign_layers import (
    seal_reusable_world, ensure_campaign_continuity,
    reusable_world_document, world_content_fingerprint,
)

SEED = 66001
PROFILES = ('A', 'B', 'C')


def _launch(setting, era, activity):
    intent = normalize_launch_intent({
        'settingGenre': setting, 'era': era, 'gameTypes': [activity],
        'scenarioMode': 'generate', 'generationCostPolicy': {'profile': 'economy'},
        'language': 'fr', 'humanPlayers': 2,
    })
    pack = generate_world_from_minimal_intent(intent, seed=SEED, language='fr')
    state = {'seed': SEED, 'config': {'launchIntent': intent, 'language': 'fr'},
             'content': {'world': {'title': pack.title, 'gameSnapshot': deepcopy(pack.game)}},
             'actors': {'humans': [], 'npcs': [], 'aiPlayers': []}}
    return _world_doc_from_session_content(state, seed=SEED)


def test_same_seed_launch_choices_reach_world_document(record_property):
    rows = []
    for setting, era, magic in (
        ('fantasy', 'medieval', 'medium'),
        ('realistic', 'industrial', 'none'),
        ('hard_science', 'far_future', 'none'),
    ):
        world = _launch(setting, era, 'investigation')
        c = world['constraints']
        assert c['genre'] == setting
        assert c['era'] == era
        assert c['magicLevel'] == magic
        assert c['activityTypes'] == ['investigation']
        rows.append({k: c[k] for k in ('genre', 'era', 'techLevel', 'magicLevel')})
    assert len({(r['era'], r['techLevel'], r['magicLevel']) for r in rows}) == 3
    record_property('launch_constraints', json.dumps(rows, sort_keys=True))


def test_activity_does_not_replace_physical_laws(record_property):
    a = _launch('hard_science', 'far_future', 'investigation')
    b = _launch('hard_science', 'far_future', 'romance')
    keys = ('genre', 'era', 'techLevel', 'magicLevel')
    assert all(a['constraints'][k] == b['constraints'][k] for k in keys)
    assert a['constraints']['activityTypes'] == ['investigation']
    assert b['constraints']['activityTypes'] == ['romance']
    record_property('activity_separation', 'investigation/romance: same physical constraints')


def _bench(profile):
    world = build_wf6_bench(profile=profile, seed=SEED)
    # The two-place kinship bench does not attach a network by default.
    # Run the same production network builder for all three controlled fixtures.
    return build_causal_geography_network(world, seed=SEED, force=True)


def _state(world, campaign):
    place = world['places'][0]['id']
    members = [(c, m) for c in causal_societies_document(world)['communities'] for m in c['members']]
    def actor(id, name, loc):
        return {'id': id, 'name': name, 'currentLocation': loc, 'currentLocationId': loc}
    state = {'seed': SEED, 'config': {'campaignMode': 'campaign', 'campaignName': campaign, 'language': 'fr'},
             'scene': {'locationId': place, 'location': place, 'status': 'active'},
             'actors': {'humans': [actor('p1', 'Pilot 1', place), actor('p2', 'Pilot 2', place)],
                        'npcs': [actor(m['id'], m['name'], m.get('placeId') or c['placeId']) for c, m in members],
                        'aiPlayers': []}}
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, campaign_name=campaign, seed=SEED)
    return state


def _exercise(profile):
    world = _bench(profile)
    a, b = _state(world, 'A'), _state(world, 'B')
    base = reusable_world_document(a)
    fingerprint = world_content_fingerprint(base)
    geo = causal_geography_document(base)
    assert geo['ready']
    mechanism = geo['mechanism']
    constraint = geo['constraints'][0]
    blocked, opened = ('differential', 'equalized') if mechanism == 'pressure_barrier' else ('high', 'low')
    origin, destination = world['places'][0]['id'], world['places'][1]['id']

    def change(value):
        result = apply_causal_constraint_change(base, constraint_key=constraint['key'],
                                                new_value=value, state=a, seed=SEED)
        assert result['ok']
    def cross(text, command):
        return attempt_causal_crossing(a, base, text=text, actor_id='p1', command_id=command, seed=SEED)

    # Same words and sequence across all profiles, not genre-specific action scripts.
    change(blocked)
    refusal = cross('Je ne franchis pas le passage.', 'refusal')
    question = cross('Puis-je franchir le passage ?', 'question')
    assert refusal['outcome'] == question['outcome'] == 'not_crossing_intent'
    closed = cross('Je franchis le passage.', 'closed')
    assert closed['outcome'] == 'blocked'
    assert a['actors']['humans'][0]['currentLocationId'] == origin
    change(opened)
    moved = cross('Je franchis le passage.', 'open')
    assert moved['outcome'] == 'crossed'
    assert a['actors']['humans'][0]['currentLocationId'] == destination
    assert a['actors']['humans'][1]['currentLocationId'] == origin
    replay = cross('Je franchis le passage.', 'open')
    assert replay['idempotentReplay'] is True

    # Connect a social event to the actual recorded crossing, not an invented reference.
    com = causal_societies_document(base)['communities'][0]
    witness = com['members'][0]['id']
    absent = next(m['id'] for m in com['members'] if m['id'] != witness)
    event = trigger_local_society_event(
        a, base, cause={'kind': 'local_crossing_incident', 'ref': 'closed',
                        'evidence': [{'kind': 'campaign_act', 'id': 'closed'}]},
        seed=SEED, command_id='event', witness_ids=[witness, absent],
        present_ids=[witness], auto_rumour=False, event_place_ids=[origin],
    )
    assert event['ok']
    assert event['event']['cause']['verificationStatus'] == CAUSE_VERIFIED
    assert event['event']['witnessIds'] == [witness]
    eid = event['event']['id']
    direct = inhabitant_event_knowledge(a, character_id=witness, event_id=eid)
    unknown = inhabitant_event_knowledge(a, character_id=absent, event_id=eid)
    assert direct['currency'] == CURRENCY_DIRECT
    assert not unknown['knowsEvent']
    initiative = record_unplanned_initiative(a, base, text='Je propose un tour de garde pour le passage.',
                                            actor_id='p1', community_id=com['id'],
                                            command_id='initiative', seed=SEED)
    assert initiative['ok'] and not initiative['initiative']['scenarioPrescribed']

    # A hook is a suggestion, not a compulsory event. Same fact, two activities.
    hooks = world['playHooks']
    hook = hooks['hooks'][0]
    discard = discard_hook(hooks, hook_id=hook['id'])
    assert hook['id'] in discard['discardedHookIds']
    fact = next(f for f in collect_accepted_facts(world) if f['id'] == hook['factId'])
    inv = facet_hook_for_fact(fact, facet='investigation')
    rom = facet_hook_for_fact(fact, facet='romance')
    assert inv['factId'] == rom['factId'] and inv['playerFacing'] != rom['playerFacing']

    restored = json.loads(json.dumps(a))
    assert world_content_fingerprint(reusable_world_document(restored)) == fingerprint
    assert world_content_fingerprint(reusable_world_document(b)) == fingerprint
    assert effective_causal_geography(base, restored)['constraints'][0]['value'] == opened
    assert effective_causal_geography(base, b)['constraints'][0]['value'] == constraint['value']
    assert inhabitant_event_knowledge(restored, character_id=witness, event_id=eid)['currency'] == CURRENCY_DIRECT
    assert not inhabitant_event_knowledge(b, character_id=witness, event_id=eid)['knowsEvent']
    # Export an allowlist of mechanical values only; no names, text or IDs.
    return {
        'mechanism': mechanism,
        'constraint': constraint['key'],
        'blocked': closed['outcome'], 'opened': moved['outcome'],
        'blockReason': closed['consequence']['reason'],
        'regime': com['organizationRegime'],
        'regimes': mechanical_society_signature(base)['regimes'],
        'initiativeMatched': bool(initiative['initiative']['matchedAffordanceId']),
        'initiativeApplied': initiative['initiative']['effectApplied'],
        'witnessScoped': True, 'restorePreserved': True, 'isolated': True,
        'hookOptional': True,
    }


def test_three_blind_profiles_have_mechanical_not_lexical_differences(record_property):
    receipts = [_exercise(p) for p in PROFILES]
    assert len({(r['mechanism'], r['regime']) for r in receipts}) == 3
    assert len({r['blockReason'] for r in receipts}) >= 2
    assert all(r['restorePreserved'] and r['isolated'] for r in receipts)
    record_property('masked_mechanical_receipts', json.dumps(receipts, sort_keys=True))
