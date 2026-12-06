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

def generation_context(state):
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
    scenario = accepted_scenario_document(state) or {}
    scene = state.get('scene') or {}
    focus = [scene.get('locationId'), scene.get('location'), *(scenario.get('regionPlaceIds') or [])]
    depth = context_for_depth(world, focus_ids=focus, limit=12)
    return {'version':'generation_handoff_v1','activities':activities(state),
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
