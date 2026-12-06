"""Lot 76: nested travel through the actual state mutation/GM prompt path."""
from copy import deepcopy
import json
import pytest
from branch_demo.state_changes import apply_changes, instruction
from branch_demo.local_travel import validate_local_travel, local_travel_context
from branch_demo.world_campaign_layers import world_content_fingerprint
from test_geographic_depth_75 import prepared

def setup():
    world=prepared()
    sites=world['geographicDepth']['sites']
    ordinary=[r for r in sites if r['access']=='ordinary' and r['role']=='meeting']
    assert ordinary, 'The fixture needs an actual ordinary local path'
    site=ordinary[0]
    by_id={p['id']:p for p in world['places']}
    anchor=by_id[site['anchorPlaceId']]
    district=by_id[site['parentPlaceId']]
    dest=by_id[site['placeId']]
    state={'actors':{'humans':[{'id':'alice','name':'Alice','type':'human',
            'currentLocation':anchor['name'],'inventory':[]},
            {'id':'bob','name':'Bob','type':'human','currentLocation':'Loin','inventory':[]}],
            'aiPlayers':[],'npcs':[]},'scene':{'location':'Loin'},
            'config':{'gmMode':'ai_gm','language':'fr'},
            'worldPrep':{'reusableWorld':deepcopy(world),'acceptedWorld':deepcopy(world)}}
    return state,anchor,district,dest

def move(state,dest):
    label=dest['name']
    prose='Alice arrive à '+label+'.'
    return apply_changes(state,[{'op':'move','actorId':'alice','location':label,'evidence':prose}],
        actor_id='alice',action_text='Je me rends à '+label+'.',public_text=prose,outcome='automatic action')

def test_path_commits_real_duration_and_private_position():
    state,anchor,district,dest=setup()
    original=world_content_fingerprint(state['worldPrep']['reusableWorld'])
    route=validate_local_travel(state,anchor['name'],dest['name'])
    assert route['path']==[anchor['id'],district['id'],dest['id']]
    assert route['durationMinutes']==10
    move(state,dest)
    assert state['actors']['humans'][0]['currentLocation']==dest['name']
    assert state['actors']['humans'][1]['currentLocation']=='Loin'
    assert state['worldContinuityRuntime']['clock']['elapsedMinutes']==10
    assert state['scene']['location']==dest['name']
    assert world_content_fingerprint(state['worldPrep']['reusableWorld'])==original
    resumed=json.loads(json.dumps(state))
    move(resumed,anchor)
    assert resumed['worldContinuityRuntime']['clock']['elapsedMinutes']==20
    assert resumed['actors']['humans'][0]['currentLocation']==anchor['name']

def test_blocked_parent_link_prevents_arrival_atomically():
    state,anchor,district,dest=setup()
    from branch_demo.canonical_consequences import apply_canonical_consequence
    link=next(r['linkId'] for r in anchor['routes'] if r['toPlaceId']==district['id'])
    apply_canonical_consequence(state,family='location_state',consequence_id=link,
        data={'locationId':link,'accessible':False,'condition':'closed'},
        summary='Passage fermé.',visibility='gm')
    before=deepcopy(state)
    with pytest.raises(ValueError,match='Passage local indisponible'):
        move(state,dest)
    assert state==before
    ctx=local_travel_context(state,'alice')
    assert not next(r for r in ctx['destinations'] if r['id']==dest['id'])['accessible']
    apply_canonical_consequence(state,family='location_state',consequence_id=link,
        data={'locationId':link,'accessible':True,'condition':'open'},
        summary='Passage rouvert.',visibility='gm')
    move(state,dest)

def test_no_cross_anchor_or_unknown_teleport():
    state,anchor,district,dest=setup()
    other=next(p for p in state['worldPrep']['reusableWorld']['places']
               if p.get('anchorPlaceId') and p['anchorPlaceId']!=anchor['id'])
    # Lot79 composes explicit bridges. The old negative now establishes that
    # no bridge exists rather than demanding isolation even with a valid route.
    for key in ('reusableWorld','acceptedWorld'):
        world=state['worldPrep'][key]
        world.pop('causalGeography',None)
        world.pop('causalGeographyNetwork',None)
        for p in world['places']:
            p['routes']=[r for r in p.get('routes',[]) if r.get('source')=='geographic_depth_v1']
    before=deepcopy(state)
    with pytest.raises(ValueError,match='Passage local indisponible'):
        move(state,other)
    assert state==before
    move(state,dest)
    before=deepcopy(state)
    with pytest.raises(ValueError,match='Trajet local non établi'):
        move(state,{'name':'Destination inventée'})
    assert state==before

def test_actual_mutation_prompt_uses_speaker_not_scene():
    state,anchor,district,dest=setup()
    text=instruction(state,'alice','Je me rends à '+dest['name']+'.')
    assert 'LOCAL TRAVEL AUTHORITY' in text
    assert dest['id'] in text and anchor['id'] in text
    assert not local_travel_context(state,'bob')
    move(state,dest)
    ctx=local_travel_context(state,'alice')
    assert ctx['originId']==dest['id']
    assert next(r for r in ctx['destinations'] if r['id']==anchor['id'])['durationMinutes']==10

def test_proposed_access_is_not_traversable():
    state,anchor,district,dest=setup()
    # Remove the validated edges in this isolated counter-example.
    # Merely naming the site in the hierarchy does not authorize travel.
    for key in ('reusableWorld','acceptedWorld'):
        world=state['worldPrep'][key]
        for p in world['places']:
            p['routes']=[r for r in p.get('routes',[]) if not
                         (r.get('source')=='geographic_depth_v1' and
                          district['id'] in (p['id'],r.get('toPlaceId')))]
    before=deepcopy(state)
    with pytest.raises(ValueError,match='Passage local indisponible'):
        move(state,dest)
    assert state==before
