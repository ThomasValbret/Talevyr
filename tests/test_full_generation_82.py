"""Generation choice and new geography handoffs, including bounded context selection."""
from copy import deepcopy
import json
import pytest
from branch_demo.world_studio import generate_world_frame,world_options
from branch_demo.world_prep_contract import build_world_document_from_frame,attach_playable_region_to_world
from branch_demo.geographic_depth import context_for_depth
from branch_demo.regional_travel import regional_destinations
from branch_demo.local_travel import local_travel_context
from test_geographic_depth_75 import prepared
from test_regional_travel_79 import fixture

def test_explicit_milieu_survives_preview_and_real_preparation():
    assert 'terrestrial' in world_options()['options']['physicalEnvironment']
    generated=generate_world_frame({'seed':75,'genre':'realistic','era':'contemporary',
                                   'physicalEnvironment':'terrestrial','complexityLevel':'medium'})
    assert generated['record']['game']['milieuFacts']['physicalEnvironment']=='terrestrial'
    doc=build_world_document_from_frame(generated,extent='medium',seed=75)
    assert doc['milieuFacts']['fieldProvenance']['physicalEnvironment']['tier']=='author'
    world=attach_playable_region_to_world(doc,seed=75)
    assert world['regionalNetwork']['routes']
    life=world['geographicDepth']['siteLife']
    assert life['routines'] and len(life['activities'])==len(world['geographicDepth']['sites'])
    with pytest.raises(ValueError):
        generate_world_frame({'physicalEnvironment':'unrecognized'})
    assert 'milieuFacts' not in generate_world_frame({'seed':75,'genre':'realistic'})['record']['game']

def test_accepted_geography_activity_and_route_projection():
    world=prepared()
    before=deepcopy(world)
    geo=context_for_depth(world,limit=3)
    assert len(geo['locations'])==3
    assert all(p['activity']['isPresenceProof'] is False for p in geo['locations'])
    assert geo['storedActivityCount']==len(world['geographicDepth']['siteLife']['activities'])
    assert geo['storedRoutineCount']==len(world['geographicDepth']['siteLife']['routines'])
    assert geo['regionalNetwork']['storedRouteCount']==len(world['regionalNetwork']['routes'])
    assert geo['regionalNetwork']['routes'] and world==before
    assert all(r['id'] in {p['id'] for p in world['regionalNetwork']['routes']} for r in geo['regionalNetwork']['routes'])

def test_requested_destination_not_crowded_out_and_local_waypoints_named():
    state,world,a,b,site,target=fixture()
    query='Je me rends à '+target['name']+'.'
    selected=regional_destinations(world,state,site['id'],limit=1,query=query)
    assert selected[0]['id']==target['id']
    assert selected[0]['waypoints'][-1]['id']==target['parentPlaceId']
    local=local_travel_context(state,'alice',limit=1,query='Je me rends à '+a['name']+'.')
    assert local['destinations'][0]['id']==a['id']
    assert local['destinations'][0]['waypoints'][0]['id']==site['parentPlaceId']


def test_procedural_opening_establishes_private_positions_once():
    from branch_demo.opening_presence import establish_procedural_opening
    world=prepared()
    place=next(p for p in world['places'] if p['id']==world['geographicDepth']['sites'][0]['anchorPlaceId'])
    state={'config':{'gmMode':'human_gm'},'lobby':{'phase':'ready_check'},
           'scene':{'location':place['name']},
           'actors':{'humans':[{'id':'a'},{'id':'b','currentLocation':'Other place'}],'aiPlayers':[],'npcs':[]},
           'worldPrep':{'reusableWorld':deepcopy(world),'acceptedWorld':deepcopy(world)}}
    assert establish_procedural_opening(state)
    assert state['actors']['humans'][0]['currentLocationId']==place['id']
    assert state['actors']['humans'][1]['currentLocation']=='Other place'
    events=state['canonicalTimeline']['events']
    assert len([e for e in events if e['kind']=='opening_presence_established'])==1
    assert not establish_procedural_opening(state)
    state['lobby']['phase']='in_play'
    state['actors']['humans'].append({'id':'late'})
    assert not establish_procedural_opening(state)
    assert 'currentLocation' not in state['actors']['humans'][-1]
