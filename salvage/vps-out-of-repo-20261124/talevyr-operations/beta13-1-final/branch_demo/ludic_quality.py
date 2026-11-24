from __future__ import annotations

import hashlib
import re
from copy import deepcopy
from typing import Any


LUDIC_QUALITY_VERSION = 'ludic_quality_runtime_v1'

# These are prompt cues, not canned prose.  The live GM still writes the scene.
_GENRE_PALETTES: dict[str, dict[str, Any]] = {
    'investigation_horror': {
        'channels': ('sound', 'light', 'air', 'touch'),
        'motifs': {
            'sound': ('small institutional noise or a suspicious absence of it', 'a precise mechanical sound that can be checked'),
            'light': ('gaslight, rain, shadow, or an altered document edge', 'light revealing a material contradiction rather than spectacle'),
            'air': ('paper, chemical, damp, cold draft, or stale room air', 'a restrained bodily unease grounded in the place'),
            'touch': ('texture or temperature of evidence, furniture, fabric, or metal', 'a material trace that can be examined later'),
        },
    },
    'fantasy_adventure': {
        'channels': ('sound', 'light', 'air', 'touch'),
        'motifs': {
            'sound': ('weather, structure, distance, animals, or a guarded silence', 'a sound that locates danger or opportunity'),
            'light': ('sun, fire, mineral glow, shadow, or weather on an old place', 'light that reveals age, route, or changing position'),
            'air': ('rain, resin, smoke, stone, soil, or high cold air', 'the smell of travel, shelter, danger, or old craft'),
            'touch': ('rope, stone, wood, metal, mud, moss, or unstable footing', 'physical contact that makes position and risk legible'),
        },
    },
    'cyberpunk': {
        'channels': ('sound', 'light', 'air', 'touch'),
        'motifs': {
            'sound': ('fans, transit, relays, power systems, crowd noise, or a sudden dropout', 'machine rhythm changing because the situation changed'),
            'light': ('maintenance indicators, rain on displays, public signage, or security light', 'light that communicates access, trace, heat, or status'),
            'air': ('ozone, recycled air, street food, coolant, dust, or wet concrete', 'an infrastructure smell tied to the current place'),
            'touch': ('heat, vibration, haptic warning, worn interface, cable, or sealed surface', 'a tactile signal of equipment, access, or pressure'),
        },
    },
    'gothic': {
        'channels': ('voice', 'light', 'air', 'gesture'),
        'motifs': {
            'voice': ('a controlled pause, changed form of address, or social silence', 'speech revealing status, appetite, debt, or fear'),
            'light': ('reflected light, threshold shadow, candle, glass, or deliberate concealment', 'light exposing hierarchy or intimacy'),
            'air': ('perfume, smoke, blood, rain, stone, or stale luxury', 'a restrained sensory sign of appetite or decay'),
            'gesture': ('hands, posture, distance, gaze, clothing, or a ritual of status', 'one physical gesture carrying social consequence'),
        },
    },
    'generic': {
        'channels': ('sound', 'light', 'air', 'touch'),
        'motifs': {
            'sound': ('one concrete local sound', 'a sound changed by the current action'),
            'light': ('one concrete local light condition', 'light showing position or consequence'),
            'air': ('one grounded smell or air condition', 'air tied to place rather than generic mood'),
            'touch': ('one physical texture, temperature, or vibration', 'touch making the situation playable'),
        },
    },
}

_BRANCH_TOKENS = (
    'quitte la piste', 'quitte volontairement', 'refuse de suivre', 'bifurque',
    'change de plan', 'autre voie', 'route improvisée', 'rather than follow',
    'instead of following', 'leave the main lead', 'change course',
)


def _is_branch_action(value: Any) -> bool:
    text = _norm(value)
    if any(token in text for token in _BRANCH_TOKENS):
        return True
    return bool(re.search(r'\bau lieu de (?:suivre|poursuivre|attaquer|rejoindre|foncer|continuer|aller)\b', text))


_SEMANTIC_ACTIONS = {'search', 'study', 'observe', 'parley', 'freeform', 'interact'}
_ENGAGEMENT_ACTIONS = {'search', 'study', 'observe', 'parley', 'interact'}


def _clean(value: Any, limit: int = 180) -> str:
    if isinstance(value, bool):
        raw = 'true' if value else 'false'
    elif value is None:
        raw = ''
    else:
        raw = str(value)
    text = re.sub(r'\s+', ' ', raw).strip()
    text = text.replace(';', ',').replace('\n', ' ')
    return text[:limit]


def _norm(value: Any) -> str:
    text = re.sub(r'\s+', ' ', str(value or '').lower()).strip()
    return re.sub(r'[^a-zà-ÿ0-9 _-]+', '', text)


def _fingerprint(value: Any) -> str:
    return hashlib.sha256(str(value or '').encode('utf-8')).hexdigest()[:16]


def _genre_key(state: dict[str, Any]) -> str:
    auto = state.get('automaticGameGeneration') if isinstance(state.get('automaticGameGeneration'), dict) else {}
    intent = auto.get('intent') if isinstance(auto.get('intent'), dict) else {}
    setting = str(intent.get('settingGenre') or '').strip().lower()
    game_types = {str(value).strip().lower() for value in (intent.get('gameTypes') or []) if str(value).strip()}
    ruleset = str((((state.get('content') or {}).get('ruleset') or {}).get('id') or '')).lower()
    if setting == 'cyberpunk' or ruleset == 'graphwrite_edge':
        return 'cyberpunk'
    if ruleset == 'graphwrite_gothic':
        return 'gothic'
    if 'investigation' in game_types or 'horror' in game_types or ruleset == 'graphwrite_investigation':
        return 'investigation_horror'
    if setting == 'fantasy' or ruleset == 'graphwrite_adventure':
        return 'fantasy_adventure'
    return 'generic'


def ensure_ludic_quality_runtime(state: dict[str, Any]) -> dict[str, Any]:
    runtime = state.get('ludicQualityRuntime') if isinstance(state.get('ludicQualityRuntime'), dict) else {}
    if str(runtime.get('version') or '') != LUDIC_QUALITY_VERSION:
        runtime = {
            'version': LUDIC_QUALITY_VERSION,
            'gmBeatCount': 0,
            'recentOpeners': [],
            'recentQuestions': [],
            'recentQuestionShapes': [],
            'recentSensory': [],
            'recentPhases': [],
            'scenarioHandleUse': {},
            'frontUse': {},
            'engagedLeadIds': [],
            'leadEngagementTurns': {},
            'branch': {'activeUntilBeat': -1, 'label': ''},
            'lastScenarioSelection': {},
            'lastPromptFrame': {},
            'recentBeatFingerprints': [],
            'genericQuestionCount': 0,
        }
    else:
        runtime = deepcopy(runtime)
        runtime.setdefault('gmBeatCount', 0)
        for key in ('recentOpeners', 'recentQuestions', 'recentQuestionShapes', 'recentSensory', 'recentPhases', 'engagedLeadIds', 'recentBeatFingerprints'):
            if not isinstance(runtime.get(key), list):
                runtime[key] = []
        for key in ('scenarioHandleUse', 'frontUse', 'leadEngagementTurns', 'lastScenarioSelection', 'lastPromptFrame'):
            if not isinstance(runtime.get(key), dict):
                runtime[key] = {}
        if not isinstance(runtime.get('branch'), dict):
            runtime['branch'] = {'activeUntilBeat': -1, 'label': ''}
        runtime.setdefault('genericQuestionCount', 0)
    # Keep all hidden ledgers bounded even on very long campaigns.
    runtime['recentOpeners'] = runtime['recentOpeners'][-6:]
    runtime['recentQuestions'] = runtime['recentQuestions'][-6:]
    runtime['recentQuestionShapes'] = runtime['recentQuestionShapes'][-6:]
    runtime['recentSensory'] = runtime['recentSensory'][-6:]
    runtime['recentPhases'] = runtime['recentPhases'][-8:]
    runtime['recentBeatFingerprints'] = runtime['recentBeatFingerprints'][-12:]
    runtime['engagedLeadIds'] = list(dict.fromkeys(str(v) for v in runtime['engagedLeadIds'] if str(v)))[-24:]
    state['ludicQualityRuntime'] = runtime
    return runtime


def _lead_relevance(action_text: str, lead: dict[str, Any]) -> int:
    text = _norm(action_text)
    kind_lane = _norm(f"{lead.get('kind') or ''} {lead.get('lane') or ''}")
    score = 0
    if any(token in text for token in ('question', 'interro', 'parle', 'négoc', 'negoc', 'témoin', 'temoin', 'contact', 'parley', 'negotiate')) and any(token in kind_lane for token in ('witness', 'social', 'contact', 'testimony')):
        score += 8
    if any(token in text for token in ('cherche', 'fouille', 'examine', 'analyse', 'étud', 'etud', 'inspect', 'preuve', 'trace', 'archive', 'registre', 'log', 'search', 'study', 'observe', 'scan')) and any(token in kind_lane for token in ('record', 'site', 'technical', 'investigation', 'physical', 'archive', 'trace', 'log', 'biometric')):
        score += 8
    if any(token in text for token in ('déplace', 'deplace', 'faufile', 'route', 'infiltr', 'passage', 'contourne', 'accès', 'acces', 'pont', 'move', 'sneak', 'maneuver')) and any(token in kind_lane for token in ('route', 'site', 'physical', 'exploration', 'technical', 'access')):
        score += 7
    if any(token in text for token in ('protège', 'protege', 'sauve', 'témoin', 'temoin', 'contact')) and any(token in kind_lane for token in ('witness', 'contact', 'family', 'social')):
        score += 5
    return score


def select_scenario_material(
    state: dict[str, Any],
    *,
    action_text: str,
    fronts: list[dict[str, Any]],
    leads: list[dict[str, Any]],
) -> dict[str, Any]:
    """Select bounded live prep with recency and revelation discipline.

    This is backstage prompt selection only.  It never mutates canonical world
    truth and never declares that an offered lead was successfully discovered.
    """
    runtime = ensure_ludic_quality_runtime(state)
    turn_no = int(state.get('turn') or 0)
    beat_no = int(runtime.get('gmBeatCount') or 0)
    selection_key = f"{turn_no}:{_fingerprint(action_text)}"
    previous = runtime.get('lastScenarioSelection') if isinstance(runtime.get('lastScenarioSelection'), dict) else {}
    if str(previous.get('selectionKey') or '') == selection_key:
        return deepcopy(previous)

    handle_use = runtime.get('scenarioHandleUse') if isinstance(runtime.get('scenarioHandleUse'), dict) else {}
    front_use_snapshot = runtime.get('frontUse') if isinstance(runtime.get('frontUse'), dict) else {}
    scored: list[tuple[int, int, int, dict[str, Any], str]] = []
    for idx, lead in enumerate(leads):
        lead_id = str(lead.get('id') or f'lead_{idx}')
        use = handle_use.get(lead_id) if isinstance(handle_use.get(lead_id), dict) else {}
        last_beat = int(use.get('lastBeat') or -999)
        count = int(use.get('count') or 0)
        relevance = _lead_relevance(action_text, lead)
        recency_penalty = 12 if beat_no - last_beat <= 1 else 6 if beat_no - last_beat <= 3 else 0
        count_penalty = min(5, count)
        front_name = str(lead.get('front') or '')
        front_row = front_use_snapshot.get(front_name) if isinstance(front_use_snapshot.get(front_name), dict) else {}
        front_count = int(front_row.get('count') or 0)
        front_last = int(front_row.get('lastBeat') or -999)
        front_penalty = min(6, front_count) + (6 if beat_no - front_last <= 1 else 3 if beat_no - front_last <= 3 else 0)
        rotation = -((idx - turn_no) % max(1, len(leads)))
        scored.append((relevance * 2 - recency_penalty - count_penalty - front_penalty, relevance, rotation, lead, lead_id))
    scored.sort(key=lambda row: (row[0], row[1], row[2]), reverse=True)

    selected_rows: list[dict[str, Any]] = []
    selected_ids: list[str] = []
    for _, _, _, lead, lead_id in scored:
        view = _clean(lead.get('playerView') or lead.get('surfaceQuestion') or '', 170)
        if not view or lead_id in selected_ids:
            continue
        selected_rows.append(deepcopy(lead))
        selected_ids.append(lead_id)
        if len(selected_rows) >= 3:
            break

    for lead_id in selected_ids:
        use = handle_use.get(lead_id) if isinstance(handle_use.get(lead_id), dict) else {}
        handle_use[lead_id] = {'count': int(use.get('count') or 0) + 1, 'lastBeat': beat_no, 'lastTurn': turn_no}
    runtime['scenarioHandleUse'] = handle_use

    # A lead becomes engaged only when the current action is semantically aimed
    # at its lane.  Merely placing it in the GM reservoir does not discover it.
    if selected_rows:
        first = selected_rows[0]
        first_id = selected_ids[0]
        relevance = _lead_relevance(action_text, first)
        action_kind = str(((state.get('lastResolution') or {}).get('actionKind') or '')).lower()
        if relevance > 0 or action_kind in _ENGAGEMENT_ACTIONS:
            engaged = [str(v) for v in (runtime.get('engagedLeadIds') or []) if str(v)]
            if first_id not in engaged:
                engaged.append(first_id)
                runtime['leadEngagementTurns'][first_id] = turn_no
            runtime['engagedLeadIds'] = engaged[-24:]

    engaged_count = len(runtime.get('engagedLeadIds') or [])
    revealed_steps = len([row for row in ((state.get('preparedScenario') or {}).get('revealedSteps') or []) if row])
    if revealed_steps >= 1 or (engaged_count >= max(4, min(5, len(leads))) and beat_no >= 16):
        reveal_stage = 'earned_partial'
    elif engaged_count >= 3 and beat_no >= 10:
        reveal_stage = 'converging'
    elif engaged_count >= 2 and beat_no >= 4:
        reveal_stage = 'suggestive'
    else:
        reveal_stage = 'concealed'

    selected_front_name = str((selected_rows[0] if selected_rows else {}).get('front') or '')
    active = next((row for row in fronts if selected_front_name and str(row.get('name') or '') == selected_front_name), None)
    if not isinstance(active, dict):
        prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
        active = prepared.get('activeFront') if isinstance(prepared.get('activeFront'), dict) else (fronts[0] if fronts else {})
    front_use = runtime.get('frontUse') if isinstance(runtime.get('frontUse'), dict) else {}
    active_name = str((active or {}).get('name') or '')
    if active_name:
        row = front_use.get(active_name) if isinstance(front_use.get(active_name), dict) else {}
        front_use[active_name] = {'count': int(row.get('count') or 0) + 1, 'lastBeat': beat_no}
    reserves = [row for row in fronts if str(row.get('name') or '') and str(row.get('name') or '') != active_name]
    reserves.sort(key=lambda row: (
        int(((front_use.get(str(row.get('name') or '')) or {}) if isinstance(front_use.get(str(row.get('name') or '')), dict) else {}).get('lastBeat') or -999),
        int(((front_use.get(str(row.get('name') or '')) or {}) if isinstance(front_use.get(str(row.get('name') or '')), dict) else {}).get('count') or 0),
        str(row.get('name') or ''),
    ))
    reserve = reserves[0] if reserves else {}
    reserve_name = str((reserve or {}).get('name') or '')
    if reserve_name:
        row = front_use.get(reserve_name) if isinstance(front_use.get(reserve_name), dict) else {}
        front_use.setdefault(reserve_name, {'count': int(row.get('count') or 0), 'lastBeat': int(row.get('lastBeat') or -999)})
    runtime['frontUse'] = front_use

    front_pulse = reserve_name if beat_no > 0 and beat_no % 6 == 0 else 'none'
    result = {
        'selectionKey': selection_key,
        'turn': turn_no,
        'beat': beat_no,
        'handles': selected_rows,
        'handleIds': selected_ids,
        'activeFront': deepcopy(active or {}),
        'reserveFront': deepcopy(reserve or {}),
        'frontPulse': front_pulse,
        'revealStage': reveal_stage,
        'engagedLeadCount': engaged_count,
    }
    runtime['lastScenarioSelection'] = deepcopy(result)
    state['ludicQualityRuntime'] = runtime
    return result


def _latest_continuity_cue(state: dict[str, Any], *, action_text: str = '') -> str:
    facts_root = state.get('canonicalFacts') if isinstance(state.get('canonicalFacts'), dict) else {}
    facts = facts_root.get('facts') if isinstance(facts_root.get('facts'), dict) else {}
    candidates: list[tuple[int, int, str]] = []
    action_tokens = {token for token in _norm(action_text).split() if len(token) >= 4}
    for key, fact in facts.items():
        if not isinstance(fact, dict) or not str(key).startswith('consequence.'):
            continue
        value = fact.get('value')
        label = _clean(fact.get('label') or key, 80)
        seq = int(fact.get('validFromEventSeq') or fact.get('eventSeq') or 0)
        if isinstance(value, dict):
            detail_parts = []
            for field in ('status', 'condition', 'accessible', 'lifeStatus', 'presence', 'attitude', 'itemLabel', 'label'):
                if field in value and value.get(field) not in ('', None):
                    detail_parts.append(f"{field}:{_clean(value.get(field), 55)}")
            transformations = value.get('transformations') if isinstance(value.get('transformations'), list) else []
            if transformations:
                detail_parts.append('change:' + _clean(transformations[-1], 70))
            detail = ', '.join(detail_parts[:3])
        else:
            detail = _clean(value, 100)
        cue = f"{label} {detail}".strip()
        if cue:
            cue_tokens = {token for token in _norm(cue).split() if len(token) >= 4}
            relevance = len(action_tokens & cue_tokens)
            candidates.append((relevance, seq, cue))
    candidates.sort(key=lambda row: (row[0], row[1]), reverse=True)
    return candidates[0][2][:180] if candidates else 'none'


def _phase_for(state: dict[str, Any], *, resolution: Any, action_text: str, beat_no: int, reveal_stage: str) -> str:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    target = max(1, int(scene.get('clockTarget') or 1))
    progress = int(scene.get('progress') or 0)
    threat = int(scene.get('threat') or 0)
    outcome = str(getattr(resolution, 'outcome', '') or '')
    action_kind = str(getattr(resolution, 'action_kind', '') or '')
    action_norm = _norm(action_text)
    if progress >= int(target * 0.75) or threat >= int(target * 0.75):
        return 'climax'
    if outcome in {'failure', 'mishap'} or threat >= progress + 4:
        return 'pressure'
    epistemic = action_kind in _ENGAGEMENT_ACTIONS or any(token in action_norm for token in ('cherche', 'fouille', 'examine', 'analyse', 'étud', 'etud', 'interro', 'question', 'preuve', 'trace', 'archive', 'registre', 'log', 'search', 'study', 'observe'))
    social = action_kind in {'parley', 'assist', 'protect'} or any(token in action_norm for token in ('parle', 'négoc', 'negoc', 'demande', 'promet', 'protège', 'protege', 'témoin', 'temoin', 'contact'))
    movement = action_kind in {'move', 'sneak', 'maneuver'} or any(token in action_norm for token in ('route', 'passage', 'déplace', 'deplace', 'faufile', 'contourne', 'quitte', 'bifurque', 'move', 'sneak'))
    if reveal_stage in {'converging', 'earned_partial'} and epistemic:
        return 'revelation'
    if beat_no > 0 and beat_no % 6 == 5:
        return 'breath'
    if beat_no < 3:
        return 'orientation'
    if social:
        return 'relationship'
    if movement or epistemic or action_kind == 'freeform':
        return 'exploration'
    return 'development'


def _question_shape(action_kind: str, phase: str, recent: list[str]) -> str:
    if phase == 'revelation':
        preferred = 'interpretation'
    elif phase in {'pressure', 'climax'} or action_kind in {'attack', 'resist', 'protect', 'defend'}:
        preferred = 'pressure'
    elif action_kind in {'search', 'study', 'observe', 'sneak', 'interact'}:
        preferred = 'method'
    elif action_kind in {'parley', 'assist'} or phase == 'relationship':
        preferred = 'commitment'
    else:
        preferred = 'choice'
    order = [preferred, 'choice', 'method', 'pressure', 'interpretation', 'commitment']
    for shape in order:
        if shape not in recent[-2:]:
            return shape
    return preferred


def build_ludic_quality_prompt_frame(state: dict[str, Any], *, action_text: str, resolution: Any) -> str:
    runtime = ensure_ludic_quality_runtime(state)
    turn_no = int(state.get('turn') or 0)
    beat_no = int(runtime.get('gmBeatCount') or 0)
    action_kind = str(getattr(resolution, 'action_kind', '') or 'freeform')
    selection = runtime.get('lastScenarioSelection') if isinstance(runtime.get('lastScenarioSelection'), dict) else {}
    reveal_stage = str(selection.get('revealStage') or 'concealed')
    frame_key = f"{turn_no}:{_fingerprint(action_text)}:{action_kind}"
    previous = runtime.get('lastPromptFrame') if isinstance(runtime.get('lastPromptFrame'), dict) else {}
    if str(previous.get('frameKey') or '') == frame_key:
        frame = previous
    else:
        branch = runtime.get('branch') if isinstance(runtime.get('branch'), dict) else {'activeUntilBeat': -1, 'label': ''}
        if _is_branch_action(action_text):
            branch = {'activeUntilBeat': beat_no + 3, 'label': _clean(action_text, 130)}
        branch_active = int(branch.get('activeUntilBeat') or -1) >= beat_no
        runtime['branch'] = branch

        palette = _GENRE_PALETTES.get(_genre_key(state), _GENRE_PALETTES['generic'])
        channels = list(palette['channels'])
        recent_sensory = [str(v) for v in (runtime.get('recentSensory') or [])]
        sensory = next((channels[(beat_no + offset) % len(channels)] for offset in range(len(channels)) if channels[(beat_no + offset) % len(channels)] not in recent_sensory[-2:]), channels[beat_no % len(channels)])
        motif_options = list((palette.get('motifs') or {}).get(sensory) or ('one concrete sensory anchor',))
        motif = motif_options[beat_no % len(motif_options)]
        phase = _phase_for(state, resolution=resolution, action_text=action_text, beat_no=beat_no, reveal_stage=reveal_stage)
        recent_phases = [str(v) for v in (runtime.get('recentPhases') or [])]
        if phase == 'revelation' and 'revelation' in recent_phases[-2:]:
            phase = 'exploration' if action_kind in {'search', 'study', 'observe', 'sneak', 'freeform'} else 'development'
        if phase == 'climax' and 'climax' in recent_phases[-2:]:
            # A scene can remain near its climax without every beat sounding like
            # the same final escalation. Preserve peaks while allowing tactical,
            # relational, and breathing beats inside the high-pressure state.
            if beat_no % 4 == 1:
                phase = 'breath'
            elif action_kind in {'parley', 'assist', 'protect'}:
                phase = 'relationship'
            elif action_kind in {'search', 'study', 'observe', 'sneak', 'move', 'maneuver', 'freeform'}:
                phase = 'exploration'
            else:
                phase = 'pressure'
        question = _question_shape(action_kind, phase, [str(v) for v in (runtime.get('recentQuestionShapes') or [])])
        continuity = _latest_continuity_cue(state, action_text=action_text)
        front_pulse = str(selection.get('frontPulse') or 'none')
        avoid_bits = []
        if runtime.get('recentOpeners'):
            avoid_bits.append('opener:' + _clean(runtime['recentOpeners'][-1], 38))
        if runtime.get('recentQuestions'):
            avoid_bits.append('question:' + _clean(runtime['recentQuestions'][-1], 38))
        avoid = ' / '.join(avoid_bits) if avoid_bits else 'none'
        frame = {
            'frameKey': frame_key,
            'phase': phase,
            'sensory': sensory,
            'motif': _clean(motif, 48),
            'reveal': reveal_stage,
            'question': question,
            'continuity': _clean(continuity, 100),
            'frontPulse': _clean(front_pulse, 80) or 'none',
            'branch': _clean(branch.get('label'), 52) if branch_active else 'none',
            'avoid': _clean(avoid, 72),
            'turn': turn_no,
            'beat': beat_no,
        }
        runtime['lastPromptFrame'] = deepcopy(frame)
        state['ludicQualityRuntime'] = runtime
    prompt_parts = [
        f"phase={frame.get('phase')}",
        f"sensory={frame.get('sensory')}",
        f"reveal={frame.get('reveal')}",
        f"question={frame.get('question')}",
    ]
    for key in ('motif', 'continuity', 'frontPulse', 'branch', 'avoid'):
        value = str(frame.get(key) or '')
        if value and value != 'none':
            prompt_parts.append(f"{key}={value}")
    return (
        'Ludic quality frame: ' + '; '.join(prompt_parts) + '\n'
        'One sensory cue; action changes situation; honor continuity. Vary opener/invitation. Reveal is a ceiling; pulse cannot override branch.\n'
    )



def record_gm_beat(state: dict[str, Any], *, text: str, action_text: str, resolution: Any) -> dict[str, Any]:
    runtime = ensure_ludic_quality_runtime(state)
    clean_text = re.sub(r'\s+', ' ', str(text or '')).strip()
    sentence_parts = [part.strip() for part in re.split(r'(?<=[.!?])\s+', clean_text) if part.strip()]
    opener = _clean(sentence_parts[0] if sentence_parts else clean_text, 120)
    question = _clean(sentence_parts[-1] if sentence_parts else '', 120)
    frame = runtime.get('lastPromptFrame') if isinstance(runtime.get('lastPromptFrame'), dict) else {}
    runtime['gmBeatCount'] = int(runtime.get('gmBeatCount') or 0) + 1
    if opener:
        runtime['recentOpeners'] = (list(runtime.get('recentOpeners') or []) + [opener])[-6:]
    question_shape = str(frame.get('question') or '')
    if question:
        runtime['recentQuestions'] = (list(runtime.get('recentQuestions') or []) + [question])[-6:]
    if question_shape:
        runtime['recentQuestionShapes'] = (list(runtime.get('recentQuestionShapes') or []) + [question_shape])[-6:]
    if str(frame.get('sensory') or ''):
        runtime['recentSensory'] = (list(runtime.get('recentSensory') or []) + [str(frame.get('sensory'))])[-6:]
    if str(frame.get('phase') or ''):
        runtime['recentPhases'] = (list(runtime.get('recentPhases') or []) + [str(frame.get('phase'))])[-8:]
    fp = _fingerprint(_norm(clean_text))
    runtime['recentBeatFingerprints'] = (list(runtime.get('recentBeatFingerprints') or []) + [fp])[-12:]
    if 'que faites-vous' in clean_text.lower() or 'que faites vous' in clean_text.lower():
        runtime['genericQuestionCount'] = int(runtime.get('genericQuestionCount') or 0) + 1
    runtime['lastBeat'] = {
        'turn': int(state.get('turn') or 0),
        'actorAction': _clean(action_text, 180),
        'actionKind': str(getattr(resolution, 'action_kind', '') or ''),
        'outcome': str(getattr(resolution, 'outcome', '') or ''),
        'opener': opener,
        'questionShape': question_shape,
        'phase': str(frame.get('phase') or ''),
        'sensory': str(frame.get('sensory') or ''),
        'reveal': str(frame.get('reveal') or ''),
        'continuity': str(frame.get('continuity') or ''),
        'fingerprint': fp,
    }
    state['ludicQualityRuntime'] = runtime
    return deepcopy(runtime['lastBeat'])


def ludic_quality_summary(state: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_ludic_quality_runtime(state)
    return {
        'version': LUDIC_QUALITY_VERSION,
        'gmBeatCount': int(runtime.get('gmBeatCount') or 0),
        'engagedLeadCount': len(runtime.get('engagedLeadIds') or []),
        'revealStage': str(((runtime.get('lastScenarioSelection') or {}) if isinstance(runtime.get('lastScenarioSelection'), dict) else {}).get('revealStage') or 'concealed'),
        'recentPhases': list(runtime.get('recentPhases') or []),
        'recentSensory': list(runtime.get('recentSensory') or []),
        'genericQuestionCount': int(runtime.get('genericQuestionCount') or 0),
        'scenarioHandleUse': deepcopy(runtime.get('scenarioHandleUse') or {}),
        'frontUse': deepcopy(runtime.get('frontUse') or {}),
        'lastBeat': deepcopy(runtime.get('lastBeat') or {}),
    }
