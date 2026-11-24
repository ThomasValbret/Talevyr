"""Small observational dependency contract, never a source of canonical state.
Safe to import in the portal and keyless engine: no database/application imports.
"""
from copy import deepcopy


def observations_from_projection(data, actor):
    state=data.get('state') or {};view=data.get('view') or {}
    roster={str(a.get('id')):a for rows in (state.get('actors') or {}).values() if isinstance(rows,list) for a in rows if isinstance(a,dict)}
    own=roster.get(str(actor),{})
    return {'sceneId':str((state.get('scene') or {}).get('id') or ''),
            'actorLocation':own.get('currentLocation'),
            'targets':{aid:{'location':a.get('currentLocation'),'presence':a.get('presence','present'),
                            'lifeStatus':a.get('lifeStatus','alive')} for aid,a in roster.items()}}


def dependencies_from_observations(observed, payload, kind):
    if kind=='private_question':return {}
    targets={str(payload.get(k) or '') for k in ('targetActorId','addressedToActorId')}
    return {'sceneId':observed.get('sceneId',''),'actorLocation':observed.get('actorLocation'),
            'targets':{aid:deepcopy((observed.get('targets') or {}).get(aid)) for aid in sorted(targets) if aid}}


def dependencies_from_projection(data, actor, payload, kind):
    return dependencies_from_observations(observations_from_projection(data,actor),payload,kind)
