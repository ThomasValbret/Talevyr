"""A narrated pause at a real waypoint, within the existing movement contract.

No itinerary is an instruction to move automatically later. The prefix is
computed from the currently admissible path, not supplied by the narrator.
"""
from copy import deepcopy
from branch_demo.regional_travel import regional_route
from branch_demo.local_travel import _index, _resolve
from branch_demo.table_intents import normalized

VERSION='journey_waypoint_v1'

def _explicit_name(places,value):
    raw=str(value or '').strip()
    if not raw:
        return ''
    pid=_resolve(places,raw)
    if pid and normalized(places[pid]['name'])==normalized(raw):
        return pid
    return ''

def validate_waypoint(state, *, origin, waypoint, final, action_text, public_text):
    from branch_demo.world_prep_contract import accepted_world_document
    from branch_demo.state_changes import _destination_supported_by_declaration
    world=accepted_world_document(state) or {}
    if not world.get('geographicDepth'):
        raise ValueError('Étape de voyage sans géographie acceptée.')
    places,_=_index(world)
    src=_resolve(places,origin)
    dst=_explicit_name(places,final)
    stop=_explicit_name(places,waypoint)
    if not src or not dst or not stop or len({src,stop,dst})!=3:
        raise ValueError('Étape de voyage : origine, étape et destination canonique distinctes requises.')
    # The final destination must be explicitly named by the player. A model
    # cannot use a travel annotation to introduce a different intended goal.
    if normalized(places[dst]['name']) not in normalized(action_text):
        raise ValueError('Destination finale du voyage non déclarée par le joueur.')
    route=regional_route(world,state,src,dst)
    if not route or stop not in route['path'][1:-1]:
        raise ValueError('Étape de voyage hors de l’itinéraire praticable.')
    # A pause is not a final arrival. The caller checks this against the
    # same arrival-evidence contract.
    # Exact arrival/actor evidence is checked by the existing caller.
    if not _destination_supported_by_declaration(waypoint,waypoint,public_text):
        raise ValueError('Étape de voyage non décrite.')
    index=route['path'].index(stop)
    legs=deepcopy(route['legs'][:index])
    remaining=deepcopy(route['legs'][index:])
    return {'version':VERSION,'path':route['path'][:index+1],
            'linkIds':[l['linkId'] for l in legs],
            'legs':legs,'durationMinutes':sum(l['durationMinutes'] for l in legs),
            'destinationId':stop,'destinationName':places[stop]['name'],
            'journey':{'status':'paused_at_waypoint','intendedDestinationId':dst,
                       'intendedDestinationName':places[dst]['name'],
                       'remainingPathAtDeparture':route['path'][index:],
                       'remainingMinutesEstimate':sum(l['durationMinutes'] for l in remaining),
                       'requiresNewPlayerAction':True,
                       'remainingPathIsNotAuthorization':True}}

def waypoint_context(world,route):
    places,_=_index(world)
    names=[{'id':pid,'name':places[pid]['name']} for pid in route['path'][1:-1]]
    return names
