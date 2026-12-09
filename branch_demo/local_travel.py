"""Authoritative travel inside the accepted geographic-depth graph.

This extends the existing movement mutation contract; it does not move actors,
teach private geography, or introduce a second position/clock authority.
Legacy travel outside the nested sites retains its existing contract.
"""
from collections import deque
from branch_demo.geographic_depth import VERSION
from branch_demo.table_intents import normalized

def _name(value):
    return ' '.join(normalized(value or '').split())

def _index(world):
    places={p['id']:p for p in world.get('places',[]) if p.get('id')}
    sites={r['placeId']:r for r in (world.get('geographicDepth') or {}).get('sites',[])}
    return places,sites

def _resolve(places, value):
    raw=str(value or '').strip()
    if raw in places:
        return raw
    name=_name(raw)
    hits=[pid for pid,p in places.items() if name and name in
          {_name(p.get('name')), *(_name(a) for a in p.get('aliases',[]))}]
    if len(hits)>1:
        raise ValueError('Lieu ambigu : précisez son nom canonique.')
    return hits[0] if hits else ''

def _destination(places, sites, origin_id, value):
    found=_resolve(places,value)
    if found:
        return found
    # Short local labels are admitted only when unique within the current
    # anchor. An ambiguous/remote local label is not a new uncharted place.
    name=_name(value)
    candidates=[pid for pid in sites if name and name==_name(
        str(places[pid].get('name') or '').rsplit(' · ',1)[-1])]
    if candidates:
        anchor=(sites.get(origin_id) or {}).get('anchorPlaceId',origin_id)
        local=[pid for pid in candidates if sites[pid]['anchorPlaceId']==anchor]
        if len(local)==1:
            return local[0]
        raise ValueError('Destination locale ambiguë ou hors du lieu actuel.')
    # Do not silently mint a duplicate of a nested site from a shortened
    # or embellished label. The MJ must use the exact accepted name.
    if name and any(len(name)>5 and (name in _name(places[pid].get('name'))
                    or _name(places[pid].get('name')) in name) for pid in sites
                    if pid in places):
        raise ValueError('Destination locale imprécise : utilisez le nom canonique.')
    return ''

def _records(state):
    rows=(state.get('canonicalConsequenceLedger') or {}).get('records') or {}
    return sorted((r for r in rows.values() if r.get('family')=='location_state'),
                  key=lambda r:int(r.get('eventSeq') or 0),reverse=True)

def _blocked(state, *, link='', target=''):
    # Match exact identities, never a substring of another passage ID.
    # A closed destination and a closed link are independent conditions.
    from branch_demo.world_continuity import location_id
    for identity,fields in ((link,('linkId','regionLinkId','locationId')),
                            (target,('locationId',))):
        if not identity:
            continue
        keys={identity,location_id(identity)}
        for row in _records(state):
            value=row.get('value') or {}
            ids={str(value.get(k) or '') for k in fields}
            # A link-specific record must not close every other entrance
            # to the same destination.
            if identity==target and (value.get('linkId') or value.get('regionLinkId')):
                continue
            if not (keys & (ids|{str(row.get('consequenceId') or '')})):
                continue
            if value.get('accessible') is False or str(value.get('condition') or '').casefold() in {
                    'sealed','sealed_during_cycle','closed','blocked','collapsed','destroyed'}:
                return True
            break
    return False

def _path(state, places, sites, origin, destination):
    anchor=(sites.get(origin) or {}).get('anchorPlaceId',origin)
    allowed={anchor}|{pid for pid,r in sites.items() if r['anchorPlaceId']==anchor}
    if origin not in allowed or destination not in allowed:
        return None
    if origin==destination:
        return {'path':[origin],'linkIds':[],'durationMinutes':0}
    queue=deque([(origin,[origin],[],0)])
    seen={origin}
    while queue:
        pid,path,links,minutes=queue.popleft()
        for route in places[pid].get('routes',[]):
            nxt=route.get('toPlaceId')
            link=route.get('linkId')
            duration=route.get('durationMinutes')
            if (nxt not in allowed or nxt not in places or nxt in seen
                    or route.get('source')!=VERSION or route.get('destinationStatus')!='resolved'
                    or not link or type(duration) is not int or not 1<=duration<=1440
                    or _blocked(state,link=link,target=nxt)):
                continue
            # The only authorized topology is the sealed parent-child tree.
            if not ((sites.get(nxt) or {}).get('parentPlaceId')==pid
                    or (sites.get(pid) or {}).get('parentPlaceId')==nxt):
                continue
            next_path=path+[nxt];next_links=links+[link]
            if nxt==destination:
                return {'path':next_path,'linkIds':next_links,'durationMinutes':minutes+duration}
            seen.add(nxt)
            queue.append((nxt,next_path,next_links,minutes+duration))
    return None

def validate_local_travel(state, origin, destination):
    from branch_demo.world_prep_contract import accepted_world_document
    world=accepted_world_document(state) or {}
    places,sites=_index(world)
    if not sites:
        return None
    src=_resolve(places,origin)
    dst=_destination(places,sites,src,destination)
    if not src or not dst:
        if src in sites or dst in sites:
            raise ValueError('Trajet local non établi : indiquez les lieux acceptés.')
        return None
    if src==dst:
        return {'path':[src],'linkIds':[],'durationMinutes':0,
                'destinationId':dst,'destinationName':places[dst]['name']}
    src_anchor=(sites.get(src) or {}).get('anchorPlaceId',src)
    dst_anchor=(sites.get(dst) or {}).get('anchorPlaceId',dst)
    if src_anchor==dst_anchor:
        route=_path(state,places,sites,src,dst)
    else:
        from branch_demo.regional_travel import regional_route
        route=regional_route(world,state,src,dst)
    if route is None:
        raise ValueError('Passage local indisponible : aucun trajet validé entre ces lieux. Rejoignez d’abord le lieu parent si nécessaire.')
    return {**route,'destinationId':dst,'destinationName':places[dst]['name']}

def local_travel_context(state, actor_id, *, limit=12, query=''):
    """GM-only, current speaker's origin, bounded reachable local destinations."""
    from branch_demo.world_prep_contract import accepted_world_document
    world=accepted_world_document(state) or {}
    places,sites=_index(world)
    if not sites:
        return {}
    actor=next((a for rows in (state.get('actors') or {}).values() if isinstance(rows,list)
                for a in rows if isinstance(a,dict) and a.get('id')==actor_id),{})
    origin=_resolve(places,actor.get('currentLocation'))
    if not origin:
        return {}
    anchor=(sites.get(origin) or {}).get('anchorPlaceId',origin)
    local=[pid for pid,r in sites.items() if r['anchorPlaceId']==anchor]
    from branch_demo.regional_travel import regional_destinations, destination_query_rank
    regional=regional_destinations(world,state,origin,limit=limit,query=query)
    if not local and not regional:
        return {}
    options=[]
    for pid in [anchor,*local]:
        if pid==origin:
            continue
        route=_path(state,places,sites,origin,pid)
        options.append({'id':pid,'name':places[pid]['name'],'accessible':route is not None,
                        'durationMinutes':route['durationMinutes'] if route else None,
                        'path':route['path'] if route else [],
                        'waypoints':[{'id':p,'name':places[p]['name']}
                                     for p in route['path'][1:-1]] if route else []})
    options.sort(key=lambda r:destination_query_rank(r['name'],query))
    return {'originId':origin,'originName':places[origin]['name'],
            'destinations':options[:max(1,min(24,int(limit)))],
            'regionalDestinations':regional,
            'rule':'GM only. Only accessible routes authorize an arrival; local and regional paths use exact names and actual duration. No unlisted shortcut or transport entitlement. No movement of other players. Do not infer the presence or knowledge of any NPC from the parent population.'}
