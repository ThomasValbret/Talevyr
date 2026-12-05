"""Lot 68 acceptance tests: real production paths, no provider or payment."""
from copy import deepcopy
import json

import pytest

from branch_demo.causal_geography import (
    build_causal_geography_for_pair, apply_causal_constraint_change,
)
from branch_demo.causal_societies import build_causal_societies
from branch_demo.material_economy import (
    attach_economic_model, advance_material_economy, economic_facts, economic_overview,
)
from branch_demo.world_hooks import attach_play_hooks, collect_accepted_facts, discard_hook
from branch_demo.causal_narrative import causal_thread_context, bind_thread_proposals, handoff_for_state, gm_thread_frame
from branch_demo.world_campaign_layers import (
    seal_reusable_world, ensure_campaign_continuity, reusable_world_document,
    effective_world_document, world_content_fingerprint,
)
from branch_demo.world_continuity import advance_world_time
from branch_demo.role_context import build_role_context, format_role_context_for_prompt
from branch_demo.milieu_sketch import fold_foundry_milieu_facts

SEED = 68001


def _account(key, stock, production, *, demand=1, **extra):
    return {'resourceKey': key, 'unit': key + '_crate', 'openingStock': stock,
            'productionPerDay': production, 'consumptionPerResidentDay': demand,
            'reserveDays': 2, **extra}


def _world(*, society=False, demographic=False, conversion=False):
    a = {'id': 'a', 'name': 'Upper Reach', 'kind': 'settlement',
         'physicalEnvironment': 'terrestrial_breathable',
         'hydrology': {'present': True}, 'waterLevel': 'low',
         'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': 'existing'},
         'economyInputs': [_account('grain', 40, 8)]}
    b = {'id': 'b', 'name': 'Lower Reach', 'kind': 'settlement',
         'physicalEnvironment': 'terrestrial_breathable',
         'hydrology': {'present': True}, 'waterLevel': 'low',
         'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': 'existing'},
         'economyInputs': [_account('grain', 0, 0)]}
    if conversion:
        a['economyInputs'] += [_account('meal', 0, 10, demand=0,
                                         inputResourceKey='grain', inputUnitsPerOutput=2, tradable=False)]
    if demographic:
        a['demographyInputs'] = {'birthsPer1000Year': 1000, 'deathsPer1000Year': 0}
    world = {'worldId': 'lot68-world', 'title': 'Two reaches', 'places': [a, b],
             'characters': [], 'institutions': [], 'constraints': {}, 'categories': {},
             'playableRegion': {'ready': True, 'link': {'fromPlaceId': 'a', 'toPlaceId': 'b'}},
             'inhabitedRegion': {'ready': True, 'inhabitants': [], 'aggregate': {},
                 'places': [{'id': 'a', 'populationMagnitude': 365 if demographic else 2,
                             'presencePattern': 'resident', 'writtenCount': 0},
                            {'id': 'b', 'populationMagnitude': 4,
                             'presencePattern': 'resident', 'writtenCount': 0}],
                 'ordinaryPractices': [{'id': 'ordinary-b', 'placeId': 'b',
                    'dependencyKind': 'exchange', 'linkedPlaceId': 'a', 'label': 'Exchange agreement',
                    'authorityRegime': 'informal_community', 'modality': 'Negotiated exchange'}]}}
    world = build_causal_geography_for_pair(world, 'a', 'b', seed=SEED, force=True)
    if society:
        world = build_causal_societies(world, seed=SEED, force=True)
    return attach_play_hooks(attach_economic_model(world, seed=SEED), seed=SEED)


def _state(world, name='A'):
    state = {'seed': SEED, 'config': {'campaignName': name, 'campaignMode': 'campaign', 'language': 'fr'},
             'scene': {'id': 'scene', 'locationId': 'b', 'location': 'Lower Reach', 'status': 'active'},
             'actors': {'humans': [], 'npcs': [], 'aiPlayers': []}}
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, campaign_name=name, seed=SEED)
    return state


def _run(state, world, prev, current):
    return advance_material_economy(state, world, previous_minute=prev*1440, current_minute=current*1440)


def _ledger(state):
    return state['campaignContinuity']['populationOverlays']['materialEconomy']


def _aid(world, place, resource='grain'):
    return next(a['id'] for a in world['economicModel']['accounts']
                if a['placeId'] == place and a['resourceKey'] == resource)


def _assert_conservation(world, ledger):
    # Every per-account day, and the complete mass balance including cargo.
    for day in ledger['days']:
        for row in day['balances'].values():
            assert row['opening'] + row['arrived'] + row['produced'] - row['usedAsInput'] - row['consumed'] - row['dispatched'] == row['closing']
            assert row['closing'] >= 0
            assert row['consumed'] + row['unserved'] == row['demand']
    accounts = {a['id']: a for a in world['economicModel']['accounts']}
    for resource, unit in {(a['resourceKey'], a['unit']) for a in accounts.values()}:
        ids = {aid for aid, a in accounts.items() if (a['resourceKey'], a['unit']) == (resource, unit)}
        total = sum(accounts[aid]['openingStock'] for aid in ids)
        for day in ledger['days']:
            total += sum(day['balances'][aid]['produced'] - day['balances'][aid]['usedAsInput'] - day['balances'][aid]['consumed'] for aid in ids)
        cargo = sum(s['amount'] for s in ledger['shipments'] if s['toAccountId'] in ids)
        assert total == sum(ledger['stocks'][aid] for aid in ids) + cargo


def test_stock_flow_transit_closure_reopening_and_campaign_isolation():
    world = _world()
    state, other = _state(world), _state(world, 'B')
    fp = world_content_fingerprint(reusable_world_document(state))
    a, b = _aid(world, 'a'), _aid(world, 'b')
    assert world['economicModel']['tradeLinks']
    _run(state, world, 0, 1)
    first = deepcopy(_ledger(state))
    assert first['lastBalances'][b]['unserved'] == 4
    assert first['lastBalances'][a]['dispatched'] > 0
    assert first['stocks'][b] == 0
    assert first['shipments']
    assert _run(state, world, 0, 1) == []
    assert _ledger(state) == first
    apply_causal_constraint_change(world, constraint_key='waterLevel', new_value='high', state=state, seed=SEED)
    state = json.loads(json.dumps(state))
    _run(state, world, 1, 2)
    closed = _ledger(state)
    assert closed['shipments'] == first['shipments']
    assert closed['lastBalances'][b]['arrived'] == 0
    assert closed['lastBalances'][a]['dispatched'] == 0
    trade = next(f for f in economic_facts(world, state) if f['kind'] == 'economic_trade')
    assert not trade['values']['dispatchAllowed']
    assert trade['values']['pendingCargo'] > 0
    apply_causal_constraint_change(world, constraint_key='waterLevel', new_value='low', state=state, seed=SEED)
    _run(state, world, 2, 4)
    assert any(e['eventKind'] == 'shipment_arrived' for e in _ledger(state)['events'])
    _assert_conservation(world, _ledger(state))
    assert 'materialEconomy' not in other['campaignContinuity']['populationOverlays']
    assert world_content_fingerprint(reusable_world_document(state)) == fp
    assert world_content_fingerprint(reusable_world_document(other)) == fp


def test_inputs_are_consumed_once_and_missing_input_cannot_create_output():
    world = _world(conversion=True)
    state = _state(world)
    _run(state, world, 0, 3)
    _assert_conservation(world, _ledger(state))
    grain, meal = _aid(world, 'a'), _aid(world, 'a', 'meal')
    for day in _ledger(state)['days']:
        assert day['balances'][grain]['usedAsInput'] == 2 * day['balances'][meal]['produced']
    raw = deepcopy(world)
    raw.pop('economicModel')
    raw['places'][0]['economyInputs'].append(_account('metal', 0, 7, demand=0,
                                                   inputResourceKey='ore', inputUnitsPerOutput=1))
    invalid = attach_economic_model(raw, seed=SEED)
    assert any(i['reason'] == 'missing_input_account' for i in invalid['economicModel']['issues'])
    state = _state(invalid)
    _run(state, invalid, 0, 1)
    assert _ledger(state)['lastBalances'][_aid(invalid, 'a', 'metal')]['produced'] == 0


def test_clock_is_partition_invariant_and_demography_updates_existing_read_model():
    world = _world(demographic=True)
    a, b = _state(world), _state(world, 'B')
    # Production world clock, not a bespoke test-only simulation entry point.
    advance_world_time(a, minutes=1440, reason='one day')
    advance_world_time(b, minutes=720, reason='half day')
    assert 'materialEconomy' not in b['campaignContinuity']['populationOverlays']
    advance_world_time(b, minutes=720, reason='half day')
    assert _ledger(a) == _ledger(b)
    assert _ledger(a)['lastDay'] == 1
    effective = effective_world_document(a)
    row = next(p for p in effective['inhabitedRegion']['places'] if p['id'] == 'a')
    assert row['populationMagnitude'] == 366
    assert next(p for p in reusable_world_document(a)['inhabitedRegion']['places'] if p['id'] == 'a')['populationMagnitude'] == 365
    assert any(e['eventKind'] == 'demographic_change' for e in _ledger(a)['events'])


def test_institutional_change_has_real_dispatch_gate_but_not_teleportation():
    world = _world(society=True)
    state = _state(world)
    link = world['economicModel']['tradeLinks'][0]
    assert link['routePracticeIds']
    pid = link['routePracticeIds'][0]
    overlay = state['campaignContinuity']['populationOverlays'].setdefault('causalSocieties', {})
    overlay['practiceShifts'] = [{'id': 'accepted-shift', 'practiceId': pid, 'kind': 'initiative_effect',
                                  'after': {'status': 'renegotiation_required'}}]
    _run(state, world, 0, 1)
    assert not _ledger(state)['shipments']
    assert next(f for f in economic_facts(world, state) if f['kind'] == 'economic_trade')['values']['reason'] == 'allocation_accord_pending'
    # The same accepted practice can be reopened, without rewriting the river.
    overlay = state['campaignContinuity']['populationOverlays']['causalSocieties']
    overlay['practiceShifts'].append({'id': 'accepted-reopening', 'practiceId': pid, 'kind': 'initiative_effect',
                                      'after': {'status': 'active'}})
    _run(state, world, 1, 2)
    assert _ledger(state)['shipments']
    _assert_conservation(world, _ledger(state))


def test_diverse_current_hooks_reference_ledger_and_survive_provider_handoff():
    world = _world()
    state = _state(world)
    _run(state, world, 0, 1)
    facts = {f['id']: f for f in collect_accepted_facts(world, state)}
    threads = causal_thread_context(world, state, place_ids=['b'], query='grain', limit=7)
    assert {'economic_balance', 'economic_trade', 'economic_governance', 'economic_population', 'economic_history'} <= {t['anchorKind'] for t in threads}
    for t in threads:
        assert t['anchorFactId'] in facts and t['optional']
        ids = {r['id'] for r in t['facts']}
        assert all(e['from'] in ids and e['to'] in ids for e in t['causalEdges'])
    chosen = next(t for t in threads if t['anchorKind'] == 'economic_history')
    plan = {'raw': {'causalThreadIds': [chosen['id']], 'threadApplications': [
        {'threadId': chosen['id'], 'factIds': [chosen['anchorFactId']], 'situationUse': 'Offer a delivery negotiation'}]}}
    assert bind_thread_proposals(plan, threads)['applicationStatus'] == 'referenced'
    bad = {'causalThreadIds': [chosen['id']], 'threadApplications': [
        {'threadId': chosen['id'], 'factIds': ['imaginary-stock']}]}
    assert bind_thread_proposals(bad, threads)['status'] == 'invalid_reference'
    state['preparedScenario'] = {'providerScenarioPlan': plan}
    # Repeated events may supersede the latest history projection; pinning an
    # already selected record must still resolve after serialization.
    _run(state, world, 1, 4)
    state = json.loads(json.dumps(state))
    handoff = handoff_for_state(state, local=True)
    assert chosen['id'] in {t['id'] for t in handoff['threads']}
    assert handoff['economicOverview']['facts']
    frame = gm_thread_frame(state, 'grain')
    assert 'Economic fact:' in frame and 'grain_crate' in frame
    gm = format_role_context_for_prompt(build_role_context(state, role='gm_presenter', query='grain'))
    npc = format_role_context_for_prompt(build_role_context(state, role='npc_director',
                           actor={'id': 'unrelated', 'name': 'Unaffiliated'}, query='grain'))
    assert 'Economic fact:' in gm
    assert 'Economic fact:' not in npc
    hooks = world['playHooks']
    victim = next(h for h in hooks['hooks'] if h.get('factKind') == 'economic_balance')
    edited = deepcopy(world)
    edited['playHooks'] = discard_hook(hooks, hook_id=victim['id'])
    assert victim['factId'] in {f['id'] for f in collect_accepted_facts(edited, state)}
    assert victim['id'] not in {t['id'] for t in causal_thread_context(edited, state, only_hook_ids={victim['id']})}


def test_generation_is_deterministic_inputs_preserve_author_zero_and_units_do_not_mix():
    raw = {'worldId': 'defaults', 'places': [
        {'id': 'a', 'physicalEnvironment': 'terrestrial_breathable'},
        {'id': 'b', 'physicalEnvironment': 'orbital_habitat'},
        {'id': 'c', 'economyInputs': []}],
        'inhabitedRegion': {'places': [{'id': p, 'populationMagnitude': 10, 'presencePattern': 'resident'} for p in ('a', 'b', 'c')]}}
    untouched = deepcopy(raw)
    world = attach_economic_model(raw, seed=SEED)
    assert raw == untouched and world == attach_economic_model(raw, seed=SEED)
    assert {a['resourceKey'] for a in world['economicModel']['accounts'] if a['placeId'] == 'b'} == {'provisions', 'life_support_supplies'}
    assert not any(a['placeId'] == 'c' for a in world['economicModel']['accounts'])
    folded = fold_foundry_milieu_facts({'places': [{'id': 'a', 'name': 'A', 'economyInputs': []}]},
        {'geography': [{'id': 'a', 'name': 'A', 'economyInputs': [_account('water', 9, 9)]}]})
    assert folded['places'][0]['economyInputs'] == []
    raw = _world()
    raw.pop('economicModel')
    raw['places'][1]['economyInputs'][0]['unit'] = 'grain_sack'
    mismatch = attach_economic_model(raw, seed=SEED)
    assert mismatch['economicModel']['tradeLinks'] == []


def test_ordinary_existing_routes_work_without_barrier_and_never_invent_reverse():
    world = _world()
    world.pop('economicModel')
    world.pop('causalGeography')
    world.pop('causalGeographyNetwork', None)
    world['places'][0]['routes'] = [{'toPlaceId': 'b', 'destinationStatus': 'resolved',
                                    'id': 'road-a-b', 'travelMinutes': 3000}]
    world['places'][1]['routes'] = []
    ordinary = attach_economic_model(world, seed=SEED)
    assert len(ordinary['economicModel']['tradeLinks']) == 1
    link = ordinary['economicModel']['tradeLinks'][0]
    assert link['routeKind'] == 'accepted_place_route'
    assert link['transitDays'] == 3 and not link['reciprocal']
    state = _state(ordinary)
    _run(state, ordinary, 0, 3)
    assert _ledger(state)['lastBalances'][_aid(ordinary, 'b')]['arrived'] == 0
    _run(state, ordinary, 3, 4)
    assert _ledger(state)['lastBalances'][_aid(ordinary, 'b')]['arrived'] > 0
    _assert_conservation(ordinary, _ledger(state))
    # A proposed route is not trade; a duplicate generic link cannot bypass
    # a causal barrier. Neither is silently interpreted as new infrastructure.
    raw = deepcopy(world)
    raw['places'][0]['routes'][0]['status'] = 'proposed'
    assert attach_economic_model(raw, seed=SEED)['economicModel']['tradeLinks'] == []
    raw = _world()
    raw.pop('economicModel')
    raw['places'][0]['routes'] = [{'toPlaceId': 'b', 'destinationStatus': 'resolved'}]
    assert len(attach_economic_model(raw, seed=SEED)['economicModel']['tradeLinks']) == 1


def test_real_preparation_request_builders_share_typed_fact_references():
    from branch_demo import engine
    from branch_demo.causal_narrative import thread_connections
    world = _world()
    state = _state(world)
    _run(state, world, 0, 1)
    state['content'] = {}
    state['config']['scenarioMode'] = 'library'
    state['preparedScenario'] = {}
    state['campaignFrame'] = {'sceneLocationId': 'b', 'locations': [{'id': 'b', 'name': 'Lower Reach', 'aliases': []}]}
    _, raw = engine._scenario_provider_prompt_bundle(state)
    request = json.loads(raw)
    assert request['economicOverview']['facts']
    assert request['threadConnections']
    threads = request['causalThreads']
    chosen = next(t for t in threads if t['anchorKind'] == 'economic_balance')
    plan = {'raw': {'causalThreadIds': [chosen['id']], 'threadApplications': [
        {'threadId': chosen['id'], 'factIds': [chosen['anchorFactId']], 'situationUse': 'A shared practical task'}]}}
    assert bind_thread_proposals(plan, threads)['status'] == 'linked'
    state['preparedScenario']['providerScenarioPlan'] = plan
    for builder in (engine._npc_cast_provider_prompt_bundle, engine._opening_frame_provider_prompt_bundle):
        _, raw = builder(state)
        handoff = json.loads(raw)['causalHandoff']
        assert handoff['selection']['selectedIds'] == [chosen['id']]
        assert chosen['id'] in {t['id'] for t in handoff['threads']}
        assert handoff['economicOverview']['facts']
    by_id = {t['id']: {f['id'] for f in t['facts']} for t in threads}
    for c in thread_connections(threads):
        left, right = c['threadIds']
        assert set(c['sharedFactIds']) <= by_id[left] & by_id[right]
        if c['kind'] == 'same_place_context_only':
            assert not c['sharedFactIds']
    assert bind_thread_proposals({'causalThreadIds': [chosen['id'], 3]}, threads)['status'] == 'invalid_reference'
    assert bind_thread_proposals({'causalThreadIds': [chosen['id']], 'threadApplications': []}, threads)['status'] == 'invalid_reference'
