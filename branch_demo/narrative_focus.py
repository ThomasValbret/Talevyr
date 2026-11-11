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
    brief['avoidDefaultPlot'] = 'Do not default to a wounded messenger, forgotten passage, stolen archive, sealed exit or countdown. Create a specific causal situation rather than rename a stock adventure.'
    return brief


def authoring_request(state, payload):
    if state.get('config', {}).get('scenarioMode') != 'generate':
        return payload
    payload = deepcopy(payload)
    payload['creativeBrief'] = generation_brief(state)
    payload['scenario'] = {'mode': 'generate', 'instruction': 'Author a new scenario from the world, rules and actual party. No bootstrap plot is canon.'}
    payload.pop('localCompiledSeed', None)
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
        'openingLocation': 'a specific place in the supplied world',
        'leadWeb': [{'id': 'stable id', 'playerView': 'a concrete accessible fact or opportunity',
                     'hiddenMeaning': 'how it fits the actual situation', 'front': 'existing front name'}],
    })
    payload['hardConstraints'].extend([
        'Use 2-3 fronts, 2-3 beats, 3-4 leads and 2-4 knowledge entries. Keep summaries compact enough to finish the JSON.',
        'Each character brief needs a distinct past event, local relationship and personal stake; avoid giving everyone the same mission in different words.',
        'Every significant choice must change a named relationship, access, possession, obligation or situation. Include refusal and alternative approaches; no predetermined ending.',
        'Openings may be ordinary, joyful, social, practical or uncertain. Tension is optional unless explicitly requested. An unchosen hook may remain unused.',
    ])
    return payload


def replace_generated_plan(state, plan):
    """Replace bootstrap fiction atomically; authored catalogue scenarios stay intact."""
    if state.get('config', {}).get('scenarioMode') != 'generate':
        return
    if state.get('lobby', {}).get('phase') == 'in_play' or int(state.get('turn') or 0) > 0:
        raise ValueError('Le scénario ne peut plus être remplacé après le début de la partie.')
    raw = plan.get('raw') or {}
    truth = str(raw.get('hiddenTruth') or '').strip()
    leads = [deepcopy(r) for r in raw.get('leadWeb', []) if isinstance(r, dict) and str(r.get('playerView') or '').strip()]
    if not truth or len(leads) < 2 or not str(raw.get('objective') or '').strip():
        raise ValueError('Le scénario généré doit contenir une situation cohérente, un objectif et au moins deux pistes concrètes. Relancez la préparation.')
    prepared = state['preparedScenario']
    prepared.update(hiddenTruth=truth, leadWeb=leads[:6], fronts=deepcopy(plan.get('fronts') or []),
                    narrativeBeats=[{'name': r['label'], 'purpose': r['purpose']} for r in plan.get('beats', [])],
                    visibleHook=plan.get('summary', ''), opening=plan.get('openingPressure', ''),
                    providerSummary=plan.get('summary', ''),
                    hiddenArchitecture={'truthCore': truth, 'publicMask': plan.get('summary', '')},
                    revelationLadder=[], contingencyRoutes=[], entryFrames=[], beatSeedKit={},
                    activeFront=deepcopy((plan.get('fronts') or [{}])[0]),
                    activeBeat=deepcopy((plan.get('beats') or [{}])[0]))
    prepared.pop('deferredOpeningPressure', None)
    prepared['scenarioGenerationPlan'] = {'providerOverlay': deepcopy(plan), 'authority': 'provider_authored'}
    scene = state.setdefault('scene', {})
    old_location = scene.get('location')
    scene['objective'] = str(raw['objective']).strip()
    if str(raw.get('openingLocation') or '').strip():
        scene['location'] = str(raw['openingLocation']).strip()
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
