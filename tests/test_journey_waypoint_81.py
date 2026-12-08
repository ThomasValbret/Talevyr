"""Lot81: validated travel pauses, durable state, subsequent actions and privacy."""
from copy import deepcopy
import json
import pytest
from branch_demo.state_changes import apply_changes,split_changes,instruction
from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo.world_campaign_layers import world_content_fingerprint
from branch_demo.world_continuity import advance_world_time,public_world_continuity_bundle
from test_regional_travel_79 import fixture
from test_local_travel_76 import move

def pause(state,stop,target,*,declaration=None,prose=None,actor='alice'):
    text=declaration or 'Je me rends à '+target['name']+'.'
    public=prose or 'Alice arrive à '+stop['name']+'. Elle marque une pause.'
    evidence=public.split('. ')[0]+'.'
    raw=public+'<state_changes>'+json.dumps([{'op':'move','actorId':actor,
         'location':stop['name'],'journeyDestination':target['name'],'evidence':evidence}],
         ensure_ascii=False)+'</state_changes>'
    spoken,rows=split_changes(raw)
    return apply_changes(state,rows,actor_id='alice',action_text=text,public_text=spoken,
                         outcome='automatic action')

def clock(state):
    return state['worldContinuityRuntime']['clock']['elapsedMinutes']

def movement(state):
    return [e for e in state['canonicalTimeline']['events'] if e['kind']=='movement']

def test_waypoint_pause_save_closure_and_resume():
    state,world,a,b,site,target=fixture()
    fp=world_content_fingerprint(world)
    prompt=instruction(state,'alice','Je me rends à '+target['name']+'.')
    assert 'journeyDestination' in prompt and 'waypoints' in prompt
    pause(state,a,target)
    assert state['actors']['humans'][0]['currentLocationId']==a['id']
    assert state['actors']['humans'][1]['currentLocation']=='Loin'
    assert clock(state)==10
    receipt=movement(state)[-1]['details']['localRoute']
    assert receipt['journey']['status']=='paused_at_waypoint'
    assert receipt['journey']['remainingMinutesEstimate']==45
    assert receipt['journey']['intendedDestinationId']==target['id']
    assert movement(state)[-1]['visibility']=='actors'
    assert movement(state)[-1]['actorId']=='alice'
    state=json.loads(json.dumps(state))
    # Time can progress at the stop without a second movement.
    advance_world_time(state,minutes=7,reason='attente au relais')
    assert clock(state)==17 and len(movement(state))==1
    assert state['actors']['humans'][0]['currentLocationId']==a['id']
    apply_canonical_consequence(state,family='location_state',consequence_id='bridge79',
        data={'locationId':'bridge79','accessible':False,'condition':'closed'},
        summary='Fermé.',visibility='gm_only')
    before=deepcopy(state)
    with pytest.raises(ValueError,match='Passage local indisponible'):
        move(state,target)
    assert state==before
    apply_canonical_consequence(state,family='location_state',consequence_id='bridge79',
        data={'locationId':'bridge79','accessible':True,'condition':'open'},
        summary='Ouvert.',visibility='gm_only')
    move(state,target)
    assert clock(state)==62 and len(movement(state))==2
    assert state['actors']['humans'][0]['currentLocationId']==target['id']
    assert world_content_fingerprint(state['worldPrep']['reusableWorld'])==fp

def test_waypoint_rejects_unrelated_or_undeclared_goals_and_false_arrivals():
    state,world,a,b,site,target=fixture()
    other=next(p for p in world['places'] if p.get('anchorPlaceId')==a['id']
               and p['id'] not in {site['id'],site['parentPlaceId']})
    for stop,dst,kwargs in [
        (other,target,{}),
        (a,target,{'declaration':'Je me rends à '+b['name']+'.'}),
        (a,target,{'prose':'Alice se dirige vers '+a['name']+'.'}),
        (a,target,{'prose':'Alice arrive à '+a['name']+'. Alice arrive à '+target['name']+'.'}),
        (a,target,{'declaration':'Je ne me rends pas à '+target['name']+'.'}),
        (target,target,{})]:
        before=deepcopy(state)
        with pytest.raises(ValueError):
            pause(state,stop,dst,**kwargs)
        assert state==before

def test_no_automatic_resume_and_player_may_change_goal():
    state,world,a,b,site,target=fixture()
    pause(state,a,target)
    move(state,site)
    assert clock(state)==20
    assert state['actors']['humans'][0]['currentLocationId']==site['id']
    assert len(movement(state))==2

def test_clock_rejection_rolls_back_pause(monkeypatch):
    state,world,a,b,site,target=fixture()
    before=deepcopy(state)
    from branch_demo import world_continuity
    def fail(*args,**kwargs):
        raise ValueError('clock refused')
    monkeypatch.setattr(world_continuity,'advance_world_time',fail)
    with pytest.raises(ValueError,match='clock refused'):
        pause(state,a,target)
    assert state==before

def test_real_prepared_network_route_and_mutation():
    from test_geographic_depth_75 import prepared
    from branch_demo.regional_travel import regional_route
    world=prepared()
    assert world['regionalNetwork']['routes']
    places={p['id']:p for p in world['places']}
    for r in world['regionalNetwork']['routes']:
        a,b=r['fromPlaceId'],r['toPlaceId']
        starts=[s for s in world['geographicDepth']['sites'] if s['anchorPlaceId']==a and s['access']=='ordinary']
        ends=[s for s in world['geographicDepth']['sites'] if s['anchorPlaceId']==b and s['access']=='ordinary']
        if not starts or not ends:
            continue
        site=places[starts[0]['placeId']]; target=places[ends[0]['placeId']]
        route=regional_route(world,{},site['id'],target['id'])
        if route and a in route['path'][1:-1]:
            break
    else:
        pytest.fail('prepared terrestrial network has no usable composed site route')
    state={'actors':{'humans':[{'id':'alice','name':'Alice','type':'human',
           'currentLocation':site['name'],'currentLocationId':site['id'],'inventory':[]},
           {'id':'bob','name':'Bob','type':'human','currentLocation':'Loin','inventory':[]}],
           'aiPlayers':[],'npcs':[]},'scene':{'location':site['name'],'locationId':site['id']},
           'config':{'language':'fr','gmMode':'ai_gm'},'seed':75,
           'worldPrep':{'reusableWorld':deepcopy(world),'acceptedWorld':deepcopy(world)}}
    pause(state,places[a],target)
    elapsed=clock(state)
    move(state,target)
    assert state['actors']['humans'][0]['currentLocationId']==target['id']
    assert clock(state)==route['durationMinutes'] and elapsed<clock(state)
    assert world_content_fingerprint(state['worldPrep']['reusableWorld'])==world_content_fingerprint(world)
