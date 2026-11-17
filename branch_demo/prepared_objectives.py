"""Optional authored material objectives, validated before preparation acceptance.
References describe possible future effects; they never create world facts.
"""
from copy import deepcopy
import json
import re
from branch_demo.canonical_consequences import canonical_requirement_valid

SOURCE='accepted_scenario_plan'

def validate(state, raw):
    supplied='completionRequirements' in raw or 'consequenceReferences' in raw
    if not supplied:return None
    requirements=raw.get('completionRequirements',[])
    references=raw.get('consequenceReferences',[])
    if not isinstance(requirements,list) or not isinstance(references,list) or len(requirements)>8 or len(references)>8:
        raise ValueError('Objectif préparé invalide : conditions et références doivent être des listes limitées à huit éléments.')
    actors={a.get('id')for rows in (state.get('actors')or{}).values() if isinstance(rows,list) for a in rows if isinstance(a,dict)}
    places={p.get('id') for p in (state.get('campaignFrame')or{}).get('locations',[]) if isinstance(p,dict)}
    refs={}
    for r in references:
        if not isinstance(r,dict) or set(r)!={'family','consequenceId','locationId','label'} or r.get('family')!='location_state':
            raise ValueError('Référence matérielle préparée invalide : seules identité, famille, lieu et désignation sont autorisés.')
        cid=r['consequenceId']
        if not isinstance(cid,str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',cid) or len(cid)>80 or cid in refs:
            raise ValueError('Référence matérielle préparée invalide : identité stable unique requise.')
        if not isinstance(r['locationId'],str) or r['locationId'] not in places:
            raise ValueError('Référence matérielle préparée invalide : le lieu doit appartenir au cadre accepté.')
        if not isinstance(r['label'],str) or not r['label'].strip() or len(r['label'])>160:
            raise ValueError('Référence matérielle préparée invalide : désignation lisible requise.')
        refs[cid]=deepcopy(r)
    used=set();fields=set()
    for r in requirements:
        if not canonical_requirement_valid(r) or r['family']!='location_state' or r['consequenceId'] not in refs:
            raise ValueError('Condition préparée invalide : une référence matérielle définie est requise.')
        known=r.get('knownByActorId')
        if known and known!='$actor' and known not in actors:
            raise ValueError('Condition préparée invalide : périmètre de connaissance non reconnu.')
        key=(r['consequenceId'],r['field'])
        if key in fields:raise ValueError('Condition préparée invalide : critères dupliqués ou contradictoires.')
        fields.add(key);used.add(r['consequenceId'])
    if used!=set(refs) or (requirements and not str(raw.get('objective')or'').strip()):
        raise ValueError('Objectif préparé invalide : chaque référence doit être reliée à une condition et à un objectif explicite.')
    return {'version':1,'source':SOURCE,'objective':str(raw.get('objective')or'').strip(),
            'requirements':deepcopy(requirements),'references':list(refs.values())}

def install(state, contract):
    scene=state.setdefault('scene',{})
    if contract is None:
        invalidate(state)
        return
    from branch_demo.campaign_frame import fingerprint
    contract=deepcopy(contract);contract['inputFingerprint']=fingerprint(state,'scenario_plan')
    scene['completionRequirements']=deepcopy(contract['requirements'])
    scene['preparedObjective']=contract

def invalidate(state):
    scene=state.get('scene')or{}
    if (scene.get('preparedObjective')or{}).get('source')==SOURCE:
        scene.pop('completionRequirements',None);scene.pop('preparedObjective',None)

def gm_context(state):
    contract=(state.get('scene')or{}).get('preparedObjective')or{}
    if contract.get('source')!=SOURCE:return ''
    return ('Accepted objective effect references (authoring contract, NOT acquired facts or character knowledge):\n'
            +json.dumps(contract,ensure_ascii=False)+'\nIf a resolved material effect is established, use the corresponding stable consequenceId and locationId. '
            'Do not claim completion from an attempt, partial result or this planned reference alone. Never change the accepted objective conditions.\n')
