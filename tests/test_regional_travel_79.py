"""Lot79: composed paths, real player mutation, causal access and clocks."""
from copy import deepcopy
import json
import pytest
from branch_demo.regional_travel import regional_route, direct_causal_leg, _minutes
from branch_demo.local_travel import validate_local_travel, local_travel_context
from branch_demo.world_campaign_layers import world_content_fingerprint
from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo.causal_geography import (build_causal_geography_for_pair,
    apply_causal_constraint_change,attempt_causal_crossing)
from branch_demo.state_changes import instruction
from test_local_travel_76 import setup,move

def fixture():
    state,a,district,site=setup()
    world=deepcopy(state['worldPrep']['reusableWorld'])
    # Isolate a single controlled bridge in an actual prepared world, not a
    # replacement mock for the route resolver. Old free text routes are absent.
    world.pop('causalGeography',None)
    world.pop('causalGeographyNetwork',None)
    world.pop('playableRegion',None)
    for p in world['places']:
        p['routes']=[r for r in p.get('routes',[]) if r.get('source')=='geographic_depth_v1']
    idx={p['id']:p for p in world['places']}
    other=next(r for r in world['geographicDepth']['sites'] if r['role']=='meeting'
               and r['access']=='ordinary' and r['anchorPlaceId']!=a['id'])
    b=idx[other['anchorPlaceId']]
    target=idx[other['placeId']]
    a=idx[a['id']]; site=idx[site['id']]
    # Deliberately directional: no reverse route is invented.
    a['routes'].append({'toPlaceId':b['id'],'to':b['name'],'linkId':'bridge79',
                        'destinationStatus':'resolved','durationMinutes':35,
                        'accessCondition':'ordinary_passage','source':'author'})
    state['actors']['humans'][0].update(currentLocation=site['name'],currentLocationId=site['id'])
    store(state,world)
    return state,world,a,b,site,target

def store(state,world):
    state['worldPrep']['reusableWorld']=deepcopy(world)
    state['worldPrep']['acceptedWorld']=deepcopy(world)

def test_composed_route_moves_only_speaker_and_advances_once():
    state,world,a,b,site,target=fixture()
    fp=world_content_fingerprint(world)
    route=validate_local_travel(state,site['name'],target['name'])
    assert route['path']==[site['id'],site['parentPlaceId'],a['id'],b['id'],
                           target['parentPlaceId'],target['id']]
    assert route['durationMinutes']==55
    assert [r['kind'] for r in route['legs']]==['local_passage','local_passage',
                                               'accepted_place_route','local_passage','local_passage']
    ctx=local_travel_context(state,'alice')
    assert any(p['id']==b['id'] for p in ctx['regionalDestinations'])
    assert 'regionalDestinations' in instruction(state,'alice','Je me rends à '+target['name'])
    move(state,target)
    assert state['actors']['humans'][0]['currentLocationId']==target['id']
    assert state['actors']['humans'][1]['currentLocation']=='Loin'
    assert state['worldContinuityRuntime']['clock']['elapsedMinutes']==55
    events=[e for e in state['canonicalTimeline']['events'] if e['kind']=='movement']
    assert events[-1]['details']['localRoute']['durationMinutes']==55
    assert world_content_fingerprint(state['worldPrep']['reusableWorld'])==fp
    state=json.loads(json.dumps(state)); before=deepcopy(state)
    with pytest.raises(ValueError,match='Passage local indisponible'):
        move(state,site)
    assert state==before

def test_closure_and_reopening_block_composite_travel_without_partial_mutation():
    state,world,a,b,site,target=fixture()
    apply_canonical_consequence(state,family='location_state',consequence_id='bridge79',
        data={'locationId':'bridge79','accessible':False,'condition':'closed'},
        summary='Fermé.',visibility='gm_only')
    before=deepcopy(state)
    with pytest.raises(ValueError,match='Passage local indisponible'):
        move(state,target)
    assert state==before
    assert regional_route(world,state,site['id'],target['id']) is None
    apply_canonical_consequence(state,family='location_state',consequence_id='bridge79',
        data={'locationId':'bridge79','accessible':True,'condition':'open'},
        summary='Ouvert.',visibility='gm_only')
    move(state,target)
    assert state['worldContinuityRuntime']['clock']['elapsedMinutes']==55

def causal_fixture(existence='existing'):
    state,world,a,b,site,target=fixture()
    a['waterLevel']='high'
    a['hydrology']={'present':True}
    a['crossingInfrastructure']={'existence':existence,'kind':'ford_or_ferry'}
    world=build_causal_geography_for_pair(world,a['id'],b['id'],seed=79,force=True)
    assert world['causalGeography']['ready']
    store(state,world)
    return state,world,a,b,site,target

def test_causal_barrier_supersedes_ordinary_bridge_and_recomputes_duration():
    state,world,a,b,site,target=causal_fixture()
    assert regional_route(world,state,site['id'],target['id']) is None
    assert regional_route(world,state,a['id'],b['id']) is None
    apply_causal_constraint_change(world,constraint_key='waterLevel',new_value='low',state=state,seed=79)
    route=regional_route(world,state,site['id'],target['id'])
    assert route['durationMinutes']==65 # 10+45+10, not the blocked baseline nor ordinary bridge
    assert route['legs'][2]['kind']=='causal_access'
    move(state,target)
    assert state['worldContinuityRuntime']['clock']['elapsedMinutes']==65

def test_proposed_infrastructure_does_not_become_a_bridge():
    state,world,a,b,site,target=causal_fixture('proposed')
    apply_causal_constraint_change(world,constraint_key='waterLevel',new_value='low',state=state,seed=79)
    assert regional_route(world,state,site['id'],target['id']) is None

def test_explicit_causal_crossing_uses_same_direct_leg_and_clock():
    state,world,a,b,site,target=causal_fixture()
    apply_causal_constraint_change(world,constraint_key='waterLevel',new_value='low',state=state,seed=79)
    # From a nested site the explicit crossing verb must not teleport to the far bank.
    result=attempt_causal_crossing(state,world,text='Je franchis le gué.',actor_id='alice',command_id='from-site')
    assert result['outcome']=='blocked'
    assert state['actors']['humans'][0]['currentLocationId']==site['id']
    state['actors']['humans'][0].update(currentLocation=a['name'],currentLocationId=a['id'])
    result=attempt_causal_crossing(state,world,text='Je franchis le gué.',actor_id='alice',command_id='from-anchor')
    assert result['outcome']=='crossed' and result['movement']['durationMinutes']==45
    assert state['actors']['humans'][0]['currentLocationId']==b['id']
    assert state['worldContinuityRuntime']['clock']['elapsedMinutes']==45
    replay=attempt_causal_crossing(state,world,text='Je franchis le gué.',actor_id='alice',command_id='from-anchor')
    assert replay['idempotentReplay'] and state['worldContinuityRuntime']['clock']['elapsedMinutes']==45

def test_duration_admits_only_actual_time():
    assert _minutes({'distance':'2 heures'})==120
    assert _minutes({'distance':'one scheduled crossing (about twenty minutes)'})==20
    assert _minutes({'distance':'2 km'}) is None
    assert _minutes({'distance':'half a watch on foot'}) is None
    assert _minutes({'durationMinutes':True}) is None
    assert _minutes({'durationHours':float('inf')}) is None

def test_crossing_clock_failure_rolls_back_whole_mutation(monkeypatch):
    state,world,a,b,site,target=causal_fixture()
    apply_causal_constraint_change(world,constraint_key='waterLevel',new_value='low',state=state,seed=79)
    state['actors']['humans'][0].update(currentLocation=a['name'],currentLocationId=a['id'])
    before=deepcopy(state)
    from branch_demo import world_continuity
    def fail(*args,**kwargs):
        raise ValueError('clock refused')
    monkeypatch.setattr(world_continuity,'advance_world_time',fail)
    with pytest.raises(ValueError,match='clock refused'):
        attempt_causal_crossing(state,world,text='Je franchis le gué.',actor_id='alice',command_id='atomic')
    assert state==before
