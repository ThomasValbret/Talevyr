"""Lot80: actual preparation, network provenance, economy and travel."""
from copy import deepcopy
import json
from branch_demo.regional_network import attach_regional_network,validate_regional_network,VERSION
from branch_demo.regional_travel import regional_route
from branch_demo.material_economy import attach_economic_model,_access_states
from branch_demo.world_campaign_layers import world_content_fingerprint
from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo.world_prep_contract import world_readiness
from test_geographic_depth_75 import prepared

def fresh_fixture():
    world=prepared()
    # Controlled fresh preparation input: remove the previous local expansion
    # and economy, reserve no ordinary edge, retain genuine residents/hierarchy.
    site_ids={r['placeId'] for r in world['geographicDepth']['sites']}
    world.pop('geographicDepth')
    world.pop('regionalNetwork',None)
    world.pop('economicModel',None)
    world.pop('causalGeography',None)
    world.pop('causalGeographyNetwork',None)
    world.pop('playableRegion',None)
    world['places']=[p for p in world['places'] if p['id'] not in site_ids]
    nodes=world['worldHierarchy']['nodes']
    world['worldHierarchy']['nodes']=[n for n in nodes if n.get('entityId') not in site_ids]
    residents={p['id'] for p in world['inhabitedRegion']['places'] if p.get('presencePattern')=='resident'
               and p.get('populationMagnitude')}
    nodes={n['entityId']:n for n in world['worldHierarchy']['nodes'] if n.get('entityId')}
    anchors=[p for p in world['places'] if p['id'] in residents and p['id'] in nodes
             and not p.get('syntheticHierarchical')]
    assert len(anchors)>=2
    # Explicit, safe, authored-free spatial and physical facts for this bench.
    shared=world['worldHierarchy']['rootId']
    for p in world['places']:
        p['routes']=[]
    for n in nodes.values():
        n['links']=[]
    for p in anchors:
        p.pop('authorProvided',None)
        p['physicalEnvironment']='terrestrial'
        p['terrain']='plain'
        nodes[p['id']]['physicalConstraints']={'environment':'terrestrial','source':'place_explicit'}
        nodes[p['id']]['parentSpatialId']=shared
        nodes[p['id']]['spatialMembership']=[shared]
    return world,anchors

def test_actual_preparation_includes_network_before_economy():
    world=prepared()
    assert world['regionalNetwork']['version']==VERSION
    assert world['regionalNetwork']['routes'], 'Explicit terrestrial prepared world must gain at least one route'
    assert validate_regional_network(world)==[]
    assert world_readiness(world)['ready']
    assert world_content_fingerprint(world)==world_content_fingerprint(prepared())
    assert world_content_fingerprint(world)==world_content_fingerprint(json.loads(json.dumps(world)))
    assert attach_regional_network(world,seed=999)==world
    assert all(r['id'] not in {p['id'] for p in world['places']} for r in world['regionalNetwork']['routes'])

def test_sparse_generation_and_shared_authorities():
    before,anchors=fresh_fixture()
    world=attach_regional_network(before,seed=80)
    routes=world['regionalNetwork']['routes']
    assert routes and len(routes)<=world['regionalNetwork']['targetAddedRoutes']
    assert world['inhabitedRegion']==before['inhabitedRegion']
    assert validate_regional_network(world)==[]
    assert attach_regional_network(before,seed=80)==world
    r=routes[0]; a,b=r['fromPlaceId'],r['toPlaceId']
    assert regional_route(world,{},a,b)['durationMinutes']<=r['durationMinutes']
    assert regional_route(world,{},b,a)
    economy=attach_economic_model(world,seed=80)['economicModel']
    baseline=attach_economic_model(before,seed=80)['economicModel']
    assert economy['accounts']==baseline['accounts'] and economy['demography']==baseline['demography']
    links=[x for x in economy['tradeLinks'] if x['routeId']==r['id']]
    assert links, 'generated path must feed compatible accounts through the existing economic producer'
    state={}
    assert all(_access_states(world,state)[x['accessId']]['open'] for x in links)
    apply_canonical_consequence(state,family='location_state',consequence_id=r['id'],
        data={'locationId':r['id'],'accessible':False,'condition':'closed'},
        summary='Fermé.',visibility='gm_only')
    assert all(not _access_states(world,state)[x['accessId']]['open'] for x in links)
    assert regional_route(world,state,a,b) is None
    tampered=deepcopy(world)
    tampered['regionalNetwork']['routes'][0]['durationMinutes']+=1
    assert validate_regional_network(tampered)
    assert world_content_fingerprint(world)!=world_content_fingerprint(tampered)

def test_barrier_and_authored_routes_not_replaced():
    world,anchors=fresh_fixture()
    a,b=anchors[:2]
    a['hydrology']={'present':True}
    a['waterLevel']='high'
    a['crossingInfrastructure']={'existence':'proposed','kind':'ford_or_ferry'}
    b['routes']=[{'toPlaceId':a['id'],'destinationStatus':'resolved','linkId':'old80',
                  'durationMinutes':30,'accessCondition':'closed','source':'author'}]
    before=deepcopy(b['routes'])
    out=attach_regional_network(world,seed=80)
    assert all(a['id'] not in (r['fromPlaceId'],r['toPlaceId']) for r in out['regionalNetwork']['routes'])
    assert next(p for p in out['places'] if p['id']==b['id'])['routes'][0]==before[0]

def test_no_generation_for_curated_or_documented_or_prepared_world():
    world,_=fresh_fixture()
    curated=deepcopy(world);curated['sourcePackId']='curated_library'
    assert attach_regional_network(curated)==curated
    documented=deepcopy(world);documented['historicalMode']='documented'
    assert attach_regional_network(documented)==documented
    ready=attach_economic_model(world,seed=80)
    assert attach_regional_network(ready)==ready

def test_cross_parent_requires_exchange_dependency():
    world,anchors=fresh_fixture()
    a,b=anchors[:2]
    nodes={n['entityId']:n for n in world['worldHierarchy']['nodes'] if n.get('entityId')}
    # A different existing hierarchy parent; keep just these two residents eligible.
    others=[n for n in world['worldHierarchy']['nodes'] if n.get('granularity')=='major_region'
            and n['id'] not in {nodes[a['id']]['parentSpatialId'],nodes[a['id']]['id'],nodes[b['id']]['id']}]
    if not others:
        # Construct the distinct-parent condition without mutating the canon
        # of any saved game; use an existing non-leaf node.
        others=[n for n in world['worldHierarchy']['nodes'] if n['id'] not in {nodes[a['id']]['parentSpatialId'],nodes[a['id']]['id'],nodes[b['id']]['id']}
                and n.get('granularity') not in {'site','settlement','district','volume'}]
    assert others
    nodes[b['id']]['parentSpatialId']=others[0]['id']
    nodes[b['id']]['spatialMembership']=[others[0]['id']]
    for p in anchors[2:]:
        p['authorProvided']=True
    world['inhabitedRegion']['ordinaryPractices']=[]
    no=attach_regional_network(world,seed=80)
    assert not no['regionalNetwork']['routes']
    world['inhabitedRegion']['ordinaryPractices']=[{'id':'exchange80','placeId':a['id'],
        'linkedPlaceId':b['id'],'dependencyKind':'exchange'}]
    yes=attach_regional_network(world,seed=80)
    assert len(yes['regionalNetwork']['routes'])==1
    r=yes['regionalNetwork']['routes'][0]
    assert r['basis']=='existing_exchange_dependency' and r['practiceIds']==['exchange80']
