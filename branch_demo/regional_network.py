"""Fresh-world settlement network: sparse, justified procedural foot paths.

A new path is a fictional baseline fact, not discovery of an existing
infrastructure. Never promote a causal infrastructure proposal into a road.
No changes to a prepared economy or a sealed/curated/documented world.
"""
from collections import defaultdict
from copy import deepcopy
import hashlib

VERSION = 'regional_network_v1'
SAFE = {'terrestrial','terrestrial_breathable','breathable','urban_indoor_outdoor'}
TERRAIN_COST = {'plain':0,'plains':0,'hills':30,'hill':30,'plateau':30,
                'mountain':90,'mountains':90,'forest':30,'urban':0}
BARRIERS = {'ocean','sea','water','river','lake','glacier','cliff','swamp',
            'desert','vacuum','impassable','restricted','ice','marsh'}
TARGETS = {'minimal':1,'basic':2,'medium':4,'major':6,'extended':9}

def _pair(a,b):
    return tuple(sorted((a,b)))

def _norm(v):
    return str(v or '').strip().casefold()

def _inputs(world):
    places={p['id']:p for p in world.get('places',[]) if p.get('id')}
    nodes={n['entityId']:n for n in (world.get('worldHierarchy') or {}).get('nodes',[]) if n.get('entityId')}
    residents={p['id']:p for p in (world.get('inhabitedRegion') or {}).get('places',[])
               if p.get('id') and p.get('presencePattern')=='resident'
               and type(p.get('populationMagnitude')) is int and p['populationMagnitude']>0}
    practices=defaultdict(list)
    for p in (world.get('inhabitedRegion') or {}).get('ordinaryPractices',[]):
        a,b=p.get('placeId'),p.get('linkedPlaceId')
        if a in residents and b in residents and a!=b and p.get('id') and p.get('dependencyKind')=='exchange':
            practices[_pair(a,b)].append(p['id'])
    return places,nodes,residents,practices

def _safe(p,node):
    physical=node.get('physicalConstraints') or {}
    env=_norm(p.get('physicalEnvironment') or p.get('environment') or physical.get('environment'))
    terrain=_norm(p.get('terrain'))
    hydro=p.get('hydrology')
    if hydro and not isinstance(hydro,dict):
        return False
    return (not p.get('authorProvided') and not p.get('syntheticHierarchical')
            and not p.get('anchorPlaceId') and node.get('granularity') in {'major_region','settlement','site','district'}
            and env in SAFE and (p.get('physicalEnvironment') or p.get('environment')
                                or physical.get('source') in {'world_explicit','place_explicit'})
            and not physical.get('requiresSpecialAccess') and not physical.get('pressureDifferential')
            and terrain not in BARRIERS and (not terrain or terrain in TERRAIN_COST)
            and not p.get('crossingInfrastructure') and not p.get('restrictedAccess')
            and p.get('accessible') is not False
            and not any(p.get(k) for k in ('pressureStatus','pressureDifferential','riverAccess','waterLevel'))
            and (hydro or {}).get('present') is not True
            and _norm(p.get('accessCondition')) in {'','ordinary','ordinary_passage','open','public','libre'})

def _reserved(world,places,nodes):
    from branch_demo.regional_travel import _causal_entries
    reserved={_pair(a,b) for a,b,*_ in _causal_entries(world)}
    for p in (world.get('causalGeographyNetwork') or {}).get('pairs',[]):
        a,b=p.get('fromPlaceId'),p.get('toPlaceId')
        if a in places and b in places and a!=b and p.get('reason')!='no_physical_barrier_mechanism':
            reserved.add(_pair(a,b))
    for a,p in places.items():
        for r in p.get('routes',[]):
            b=r.get('toPlaceId')
            if b in places and a!=b:
                reserved.add(_pair(a,b))
        for l in (nodes.get(a) or {}).get('links',[]):
            b=l.get('toEntityId')
            # Only the generic synthetic hierarchy suggestion is replaceable.
            if b in places and a!=b and not (l.get('synthetic') and
                      l.get('kind')=='proposed_structural_link' and l.get('status')=='proposed'):
                reserved.add(_pair(a,b))
    return reserved

def _basis(a,b,nodes,practices):
    pair=_pair(a,b)
    parent_a=nodes[a].get('parentSpatialId')
    parent_b=nodes[b].get('parentSpatialId')
    refs=sorted(set(practices.get(pair,[])))
    if refs:
        return 'existing_exchange_dependency',refs
    if parent_a and parent_a==parent_b:
        return 'shared_spatial_parent',[]
    return '',[]

def _duration(world,a,b,p,q,seed,basis):
    # Fictional scale estimate, not a measured distance or a simulated vehicle.
    raw=hashlib.sha256(f"{world['worldId']}|{seed}|{a}|{b}|foot".encode()).digest()
    base=(60 if basis=='existing_exchange_dependency' else 30)+15*(raw[0]%5)
    relief=max(TERRAIN_COST.get(_norm(p.get('terrain')),0),TERRAIN_COST.get(_norm(q.get('terrain')),0))
    return base+relief

def attach_regional_network(world,*,seed=0):
    from branch_demo.geographic_depth import is_procedural
    from branch_demo.historical_dossier import requested
    from branch_demo.causal_geography import select_mechanism_ids
    from branch_demo.world_hierarchy import _make_link, LINK_EXISTING, validate_hierarchy
    from branch_demo.world_prep_contract import stable_id
    if (requested(world) or not is_procedural(world) or world.get('regionalNetwork')
            or world.get('geographicDepth') or (world.get('economicModel') or {}).get('ready')):
        return world
    if not (world.get('worldHierarchy') or {}).get('ready'):
        return world
    doc=deepcopy(world)
    places,nodes,residents,practices=_inputs(doc)
    eligible=sorted(pid for pid in residents if pid in places and pid in nodes
                    and _safe(places[pid],nodes[pid]))
    reserved=_reserved(doc,places,nodes)
    candidates=[]
    for i,a in enumerate(eligible):
        for b in eligible[i+1:]:
            if _pair(a,b) in reserved or select_mechanism_ids(places[a],places[b],doc):
                continue
            basis,refs=_basis(a,b,nodes,practices)
            if not basis:
                continue
            minutes=_duration(doc,a,b,places[a],places[b],seed,basis)
            if any(nodes[pid].get('granularity')=='major_region' for pid in (a,b)):
                minutes*=3  # regional aggregate to regional aggregate, not a local street
            # Exchange dependency first, then larger settlements, then stable IDs.
            candidates.append((not bool(refs),-min(residents[a]['populationMagnitude'],
                                residents[b]['populationMagnitude']),minutes,a,b,basis,refs))
    degree=defaultdict(int)
    records=[]
    # No all-to-all mesh. Prefer links between disconnected components and
    # cap the number of additions per anchor and profile.
    parent={pid:pid for pid in eligible}
    def root(pid):
        while parent[pid]!=pid:
            pid=parent[pid]
        return pid
    # Only existing ordinary direct pairs count as connected for this purpose.
    from branch_demo.regional_travel import regional_route
    for a,b in sorted(reserved):
        if a in parent and b in parent and regional_route(doc,{},a,b) and regional_route(doc,{},b,a):
            parent[root(a)]=root(b)
    limit=TARGETS.get(str(doc.get('extent') or 'medium'),4)
    for _,_,minutes,a,b,basis,refs in sorted(candidates):
        if len(records)>=limit:
            break
        if degree[a]>=3 or degree[b]>=3 or root(a)==root(b):
            continue
        lid=stable_id('regional-link',str(doc['worldId']),a,b,VERSION)
        row={'id':lid,'fromPlaceId':a,'toPlaceId':b,'durationMinutes':minutes,
             'mode':'foot','basis':basis,'practiceIds':refs,
             'parentSpatialIds':[nodes[a].get('parentSpatialId'),nodes[b].get('parentSpatialId')],
             'populationMagnitudes':[residents[a]['populationMagnitude'],residents[b]['populationMagnitude']],
             'durationSource':'fictional_seeded_scale_and_endpoint_terrain',
             'provenance':VERSION}
        for src,dst in ((a,b),(b,a)):
            places[src].setdefault('routes',[]).append({
                'toPlaceId':dst,'to':places[dst]['name'],'linkId':lid,
                'distance':f'{minutes} minutes','travelMinutes':minutes,
                'durationMinutes':minutes,'mode':'foot','ordinaryUse':'local_exchange_and_travel',
                'accessCondition':'ordinary_passage','destinationStatus':'resolved',
                'source':VERSION,'travelSource':VERSION,
                'durationSource':row['durationSource']})
            links=nodes[src].setdefault('links',[])
            links[:]=[l for l in links if not (l.get('toEntityId')==dst and l.get('synthetic')
                        and l.get('kind')=='proposed_structural_link')]
            links.append(_make_link(to_node_id=nodes[dst]['id'],to_entity_id=dst,
                mode='foot',access_condition='ordinary_passage',
                physical_constraint=nodes[src].get('physicalConstraints') or {},
                status=LINK_EXISTING,kind='procedural_regional_path',synthetic=False))
        records.append(row)
        degree[a]+=1;degree[b]+=1
        parent[root(a)]=root(b)
    # A zero-route receipt is useful: unknown terrain or existing barriers
    # must not be papered over by an invented connection.
    doc['regionalNetwork']={'version':VERSION,'routes':records,'eligibleAnchorIds':eligible,
                            'targetAddedRoutes':limit,'candidateCount':len(candidates),
                            'policy':'fresh_procedural_footpaths_only'}
    doc['worldHierarchy']['spatialValidation']=validate_hierarchy(doc)
    errors=validate_regional_network(doc)
    if errors:
        raise ValueError('regional_network_invalid:'+';'.join(errors))
    return doc

def validate_regional_network(world):
    network=world.get('regionalNetwork')
    if not network:
        return []
    from branch_demo.causal_geography import select_mechanism_ids
    places,nodes,residents,practices=_inputs(world)
    errors=[]; seen=set();pairs=set()
    for r in network.get('routes',[]):
        a,b,lid=r.get('fromPlaceId'),r.get('toPlaceId'),r.get('id')
        if not lid or lid in seen or a==b or not all(p in places and p in nodes and p in residents for p in (a,b)):
            errors.append('invalid_regional_identity:'+str(lid))
            continue
        pair=_pair(a,b)
        if pair in pairs:
            errors.append('duplicate_regional_pair:'+lid)
        seen.add(lid);pairs.add(pair)
        basis,refs=_basis(a,b,nodes,practices)
        minutes=r.get('durationMinutes')
        if (not basis or r.get('basis')!=basis or r.get('practiceIds')!=refs or r.get('mode')!='foot'
                or type(minutes) is not int or not 1<=minutes<=43200
                or r.get('parentSpatialIds')!=[nodes[a].get('parentSpatialId'),nodes[b].get('parentSpatialId')]
                or r.get('populationMagnitudes')!=[residents[a]['populationMagnitude'],residents[b]['populationMagnitude']]
                or not all(_safe(places[p],nodes[p]) for p in (a,b))
                or select_mechanism_ids(places[a],places[b],world)):
            errors.append('invalid_regional_basis:'+lid)
        for src,dst in ((a,b),(b,a)):
            rows=[p for p in places[src].get('routes',[]) if p.get('linkId')==lid]
            if (len(rows)!=1 or rows[0].get('toPlaceId')!=dst or rows[0].get('source')!=VERSION
                    or rows[0].get('travelMinutes')!=minutes or rows[0].get('durationMinutes')!=minutes
                    or rows[0].get('accessCondition')!='ordinary_passage'
                    or rows[0].get('destinationStatus')!='resolved' or rows[0].get('mode')!='foot'):
                errors.append('regional_route_mismatch:'+lid)
            links=[l for l in nodes[src].get('links',[]) if l.get('toEntityId')==dst
                   and l.get('kind')=='procedural_regional_path' and l.get('practicable') is True]
            if len(links)!=1:
                errors.append('regional_hierarchy_mismatch:'+lid)
    actual={r.get('linkId') for p in places.values() for r in p.get('routes',[]) if r.get('source')==VERSION}
    if actual!=seen:
        errors.append('unregistered_regional_route')
    return errors
