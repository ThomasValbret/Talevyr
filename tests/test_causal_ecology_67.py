"""Offline regression: ecology -> causal hooks -> cross-call handoff."""
from copy import deepcopy
import json

from branch_demo.local_ecology import attach_local_ecology, attach_ecological_links
from branch_demo.causal_narrative import causal_thread_context, bind_thread_proposals, handoff_for_state
from branch_demo.world_hooks import attach_play_hooks, collect_accepted_facts
from branch_demo.causal_societies import build_wf4_bench
from branch_demo.causal_geography import apply_causal_constraint_change, causal_geography_document
from branch_demo.world_campaign_layers import seal_reusable_world, ensure_campaign_continuity, world_content_fingerprint

SEED = 67001


def _world():
    world = build_wf4_bench(profile='A', seed=SEED)
    for i, p in enumerate(world['places']):
        p.update({'terrain': 'mountains' if i else 'plain',
                  'climate': 'arid', 'elevationM': 1200 if i else 100,
                  'annualPrecipitationMm': 140, 'meanTemperatureC': 16})
    return attach_play_hooks(attach_ecological_links(attach_local_ecology(world, seed=SEED)), seed=SEED)


def test_ecology_derivation_is_bounded_and_stable():
    raw = {'worldId': 'w', 'places': [
        {'id': 'a', 'physicalEnvironment': 'terrestrial_breathable', 'terrain': 'plain', 'climate': 'arid'},
        {'id': 'b', 'physicalEnvironment': 'orbital_habitat', 'climate': 'arid'},
        {'id': 'c', 'physicalEnvironment': 'terrestrial_breathable', 'terrain': 'hills', 'elevationM': 0}]}
    original = deepcopy(raw)
    world = attach_local_ecology(raw, seed=SEED)
    assert raw == original
    assert world == attach_local_ecology(raw, seed=SEED)
    facts = world['localEcology']['facts']
    assert all('b' not in row['placeIds'] for row in facts)
    a = next(r for r in facts if r['kind'] == 'local_physical_conditions' and r['placeIds'] == ['a'])
    assert a['values']['annualPrecipitationMm'] <= 250
    c = next(r for r in facts if r['placeIds'] == ['c'])
    assert c['values']['elevationM'] == 0
    assert 'hydrology' not in world['places'][0]
    assert any(r.get('status') == 'need_not_supply' for r in facts)
    altered = deepcopy(raw)
    altered['places'][0]['climate'] = 'tropical'
    assert world_content_fingerprint(world) != world_content_fingerprint(attach_local_ecology(altered, seed=SEED))


def test_threads_reference_real_dependencies_and_current_access():
    world = _world()
    facts = {f['id'] for f in collect_accepted_facts(world)}
    assert any(h['factKind'] == 'water_management_need' for h in world['playHooks']['hooks'])
    assert world['localEcology']['routeFactors']
    state = {'seed': SEED, 'config': {'campaignName': 'A'}, 'actors': {'humans': [], 'npcs': []}}
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, campaign_name='A', seed=SEED)
    before = causal_thread_context(world, state, limit=6)
    assert before
    for thread in before:
        assert thread['anchorFactId'] in facts and thread['optional']
        ids = {r['id'] for r in thread['facts']}
        connected = {thread['anchorFactId']}
        for edge in thread['causalEdges']:
            assert edge['from'] in ids and edge['to'] in ids
        for _ in ids:
            for edge in thread['causalEdges']:
                if edge['from'] in connected or edge['to'] in connected:
                    connected.update((edge['from'], edge['to']))
        assert connected == ids
    assert any(r['facts'][0]['kind'] == 'route_relief_cost' for r in before)
    chosen = next(t for t in before if any(r['kind'] == 'accessRules' for r in t['facts']))
    geo = causal_geography_document(world)
    constraint = geo['constraints'][0]
    apply_causal_constraint_change(world, constraint_key=constraint['key'], new_value='high', state=state, seed=SEED)
    plan = {'raw': {'causalThreadIds': [chosen['id']]}}
    assert bind_thread_proposals(plan, before)['status'] == 'linked'
    state['preparedScenario'] = {'providerScenarioPlan': plan}
    state = json.loads(json.dumps(state))
    handoff = handoff_for_state(state, local=True)
    after = next(t for t in handoff['threads'] if t['id'] == chosen['id'])
    assert any(r['kind'] == 'accessRules' and r['state']['practicable'] is False for r in after['facts'])
    assert world_content_fingerprint(state['worldPrep']['reusableWorld']) == world_content_fingerprint(world)
    assert not handoff['selection']['outcomesCommitted']
    assert bind_thread_proposals({'causalThreadIds': ['invented']}, before)['status'] == 'invalid_reference'
    assert bind_thread_proposals({}, before)['status'] == 'unlinked'
