"""Site routines use accepted places, current clock, contacts and shared accounts."""
from copy import deepcopy
import json
from branch_demo.site_life import site_context, validate_site_life, attach_site_life
from branch_demo.world_campaign_layers import world_content_fingerprint
from branch_demo.inhabited_region import individualize_from_population, apply_player_population_act
from branch_demo.role_context import build_role_context, format_role_context_for_prompt
from test_geographic_depth_75 import prepared

def setup():
    world=prepared()
    life=world['geographicDepth']['siteLife']
    routine=life['routines'][0]
    places={p['id']:p for p in world['places']}
    site=places[routine['placeId']]
    person=next(p for p in world['inhabitedRegion']['inhabitants'] if p['id']==routine['characterId'])
    state={'actors':{'humans':[{'id':'alice','name':'Alice','type':'human',
           'currentLocation':site['name'],'currentLocationId':site['id'],'inventory':[]}],
           'aiPlayers':[],'npcs':[]},'scene':{'location':site['name'],'locationId':site['id']},
           'config':{'language':'fr','gmMode':'ai_gm'},'seed':75,
           'worldPrep':{'reusableWorld':deepcopy(world),'acceptedWorld':deepcopy(world)},
           'worldContinuityRuntime':{'clock':{'minuteOfDay':routine['startMinute']}}}
    return world,state,site,person,routine

def test_preparation_deterministic_no_new_population_or_accounts():
    world,state,site,person,r=setup()
    life=world['geographicDepth']['siteLife']
    assert validate_site_life(world)==[]
    assert len(life['activities'])==len(world['geographicDepth']['sites'])
    assert len({x['characterId'] for x in life['routines']})==len(life['routines'])
    assert attach_site_life(world)==world
    assert world_content_fingerprint(prepared())==world_content_fingerprint(world)
    assert not {p['id'] for p in world['inhabitedRegion']['places']}.intersection(x['placeId'] for x in life['activities'])
    assert not {p['placeId'] for p in world['economicModel']['accounts']}.intersection(x['placeId'] for x in life['activities'])
    bad=deepcopy(world)
    bad['geographicDepth']['siteLife']['routines'].append(deepcopy(r))
    assert validate_site_life(bad) and world_content_fingerprint(bad)!=world_content_fingerprint(world)

def test_routine_window_closure_and_live_position_precedence():
    world,state,site,person,r=setup()
    before=deepcopy(state)
    ctx=site_context(world,state,place_id=site['id'])
    assert person['id'] in {p['characterId'] for p in ctx['scheduledCandidates']}
    assert not ctx['present'] and state==before
    state['worldContinuityRuntime']['clock']['minuteOfDay']=r['endMinute']
    assert person['id'] not in {p['characterId'] for p in site_context(world,state,place_id=site['id'])['scheduledCandidates']}
    state['actors']['npcs']=[{'id':person['id'],'currentLocation':site['name'],'lifeStatus':'active'}]
    assert person['id'] in {p['characterId'] for p in site_context(world,state,place_id=site['id'])['present']}
    state['worldContinuityRuntime']['clock']['minuteOfDay']=r['startMinute']
    state['actors']['npcs'][0]['currentLocation']='Ailleurs'
    ctx=site_context(world,state,place_id=site['id'])
    assert person['id'] not in {p['characterId'] for p in ctx['present']+ctx['scheduledCandidates']}
    state['actors']['npcs']=[]
    from branch_demo.canonical_consequences import apply_canonical_consequence
    apply_canonical_consequence(state,family='location_state',consequence_id=site['id'],
        data={'locationId':site['id'],'accessible':False,'condition':'closed'},summary='Fermé.',visibility='gm')
    assert not site_context(world,state,place_id=site['id'])['scheduledCandidates']

def test_contact_reuses_identity_and_persists_without_expanding_canon():
    world,state,site,person,r=setup()
    fp=world_content_fingerprint(world)
    out=individualize_from_population(world,state,place_id=site['id'],hint=person['name'])
    assert out['outcome']=='found' and out['characterId']==person['id']
    assert not out['individualizedFromAggregate']
    assert state['populationContinuity']['byCharacterId'][person['id']]['placeId']==site['id']
    restored=json.loads(json.dumps(state))
    assert world_content_fingerprint(restored['worldPrep']['reusableWorld'])==fp
    assert individualize_from_population(world,restored,place_id=site['id'],hint=person['name'])['characterId']==person['id']
    restored['worldContinuityRuntime']['clock']['minuteOfDay']=r['endMinute']
    assert individualize_from_population(world,restored,place_id=site['id'],hint=person['name'])['outcome']=='absent'

def test_actual_gm_context_and_seek_use_speaker_site():
    world,state,site,person,r=setup()
    state['scene']={'location':'Ailleurs','locationId':'elsewhere'}
    packet=build_role_context(state,role='gm_presenter',actor=state['actors']['humans'][0],query='chercher quelqu’un')
    assert packet['siteLife']['placeId']==site['id']
    assert 'Site life (GM only)' in format_role_context_for_prompt(packet)
    result=apply_player_population_act(state,text="Je cherche quelqu'un, "+person['name'],
                                      actor_id='alice',command_id='site-77')
    assert result['outcome']=='found' and result['characterId']==person['id']
    assert result['placeId']==site['id']
    npc=next(a for a in state['actors']['npcs'] if a['id']==person['id'])
    assert npc['currentLocation']==site['name']
    assert state['scene']['location']=='Ailleurs'
