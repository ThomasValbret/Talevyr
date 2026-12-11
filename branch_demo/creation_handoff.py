"""Explicit author customization and compact generation handoff.

No code, provider settings, source claims or world laws can be supplied here.
The selected pack stays authoritative for its family and narrative doctrine.
"""
from copy import deepcopy
import json

OPTION_KEYS={'attributes','skills','actionSkills','classless','attributeLabels'}
CREATION_KEYS={'min','max','step','budget','growth','primaryMin','secondaryMin'}

def customize_pack(pack, customization):
    from branch_demo.content import build_inline_pack
    from branch_demo.rules_profiles import canonical_rules_profile
    from branch_demo.rule_systems import modular_bands
    if not isinstance(customization,dict) or set(customization)-{'characterOptions','characterCreation','modularResolution'}:
        raise ValueError('Personnalisation de règles non autorisée.')
    if len(json.dumps(customization,allow_nan=False))>24000:
        raise ValueError('Personnalisation de règles trop longue.')
    raw=deepcopy(pack.raw)
    game=deepcopy(pack.game)
    if 'characterOptions' in customization:
        options=customization['characterOptions']
        if not isinstance(options,dict) or set(options)-OPTION_KEYS:
            raise ValueError('Options mécaniques non autorisées.')
        # Strict schema for these options is enforced by character_rules.catalog/template.
        if 'attributeLabels' in options and (not isinstance(options['attributeLabels'],dict)
                or len(options['attributeLabels'])>16 or any(not isinstance(v,str) or not v.strip() or len(v)>100 for v in options['attributeLabels'].values())):
            raise ValueError('Libellés de caractéristiques invalides.')
        game['characterOptions']={**(game.get('characterOptions') or {}),**deepcopy(options)}
    if 'characterCreation' in customization:
        creation=customization['characterCreation']
        if not isinstance(creation,dict) or set(creation)-CREATION_KEYS or any(type(v) is not int for v in creation.values()):
            raise ValueError('Paramètres de création invalides.')
        game['characterCreation']={**(game.get('characterCreation') or {}),**deepcopy(creation)}
    if 'modularResolution' in customization:
        game['modularResolution']=deepcopy(customization['modularResolution'])
        modular_bands(game,canonical_rules_profile(pack)['family'])
    raw['game']=game
    return build_inline_pack('ruleset',raw,fallback_id=pack.id,fallback_title=pack.title)

def world_authority(state, world):
    """Distinguish selected inputs from accepted backstage facts."""
    snapshot=(((state.get('content') or {}).get('world') or {}).get('gameSnapshot') or {})
    frame=snapshot.get('frame') or {}
    physical=(world.get('milieuFacts') or {}) if world else (snapshot.get('milieuFacts') or {})
    choices=world.get('constraints') or frame
    result={'stage':'accepted_world' if world else 'selected_pack',
            'choices':{k:deepcopy(choices[k]) for k in ('genre','era','techLevel','magicLevel','tone','secrecy','extent','complexityLevel') if k in choices}}
    if physical.get('physicalEnvironment'):
        prov=(physical.get('fieldProvenance') or {}).get('physicalEnvironment') or {}
        result['physicalEnvironment']={'value':physical['physicalEnvironment'],
            'tier':prov.get('tier') or ('author' if physical.get('authorProvided') else 'unspecified'),
            'source':prov.get('source') or physical.get('source')}
    if not world:
        result['startingLocations']=[str(x)[:160] for x in snapshot.get('startingLocations',[])[:12] if isinstance(x,str)]
        result['rule']='Selected pack and explicit author facts constrain the proposal; no world seal exists yet. Do not infer physical facts from genre.'
        return result
    store=state.get('worldPrep') or {}
    result.update(worldId=world.get('worldId'),worldVersionId=store.get('worldVersionId'),
                  baselineFingerprint=store.get('worldContentFingerprint'))
    def select(rows, fields, limit=8):
        rows=[r for r in rows if isinstance(r,dict)]
        rows.sort(key=lambda r:(not str(r.get('source') or '').startswith('provider_'),str(r.get('id') or '')))
        return [{k:(r[k][:320] if isinstance(r[k],str) else deepcopy(r[k]))
                 for k in fields if k in r} for r in rows[:limit]]
    result['institutions']=select(world.get('institutions',[]),('id','name','placeId','agenda','summary','source'))
    # Studio timeline rows use text; accepted foundry beats use label.
    # Normalize only the prompt projection, preserving the sealed document.
    history=[]
    for entry in ((world.get('categories') or {}).get('history') or {}).get('entries',[]):
        row=entry if isinstance(entry,dict) else {'label':entry} if isinstance(entry,str) else {}
        label=next((row[k].strip() for k in ('label','text','title','name')
                    if isinstance(row.get(k),str) and row[k].strip()),None)
        if label:
            history.append({**row,'label':label})
    result['history']=select(history,('id','label','kind','age','impact','source'))
    result['pressures']=select((world.get('presentState') or {}).get('pressures',[]),('id','text','source'))
    critique=(world.get('creativeProvenance') or {}).get('creativeCritique') or {}
    if critique.get('revisedSummary'):
        result['critiqueSummary']=str(critique['revisedSummary'])[:600]
    result['rule']='Accepted backstage facts and pressures, not actor knowledge or executed events. Baseline fingerprint identifies the seal; current overlays may differ.'
    return result


def generation_context(state, *, world_only=False):
    """The same accepted catalog and pack snapshot used by mechanical execution.

    No biographies, private objectives, provider settings or hidden facts.
    """
    from branch_demo.open_situations import activities
    cfg=state.get('config') or {}
    intent=cfg.get('launchIntent') or {}
    rules=(state.get('content') or {}).get('ruleset') or {}
    catalog=state.get('characterCatalog') or {}
    game=rules.get('gameSnapshot') or {}
    # Use the authoritative compiled sheet's effective family and attributes.
    actors=state.get('actors') or {}
    sheet=next((a['rulesSheet'] for b in ('humans','aiPlayers','npcs') for a in actors.get(b,[])
                if isinstance(a.get('rulesSheet'),dict) and a['rulesSheet'].get('family')), {})
    from branch_demo.world_prep_contract import accepted_world_document, accepted_scenario_document
    from branch_demo.geographic_depth import context_for_depth
    world = accepted_world_document(state) or {}
    # A world author must not inherit the bootstrap scenario's scene focus.
    scenario = {} if world_only else (accepted_scenario_document(state) or {})
    scene = {} if world_only else (state.get('scene') or {})
    focus = [] if world_only else [scene.get('locationId'), scene.get('location'), *(scenario.get('regionPlaceIds') or [])]
    depth = context_for_depth(world, focus_ids=focus, limit=12)
    return {'version':'generation_handoff_v1','activities':activities(state),
            'worldAuthority':world_authority(state,world),
            **({'geographicDepth': depth} if depth else {}),
            'campaignMode':cfg.get('campaignMode','autonomous_scenario'),
            'durationMinutes':cfg.get('sessionDurationMinutes'),
            'openingStyle':cfg.get('openingStyle'),
            'worldComplexity':cfg.get('worldComplexity') or intent.get('worldComplexity'),
            'generationProfile':intent.get('generationProfile'),
            'characterCreation':{'startingLevel':cfg.get('startingLevel',1),
                'allocationMode':cfg.get('characterAllocationMode','point_buy'),
                'classlessAvailable':any(r.get('classless') for r in catalog.get('roles',[]))},
            'rules':{'id':rules.get('id'),'family':sheet.get('family'),
                'attributes':[{k:a.get(k) for k in ('id','name','stat','min','max','step','description') if k in a}
                              for a in sheet.get('attributes',[])],
                'skills':[{k:s.get(k) for k in ('id','name','stat','attributeId','description') if k in s}
                          for s in sheet.get('skills',[])],
                'actionSkills':deepcopy(catalog.get('actionSkills') or {}),
                'modularResolution':deepcopy((sheet.get('ruleGame') or {}).get('modularResolution')),
                'creationParameters':deepcopy(game.get('characterCreation') or {})},
            'rule':'Use these accepted mechanics and choices as data. Do not invent capabilities, change thresholds, force the selected activities, or reinterpret game rules as world laws.'}

def allowed_skill_ids(state):
    return {s['id'] for s in (state.get('characterCatalog') or {}).get('skills',[]) if s.get('id')}
