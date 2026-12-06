"""Bounded off-screen local routine movement on the authoritative world clock.

Only already-instantiated NPCs with a sealed site routine are eligible.
A deferred intent is not a departure, a presence claim or an applied effect.
No new actor, stock, commitment completion, or extra clock tick is produced.
"""
from copy import deepcopy
from branch_demo.local_travel import _index, _resolve, _path
from branch_demo.temporal_memory import append_canonical_event
from branch_demo.table_intents import normalized

VERSION = 'site_routine_runtime_v1'
_BLOCKING_CONDITIONS = {'dead','unconscious','immobilized','immobilised','incapacitated',
                        'restrained','paralyzed','paralysed','detained','imprisoned',
                        'mort','inconscient','immobilise','paralyse','prisonnier'}

def routines(world):
    return {r['characterId']:r for r in ((world or {}).get('geographicDepth') or {})
            .get('siteLife',{}).get('routines',[])}

def _place(places, actor):
    # The established display name is the legacy movement authority. Never
    # substitute the shared scene for an unknown actor location.
    try:
        by_name = _resolve(places,actor.get('currentLocation'))
        by_id = _resolve(places,actor.get('currentLocationId'))
    except ValueError:
        return ''
    if by_name and by_id and by_name!=by_id:
        return ''
    if actor.get('currentLocation') and not by_name:
        return ''
    return by_name or by_id

def _has_commitment(state, actor_id):
    pop=state.get('populationContinuity') or (state.get('campaignContinuity') or {}).get('populationContinuity') or {}
    person=(pop.get('byCharacterId') or {}).get(actor_id) or {}
    for p in person.get('promises',[]):
        if (p.get('executed') is not True and str(p.get('status') or 'active').lower()
                not in {'fulfilled','broken','cancelled','canceled','expired','released','refused'}):
            return True
    for row in ((state.get('canonicalConsequenceLedger') or {}).get('records') or {}).values():
        v=row.get('value') or {}
        if (row.get('family')=='commitment' and v.get('promisorActorId')==actor_id
                and str(v.get('status') or 'active').lower() in {'active','pending','promised','conditional','accepted'}):
            return True
    return False

def _phase(routine, start_minute_of_day, current):
    absolute=start_minute_of_day+current
    day,minute=divmod(absolute,1440)
    start,end=routine['startMinute'],routine['endMinute']
    if start<=minute<end:
        return routine['placeId'], day*1440+start-start_minute_of_day
    if minute>=end:
        return routine['homePlaceId'],day*1440+end-start_minute_of_day
    return routine['homePlaceId'],(day-1)*1440+end-start_minute_of_day

def advance_site_routines(state, runtime, world, *, previous_minute, current_minute, established_ids):
    scheduled=routines(world)
    if not scheduled or current_minute<=previous_minute:
        return []
    places,sites=_index(world)
    roster=state.get('actors') or {}
    players=[p for key in ('humans','aiPlayers') for p in roster.get(key,[]) if isinstance(p,dict)]
    protected={_place(places,p) for p in players}
    scene=state.get('scene') or {}
    try:
        scene_place=_resolve(places,scene.get('location')) or _resolve(places,scene.get('locationId'))
    except ValueError:
        scene_place=''
    if scene_place:
        protected.add(scene_place)
    protected.discard('')
    events=[]
    start=int(runtime.get('startMinuteOfDay') or 480)
    for actor in sorted(roster.get('npcs',[]),key=lambda p:str(p.get('id') or '')):
        aid=actor.get('id')
        routine=scheduled.get(aid)
        row=(runtime.get('npcs') or {}).get(aid)
        if not routine or not isinstance(row,dict):
            continue
        origin=_place(places,actor)
        target,phase_start=_phase(routine,start,current_minute)
        prior=row.get('siteRoutine') or {}
        def defer(reason, credit=0, path=None):
            row['siteRoutine']={'version':VERSION,'status':reason,'originId':origin,
                'targetId':target,'phaseStartMinute':phase_start,'lastEvaluatedMinute':current_minute,
                'eligibleMinutes':credit,'path':list(path or [])}
        if aid not in established_ids or not origin:
            defer('position_unestablished')
            continue
        conditions={' '.join(normalized(c).split()) for c in actor.get('conditions',[])}
        if (conditions.intersection(_BLOCKING_CONDITIONS)
                or str(actor.get('lifeStatus') or 'active').lower() not in {'active','alive'}
                or str(row.get('lifeStatus') or 'alive').lower()!='alive'):
            defer('incapacitated')
            continue
        if origin==target:
            defer('at_scheduled_destination')
            continue
        if origin in protected:
            defer('player_or_scene_presence')
            continue
        if _has_commitment(state,aid):
            defer('outstanding_commitment')
            continue
        # A routine is restricted to its own anchor: never relocate a visitor
        # from a different settlement or a currently uncharted place.
        anchor=(sites.get(origin) or {}).get('anchorPlaceId',origin)
        if anchor!=routine['homePlaceId']:
            defer('outside_routine_anchor')
            continue
        route=_path(state,places,sites,origin,target)
        if not route or not route['durationMinutes']:
            defer('blocked_route')
            continue
        # Accumulate contiguous eligible time only within this schedule phase.
        # This is deferred opportunity credit, not a fictional transit state.
        # At completion the route is revalidated at the current clock boundary.
        eligible=max(0,current_minute-max(previous_minute,phase_start))
        if (prior.get('status')=='awaiting_travel_time'
                and prior.get('originId')==origin and prior.get('targetId')==target
                and prior.get('phaseStartMinute')==phase_start
                and prior.get('lastEvaluatedMinute')==previous_minute
                and prior.get('path')==route['path']
                and prior.get('linkIds')==route['linkIds']
                and prior.get('durationMinutes')==route['durationMinutes']):
            eligible+=int(prior.get('eligibleMinutes') or 0)
        if eligible<route['durationMinutes']:
            defer('awaiting_travel_time',eligible,route['path'])
            row['siteRoutine'].update(linkIds=route['linkIds'],durationMinutes=route['durationMinutes'])
            continue
        label=places[target]['name']
        presence='present' if target==scene_place else 'offscreen'
        actor['currentLocation']=label
        actor['currentLocationId']=target
        actor['worldContinuity']={'currentLocationId':target,'currentLocationName':label,
                                  'presence':presence,'lifeStatus':'alive'}
        row.update(currentLocationId=target,currentLocationName=label,presence=presence,
                   movementReason='site_routine')
        defer('arrived',eligible,route['path'])
        receipt={'kind':'npc_site_routine_arrival','actorId':aid,'originId':origin,
                 'destinationId':target,'atMinute':current_minute,'durationMinutes':route['durationMinutes'],
                 'path':route['path'],'linkIds':route['linkIds'],'effectApplied':True,
                 'visibility':'gm_only','summary':f"{actor.get('name') or aid}: routine → {label}."}
        row['siteRoutine']['lastArrival']=deepcopy(receipt)
        event=append_canonical_event(state,kind=receipt['kind'],summary=receipt['summary'],
            actor_id=aid,visibility='gm_only',source=VERSION,canonicality='background_world_event',
            facts=[{'key':f'actor.{aid}.location','value':label,'visibility':'gm_only',
                    'label':'NPC location'}],details=receipt)
        receipt['eventId']=event['id']
        events.append(receipt)
    return events
