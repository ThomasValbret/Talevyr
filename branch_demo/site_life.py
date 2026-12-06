"""Prepared site routines and live, non-additive local contact projections.

A routine is a candidate for an as-yet uninstantiated person, not a movement
receipt. Once a person is on the actor roster, their established position wins.
Neither a visit nor a routine creates residents, stock, permissions or knowledge.
"""
from copy import deepcopy
from branch_demo.table_intents import normalized

VERSION = 'site_life_v1'
PRACTICE_ROLES = {
    'coordination': {'allocate'}, 'exchange': {'exchange'},
    'work': {'household', 'use'}, 'repair': {'household'},
    'meeting': {'exchange'}, 'learning': {'use'},
}
WINDOWS = {
    'meeting': (480, 720), 'coordination': (480, 720),
    'exchange': (480, 720), 'work': (480, 1020),
    'rest': (1080, 1320), 'storage': (480, 1020),
    'repair': (480, 1020), 'learning': (840, 1080), 'shared': (840, 1200),
}
ACTIVITIES = {
    'meeting': ('rencontres et échanges de nouvelles', 'meetings and news'),
    'coordination': ('concertation sur les usages', 'coordination of practices'),
    'exchange': ('échanges selon les usages locaux', 'exchange under local practices'),
    'work': ('activités liées aux moyens de subsistance', 'livelihood activities'),
    'rest': ('repos et conversations informelles', 'rest and informal conversation'),
    'storage': ('rangement et préparation', 'storage and preparation'),
    'repair': ('entretien des installations', 'maintenance'),
    'learning': ('transmission de savoir-faire', 'sharing skills'),
    'shared': ('activités communes', 'shared activities'),
    'local_district': ('circulation entre les sites', 'circulation between sites'),
}

def _rows(world):
    depth=world.get('geographicDepth') or {}
    return {r['placeId']:r for r in depth.get('sites',[])}, depth.get('siteLife') or {}

def attach_site_life(world, *, language='fr'):
    sites,life=_rows(world)
    if not sites or life:
        return world
    doc=deepcopy(world)
    region=doc.get('inhabitedRegion') or {}
    practices={p['id']:p for p in region.get('ordinaryPractices',[]) if p.get('id')}
    accounts={a['id']:a for a in (doc.get('economicModel') or {}).get('accounts',[]) if a.get('id')}
    french=str(language).startswith('fr')
    activities=[]
    for pid,s in sorted(sites.items()):
        role=s['role']
        ps=[ident for ident in s.get('practiceIds',[]) if ident in practices
            and practices[ident].get('placeId')==s['anchorPlaceId']
            and practices[ident].get('dependencyKind') in PRACTICE_ROLES.get(role,set())]
        ac=[ident for ident in s.get('economicAccountIds',[]) if ident in accounts
            and accounts[ident].get('placeId')==s['anchorPlaceId']
            and (accounts[ident].get('practiceId') in ps
                 or role in {'exchange','storage','work','repair'})]
        start,end=WINDOWS.get(role,(0,1440))
        activities.append({'placeId':pid,'anchorPlaceId':s['anchorPlaceId'],
            'role':role,'activity':ACTIVITIES[role][0 if french else 1],
            'startMinute':start,'endMinute':end,'practiceIds':ps,'accountIds':ac,
            'provenance':'procedural_activity_hypothesis'})
    by_site={r['placeId']:r for r in activities}
    schedules=[]
    used=set()
    # Distribute written residents, not the aggregate headcount. Match an
    # established practice first; otherwise distribute across ordinary sites.
    for anchor in sorted({s['anchorPlaceId'] for s in sites.values()}):
        options=[r for r in activities if r['anchorPlaceId']==anchor
                 and r['role']!='local_district' and sites[r['placeId']]['access']=='ordinary']
        options.sort(key=lambda r:(r['startMinute'],r['role'],r['placeId']))
        people=sorted((p for p in region.get('inhabitants',[]) if p.get('placeId')==anchor
                       and p.get('id')),key=lambda p:p['id'])
        for i,p in enumerate(people):
            if not options or p['id'] in used:
                continue
            roles={r.get('practiceId') for r in p.get('practiceRoles',[])}
            ranked=[r for r in options if roles.intersection(r['practiceIds'])]
            r=(ranked or options)[i%len(ranked or options)]
            used.add(p['id'])
            schedules.append({'characterId':p['id'],'homePlaceId':anchor,
                'placeId':r['placeId'],'startMinute':r['startMinute'],'endMinute':r['endMinute'],
                'basis':'existing_practice_role' if ranked else 'local_routine_hypothesis'})
    doc['geographicDepth']['siteLife']={'version':VERSION,'activities':activities,
        'routines':schedules,'populationPolicy':'existing_written_people_only',
        'economyPolicy':'references_to_anchor_accounts_only'}
    errors=validate_site_life(doc)
    if errors:
        raise ValueError('site_life_invalid:'+';'.join(errors))
    return doc

def validate_site_life(world):
    sites,life=_rows(world)
    if not life:
        return []
    errors=[]
    region=world.get('inhabitedRegion') or {}
    people={p['id']:p for p in region.get('inhabitants',[]) if p.get('id')}
    practices={p['id']:p for p in region.get('ordinaryPractices',[]) if p.get('id')}
    accounts={a['id']:a for a in (world.get('economicModel') or {}).get('accounts',[]) if a.get('id')}
    acts={}
    for r in life.get('activities',[]):
        pid=r.get('placeId'); s=sites.get(pid) or {}
        anchor=s.get('anchorPlaceId')
        if not s or pid in acts or r.get('anchorPlaceId')!=anchor or r.get('role')!=s.get('role'):
            errors.append('invalid_site_activity:'+str(pid))
        if not 0<=r.get('startMinute',-1)<r.get('endMinute',-1)<=1440:
            errors.append('invalid_activity_window:'+str(pid))
        for key,index in (('practiceIds',practices),('accountIds',accounts)):
            if any(index.get(i,{}).get('placeId')!=anchor for i in r.get(key,[])):
                errors.append('foreign_site_reference:'+str(pid))
        acts[pid]=r
    if set(acts)!=set(sites):
        errors.append('missing_site_activity')
    seen=set()
    for r in life.get('routines',[]):
        cid=r.get('characterId'); pid=r.get('placeId'); home=r.get('homePlaceId')
        s=sites.get(pid) or {}; a=acts.get(pid) or {}
        if (cid in seen or people.get(cid,{}).get('placeId')!=home or
                s.get('anchorPlaceId')!=home or s.get('access')!='ordinary' or
                not a or not a['startMinute']<=r.get('startMinute',-1)<r.get('endMinute',-1)<=a['endMinute']):
            errors.append('invalid_site_routine:'+str(cid))
        seen.add(cid)
    return errors

def resolve_site(world, place_id='', place_name=''):
    sites,life=_rows(world)
    if not life:
        return ''
    from branch_demo.local_travel import _index, _resolve
    places,_=_index(world)
    pid=_resolve(places,place_id) or _resolve(places,place_name)
    return pid if pid in sites else ''

def _minute(state):
    runtime=(state or {}).get('worldContinuityRuntime') or {}
    clock=runtime.get('clock') or {}
    return int(clock.get('minuteOfDay',(int(runtime.get('startMinuteOfDay',480))+
                  int(clock.get('elapsedMinutes',0)))%1440))%1440

def site_context(world, state=None, *, place_id='', place_name='', limit=4, include_economy=True):
    """Read-only GM projection. Routines are not observations or roster moves."""
    pid=resolve_site(world,place_id,place_name)
    if not pid:
        return {}
    state=state or {}
    sites,life=_rows(world)
    from branch_demo.local_travel import _index, _resolve, _path, _blocked
    places,_=_index(world)
    s=sites[pid]; anchor=s['anchorPlaceId']
    activity=next(r for r in life['activities'] if r['placeId']==pid)
    minute=_minute(state)
    active=activity['startMinute']<=minute<activity['endMinute']
    region=world.get('inhabitedRegion') or {}
    people={p['id']:p for p in region.get('inhabitants',[]) if p.get('id')}
    actors={p['id']:p for p in (state.get('actors') or {}).get('npcs',[]) if p.get('id')}
    actual=[]; candidates=[]
    for cid,p in people.items():
        actor=actors.get(cid)
        if actor is None:
            continue
        if str(actor.get('lifeStatus') or '').casefold() in {'dead','absent','missing','destroyed'}:
            continue
        loc=_resolve(places,actor.get('currentLocationId')) or _resolve(places,actor.get('currentLocation'))
        if loc==pid:
            routine_status = (((state.get('worldContinuityRuntime') or {}).get('npcs') or {}).get(cid) or {}).get('siteRoutine') or {}
            actual.append({'characterId':cid,'characterName':p['name'],
                'occupation':p.get('occupation'),'presenceSource':'established_actor_position',
                **({'routineStatus':routine_status['status']} if routine_status.get('status') else {})})
    if active and not _blocked(state,target=pid) and _path(state,places,sites,anchor,pid):
        for r in life['routines']:
            cid=r['characterId']
            if r['placeId']!=pid or cid in actors or cid not in people or not r['startMinute']<=minute<r['endMinute']:
                continue
            p=people[cid]
            candidates.append({'characterId':cid,'characterName':p['name'],
                'occupation':p.get('occupation'),'presenceSource':'scheduled_candidate'})
    facts=[]
    if include_economy and activity['accountIds']:
        from branch_demo.material_economy import economic_facts
        ids=set(activity['accountIds'])
        facts=[{'id':f['id'],'summary':f['summary'],'values':f['values']}
               for f in economic_facts(world,state) if f['id'] in ids][:4]
    return {'version':VERSION,'placeId':pid,'placeName':places[pid]['name'],
            'anchorPlaceId':anchor,'minuteOfDay':minute,'activity':activity['activity'],
            'activityWindow':[activity['startMinute'],activity['endMinute']],'activityScheduledNow':active,
            'practiceIds':activity['practiceIds'],'accountIds':activity['accountIds'],
            'anchorEconomicFacts':facts,'present':actual[:limit],
            'scheduledCandidates':candidates[:limit],
            'rule':'GM only. A scheduled candidate is eligible for contact, not observed presence. Established actor position overrides routine. Accounts belong to the anchor, not stock at this site. No automatic knowledge, authority, transfer or extra residents.'}

def contact_candidates(world,state,*,place_id='',place_name=''):
    context=site_context(world,state,place_id=place_id,place_name=place_name,
                         limit=10000,include_economy=False)
    if not context:
        return None
    return context['present']+context['scheduledCandidates']

def person_available(world,state,character_id,place_id):
    candidates=contact_candidates(world,state,place_id=place_id)
    return candidates is None or any(p['characterId']==character_id for p in candidates)
