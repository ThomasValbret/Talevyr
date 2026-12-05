"""Accepted launch components and preparation dependencies, never narrative inference."""
from copy import deepcopy
import hashlib
import json
from branch_demo.content import get_pack, list_catalog
from branch_demo.compatibility import _pack_theme
from branch_demo.world_continuity import location_id


def default_pack(kind, genre, anchors=(), randomize=False, rng=None):
    """Only unspecified components use defaults; authored hybrids remain possible."""
    theme = _pack_theme(anchors[0]) if anchors else {
        'fantasy':'fantasy', 'realistic':'urban_noir', 'science_fiction':'transhuman',
        'hard_science':'transhuman', 'cyberpunk':'transhuman', 'steampunk':'generic',
    }.get(genre, 'generic')
    candidates = [get_pack(kind, p['id']) for p in list_catalog()[kind]]
    aligned = [p for p in candidates if _pack_theme(p) == theme]
    if not aligned:
        aligned = [p for p in candidates if _pack_theme(p) == 'generic'] if anchors else []
    if not aligned:
        raise ValueError('Aucun composant de bibliothèque compatible : choisissez explicitement ce composant ou le mode généré.')
    if randomize and rng:
        return rng.choice(aligned)
    # Affinity breaks ties only WITHIN the compatible candidates.
    if anchors:
        from branch_demo.content import _affinity_tokens
        tokens = set().union(*(_affinity_tokens(p) for p in anchors))
        return max(aligned, key=lambda p: len(tokens & _affinity_tokens(p)))
    return aligned[0]


def accepted(config, intent, world, rules, cast, scenario, scene, actors):
    explicit = set(config['_explicitFields'] if '_explicitFields' in config else config.keys())
    packs = {'world':world, 'ruleset':rules, 'cast':cast, 'scenario':scenario}
    locations = []
    aliases = world.game.get('locationAliases') or {}
    for name in [scene['location'], *(world.game.get('startingLocations') or [])]:
        if not isinstance(name, str) or any(p['id']==location_id(name) for p in locations):continue
        locations.append({'id':location_id(name), 'name':name,
                          'aliases':[a for a in aliases.get(name, []) if isinstance(a,str)]})
    return {'version':1, 'choices':deepcopy(intent),
            'modeSource':'explicit' if 'scenarioMode' in explicit else 'default_library',
            'components':{k:{'id':p.id,'title':p.title,'source':'random' if (config.get('selectionModes') or {}).get(k)=='random' else 'explicit' if config.get(k+'Id') or isinstance(config.get('custom'+k.title()),dict) else ('procedural' if p.id.startswith('generated_') else 'compatible_default')} for k,p in packs.items()},
            'locations':locations, 'sceneLocationId':location_id(scene['location']),
            'characterDefaults':{a['id']:{'roleId':(a.get('characterBuild') or {}).get('roleId'), 'source':'explicit_template' if a['id'] in config.get('_authoredActorIds',[]) else 'generated_default_confirm_in_lobby'} for a in actors.get('humans',[])}}


def context(state):
    frame = deepcopy(state.get('campaignFrame'))
    if isinstance(frame, dict) and isinstance(frame.get('choices'), dict):
        frame['choices'].pop('historicalDossier', None)
    return {'accepted':frame,
            'characters':[{'id':a['id'],'profession':a.get('archetype'),'biography':a.get('biography'),'build':deepcopy(a.get('characterBuild'))} for a in state.get('actors',{}).get('humans',[])]}


def validate_opening(state, proposal):
    frame=state.get('campaignFrame')
    if not frame:return  # Older drafts retain their original contract; no retroactive rewrite.
    ref=proposal.get('raw',proposal).get('locationRef') or {}
    current=next(p for p in frame['locations'] if p['id']==frame['sceneLocationId'])
    if not isinstance(ref,dict) or ref.get('id')!=current['id']:
        raise ValueError('Lieu d’ouverture non validé : conservez la référence acceptée; un nouveau lieu demande une proposition puis une validation de cadre.')
    if ref.get('label') and ref['label'] not in [current['name'],*current['aliases']]:
        raise ValueError('Libellé de lieu non reconnu : choisissez le nom accepté ou un alias explicitement autorisé.')
    proposal['locationRef']=deepcopy(ref)


def fingerprint(state, task):
    content=state.get('content') or {}; frame=state.get('campaignFrame') or {}
    intent=((state.get('config') or {}).get('launchIntent') or {}) if isinstance(state.get('config'), dict) else {}
    if task=='world_context':
        # Physical world choices only — activityTypes (romance vs investigation) must not
        # invalidate an already accepted station / world document.
        value={
            'world': content.get('world'),
            'worldChoices': {
                'settingGenre': intent.get('settingGenre') or (frame.get('choices') or {}).get('settingGenre'),
                'era': intent.get('era') or (frame.get('choices') or {}).get('era'),
            },
        }
    elif task=='rules_context': value=content.get('ruleset')
    elif task=='scenario_plan':
        value={'world':content.get('world'),'rules':content.get('ruleset'),'scenario':content.get('scenario'),'choices':frame.get('choices')}
        # Preserve existing fingerprints for drafts without a brief. A new or
        # changed explicit brief invalidates only this plan and its dependants.
        brief=str((state.get('config') or {}).get('prepNotes') or '').strip()[:1500]
        if brief:value['tableBrief']=brief
        # Activity changes must refresh scenario prep while keeping the world stable.
        value['activityTypes']=list(intent.get('gameTypes') or (frame.get('choices') or {}).get('gameTypes') or [])
    else:
        value={'plan':fingerprint(state,'scenario_plan'),'cast':content.get('cast'),'characters':context(state)['characters']}
        if task=='opening_frame':value.update(location=frame.get('sceneLocationId'),style=state.get('config',{}).get('openingStyle'))
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def invalidate_changed(state):
    """Reuse existing checkpoint store/DAG; only pre-play dependent results are cleared."""
    if not state.get('campaignFrame') or state.get('lobby',{}).get('phase')=='in_play':return []
    prep=state.get('asyncPreparation') or {};tasks=prep.get('tasks') or {};artifacts=state.get('preparationArtifacts',{}).get('tasks',{})
    changed={k for k,a in artifacts.items() if a.get('inputFingerprint') and a['inputFingerprint']!=fingerprint(state,k)}
    if not changed:return []
    while True:
        dependents={k for k,t in tasks.items() if set(t.get('dependsOn') or []) & changed}
        if dependents<=changed:break
        changed |= dependents
    for k in changed:
        artifacts.pop(k,None)
        if k in tasks:tasks[k].update(status='queued',progress=0,executionStatus='inputs_changed',startedAt='',completedAt='',failureReason='',recoverable=False)
    prepared=state.get('preparedScenario') or {}
    for task,keys in {'scenario_plan':['providerScenarioPlan'], 'npc_and_cast':['providerNpcCast'], 'opening_frame':['providerOpeningFrame']}.items():
        if task in changed:
            for key in keys:prepared.pop(key,None)
    if 'scenario_plan' in changed:
        from branch_demo.prepared_objectives import invalidate
        invalidate(state)
    if 'opening_frame' in changed:
        opening=state.get('openingSceneFrame') or {}
        opening.pop('providerOverlay',None);opening.pop('providerBinding',None)
        opening['text']='Ouverture à reprendre après modification des choix confirmés.'
        opening['certainty']='awaiting_compatible_preparation'
        from branch_demo.engine import _replace_opening_scene_history_event
        _replace_opening_scene_history_event(state, opening)
        prepared['openingSceneFrame']=deepcopy(opening)
        if prepared.get('onboardingFrame'):prepared['onboardingFrame']=deepcopy(opening)
    # Keep worldPrep in the same invalidation path (no parallel orchestrator).
    if changed & {'world_context', 'scenario_plan'}:
        from branch_demo.world_prep_contract import invalidate_world_prep_steps
        invalidate_world_prep_steps(state, task_ids=sorted(changed & {'world_context', 'scenario_plan'}))
    prep.update(status='running',completedAt='')
    prep.setdefault('events',[]).append({'kind':'accepted_inputs_changed','tasks':sorted(changed),'summary':'Reprise des seules étapes dépendantes des choix modifiés.'})
    return sorted(changed)
