"""Compose existing local and regional travel authorities.

No new route, transport entitlement or duration is inferred from proximity.
Causal access supersedes ordinary route descriptions for the same pair.
The local-only path used by NPC routines remains deliberately unchanged.
"""
from copy import deepcopy
import heapq
import math
import re
from collections import defaultdict
from branch_demo.local_travel import _index, _blocked
from branch_demo.geographic_depth import VERSION as LOCAL_VERSION

VERSION = 'regional_travel_v1'
MAX_TRAVEL_MINUTES = 43200
OPEN_CONDITIONS = {'ordinary','ordinary_passage','open','public','unrestricted',
                   'libre','ouvert','accessible','acces libre','accès libre'}

def _minutes(row):
    # No economy freight default and no conversion of distances into time.
    for key in ('travelMinutes','durationMinutes'):
        if key in row:
            v=row[key]
            return v if type(v) is int and 0<v<=MAX_TRAVEL_MINUTES else None
    if 'durationHours' in row:
        v=row['durationHours']
        if type(v) not in (int,float) or not math.isfinite(v) or not 0<v<=720:
            return None
        return math.ceil(v*60)
    value=str(row.get('distance') or row.get('duration') or '').strip().casefold()
    # Existing playable-region templates have an explicit approximate time.
    templates={'one scheduled crossing (about twenty minutes)':20,
               'one pressurization window (about twelve minutes)':12}
    if value in templates:
        return templates[value]
    match=re.fullmatch(r'(?:about |environ )?(\d+(?:[.,]\d+)?)\s*(minutes?|min|hours?|heures?|h)',value)
    if not match:
        return None
    amount=float(match[1].replace(',','.'))
    if not math.isfinite(amount) or amount>MAX_TRAVEL_MINUTES:
        return None
    minutes=math.ceil(amount*(60 if match[2] in {'hour','hours','heure','heures','h'} else 1))
    return minutes if 0<minutes<=MAX_TRAVEL_MINUTES else None

def _causal_entries(world):
    """Retain incomplete network pairs as reserved barriers, not ordinary shortcuts."""
    seen=set()
    for r in (world.get('causalGeographyNetwork') or {}).get('routes',[]):
        if not isinstance(r,dict):
            continue
        a,b=r.get('fromPlaceId'),r.get('toPlaceId')
        if a and b and a!=b:
            seen.add(r.get('accessId'))
            yield a,b,r.get('id'),r.get('accessId'),r.get('causalSlice'),r.get('validationStatus')
    geo=world.get('causalGeography') or {}
    if geo.get('ready'):
        for access in geo.get('accessRules',[]):
            a,b=access.get('fromPlaceId'),access.get('toPlaceId')
            aid=access.get('id')
            if a and b and a!=b and aid not in seen:
                yield a,b,aid,aid,geo,'accepted'

def _playable_gate(world,state,a,b):
    from branch_demo.world_prep_contract import effective_link_access
    link=(world.get('playableRegion') or {}).get('link') or {}
    lid=link.get('id')
    if not lid or {a,b}!={link.get('fromPlaceId'),link.get('toPlaceId')}:
        return True
    # Match the existing link authority and exact current closure, not labels.
    return not _blocked(state,link=lid) and bool(effective_link_access(deepcopy(state),world).get('accessible',True))

def _causal_leg(world,state,places,a,b,rid,aid,geo,status):
    from branch_demo.causal_geography import (effective_causal_geography,
        _travel_duration_hours,_access_practicable,select_mechanism_ids)
    if (status!='accepted' or not rid or not aid or not isinstance(geo,dict)
            or not geo.get('ready') or a not in places or b not in places):
        return None
    effective=effective_causal_geography({'causalGeography':geo},state) or {}
    access=next((x for x in effective.get('accessRules',[]) if x.get('id')==aid
                 and x.get('fromPlaceId')==a and x.get('toPlaceId')==b),None)
    if not access or access.get('practicable') is not True:
        return None
    constraint=next((x for x in effective.get('constraints',[])
                     if x.get('id')==access.get('constraintId')),None)
    infra=next((x for x in effective.get('infrastructures',[])
                if x.get('id')==access.get('infrastructureId')),None)
    mechanism=effective.get('mechanism')
    if not constraint or not infra or not _access_practicable(mechanism,constraint.get('value'),
                                                               infrastructure_existence=infra.get('existence'))[0]:
        return None
    if set(select_mechanism_ids(places[a],places[b],world))-{mechanism}:
        return None # a second material barrier remains unqualified
    if any(_blocked(state,link=x) for x in (rid,aid,infra['id'])):
        return None
    if not _playable_gate(world,state,a,b):
        return None
    minutes=math.ceil(60*_travel_duration_hours(mechanism,True,constraint.get('value')))
    return {'linkId':rid,'accessId':aid,'mechanism':mechanism,
            'durationMinutes':minutes,'kind':'causal_access',
            'condition':access.get('reason')}

def _graph(world,state):
    from branch_demo.causal_geography import select_mechanism_ids
    places,sites=_index(world)
    edges=defaultdict(list)
    def add(a,b,leg):
        if a!=b and b in places and not _blocked(state,target=b):
            edges[a].append({**leg,'fromPlaceId':a,'toPlaceId':b})
    reserved=set()
    for a,b,rid,aid,geo,status in _causal_entries(world):
        reserved.add(frozenset((a,b)))
        if a in sites or b in sites:
            continue
        leg=_causal_leg(world,state,places,a,b,rid,aid,geo,status)
        if leg:
            # The existing causal crossing contract supports both directions.
            add(a,b,leg)
            add(b,a,leg)
    playable=(world.get('playableRegion') or {}).get('link') or {}
    for a,p in places.items():
        for row in p.get('routes',[]):
            b=row.get('toPlaceId')
            lid=row.get('linkId') or row.get('id')
            if (not lid or b not in places or b==a or row.get('destinationStatus')!='resolved'
                    or row.get('unexplored') or row.get('synthetic') or row.get('practicable') is False
                    or row.get('status') in {'proposed','planned','blocked'}
                    or row.get('existence') in {'proposed','planned','absent','destroyed'}
                    or _blocked(state,link=lid)):
                continue
            minutes=_minutes(row)
            if minutes is None:
                continue
            if a in sites or b in sites:
                if (row.get('source')!=LOCAL_VERSION or
                    not ((sites.get(a) or {}).get('parentPlaceId')==b
                         or (sites.get(b) or {}).get('parentPlaceId')==a)):
                    continue
                add(a,b,{'linkId':lid,'durationMinutes':minutes,'kind':'local_passage'})
                continue
            if frozenset((a,b)) in reserved or select_mechanism_ids(p,places[b],world):
                continue
            if not _playable_gate(world,state,a,b):
                continue
            playable_exact=(lid==playable.get('id') and
                            {a,b}=={playable.get('fromPlaceId'),playable.get('toPlaceId')})
            condition=str(row.get('accessCondition') or '').strip().casefold()
            # Existing playable-link contract owns its current access. For other
            # routes do not interpret arbitrary permission/season/transport prose.
            if not playable_exact and condition not in OPEN_CONDITIONS:
                continue
            add(a,b,{'linkId':lid,'durationMinutes':minutes,'kind':'accepted_place_route',
                     'condition':condition})
    for a in edges:
        edges[a].sort(key=lambda r:(r['toPlaceId'],r['linkId'],r['durationMinutes']))
    return places,edges

def _search(places,edges,origin):
    if origin not in places:
        return {}
    # Positive weights; deterministic lexical tie breaking by path and link IDs.
    best={origin:(0,(origin,),())}
    receipts={origin:[]}
    queue=[(0,(origin,),(),origin)]
    while queue:
        minutes,path,links,a=heapq.heappop(queue)
        if best[a]!=(minutes,path,links):
            continue
        for leg in edges.get(a,[]):
            b=leg['toPlaceId']
            candidate=(minutes+leg['durationMinutes'],path+(b,),links+(leg['linkId'],))
            if candidate[0]>MAX_TRAVEL_MINUTES or (b in best and candidate>=best[b]):
                continue
            best[b]=candidate
            receipts[b]=receipts[a]+[leg]
            heapq.heappush(queue,(*candidate,b))
    return {pid:{'version':VERSION,'path':list(path),'linkIds':list(links),
                 'durationMinutes':minutes,'legs':receipts[pid],
                 'destinationId':pid,'destinationName':places[pid]['name']}
            for pid,(minutes,path,links) in best.items()}

def regional_route(world,state,origin,destination):
    places,edges=_graph(world,state)
    return _search(places,edges,origin).get(destination)

def direct_causal_leg(world,state,origin,destination,access_id):
    _,edges=_graph(world,state)
    return next((r for r in edges.get(origin,[]) if r['toPlaceId']==destination
                 and r.get('accessId')==access_id and r['kind']=='causal_access'),None)

def destination_query_rank(name, query):
    # Longest exact phrase wins before distance; a named far destination must
    # not be evicted by the first dozen nearer waypoints.
    from branch_demo.table_intents import normalized
    phrase=' '.join(normalized(name or '').split())
    value=' '+ ' '.join(normalized(query or '').split())+' '
    return -len(phrase) if phrase and ' '+phrase+' ' in value else 0

def regional_destinations(world,state,origin,*,limit=12,query=''):
    places,sites=_index(world)
    anchor=(sites.get(origin) or {}).get('anchorPlaceId',origin)
    places,edges=_graph(world,state)
    paths=_search(places,edges,origin)
    rows=[]
    for pid,r in paths.items():
        if pid==origin or (sites.get(pid) or {}).get('anchorPlaceId',pid)==anchor:
            continue
        rows.append({'id':pid,'name':r['destinationName'],'accessible':True,
                     'durationMinutes':r['durationMinutes'],'path':r['path'],
                     'legKinds':[x['kind'] for x in r['legs']],
                     'waypoints':[{'id':p,'name':places[p]['name']} for p in r['path'][1:-1]]})
    rows.sort(key=lambda r:(destination_query_rank(r['name'],query),r['durationMinutes'],r['id']))
    return rows[:max(1,min(24,int(limit)))]
