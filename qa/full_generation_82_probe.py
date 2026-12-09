"""Offline travel probe from the exact state generated and launched in Chromium.

Only the provider answer is scripted. The native role validator, parser, route
resolver, mutation and clock are real. No mutation of the running browser game.
The original actor position is retained; no fixture route/actor is injected.
"""
from copy import deepcopy
import json
from unittest.mock import patch

def qualify(saved):
    from branch_demo import engine
    from branch_demo.state_changes import instruction, apply_changes
    from branch_demo.world_campaign_layers import world_content_fingerprint
    from branch_demo.world_prep_contract import accepted_world_document
    from branch_demo.local_travel import _index, _resolve, local_travel_context
    from branch_demo.regional_travel import regional_route
    from branch_demo.canonical_consequences import apply_canonical_consequence
    from branch_demo.role_context import build_role_context, format_role_context_for_prompt
    from branch_demo.site_life import site_context
    state=deepcopy(saved)
    world=accepted_world_document(state)
    fp=world_content_fingerprint(state['worldPrep']['reusableWorld'])
    places,sites=_index(world)
    actor=state['actors']['humans'][0]
    aid=actor['id']
    origin=_resolve(places,actor.get('currentLocation'))
    assert origin, 'Opening position must resolve to a generated canonical location'
    other_positions={p['id']:p.get('currentLocation') for p in state['actors']['humans'] if p['id']!=aid}
    # Select an actual route from the actual launch position. Prefer a regional
    # endpoint and a genuine intermediate waypoint, never add a bridge.
    choices=[]
    for pid,s in sites.items():
        if s['access']!='ordinary':
            continue
        route=regional_route(world,state,origin,pid)
        if route and len(route['path'])>2:
            choices.append((not any(x['kind']!='local_passage' for x in route['legs']),
                            route['durationMinutes'],pid,route))
    assert choices,'No composed path from the opening location of the freshly prepared game'
    _,_,destination,route=min(choices,key=lambda x:x[:3])
    target=places[destination]['name']
    stop=route['path'][-2]
    stop_name=places[stop]['name']
    expected=sum(r['durationMinutes'] for r in route['legs'][:-1])
    start=int(((state.get('worldContinuityRuntime') or {}).get('clock') or {}).get('elapsedMinutes') or 0)
    # Configure a scripted role on this isolated copy only. No transport
    # credential, finance grant or external provider is used.
    state['provider']={'provider':'ollama','model':'scripted-qa82'}
    state['directorStack']={}
    state['directorRuntime']={}
    state['config']['gmMode']='ai_gm'
    def receive(location,final=None):
        action='Je me rends à '+(final or location)+'.'
        sentence='Vous arrivez à '+location+'.'
        prose=sentence+(' Vous marquez une pause avant la suite du trajet.' if final else ' Le lieu est atteint; vous pouvez observer les activités.')
        row={'op':'move','actorId':aid,'location':location,'evidence':sentence}
        if final:
            row['journeyDestination']=final
        raw=prose+'\n<state_changes>'+json.dumps([row],ensure_ascii=False)+'</state_changes>'
        prompt=instruction(state,aid,action)
        context=build_role_context(state,role='gm_presenter',actor=next(p for p in state['actors']['humans'] if p['id']==aid),query=action)
        full=prompt+'\n'+format_role_context_for_prompt(context)
        assert 'LOCAL TRAVEL AUTHORITY' in full
        if final:
            options=context['localTravel']['destinations']+context['localTravel']['regionalDestinations']
            option=next(p for p in options if p['id']==destination)
            assert any(p['id']==stop for p in option['waypoints'])
        # Patch only the response boundary, not the role validator or mutation.
        with patch.object(engine,'_call_provider_with_runtime_cfg',return_value={'text':raw}) as adapter:
            result=engine._attempt_role_text_with_fault_containment(state,role='gm_presenter',
                system_prompt='Narrate established facts.',user_prompt=full,
                mutation_context={'actor_id':aid,'action_text':action,'outcome':'automatic action'})
        assert adapter.call_count and result['ok'],result.get('reason')
        apply_changes(state,result['auxiliaryStateChanges'],actor_id=aid,action_text=action,
                      public_text=result['text'],outcome='automatic action')
    receive(stop_name,target)
    assert next(p for p in state['actors']['humans'] if p['id']==aid)['currentLocationId']==stop
    assert state['worldContinuityRuntime']['clock']['elapsedMinutes']==start+expected
    state=json.loads(json.dumps(state))
    # Refuse the next passage against the same authoritative closure.
    last=route['legs'][-1]
    link=last['linkId']
    apply_canonical_consequence(state,family='location_state',consequence_id=link,
        data={'locationId':link,'accessible':False,'condition':'closed'},
        summary='Passage fermé.',visibility='gm_only')
    assert regional_route(accepted_world_document(state),state,stop,destination) is None
    apply_canonical_consequence(state,family='location_state',consequence_id=link,
        data={'locationId':link,'accessible':True,'condition':'open'},
        summary='Passage rouvert.',visibility='gm_only')
    receive(target)
    assert next(p for p in state['actors']['humans'] if p['id']==aid)['currentLocationId']==destination
    assert state['worldContinuityRuntime']['clock']['elapsedMinutes']==start+route['durationMinutes']
    assert all(p.get('currentLocation')==other_positions[p['id']] for p in state['actors']['humans'] if p['id']!=aid)
    assert world_content_fingerprint(state['worldPrep']['reusableWorld'])==fp
    context=site_context(accepted_world_document(state),state,place_id=destination)
    assert context['placeId']==destination and context['activity']
    return {'mode':'scripted_provider_response_on_isolated_copy','fromActualOpening':True,
            'legs':len(route['legs']),'regional':any(x['kind']!='local_passage' for x in route['legs']),
            'minutes':route['durationMinutes'],'pauseMinutes':expected,'closureChecked':True,
            'siteLifeRead':True,'worldPreserved':True,'externalCalls':0}
