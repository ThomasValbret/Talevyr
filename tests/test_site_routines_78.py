"""Clock-driven site routines, not a separate simulation or mock transport."""
from copy import deepcopy
import json
from branch_demo.world_continuity import (advance_world_time,ensure_world_continuity_runtime,
                                         public_world_continuity_bundle)
from branch_demo.site_life import site_context
from branch_demo.world_campaign_layers import world_content_fingerprint
from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo.inhabited_region import record_population_interaction
from test_site_life_77 import setup

def fixture():
    world,state,site,person,routine=setup()
    home=next(p for p in world['places'] if p['id']==routine['homePlaceId'])
    state['scene']={'location':'Lieu distant','locationId':'distant'}
    state['actors']['humans'][0].update(currentLocation='Lieu distant',currentLocationId='distant')
    state['actors']['npcs']=[{'id':person['id'],'name':person['name'],'type':'npc',
        'currentLocation':home['name'],'currentLocationId':home['id'],'lifeStatus':'active',
        'inventory':[]}]
    runtime=ensure_world_continuity_runtime(state)
    runtime['clock']['elapsedMinutes']=routine['startMinute']-480
    return world,state,site,person,routine,home

def tick(state,minutes):
    return advance_world_time(state,minutes=minutes,reason='test routine')

def npc(state):
    return state['actors']['npcs'][0]

def arrivals(state):
    return [e for e in state['canonicalTimeline']['events'] if e['kind']=='npc_site_routine_arrival']

def status(state):
    return state['worldContinuityRuntime']['npcs'][npc(state)['id']]['siteRoutine']['status']

def test_real_tick_split_duration_save_resume_and_return():
    world,state,site,person,r,home=fixture()
    fp=world_content_fingerprint(world)
    tick(state,5)
    assert npc(state)['currentLocation']==home['name'] and status(state)=='awaiting_travel_time'
    state=json.loads(json.dumps(state))
    event=tick(state,5)
    assert npc(state)['currentLocationId']==site['id']
    assert status(state)=='arrived' and len(arrivals(state))==1
    assert arrivals(state)[0]['visibility']=='gm_only'
    assert arrivals(state)[0]['details']['durationMinutes']==10
    assert any(e['kind']=='npc_site_routine_arrival' for e in event['npcEvents'])
    assert site_context(world,state,place_id=site['id'])['present'][0]['characterId']==person['id']
    tick(state,0)
    assert len(arrivals(state))==1
    tick(state,5)
    assert len(arrivals(state))==1
    now=state['worldContinuityRuntime']['clock']['minuteOfDay']
    tick(state,r['endMinute']-now+10)
    assert npc(state)['currentLocationId']==home['id']
    assert len(arrivals(state))==2
    assert world_content_fingerprint(state['worldPrep']['reusableWorld'])==fp
    assert 'npc_site_routine_arrival' not in json.dumps(public_world_continuity_bundle(state))
    assert state['actors']['humans'][0]['currentLocation']=='Lieu distant'

def test_closure_discards_credit_and_reopening_requires_new_duration():
    world,state,site,person,r,home=fixture()
    link=next(x['linkId'] for x in home['routes'] if x['toPlaceId']==site['parentPlaceId'])
    tick(state,5)
    apply_canonical_consequence(state,family='location_state',consequence_id=link,
        data={'locationId':link,'accessible':False,'condition':'closed'},summary='Fermé.',visibility='gm_only')
    tick(state,10)
    assert status(state)=='blocked_route' and npc(state)['currentLocationId']==home['id']
    apply_canonical_consequence(state,family='location_state',consequence_id=link,
        data={'locationId':link,'accessible':True,'condition':'open'},summary='Ouvert.',visibility='gm_only')
    tick(state,5)
    assert status(state)=='awaiting_travel_time'
    tick(state,5)
    assert npc(state)['currentLocationId']==site['id'] and len(arrivals(state))==1

def test_player_presence_and_commitment_take_priority():
    world,state,site,person,r,home=fixture()
    state['actors']['humans'][0].update(currentLocation=home['name'],currentLocationId=home['id'])
    tick(state,10)
    assert status(state)=='player_or_scene_presence'
    state['actors']['humans'][0].update(currentLocation='Lieu distant',currentLocationId='distant')
    record_population_interaction(state,character_id=person['id'],kind='promise',text='Attendre Alice.',
                                  toward_actor_id='alice',act_key='p78')
    tick(state,10)
    assert status(state)=='outstanding_commitment' and npc(state)['currentLocationId']==home['id']
    state['populationContinuity']['byCharacterId'][person['id']]['promises'][0]['executed']=True
    tick(state,10)
    assert npc(state)['currentLocationId']==site['id']
    assert len(arrivals(state))==1

def test_unknown_or_incapacitated_npc_cannot_move():
    world,state,site,person,r,home=fixture()
    npc(state)['conditions']=['immobilized']
    tick(state,30)
    assert status(state)=='incapacitated' and npc(state)['currentLocationId']==home['id']
    npc(state)['conditions']=[]
    npc(state).pop('currentLocationId')
    npc(state)['currentLocation']=''
    tick(state,30)
    assert status(state)=='position_unestablished'
    assert not arrivals(state)
