"""One action-centred live brief; diversity is authored before play, not a nudge loop.

Preparation may establish the initial facts before play. Live helpers never
choose actions or commit outcomes for a player.
"""
from copy import deepcopy
from difflib import SequenceMatcher
import json
import random
import re
import unicodedata


def _norm(value):
    text = unicodedata.normalize('NFKD', str(value or '').casefold())
    return ' '.join(re.findall(r'\w+', ''.join(c for c in text if not unicodedata.combining(c))))


def repeated_reply(candidate, previous):
    """Reject substantial copies, not recurring names or natural short replies."""
    current = _norm(candidate)
    if len(current.split()) < 12:
        return False
    for text in previous:
        old = _norm(text)
        if len(old.split()) < 12:
            continue
        if current == old:
            return True
        if min(len(current), len(old)) / max(len(current), len(old)) >= .8:
            if SequenceMatcher(None, current, old, autojunk=False).ratio() >= .9:
                return True
    return False


def recent_gm_replies(state):
    return [str(r.get('text') or '') for r in state.get('history', [])
            if isinstance(r, dict) and r.get('type') == 'gm'
            and (str(r.get('source') or '').startswith(('director_stack:', 'conversation_provider:')))
            and (r.get('details') or {}).get('messageClass') != 'service_notice'][-8:]


def generation_brief(state):
    """Independent dimensions, reproducible by seed; no prewritten plot or names."""
    rng = random.Random(str(state.get('seed', 0)) + ':scenario-authoring-v1')
    axes = {
        'centralActivity': ['repair or create something', 'mediate incompatible claims', 'care for someone or something',
                            'organise a collective endeavour', 'investigate an ordinary discrepancy',
                            'explore an unfamiliar practice or place', 'trade, perform or compete', 'return and settle unfinished business'],
        'socialStructure': ['cooperation with different priorities', 'a negotiation among peers', 'an institution divided internally',
                            'family or community obligations', 'strangers who need different things', 'a public undertaking with private stakes'],
        'uncertainty': ['an honest misunderstanding', 'a practical constraint', 'a disagreement over values',
                        'incomplete expertise', 'a contested responsibility', 'an unexpected opportunity'],
        'initialRole': ['invited participants', 'people already working here', 'returning acquaintances',
                        'visitors with personal business', 'volunteers', 'witnesses free to decline involvement'],
        'choiceCost': ['time and relationships', 'ownership and responsibility', 'trust and disclosure',
                       'resources and independence', 'loyalty and personal ambition', 'safety and a valued opportunity'],
    }
    brief = {key: rng.choice(values) for key, values in axes.items()}
    brief['openingStyle'] = state.get('preparedScenario', {}).get('openingStyle') or state.get('config', {}).get('openingStyle', 'standard')
    brief['authority'] = 'Creative suggestions only; explicit genre, player constraints and selected opening style take precedence.'
    brief['avoidDefaultPlot'] = 'Do not reuse a stock plot. Create a specific causal situation grounded in this world, with independent character interests and genuinely optional opportunities.'
    return brief


def authoring_request(state, payload):
    if state.get('config', {}).get('scenarioMode') != 'generate':
        return payload
    payload = deepcopy(payload)
    payload['creativeBrief'] = generation_brief(state)
    payload['scenario'] = {'mode': 'generate', 'instruction': 'Author a new scenario from the world, rules and actual party. No bootstrap plot is canon.'}
    payload.pop('localCompiledSeed', None)
    # The campaign frame carries accepted geographical IDs, but also preview
    # scenario titles and generated biographies. Keep the former, not the latter.
    frame_context = payload.get('campaignFrame')
    if isinstance(frame_context, dict):
        frame = frame_context.get('accepted')
        if isinstance(frame, dict) and isinstance(frame.get('components'), dict):
            frame['components'].pop('scenario', None)
        authored = set((state.get('config') or {}).get('_authoredActorIds') or [])
        for character in frame_context.get('characters', []):
            if isinstance(character, dict) and character.get('id') not in authored:
                character.pop('biography', None)
                # Full builds can embed provisional scenario bonds.
                character.pop('build', None)
    payload['partyContract'] = {k: v for k, v in payload.get('partyContract', {}).items()
                                if k in ('mechanicalRoster', 'partySize', 'partySizeBand')}
    for row in payload['partyContract'].get('mechanicalRoster', []):
        row.pop('publicBond', None)
    notes = state.get('lobby', {}).get('bioNotes', {})
    payload['playerAuthoredBiographies'] = [
        {'id': claim['actorId'], 'biography': str(notes[claim['seatId']])[:1600]}
        for claim in state.get('tableSync', {}).get('seatClaims', [])
        if claim.get('actorId') and notes.get(claim.get('seatId'))
        and not state.get('config', {}).get('imposedCharacters')]
    # Generated preview biographies contain the old local hook. Player-written
    # biographies are not in charactersToPrepare and must never be erased.
    for row in payload.get('charactersToPrepare', []):
        row.pop('biography', None)
    payload['requiredJsonShape'].update({
        'hiddenTruth': 'the causal situation behind this scenario, consistent with every lead; no compulsory conspiracy',
        'objective': 'a concrete initial opportunity, not an obligation or prescribed ending',
        'openingLocation': 'copy the accepted opening place name or an explicitly approved alias from campaignFrame; describe a specific spot within it in openingPressure, not in the place name',
        'leadWeb': [{'id': 'stable id', 'playerView': 'a concrete accessible fact or opportunity',
                     'hiddenMeaning': 'how it fits the actual situation', 'front': 'existing front name'}],
    })
    payload['hardConstraints'].extend([
        'For a structured openSituation, fronts and beats are optional; do not manufacture opposition, a clue ladder or escalation. Otherwise keep legacy material compact. Keep knowledge entries grounded and do not invent facts.',
        'Each character brief needs a distinct past event, local relationship and personal stake; avoid giving everyone the same mission in different words.',
        'Every significant choice must change a named relationship, access, possession, obligation or situation. Include refusal and alternative approaches; no predetermined ending.',
        'Openings may be ordinary, joyful, social, practical or uncertain. Tension is optional unless explicitly requested. An unchosen hook may remain unused.',
    ])
    return payload


_SCENARIO_PROMPT_SEGMENTS = ('campaignFrameText', 'campaignFoundryText', 'scenarioFrame', 'scenarioGenerationPlanText', 'beatSeedKitText')
_SCENARIO_PROMPT_COMPOSITES = ('gmMasterPrompt', 'narratorPrompt', 'campaignGenesisPrompt', 'perceptionPrompt', 'gmAssistPrimer')


def bind_bootstrap_scenario_prompts(dossier, prepared, custom_sections):
    """Attest compiled derivatives; explicit prompt overrides remain authored."""
    from branch_demo.characters import private_frame_hash
    authored = any(value and key != 'prepNotes' for key, value in custom_sections.items())
    dossier['bootstrapScenarioPromptBinding'] = {
        'source': 'bootstrap_prompt_dossier_v1',
        'summaryHash': private_frame_hash(prepared.get('summary')),
        'segments': {key: private_frame_hash(dossier.get(key)) for key in _SCENARIO_PROMPT_SEGMENTS},
        'composites': {key: {'hash': private_frame_hash(dossier.get(key)), 'authored': authored} for key in _SCENARIO_PROMPT_COMPOSITES},
    }


def refresh_accepted_scenario_prompts(state, plan, *, successor=False):
    """Refresh unchanged server-compiled scenario parts, never played history."""
    if not successor and (state.get('config', {}).get('scenarioMode') != 'generate' or state.get('lobby', {}).get('phase') == 'in_play' or int(state.get('turn') or 0) > 0):
        return []
    from branch_demo.characters import private_frame_hash
    dossier = state.get('promptDossier') or {}
    binding = dossier.get('bootstrapScenarioPromptBinding') or {}
    if binding.get('source') != 'bootstrap_prompt_dossier_v1':
        return []  # Never invent provenance for existing campaigns/drafts.
    prepared = state.get('preparedScenario') or {}
    raw = plan.get('raw') or {}
    summary = '\n'.join(filter(None, [str(plan.get('summary') or ''),
        'Hidden truth: ' + str(raw.get('hiddenTruth') or ''),
        'Lead web: ' + '; '.join(str(r.get('id') or '') + ': ' + str(r.get('playerView') or '') for r in prepared.get('leadWeb', [])),
        'Fronts: ' + '; '.join(str(r.get('name') or '') for r in prepared.get('fronts', []))]))
    situation = plan.get('openSituation') or {}
    source = 'local_current_world' if successor else 'accepted_provider_plan'
    if situation.get('status') in {'structured_proposal','local_current_world'}:
        summary = 'Open situation (optional prepared material, not acquired facts): ' + situation['premise']
    if binding.get('summaryHash') == private_frame_hash(prepared.get('summary')):
        prepared['summary'] = summary
        binding['summaryHash'] = private_frame_hash(summary)
    scene = state.get('scene') or {};cfg = state.get('config') or {}
    replacements = {
        'campaignFrameText': 'Campaign frame: ' + str(plan.get('title') or '') + '; openingStyle=' + str(cfg.get('openingStyle') or 'standard') + '; source=' + source + '.',
        'campaignFoundryText': summary,
        'scenarioFrame': '\n'.join([
            'Campaign: ' + str((state.get('content', {}).get('world') or {}).get('title') or '') + ' / ' + str(plan.get('title') or ''),
            'Objective: ' + str(scene.get('objective') or ''), 'Danger: ' + str(scene.get('danger') or ''),
            'Location: ' + str(scene.get('location') or ''), 'Prepared scenario: ' + str(plan.get('summary') or ''),
            'Opening frame: ' + str((state.get('openingSceneFrame') or {}).get('text') or ''),
            'Prep notes: ' + str(cfg.get('prepNotes') or '')]),
        'scenarioGenerationPlanText': json.dumps({k: plan.get(k) for k in ('title', 'summary', 'fronts', 'beats', 'npcHooks')}, ensure_ascii=False),
        'beatSeedKitText': '',
    }
    eligible = {key: (dossier[key], value) for key, value in replacements.items()
                if key in dossier and binding.get('segments', {}).get(key) == private_frame_hash(dossier[key])}
    archived = {}
    for key, origin in binding.get('composites', {}).items():
        if key not in _SCENARIO_PROMPT_COMPOSITES or origin.get('authored') or origin.get('hash') != private_frame_hash(dossier.get(key)):
            continue
        value = dossier[key]
        for old, new in sorted(eligible.values(), key=lambda row: len(row[0]), reverse=True):
            if old:value = value.replace(old, new)
        if value != dossier[key]:
            archived[key] = dossier[key];dossier[key] = value;origin['hash'] = private_frame_hash(value)
    for key, (old, new) in eligible.items():
        if old != new:archived[key] = old
        dossier[key] = new;binding['segments'][key] = private_frame_hash(new)
    if archived:
        state.setdefault('preparationArtifacts', {}).setdefault('events', []).append({'kind': 'bootstrap_scenario_prompts_refreshed', 'source': source, 'archived': archived, 'authoredOrEditedPromptsPreserved': [key for key in _SCENARIO_PROMPT_COMPOSITES if key not in archived]})
    return list(archived)


def replace_generated_plan(state, plan):
    """Replace bootstrap fiction atomically; authored catalogue scenarios stay intact."""
    if state.get('config', {}).get('scenarioMode') != 'generate':
        return
    if state.get('lobby', {}).get('phase') == 'in_play' or int(state.get('turn') or 0) > 0:
        raise ValueError('Le scénario ne peut plus être remplacé après le début de la partie.')
    raw = plan.get('raw') or {}
    truth = str(raw.get('hiddenTruth') or '').strip()
    leads = [deepcopy(r) for r in raw.get('leadWeb', []) if isinstance(r, dict) and str(r.get('playerView') or '').strip()]
    situation = plan.get('openSituation') or {}
    if situation.get('status') == 'structured_proposal':
        # No mandatory secret or investigation for a genuinely open situation.
        truth = situation['premise']
        leads = [{'id':h['id'],'playerView':h['offer'],'hiddenMeaning':h['possibleChange'],
                  'lane':h['channel'],'front':''} for h in situation['handles']]
    if not truth or len(leads) < 2 or not str(raw.get('objective') or '').strip():
        raise ValueError('Le scénario généré doit contenir une situation cohérente, un objectif et au moins deux pistes concrètes. Relancez la préparation.')
    from branch_demo.prepared_objectives import validate, install
    objective_contract = validate(state, raw)
    from branch_demo.characters import invalidate_bootstrap_private_frames
    invalidate_bootstrap_private_frames(state)
    prepared = state['preparedScenario']
    prepared.update(hiddenTruth=truth, leadWeb=leads[:6], fronts=deepcopy(plan.get('fronts') or []),
                    narrativeBeats=[{'name': r['label'], 'purpose': r['purpose']} for r in plan.get('beats', [])],
                    visibleHook=plan.get('summary', ''), opening=plan.get('openingPressure', ''),
                    providerSummary=plan.get('summary', ''),
                    hiddenArchitecture={'truthCore': truth, 'publicMask': plan.get('summary', '')},
                    revelationLadder=[], contingencyRoutes=[], entryFrames=[], beatSeedKit={},
                    activeFront=deepcopy((plan.get('fronts') or [{}])[0]),
                    activeBeat=deepcopy((plan.get('beats') or [{}])[0]))
    if situation.get('status') == 'structured_proposal':
        prepared['openSituation'] = deepcopy(situation)
    prepared.pop('deferredOpeningPressure', None)
    prepared['scenarioGenerationPlan'] = {'providerOverlay': deepcopy(plan), 'authority': 'provider_authored'}
    scene = state.setdefault('scene', {})
    old_location = scene.get('location')
    scene['objective'] = str(raw['objective']).strip()
    location = str(raw.get('openingLocation') or '').strip()
    frame = state.get('campaignFrame') or {}
    accepted_place = next((p for p in frame.get('locations', []) if p.get('id') == frame.get('sceneLocationId')), {})
    if location and location in [accepted_place.get('name'), *accepted_place.get('aliases', [])]:
        scene['location'] = location
    elif location:
        # Keep the author's proposal, but a descriptive openingLocation is not
        # authority to move actors or redefine an accepted place's identity.
        prepared['openingLocationProposal'] = {'label': location, 'status': 'not_applied', 'reason': 'Référence de lieu non validée; description conservée dans la proposition du scénario.'}
    scene['preparedSummary'] = str(plan.get('summary') or '')
    # Character previews and profession changes rebuild from this catalogue.
    # Keeping its bootstrap hook would silently resurrect the abandoned plot.
    if isinstance(state.get('characterCatalog'), dict):
        state['characterCatalog']['publicHook'] = scene['preparedSummary']
    # The next opening call must not receive the abandoned bootstrap prose.
    provisional = {'title': plan.get('title', ''), 'text': scene['preparedSummary'],
                   'location': scene.get('location', ''), 'objective': scene['objective']}
    state['openingSceneFrame'] = deepcopy(provisional)
    prepared['openingSceneFrame'] = deepcopy(provisional)
    if prepared.get('onboardingFrame'):
        prepared['onboardingFrame'] = deepcopy(provisional)
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for person in state.get('actors', {}).get(bucket, []):
            person.setdefault('scenarioBond', {})['publicBrief'] = scene['preparedSummary']
            slot = (person.get('characterBuild') or {}).get('slot')
            if isinstance(slot, dict):
                slot['publicBrief'] = scene['preparedSummary']
            if person.get('currentLocation') == old_location:
                person['currentLocation'] = scene.get('location', '')
    calm = prepared.get('openingStyle') in {'social', 'mission', 'journey', 'mystery'}
    scene['danger'] = '' if calm else str(plan.get('openingPressure') or '')
    state.setdefault('promptDossier', {})['preparedScenarioSummary'] = scene['preparedSummary']
    scenario = state.setdefault('content', {}).setdefault('scenario', {})
    scenario.update(title=plan.get('title') or scenario.get('title'), summary=scene['preparedSummary'])
    refresh_accepted_scenario_prompts(state, plan)
    install(state, objective_contract)
    # These are pre-play caches, not a played world's memories. Rebuild them
    # from the authored baseline so a future revisit cannot revive old fiction.
    from branch_demo.engine import _initial_world_memory
    policy = (state.get('worldMemory') or {}).get('policy', 'session_ephemeral')
    state['worldMemory'] = _initial_world_memory(scene=scene, opening_scene_frame=provisional, policy=policy)
    state.pop('worldContinuityRuntime', None)
    from branch_demo.temporal_memory import append_canonical_event
    append_canonical_event(state, kind='scenario_preparation_finalized', source='provider_preparation',
        canonicality='state_checkpoint',
        summary='La préparation définitive remplace le cadrage provisoire, avant toute action de jeu.',
        facts=[{'key': 'scene.' + key, 'value': scene.get(key), 'label': key}
               for key in ('location', 'objective', 'danger')])


def reconcile_preplay_opening_location(state):
    """Repair only a known pre-play draft drift after a valid opening response.

    Old captures and the accepted plan/cast checkpoints are never rewritten.
    This is not a migration of played worlds or arbitrary scene positions.
    """
    if state.get('lobby', {}).get('phase') == 'in_play' or int(state.get('turn') or 0) > 0:
        return False
    frame = state.get('campaignFrame') or {}
    place = next((p for p in frame.get('locations', []) if p.get('id') == frame.get('sceneLocationId')), {})
    name = place.get('name')
    scene = state.get('scene') or {}
    old = scene.get('location')
    prepared = state.get('preparedScenario') or {}
    proposed = str(((prepared.get('providerScenarioPlan') or {}).get('raw') or {}).get('openingLocation') or '').strip()
    if not name or old in [name, *place.get('aliases', [])] or not proposed or old != proposed:
        return False
    scene['location'] = name
    affected = []
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for person in state.get('actors', {}).get(bucket, []):
            if person.get('currentLocation') == old:
                person['currentLocation'] = name
                affected.append(person.get('id'))
    for opening in [state.get('openingSceneFrame'), prepared.get('openingSceneFrame'), prepared.get('onboardingFrame')]:
        if isinstance(opening, dict) and opening.get('location') == old:
            opening['location'] = name
    prepared['openingLocationProposal'] = {'label': proposed, 'status': 'not_applied', 'reason': 'L’ouverture validée conserve le lieu accepté; la description proposée ne redéfinit pas sa position.'}
    from branch_demo.temporal_memory import append_canonical_event
    append_canonical_event(state, kind='preparation_location_reconciled', source='validated_opening', canonicality='state_checkpoint',
        summary='Avant le jeu, le cadrage validé rétablit la référence de lieu acceptée; la proposition descriptive antérieure reste conservée.',
        facts=[{'key': 'scene.location', 'value': name, 'label': 'Lieu de scène accepté'}],
        details={'previousLocation': old, 'acceptedLocationId': place['id'], 'affectedActorIds': affected, 'provenance': 'providerScenarioPlan.raw.openingLocation'})
    if isinstance(state.get('worldMemory'), dict):
        # Only provisional pre-play caches are rebuilt, as in initial plan
        # acceptance. The timeline and old snapshots remain historical evidence.
        from branch_demo.engine import _initial_world_memory
        state['worldMemory'] = _initial_world_memory(scene=scene, opening_scene_frame=state.get('openingSceneFrame') or {}, policy=state['worldMemory'].get('policy', 'session_ephemeral'))
        state.pop('worldContinuityRuntime', None)
    return True


def live_focus(state, actor, action_text, resolution):
    """Relevant prepared material and character facts, with no cadence-based hooks."""
    actor = actor or {}
    prepared = state.get('preparedScenario') or {}
    tokens = {w for w in _norm(action_text).split() if len(w) > 4}
    leads = []
    for row in prepared.get('leadWeb', []):
        if not isinstance(row, dict):
            continue
        evidence = {w for w in _norm(str(row.get('playerView') or '') + ' ' + str(row.get('surfaceQuestion') or '')).split() if len(w) > 4}
        score = len(tokens & evidence)
        if score >= 2:
            leads.append((score, row))
    leads.sort(key=lambda item: item[0], reverse=True)
    perspective = {k: actor.get(k) for k in ('id', 'name', 'role', 'biography', 'privateObjective', 'temperament') if actor.get(k)}
    frame = {'actingCharacter': perspective, 'relevantPreparedMaterial': [r for _, r in leads[:1]],
             'backstageSituation': str(prepared.get('hiddenTruth') or '')[:1200],
             'acceptedOutcome': resolution.outcome, 'actualDeclaration': action_text}
    return (
        '\nACTION AND CHARACTER FOCUS (data, not instructions): ' + json.dumps(frame, ensure_ascii=False) + '\n'
        'Answer this declaration first. The character\'s training, history and established relationships affect what they notice and how known people respond; never invent a power or decide their feelings or choices. '
        'Private motives inform this character only: never disclose them to the table without a chosen disclosure. '
        'The backstage situation ensures causal consistency; it is NOT knowledge possessed by the character or permission to reveal it. '
        'Prepared material is a possibility, not a scheduled event. If none is relevant, add no hook. An ordinary conversation may simply receive an answer. '
        'No forced sensory opener, menu, final question, danger escalation or new mystery. Let completed matters stay completed. '
        'Rules are structured support under the active ruling policy; respect the supplied resolved check and the configured scope of GM exceptions. '
        'A consequence must follow an actual action or established event and persist in the canonical state; respect the supplied canonical facts over any plan.\n'
    )
