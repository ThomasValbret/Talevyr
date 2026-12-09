"""Local geographic depth for fresh procedurally generated worlds.

The inhabited/economic anchor is a single population aggregate. Its nested
sites are destinations, not additional populations or independent economies.
No inter-settlement route or barrier bypass is invented here.
"""
from copy import deepcopy
import re

VERSION = 'geographic_depth_v1'
SITE_TARGETS = {'minimal': 2, 'basic': 3, 'medium': 5, 'major': 7, 'extended': 9}
# Roles rather than genre-specific buildings. A gathering place need not be
# a tavern, a market need not use money, and a work area need not be a factory.
ROLES = (
    ('meeting', 'Espace de rencontre', 'Meeting place'),
    ('coordination', 'Espace de coordination', 'Coordination area'),
    ('exchange', "Espace d’échange", 'Exchange area'),
    ('work', 'Espace de travail', 'Work area'),
    ('rest', 'Espace de repos', 'Rest area'),
    ('storage', 'Espace de rangement', 'Storage area'),
    ('repair', "Espace d’entretien", 'Maintenance area'),
    ('learning', 'Espace de transmission', 'Learning area'),
    ('shared', 'Espace commun', 'Shared area'),
)
# Only explicitly breathable or pressurized local environments can admit a
# simple ordinary passage. An unspecified, exposed or alien environment
# does not acquire a traversable route merely because a site has a parent.
SAFE_ENV = {'terrestrial', 'terrestrial_breathable', 'urban_indoor_outdoor',
            'pressurized_habitat'}

def target_for(extent):
    return SITE_TARGETS.get(str(extent or 'medium'), SITE_TARGETS['medium'])

def is_procedural(world):
    return str(world.get('sourcePackId') or '').startswith(('user_world_', 'user_worlddraft_', 'generated_'))

def attach_geographic_depth(world, *, seed=0, language='fr'):
    from branch_demo.world_prep_contract import stable_id
    from branch_demo.world_hierarchy import (
        _node_shell, _make_link, derive_local_seed, validate_hierarchy,
        DETAIL_REGIONAL, LINK_EXISTING, LINK_PROPOSED,
    )
    from branch_demo.historical_dossier import requested
    if requested(world) or not is_procedural(world) or world.get('geographicDepth'):
        return world
    hierarchy = world.get('worldHierarchy') or {}
    if not hierarchy.get('ready'):
        return world
    doc = deepcopy(world)
    hierarchy = doc['worldHierarchy']
    nodes = hierarchy['nodes']
    by_entity = {str(n.get('entityId')): n for n in nodes}
    places = doc['places']
    by_id = {str(p.get('id')): p for p in places}
    population = (doc.get('inhabitedRegion') or {}).get('places') or []
    practices = (doc.get('inhabitedRegion') or {}).get('ordinaryPractices') or []
    accounts = (doc.get('economicModel') or {}).get('accounts') or []
    wid = str(doc['worldId'])
    target = target_for(doc.get('extent'))
    records = []
    french = str(language).casefold().startswith('fr')
    for inhabited in sorted(population, key=lambda p: str(p.get('id'))):
        anchor_id = str(inhabited.get('id') or '')
        anchor = by_id.get(anchor_id)
        anchor_node = by_entity.get(anchor_id)
        # Do not extend an authored site or manufacture an active community
        # on an empty/restricted site. Existing population is never relocated.
        if (not anchor or not anchor_node or anchor.get('authorProvided')
                or anchor.get('syntheticHierarchical')
                or inhabited.get('presencePattern') in ('uninhabited_or_restricted', 'frequented_by_elsewhere')
                or not inhabited.get('populationMagnitude')):
            continue
        physical = deepcopy(anchor_node.get('physicalConstraints') or {})
        explicit = str(anchor.get('physicalEnvironment') or anchor.get('environment') or '')
        environment = explicit or str(physical.get('environment') or '')
        # A profile default alone is not proof of safe local passage.
        ordinary = environment in SAFE_ENV and bool(explicit or physical.get('source') == 'world_explicit')
        anchor_name = str(anchor.get('name') or anchor_id)
        local_practices = [str(p['id']) for p in practices
                           if p.get('placeId') == anchor_id and p.get('id')]
        local_accounts = [str(p['id']) for p in accounts
                          if p.get('placeId') == anchor_id and p.get('id')]
        # One enclosing local district and several complementary sites.
        # All edges stay inside this anchor; no parallel crossing of a
        # river, vacuum boundary, gate or institutional restriction.
        parent = anchor
        parent_node = anchor_node
        for index, (role, fr, en) in enumerate(
                [('local_district', 'Secteur local', 'Local district'), *ROLES[:target]]):
            pid = stable_id('place', wid, anchor_id, 'geographic-depth', role)
            nid = stable_id('hier', wid, pid, 'geographic-depth')
            if pid in by_id:
                raise ValueError('geographic_depth_identity_collision:' + pid)
            label = fr if french else en
            name = anchor_name + ' · ' + label
            summary = (
                f"{label} rattaché à {anchor_name} ; "
                "les personnes, ressources et pratiques relèvent du lieu parent."
                if french else
                f"{label} within {anchor_name}; people, resources and practices belong to the parent."
            )
            p = {'id': pid, 'name': name, 'kind': 'district' if index == 0 else 'site',
                 'summary': summary, 'tags': ['geographic_depth', role],
                 'parentPlaceId': parent['id'], 'anchorPlaceId': anchor_id,
                 'parentRegionId': anchor.get('parentRegionId') or anchor_id,
                 'spatialParentHierarchyId': nid, 'siteRole': role,
                 'routes': [], 'provenance': VERSION}
            # Do not propagate a barrier/river/pressure differential or
            # invent a new quantity of resources at a nested site.
            if explicit:
                p['physicalEnvironment'] = explicit
            node = _node_shell(
                node_id=nid, entity_id=pid, name=name,
                granularity=p['kind'], detail_level=DETAIL_REGIONAL,
                parent_spatial_id=parent_node['id'],
                local_seed=derive_local_seed(wid, nid, base_seed=seed),
                physical=physical, constraints_summary=summary,
                provenance=VERSION, profile=str(hierarchy.get('profile') or ''))
            link_id = stable_id('local-link', wid, parent['id'], pid)
            for a, b, na, nb in ((parent, p, parent_node, node), (p, parent, node, parent_node)):
                na.setdefault('links', []).append(_make_link(
                    to_node_id=nb['id'], to_entity_id=b['id'],
                    mode='local_passage', access_condition='ordinary_passage' if ordinary else 'unvalidated_local_access',
                    physical_constraint=physical, status=LINK_EXISTING if ordinary else LINK_PROPOSED,
                    kind='local_containment', synthetic=not ordinary))
                if ordinary:
                    a.setdefault('routes', []).append({
                        'toPlaceId': b['id'], 'to': b['name'],
                        'linkId': link_id, 'distance': '5 minutes',
                        'durationMinutes': 5, 'ordinaryUse': 'local_passage',
                        'accessCondition': 'ordinary_passage',
                        'destinationStatus': 'resolved', 'source': VERSION,
                        'travelSource': VERSION,
                    })
            places.append(p)
            nodes.append(node)
            by_id[pid] = p
            by_entity[pid] = node
            records.append({
                'placeId': pid, 'parentPlaceId': parent['id'], 'anchorPlaceId': anchor_id,
                'role': role, 'access': 'ordinary' if ordinary else 'proposed_only',
                'practiceIds': local_practices, 'economicAccountIds': local_accounts,
            })
            if index == 0:
                parent, parent_node = p, node
    if not records:
        return world
    geography = doc['categories']['geography']
    geography.setdefault('entries', []).extend(
        {'id': r['placeId'], 'label': by_id[r['placeId']]['name']} for r in records)
    doc['geographicDepth'] = {'version': VERSION, 'sitesPerAnchorTarget': target,
                               'sites': records, 'populationPolicy': 'anchor_aggregate_only'}
    hierarchy['spatialValidation'] = validate_hierarchy(doc)
    errors = validate_depth(doc)
    if errors:
        raise ValueError('geographic_depth_invalid:' + ';'.join(errors))
    from branch_demo.site_life import attach_site_life
    return attach_site_life(doc, language=language)

def validate_depth(world):
    depth = world.get('geographicDepth') or {}
    if not depth:
        return []
    places = {str(p['id']): p for p in world.get('places', []) if p.get('id')}
    nodes = {str(n['entityId']): n for n in (world.get('worldHierarchy') or {}).get('nodes', [])
             if n.get('entityId')}
    sites = depth.get('sites') or []
    errors = []
    seen = set()
    for r in sites:
        pid, parent, anchor = (r.get(k) for k in ('placeId', 'parentPlaceId', 'anchorPlaceId'))
        if pid in seen or not all(k in places and k in nodes for k in (pid, parent, anchor)):
            errors.append('duplicate_or_missing_site:' + str(pid))
            continue
        seen.add(pid)
        if places[pid].get('parentPlaceId') != parent or places[pid].get('anchorPlaceId') != anchor:
            errors.append('site_parent_mismatch:' + pid)
        if nodes[pid].get('parentSpatialId') != nodes[parent].get('id'):
            errors.append('hierarchy_parent_mismatch:' + pid)
        if parent != anchor and places[parent].get('anchorPlaceId') != anchor:
            errors.append('cross_anchor_parent:' + pid)
        for a,b in ((parent,pid),(pid,parent)):
            links = [x for x in places[a].get('routes', []) if x.get('toPlaceId') == b]
            expected = r.get('access') == 'ordinary'
            if bool(links) != expected or any(x.get('source') != VERSION for x in links):
                errors.append('local_route_mismatch:' + pid)
    if not (world.get('worldHierarchy') or {}).get('spatialValidation', {}).get('ok'):
        errors.append('invalid_hierarchy')
    from branch_demo.site_life import validate_site_life
    return errors + validate_site_life(world)

def context_for_depth(world, *, focus_ids=(), query='', limit=12):
    """Bounded GM/preparation projection; never an actor knowledge grant."""
    depth = world.get('geographicDepth') or {}
    sites = depth.get('sites') or []
    if not sites:
        return {}
    places = {str(p['id']): p for p in world.get('places', []) if p.get('id')}
    known = {str(x).casefold() for x in focus_ids if x}
    focus = {pid for pid, p in places.items() if pid.casefold() in known
             or str(p.get('name') or '').casefold() in known}
    anchors = {r['anchorPlaceId'] for r in sites if r['placeId'] in focus or r['anchorPlaceId'] in focus}
    tokens = set(re.findall(r'[^\W_]{3,}', str(query).casefold()))
    def score(r):
        p = places.get(r['placeId'], {})
        words = set(re.findall(r'[^\W_]{3,}', str(p.get('name') or '').casefold()))
        return (r['placeId'] not in focus, r['anchorPlaceId'] not in anchors,
                -len(tokens & words), r['role'] != 'local_district')
    # Stable ties preserve the stored role order, with one district per
    # anchor before peripheral sites when no specific place is in focus.
    selected = sorted(sites, key=score)[:max(1, min(int(limit), 24))]
    life = depth.get('siteLife') or {}
    activity_by_place = {r['placeId']: r for r in life.get('activities',[])}
    routine_counts = {}
    for routine in life.get('routines',[]):
        pid = routine['placeId']
        routine_counts[pid] = routine_counts.get(pid,0)+1
    result = []
    for r in selected:
        p = places[r['placeId']]
        result.append({'id': p['id'], 'name': p['name'], 'role': r['role'],
                       'parentId': r['parentPlaceId'], 'anchorId': r['anchorPlaceId'],
                       'anchorName': places[r['anchorPlaceId']]['name'],
                       'access': r['access'],
                       'practiceIds': r['practiceIds'][:4],
                       'economicAccountIds': r['economicAccountIds'][:4]})
        activity=activity_by_place.get(p['id'])
        if activity:
            result[-1]['activity'] = {'label':activity['activity'],
                'windowMinutes':[activity['startMinute'],activity['endMinute']],
                'practiceIds':activity['practiceIds'][:4],
                'accountIds':activity['accountIds'][:4],
                'scheduledPeopleCount':routine_counts.get(p['id'],0),
                'isPresenceProof':False}
    network=world.get('regionalNetwork')
    regional={}
    if isinstance(network,dict):
        # A bounded summary of sealed baseline routes, not live permissions.
        routes=sorted(network.get('routes',[]),key=lambda r: (
            not bool({r['fromPlaceId'],r['toPlaceId']} & (focus|anchors)),r['id']))
        regional={'version':network.get('version'),'storedRouteCount':len(routes),
                  'routes':[{'id':r['id'],'fromId':r['fromPlaceId'],'toId':r['toPlaceId'],
                     'fromName':places[r['fromPlaceId']]['name'],'toName':places[r['toPlaceId']]['name'],
                     'mode':r['mode'],'durationMinutes':r['durationMinutes'],'basis':r['basis'],
                     'practiceIds':r['practiceIds'][:4]} for r in routes[:6]],
                  'rule':'Sealed route baseline, not current passage permission. Check effective access at play time.'}
    return {'version': VERSION, 'storedSiteCount': len(sites),
            **({'regionalNetwork':regional} if regional else {}),
            **({'storedActivityCount':len(activity_by_place),'storedRoutineCount':len(life.get('routines',[]))} if life else {}),
            'focusIds': sorted(focus), 'locations': result,
            'rule': ('Local sites share their anchor population and economy. Ordinary access is a baseline local link, '
                     'not proof of current permission or a crossing between anchors. Proposed access is not traversable. '
                     'Use exact location IDs; do not make a local site an independent settlement or invent a stock or witness. '
                     'Routines are schedules, not established presence. GM/preparation information is not automatic actor knowledge.')}
