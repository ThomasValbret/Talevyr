from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from typing import Any


SCENE_AFFORDANCE_VERSION = 'scene_affordance_runtime_v1'
_OPPORTUNITY_PATTERN = re.compile(
    r"<gm_opportunities>\s*(\[.*?\]|\{.*?\})\s*</gm_opportunities>",
    re.IGNORECASE | re.DOTALL,
)
_ALLOWED_DISPOSITIONS = {'texture', 'deepen', 'side_thread', 'tie_existing', 'defer', 'close'}

_STOPWORDS = {
    'avec', 'dans', 'pour', 'sans', 'mais', 'donc', 'alors', 'comme', 'plus', 'moins',
    'cette', 'celui', 'celle', 'ceux', 'elles', 'nous', 'vous', 'leur', 'leurs', 'notre',
    'votre', 'être', 'avoir', 'fait', 'faire', 'quoi', 'quel', 'quelle', 'quand', 'comment',
    'pourquoi', 'scene', 'scène', 'detail', 'détail', 'action', 'joueur', 'groupe', 'monde',
    # Structured-turn boilerplate must not be mistaken for repeated interest
    # in a fictional detail merely because several AI actors use the same
    # protocol words.
    'choisit', 'tenant', 'compte', 'dernière', 'derniere', 'conséquence', 'consequence',
    'autres', 'membres', 'search', 'study', 'observe', 'assist', 'protect', 'sneak',
    'parley', 'attack', 'move', 'freeform',
    'the', 'and', 'with', 'from', 'that', 'this', 'what', 'when', 'where', 'scene', 'detail',
}

_GENRE_AMBIENT: dict[str, tuple[dict[str, str], ...]] = {
    'investigation_horror': (
        {'kind': 'material_anomaly', 'cue': 'un objet administratif dont l’usure ne correspond pas à son usage annoncé'},
        {'kind': 'temporal_anomaly', 'cue': 'une horloge, un registre ou un sceau présente un décalage mineur mais vérifiable'},
        {'kind': 'procedural_anomaly', 'cue': 'une procédure quotidienne laisse une exception discrète que personne ne commente spontanément'},
        {'kind': 'human_trace', 'cue': 'un geste, une habitude ou une absence laisse une trace concrète qui peut rester locale'},
    ),
    'fantasy_adventure': (
        {'kind': 'material_anomaly', 'cue': 'une réparation ancienne utilise un matériau absent des environs immédiats'},
        {'kind': 'living_world', 'cue': 'un animal, une offrande ou une marque de passage réagit différemment à un seuil précis'},
        {'kind': 'old_history', 'cue': 'un détail d’architecture appartient à une occupation plus ancienne que le récit local'},
        {'kind': 'route_affordance', 'cue': 'un relief, une corde, une corniche ou un ancien ouvrage laisse deviner un usage latéral du lieu'},
    ),
    'cyberpunk': (
        {'kind': 'system_anomaly', 'cue': 'un voyant de maintenance contredit l’état annoncé par la topologie réseau'},
        {'kind': 'obsolete_layer', 'cue': 'un composant obsolète continue de recevoir une alimentation ou une autorisation récente'},
        {'kind': 'human_trace', 'cue': 'une réparation manuelle, un badge usé ou une habitude d’opérateur révèle une couche humaine du système'},
        {'kind': 'side_channel', 'cue': 'un flux secondaire de données, de chaleur ou de circulation suggère un usage non documenté'},
    ),
    'gothic': (
        {'kind': 'social_anomaly', 'cue': 'une forme d’adresse, une place laissée vide ou un silence marque une hiérarchie que personne n’explique'},
        {'kind': 'material_anomaly', 'cue': 'un verre intact, une lettre scellée ou un vêtement déplacé porte une intention sans livrer sa cause'},
        {'kind': 'ritual_trace', 'cue': 'un geste répété ressemble à une politesse avant de révéler éventuellement une obligation'},
        {'kind': 'private_access', 'cue': 'une porte, un salon ou un service paraît banal mais n’est accessible qu’à certaines relations'},
    ),
    'generic': (
        {'kind': 'material_anomaly', 'cue': 'un détail matériel concret ne correspond pas tout à fait à l’usage apparent du lieu'},
        {'kind': 'social_anomaly', 'cue': 'une réaction secondaire d’un témoin ou d’un passant ouvre une lecture différente de la scène'},
        {'kind': 'route_affordance', 'cue': 'un accès, un objet ou une position permet une approche latérale sans garantir qu’elle soit importante'},
        {'kind': 'world_trace', 'cue': 'une trace du fonctionnement ordinaire du monde peut devenir pertinente si les joueurs s’y intéressent'},
    ),
}


def _clean(value: Any, limit: int = 220) -> str:
    if isinstance(value, bool):
        raw = 'true' if value else 'false'
    elif value is None:
        raw = ''
    else:
        raw = str(value)
    return re.sub(r'\s+', ' ', raw).strip()[:limit]


def _norm(value: Any) -> str:
    text = re.sub(r'\s+', ' ', str(value or '').lower()).strip()
    return re.sub(r'[^a-zà-ÿ0-9 _-]+', '', text)


def _fingerprint(value: Any, size: int = 16) -> str:
    return hashlib.sha256(str(value or '').encode('utf-8')).hexdigest()[:size]


def _tokens(value: Any) -> set[str]:
    return {
        token for token in _norm(value).replace('-', ' ').split()
        if len(token) >= 4 and token not in _STOPWORDS
    }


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


def _scene_key(state: dict[str, Any]) -> str:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    return _fingerprint('|'.join([
        _clean(scene.get('id') or ''),
        _clean(scene.get('location') or ''),
        _clean(scene.get('objective') or ''),
        _clean(scene.get('status') or ''),
    ]), 20)


def _generation_profile(state: dict[str, Any]) -> str:
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    policy = config.get('generationCostPolicy') if isinstance(config.get('generationCostPolicy'), dict) else {}
    profile = str(policy.get('profile') or (state.get('meta') or {}).get('generationCostProfile') or 'balanced').lower()
    return profile if profile in {'economy', 'balanced', 'rich', 'custom'} else 'balanced'


def scene_opportunity_policy(state: dict[str, Any]) -> dict[str, Any]:
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    raw = config.get('sceneOpportunityPolicy') if isinstance(config.get('sceneOpportunityPolicy'), dict) else {}
    profile = _generation_profile(state)
    defaults = {
        'economy': {'maxActiveThreads': 2, 'maxPromptAffordances': 3, 'promotionInterestThreshold': 2},
        'balanced': {'maxActiveThreads': 3, 'maxPromptAffordances': 4, 'promotionInterestThreshold': 2},
        'rich': {'maxActiveThreads': 4, 'maxPromptAffordances': 5, 'promotionInterestThreshold': 2},
        'custom': {'maxActiveThreads': 3, 'maxPromptAffordances': 4, 'promotionInterestThreshold': 2},
    }[profile]
    auto = state.get('automaticGameGeneration') if isinstance(state.get('automaticGameGeneration'), dict) else {}
    default_enabled = bool(auto.get('completeMinimum'))
    return {
        'version': 'scene_opportunity_policy_v1',
        'profile': profile,
        # Rich open-scene prompting is the default for the modern automatically
        # generated game path. Historical/library sessions retain their compact
        # v279 prompt unless they opt in explicitly, which preserves old budget
        # contracts while allowing the new UI path to be substantially richer.
        'enabled': bool(raw.get('enabled', default_enabled)),
        'maxActiveThreads': max(1, min(6, int(raw.get('maxActiveThreads') or defaults['maxActiveThreads']))),
        'maxPromptAffordances': max(3, min(6, int(raw.get('maxPromptAffordances') or defaults['maxPromptAffordances']))),
        'promotionInterestThreshold': max(1, min(4, int(raw.get('promotionInterestThreshold') or defaults['promotionInterestThreshold']))),
        'sameCallDisposition': bool(raw.get('sameCallDisposition', True)),
        'truth': 'details may remain texture, deepen locally, connect to existing prep, or become optional side threads; player interest matters, but no detail is automatically part of hidden truth',
    }


def ensure_scene_opportunity_runtime(state: dict[str, Any]) -> dict[str, Any]:
    runtime = state.get('sceneOpportunityRuntime') if isinstance(state.get('sceneOpportunityRuntime'), dict) else {}
    current_scene = _scene_key(state)
    if str(runtime.get('version') or '') != SCENE_AFFORDANCE_VERSION:
        runtime = {
            'version': SCENE_AFFORDANCE_VERSION,
            'sceneKey': current_scene,
            'detailSeq': 1,
            'threadSeq': 1,
            'details': {},
            'threads': {},
            'recentPresented': [],
            'recentEngaged': [],
            'lastFrame': {},
            'stats': {
                'presented': 0, 'engaged': 0, 'deepened': 0,
                'promoted': 0, 'deferred': 0, 'closed': 0,
            },
        }
    else:
        runtime = deepcopy(runtime)
        runtime.setdefault('sceneKey', current_scene)
        runtime.setdefault('detailSeq', 1)
        runtime.setdefault('threadSeq', 1)
        for key in ('details', 'threads', 'lastFrame', 'stats'):
            if not isinstance(runtime.get(key), dict):
                runtime[key] = {}
        for key in ('recentPresented', 'recentEngaged'):
            if not isinstance(runtime.get(key), list):
                runtime[key] = []
        for key in ('presented', 'engaged', 'deepened', 'promoted', 'deferred', 'closed'):
            runtime['stats'].setdefault(key, 0)
        if runtime.get('sceneKey') != current_scene:
            old_scene = str(runtime.get('sceneKey') or '')
            for detail in runtime['details'].values():
                if isinstance(detail, dict) and detail.get('sceneKey') == old_scene and detail.get('status') in {'latent', 'observed'}:
                    detail['status'] = 'dormant'
            runtime['sceneKey'] = current_scene
            runtime['recentPresented'] = []
            runtime['lastFrame'] = {}
    runtime['recentPresented'] = [str(value) for value in runtime['recentPresented'] if str(value)][-12:]
    runtime['recentEngaged'] = [str(value) for value in runtime['recentEngaged'] if str(value)][-12:]
    # The backstage store is bounded. Active/dormant threads are retained; old
    # untouched texture can be discarded without mutating canonical state.
    details = runtime['details']
    if len(details) > 80:
        removable = sorted(
            (row for row in details.values() if isinstance(row, dict) and row.get('status') in {'latent', 'dormant', 'texture', 'closed'}),
            key=lambda row: (int(row.get('lastPresentedBeat') or -999), int(row.get('createdBeat') or 0)),
        )
        for row in removable[: max(0, len(details) - 80)]:
            details.pop(str(row.get('id') or ''), None)
    state['sceneOpportunityRuntime'] = runtime
    return runtime


def _new_detail(
    runtime: dict[str, Any],
    *,
    source: str,
    kind: str,
    summary: str,
    scene_key: str,
    beat: int,
    linked_lead_id: str = '',
    linked_front: str = '',
    anchor: str = '',
) -> dict[str, Any]:
    canonical_basis = '|'.join([scene_key, source, kind, _clean(summary, 260), linked_lead_id, linked_front])
    detail_id = f"detail_{_fingerprint(canonical_basis, 18)}"
    existing = runtime['details'].get(detail_id)
    if isinstance(existing, dict):
        return existing
    row = {
        'id': detail_id,
        'sceneKey': scene_key,
        'source': source,
        'kind': kind,
        'summary': _clean(summary, 260),
        'anchor': _clean(anchor, 120),
        'keywords': sorted(_tokens(summary))[:18],
        'status': 'latent',
        'disposition': 'unresolved',
        'createdBeat': beat,
        'lastPresentedBeat': -999,
        'presentedCount': 0,
        'interestCount': 0,
        'lastEngagedBeat': -999,
        'linkedLeadId': linked_lead_id,
        'linkedFront': linked_front,
        'canonical': False,
    }
    runtime['details'][detail_id] = row
    return row


def _seed_prepared_details(state: dict[str, Any], runtime: dict[str, Any], beat: int) -> list[dict[str, Any]]:
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    rows: list[dict[str, Any]] = []
    for idx, lead in enumerate([row for row in (prepared.get('leadWeb') or []) if isinstance(row, dict)]):
        summary = _clean(lead.get('playerView') or lead.get('surfaceQuestion') or '', 250)
        if not summary:
            continue
        rows.append(_new_detail(
            runtime,
            source='prepared_scene',
            kind=str(lead.get('kind') or 'prepared_hook'),
            summary=summary,
            scene_key=runtime['sceneKey'],
            beat=beat,
            linked_lead_id=str(lead.get('id') or f'lead_{idx}'),
            linked_front=str(lead.get('front') or ''),
        ))
    for idx, frame in enumerate([row for row in (prepared.get('entryFrames') or []) if isinstance(row, dict)]):
        summary = _clean(frame.get('playerFacingFrame') or frame.get('purpose') or '', 250)
        if summary:
            rows.append(_new_detail(
                runtime,
                source='scene',
                kind=str(frame.get('kind') or 'entry_detail'),
                summary=summary,
                scene_key=runtime['sceneKey'],
                beat=beat,
                anchor=str(frame.get('site') or ''),
            ))
    return rows


def _seed_world_details(state: dict[str, Any], runtime: dict[str, Any], beat: int) -> list[dict[str, Any]]:
    content = state.get('content') if isinstance(state.get('content'), dict) else {}
    world = content.get('world') if isinstance(content.get('world'), dict) else {}
    foundry = world.get('worldFoundry') if isinstance(world.get('worldFoundry'), dict) else {}
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    location = _clean(scene.get('location') or 'le lieu actuel', 80)
    rows: list[dict[str, Any]] = []
    for region in [row for row in (foundry.get('regions') or []) if isinstance(row, dict)][:5]:
        name = _clean(region.get('name') or '', 80)
        pressure = _clean(region.get('pressure') or '', 100)
        landmark = _clean(region.get('landmark') or '', 80)
        summary = f"À {location}, un signe local de la pression « {pressure or 'ordinaire'} » de {name or 'la région'} peut apparaître autour de {landmark or 'un usage quotidien'}, sans devenir automatiquement une quête."
        rows.append(_new_detail(runtime, source='world', kind='regional_trace', summary=summary, scene_key=runtime['sceneKey'], beat=beat, anchor=name or landmark))
    for faction in [row for row in (foundry.get('factions') or []) if isinstance(row, dict)][:5]:
        name = _clean(faction.get('name') or '', 80)
        method = _clean(faction.get('method') or faction.get('signature') or '', 100)
        summary = f"Une trace indirecte de {name or 'une puissance du monde'} peut se manifester par {method or 'une méthode reconnaissable'}, sans révéler son rôle réel ni la rattacher forcément au scénario principal."
        rows.append(_new_detail(runtime, source='world', kind='faction_trace', summary=summary, scene_key=runtime['sceneKey'], beat=beat, linked_front=name))
    for affordance in [row for row in (foundry.get('meetingAffordances') or []) if isinstance(row, dict)][:4]:
        summary = _clean(affordance.get('playerFacingUse') or '', 250)
        if summary:
            rows.append(_new_detail(runtime, source='world', kind=str(affordance.get('kind') or 'social_space'), summary=summary, scene_key=runtime['sceneKey'], beat=beat, anchor=str(affordance.get('site') or '')))
    return rows


def _seed_ambient_details(state: dict[str, Any], runtime: dict[str, Any], beat: int) -> list[dict[str, Any]]:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    location = _clean(scene.get('location') or 'le lieu actuel', 80)
    genre = _genre_key(state)
    rows: list[dict[str, Any]] = []
    for idx, seed in enumerate(_GENRE_AMBIENT.get(genre, _GENRE_AMBIENT['generic'])):
        summary = f"À {location}, {seed['cue']}. Ce détail peut rester texture, recevoir une explication locale, ou devenir un fil optionnel si les joueurs y reviennent."
        rows.append(_new_detail(runtime, source='ambient', kind=seed['kind'], summary=summary, scene_key=runtime['sceneKey'], beat=beat, anchor=location))
    return rows


def _action_consequence_summary(action_text: str, action_kind: str, outcome: str) -> tuple[str, str]:
    action = _clean(action_text, 150) or 'l’action actuelle'
    outcome = str(outcome or 'freeform').lower()
    kind = str(action_kind or 'freeform').lower()
    if kind in {'search', 'study', 'observe'}:
        shape = 'un objet déplacé, une source secondaire, une contradiction locale ou une personne qui remarque l’enquête'
    elif kind in {'parley', 'assist', 'protect'}:
        shape = 'une dette, une attente, une réaction de témoin ou une relation rendue disponible'
    elif kind in {'move', 'sneak', 'maneuver', 'interact'}:
        shape = 'un accès latéral, une trace laissée, un obstacle déplacé ou un changement de circulation'
    elif kind in {'attack', 'defend', 'resist'}:
        shape = 'une position modifiée, un objet endommagé, un témoin exposé ou une menace qui change de cible'
    else:
        shape = 'une trace matérielle, sociale, spatiale ou temporelle indépendante de l’objectif principal'
    if outcome in {'failure', 'mishap'}:
        qualifier = 'Le coût de l’échec peut créer'
    elif outcome == 'mixed success':
        qualifier = 'Le succès avec coût peut ouvrir une prise tout en créant'
    else:
        qualifier = 'La réussite ou l’initiative peut rendre disponible'
    return 'player_consequence', f"{qualifier} {shape}, à partir de « {action} », sans pré-écrire ce que les joueurs doivent en faire."


def _seed_action_detail(state: dict[str, Any], runtime: dict[str, Any], beat: int, *, action_text: str, resolution: Any) -> dict[str, Any]:
    kind = str(getattr(resolution, 'action_kind', '') or 'freeform')
    outcome = str(getattr(resolution, 'outcome', '') or 'freeform')
    source, summary = _action_consequence_summary(action_text, kind, outcome)
    # Action details are per-beat, so include the beat in the identity.
    return _new_detail(runtime, source=source, kind=f'{kind}_{outcome}'.replace(' ', '_'), summary=f"Beat {beat}: {summary}", scene_key=runtime['sceneKey'], beat=beat, anchor=_clean(action_text, 80))


def _recent_gm_sentences(state: dict[str, Any], limit: int = 5) -> list[str]:
    history = state.get('history') if isinstance(state.get('history'), list) else []
    rows: list[str] = []
    for row in reversed(history):
        if not isinstance(row, dict) or str(row.get('type') or '') != 'gm':
            continue
        text = str(row.get('text') or '').strip()
        for sentence in re.split(r'(?<=[.!?])\s+', text):
            sentence = _clean(sentence, 280)
            if sentence:
                rows.append(sentence)
        if len(rows) >= limit * 4:
            break
    return rows[: limit * 4]


def _explicit_detail_interest(action_text: str) -> bool:
    text = _norm(action_text)
    markers = (
        'je m interesse', 'je mintéresse', 'je examine', 'j examine', 'je regarde', 'j observe',
        'je touche', 'je suis ce', 'je reviens sur', 'je retourne', 'je vérifie encore', 'je verifie encore', 'ce détail', 'ce detail', 'cette anomalie',
        'pourquoi', 'etrange', 'étrange', 'anormal', 'inhabituel', 'décalage', 'decalage',
    )
    return any(marker in text for marker in markers)


def capture_player_interest(state: dict[str, Any], *, action_text: str, beat: int) -> dict[str, Any] | None:
    runtime = ensure_scene_opportunity_runtime(state)
    action_tokens = _tokens(action_text)
    explicit = _explicit_detail_interest(action_text)
    if not action_tokens:
        return None
    candidates: list[tuple[int, int, int, int, dict[str, Any]]] = []
    source_priority = {
        'emergent_narration': 6,
        'ambient': 5,
        'prepared_scene': 5,
        'scene': 4,
        'world': 4,
        'player_consequence': 1,
    }
    for detail in runtime['details'].values():
        if not isinstance(detail, dict) or detail.get('status') in {'closed'}:
            continue
        overlap = len(action_tokens & set(detail.get('keywords') or []))
        if overlap >= 2 or ((explicit or int(detail.get('interestCount') or 0) > 0) and overlap >= 1):
            candidates.append((
                int(detail.get('interestCount') or 0),
                overlap,
                source_priority.get(str(detail.get('source') or ''), 0),
                int(detail.get('presentedCount') or 0),
                detail,
            ))
    # Explicit player attention should bind to the most concrete scene/world
    # affordance, not to a generic consequence record that happened to collect
    # a high interest count from repeated boilerplate AI actions. Outside an
    # explicit revisit, continuity of prior interest remains the first signal.
    if explicit:
        candidates.sort(key=lambda row: (row[2], row[1], row[0], row[3]), reverse=True)
    else:
        candidates.sort(key=lambda row: (row[0], row[1], row[2], row[3]), reverse=True)
    detail = candidates[0][4] if candidates else None
    if detail is None:
        best_sentence = ''
        best_overlap = 0
        for sentence in _recent_gm_sentences(state):
            overlap = len(action_tokens & _tokens(sentence))
            if overlap > best_overlap and (overlap >= 2 or (explicit and overlap >= 1)):
                best_sentence = sentence
                best_overlap = overlap
        if best_sentence:
            # If the sentence echoes a prepared lead, preserve that provenance.
            prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
            linked_lead = ''
            linked_front = ''
            for lead in [row for row in (prepared.get('leadWeb') or []) if isinstance(row, dict)]:
                if len(_tokens(best_sentence) & _tokens(lead.get('playerView') or '')) >= 2:
                    linked_lead = str(lead.get('id') or '')
                    linked_front = str(lead.get('front') or '')
                    break
            detail = _new_detail(
                runtime,
                source='prepared_scene' if linked_lead else 'emergent_narration',
                kind='noticed_detail',
                summary=best_sentence,
                scene_key=runtime['sceneKey'],
                beat=beat,
                linked_lead_id=linked_lead,
                linked_front=linked_front,
            )
    if not isinstance(detail, dict):
        return None
    # Once a player names or manipulates a detail, retain the vocabulary they
    # used as an alias for the same affordance. This prevents a concretised
    # ambient detail (for example, "the blue rope") from being shadowed on
    # the next turn by the generic player-consequence record created from the
    # first inspection. The identity stays stable; only its player-facing
    # vocabulary becomes more precise.
    existing_keywords = [str(token) for token in (detail.get('keywords') or []) if str(token)]
    merged_keywords = list(existing_keywords)
    for token in sorted(action_tokens):
        if token not in merged_keywords:
            merged_keywords.append(token)
    detail['keywords'] = merged_keywords[:32]
    if explicit:
        detail['playerFacingAnchor'] = _clean(action_text, 220)
    detail['interestCount'] = int(detail.get('interestCount') or 0) + 1
    detail['lastEngagedBeat'] = beat
    if detail.get('status') in {'latent', 'observed', 'dormant'}:
        detail['status'] = 'engaged'
    runtime['recentEngaged'] = (list(runtime.get('recentEngaged') or []) + [str(detail.get('id') or '')])[-12:]
    runtime['stats']['engaged'] = int(runtime['stats'].get('engaged') or 0) + 1
    state['sceneOpportunityRuntime'] = runtime
    return deepcopy(detail)


def _active_threads(runtime: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        row for row in runtime.get('threads', {}).values()
        if isinstance(row, dict) and row.get('status') in {'active', 'dormant'}
    ]


def _promotion_recommendation(state: dict[str, Any], runtime: dict[str, Any], engaged: dict[str, Any] | None, *, phase: str = '') -> str:
    if not isinstance(engaged, dict):
        return 'none'
    policy = scene_opportunity_policy(state)
    source = str(engaged.get('source') or '')
    interest = int(engaged.get('interestCount') or 0)
    if source == 'prepared_scene':
        return 'tie_existing_or_deepen'
    if source == 'player_consequence':
        return 'follow_consequence_or_side_thread'
    if interest >= int(policy.get('promotionInterestThreshold') or 2) and len(_active_threads(runtime)) < int(policy.get('maxActiveThreads') or 3):
        # A tense beat may be the wrong moment to foreground the thread, but
        # repeated player attention must not be forgotten merely because the
        # scene is under pressure. The same-call GM may register the optional
        # thread now and leave it dormant until pacing permits.
        if phase in {'climax', 'pressure'}:
            return 'optional_side_thread_available_after_current_pressure'
        return 'optional_side_thread_available'
    if phase in {'climax', 'pressure'} and source not in {'prepared_scene', 'player_consequence'}:
        return 'deepen_or_defer'
    return 'deepen_locally_without_forcing_quest'


def narrative_length_target(state: dict[str, Any], *, phase: str, action_kind: str) -> dict[str, Any]:
    rule = state.get('ruleSystem') if isinstance(state.get('ruleSystem'), dict) else {}
    mode = str(rule.get('mode') or 'freeform')
    profile = _generation_profile(state)
    if mode == 'structured':
        low, high = (140, 240)
    elif mode == 'structured_light':
        low, high = (165, 285)
    else:
        low, high = (200, 340)
    if _genre_key(state) in {'investigation_horror', 'gothic'}:
        low += 20
        high += 40
    if phase in {'revelation', 'climax', 'orientation'}:
        low += 30
        high += 60
    elif phase == 'breath':
        low = max(120, low - 25)
        high = max(low + 60, high - 35)
    if profile == 'economy':
        # Economy removes auxiliary calls, not the narrative core. It may be
        # slightly tighter, but never collapses into a one-line system message.
        low = max(110, low - 20)
        high = max(low + 50, high - 40)
    elif profile == 'rich':
        low += 40
        high += 80
    low = min(low, 360)
    high = min(max(high, low + 50), 480)
    paragraphs = 2 if high <= 220 else 3 if high <= 340 else 4
    return {
        'minWords': low,
        'maxWords': high,
        'paragraphs': f'2-{paragraphs}',
        'ending': 'open_situation_or_natural_invitation',
        'questionRequired': False,
    }


def _source_rank(source: str) -> int:
    return {
        'engaged': 100,
        'scene': 40,
        'world': 35,
        'player_consequence': 30,
        'prepared_scene': 25,
        'ambient': 20,
        'emergent_narration': 50,
    }.get(source, 10)


def build_scene_opportunity_prompt_frame(state: dict[str, Any], *, action_text: str, resolution: Any, phase: str = '') -> str:
    policy = scene_opportunity_policy(state)
    if not policy.get('enabled'):
        return ''
    runtime = ensure_scene_opportunity_runtime(state)
    beat = int(((state.get('ludicQualityRuntime') or {}).get('gmBeatCount') or 0))
    engaged = capture_player_interest(state, action_text=action_text, beat=beat)
    runtime = ensure_scene_opportunity_runtime(state)
    prepared = _seed_prepared_details(state, runtime, beat)
    world = _seed_world_details(state, runtime, beat)
    ambient = _seed_ambient_details(state, runtime, beat)
    action_detail = _seed_action_detail(state, runtime, beat, action_text=action_text, resolution=resolution)

    candidates: list[dict[str, Any]] = []
    if engaged:
        engaged_row = runtime['details'].get(str(engaged.get('id') or ''))
        if isinstance(engaged_row, dict):
            candidates.append(engaged_row)
    source_buckets = [
        ('scene', prepared),
        ('world', world),
        ('player_consequence', [action_detail]),
        ('ambient', ambient),
        ('prepared_scene', prepared),
    ]
    recent = set(runtime.get('recentPresented') or [])
    beat_seed = beat + int(state.get('turn') or 0)
    for desired_source, bucket in source_buckets:
        rows = [row for row in bucket if isinstance(row, dict) and str(row.get('id') or '') not in {str(x.get('id') or '') for x in candidates}]
        rows.sort(key=lambda row: (
            0 if str(row.get('id') or '') not in recent else 1,
            int(row.get('presentedCount') or 0),
            (int(_fingerprint(row.get('id') or '0', 6), 16) + beat_seed) % 997,
        ))
        chosen = next((row for row in rows if desired_source == 'scene' and row.get('source') == 'scene'), None)
        if chosen is None:
            chosen = next((row for row in rows if desired_source == row.get('source')), None)
        if chosen is None and rows:
            chosen = rows[0]
        if chosen is not None:
            candidates.append(chosen)
        if len(candidates) >= int(policy.get('maxPromptAffordances') or 4):
            break

    # Guarantee diversity: at least scene/ambient, world, and player consequence
    # when those sources exist, without forcing every cue into public narration.
    distinct: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for row in candidates:
        detail_id = str(row.get('id') or '')
        if detail_id and detail_id not in seen_ids:
            distinct.append(row)
            seen_ids.add(detail_id)
    candidates = distinct[: int(policy.get('maxPromptAffordances') or 4)]

    length = narrative_length_target(state, phase=phase or 'development', action_kind=str(getattr(resolution, 'action_kind', '') or 'freeform'))
    recommendation = _promotion_recommendation(state, runtime, engaged, phase=phase)
    active_threads = sorted(_active_threads(runtime), key=lambda row: int(row.get('lastTouchedBeat') or 0), reverse=True)
    frame = {
        'version': SCENE_AFFORDANCE_VERSION,
        'frameKey': f"{int(state.get('turn') or 0)}:{_fingerprint(action_text)}:{beat}",
        'beat': beat,
        'sceneKey': runtime['sceneKey'],
        'phase': str(phase or 'development'),
        'narrative': length,
        'affordances': [
            {
                'id': str(row.get('id') or ''),
                'source': str(row.get('source') or ''),
                'kind': str(row.get('kind') or ''),
                'cue': _clean(row.get('summary') or '', 220),
                'status': str(row.get('status') or 'latent'),
                'interest': int(row.get('interestCount') or 0),
                'linkedFront': str(row.get('linkedFront') or ''),
            }
            for row in candidates
        ],
        'engagedDetail': deepcopy(engaged or {}),
        'promotionRecommendation': recommendation,
        'activeThreads': [
            {
                'id': str(row.get('id') or ''),
                'title': _clean(row.get('title') or row.get('summary') or '', 100),
                'status': str(row.get('status') or ''),
                'interest': int(row.get('interestCount') or 0),
            }
            for row in active_threads[:3]
        ],
        'workload': {
            'activeThreads': len(active_threads),
            'maxActiveThreads': int(policy.get('maxActiveThreads') or 3),
        },
    }
    runtime['lastFrame'] = deepcopy(frame)
    state['sceneOpportunityRuntime'] = runtime

    affordance_lines = []
    for row in frame['affordances']:
        affordance_lines.append(
            f"- id={row['id']} source={row['source']} kind={row['kind']} interest={row['interest']}: {row['cue']}"
        )
    engaged_line = ''
    if engaged:
        engaged_line = (
            f"Player-engaged detail: id={engaged.get('id')} source={engaged.get('source')} interest={engaged.get('interestCount')}; "
            f"recommendation={recommendation}.\n"
        )
    thread_line = ''
    if frame['activeThreads']:
        thread_line = 'Optional active threads: ' + ' | '.join(f"{row['id']}:{row['title']}" for row in frame['activeThreads']) + '\n'
    directive_line = ''
    if policy.get('sameCallDisposition') and engaged:
        directive_line = (
            'Optional hidden disposition for the engaged detail only: '
            '<gm_opportunities>[{"detailId":"id","disposition":"texture|deepen|side_thread|tie_existing|defer|close","title":"short","reason":"short"}]</gm_opportunities>. '
            'Use side_thread only when player interest, rhythm, and active-thread load justify it; this backstage choice is not itself canonical world truth.\n'
        )
    return (
        f"Open scene field (backstage): narrative={length['minWords']}-{length['maxWords']} words; paragraphs={length['paragraphs']}; "
        f"questionRequired=false; activeThreads={frame['workload']['activeThreads']}/{frame['workload']['maxActiveThreads']}.\n"
        + '\n'.join(affordance_lines) + '\n'
        + engaged_line + thread_line
        + 'Use two to four coherent affordances from different sources when the fiction supports them, but weave them into prose rather than listing a menu. '
        'At least one available vector should be independent of the main scenario: a person, place, object, route, institution, timing, or consequence the players may ignore. '
        'Not every abnormal detail is a clue or quest: it may remain texture, gain a local explanation, connect to existing prep, or become an optional thread only after genuine player interest. '
        'Never retroactively make every noticed detail part of hidden truth. Let player-created consequences open new possibilities. '
        'Render every surfaced affordance in the session language: paraphrase mixed-language source labels and never echo internal placeholders or truncated machine text. '
        'Do not close the beat around a single prescribed question; end with an open situation, a natural line of dialogue, a visible change, or a non-exclusive invitation.\n'
        + directive_line
    )


def build_living_campaign_prompt_frame(
    state: dict[str, Any],
    *,
    actor: dict[str, Any] | None,
    action_text: str = '',
    max_recent_scenes: int = 3,
) -> str:
    """Give the AI GM a bounded, state-grounded campaign generation frame.

    This frame is intentionally advisory: it supplies style, established
    history, character affordances and recent scene dynamics without choosing
    outcomes or making an ordinary conversation advance time.
    """
    actor = actor if isinstance(actor, dict) else {}
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    profile = prepared.get('tableStyleProfile') if isinstance(prepared.get('tableStyleProfile'), dict) else {}
    axes = prepared.get('scenarioAxes') if isinstance(prepared.get('scenarioAxes'), dict) else {}
    style = str(profile.get('mode') or profile.get('style') or axes.get('tableStyleMode') or '').strip()
    style_intent = str(profile.get('description') or profile.get('guidance') or profile.get('tone') or '').strip()
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    runtime = state.get('worldContinuityRuntime') if isinstance(state.get('worldContinuityRuntime'), dict) else {}
    ledger = [row for row in (runtime.get('sceneLedger') or []) if isinstance(row, dict)]
    recent_scenes = []
    for row in ledger[-max(1, min(4, int(max_recent_scenes))):]:
        objective = _clean(row.get('objective') or '', 130)
        danger = _clean(row.get('danger') or '', 130)
        if objective or danger:
            recent_scenes.append(f"{objective or 'enjeu non formulé'} / {danger or 'pression non formulée'}")

    sheet = actor.get('rulesSheet') if isinstance(actor.get('rulesSheet'), dict) else {}
    skills = [row for row in (sheet.get('skills') or []) if isinstance(row, dict) and str(row.get('name') or '').strip()]
    skills.sort(key=lambda row: (-int(row.get('value') or 0), str(row.get('name') or '')))
    skill_line = ', '.join(
        f"{_clean(row.get('name'), 48)} {int(row.get('value') or 0)}"
        for row in skills[:5]
    )
    inventory = actor.get('inventory') if isinstance(actor.get('inventory'), list) else []
    equipment_names = []
    for item in inventory:
        label = str(item.get('name') or item.get('label') or '') if isinstance(item, dict) else str(item)
        label = _clean(label, 50)
        if label and label not in equipment_names:
            equipment_names.append(label)
    equipment_line = ', '.join(equipment_names[:5])

    lived_frame = ''
    temporal_frame = ''
    actor_id = str(actor.get('id') or '')
    if actor_id:
        try:
            from branch_demo.character_development import character_development_prompt_frame
            lived_frame = character_development_prompt_frame(state, actor_id, max_priorities=3, max_relationships=2)
        except (KeyError, TypeError, ValueError):
            lived_frame = ''
        try:
            from branch_demo.temporal_memory import canonical_temporal_prompt_frame
            temporal_frame = canonical_temporal_prompt_frame(state, max_events=3, max_facts=5, actor_id=actor_id)
        except (KeyError, TypeError, ValueError):
            temporal_frame = ''

    parts = [
        'Living campaign frame (AI GM authority; grounded suggestions, not a deterministic script):',
        f"chosenStyle={style or 'unspecified'}" + (f" — {style_intent[:180]}" if style_intent else ''),
        f"currentSituation={_clean(scene.get('objective') or '', 180)}; pressure={_clean(scene.get('danger') or '', 180)}; place={_clean(scene.get('location') or '', 100)}",
    ]
    if recent_scenes:
        parts.append('recentSceneStructures=' + ' | '.join(recent_scenes))
    situation_patterns = [row for row in (prepared.get('situationPatterns') or []) if isinstance(row, dict)]
    if situation_patterns:
        parts.append('availableSituationShapes=' + ' | '.join(
            f"{_clean(row.get('id'), 36)}: {_clean(row.get('conflict'), 110)}; stakes={_clean(row.get('stakes'), 72)}; pressure={_clean(row.get('pressure'), 72)}; approaches={_clean(row.get('approaches'), 120)}; outcomeSpace={_clean(row.get('possibleResolutionShape'), 100)}"
            for row in situation_patterns[:4]
        ))
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    current_location = str(scene.get('location') or '').strip().casefold()
    motivations = []
    for group_name in ('npcs', 'aiPlayers'):
        for row in actors.get(group_name, []) if isinstance(actors.get(group_name), list) else []:
            if not isinstance(row, dict):
                continue
            location = str(row.get('currentLocation') or row.get('location') or '').strip()
            if location and current_location and location.casefold() != current_location:
                continue
            name = _clean(row.get('name') or '', 48)
            goal = _clean(row.get('objective') or row.get('agenda') or row.get('providerAgenda') or row.get('privateObjective') or '', 110)
            if name and goal:
                motivations.append(f"{name}: {goal}")
    if motivations:
        parts.append('relevantNonHumanActorGoals (GM-only; do not assume player characters know private goals)=' + ' | '.join(motivations[:4]))
    fronts = [row for row in (prepared.get('fronts') or []) if isinstance(row, dict)]
    if fronts:
        parts.append('campaignFronts=' + ' | '.join(
            f"{_clean(row.get('name'), 54)}: goal={_clean(row.get('drive') or row.get('objective'), 90)}; pressure={_clean(row.get('pressure') or row.get('escalation'), 75)}"
            for row in fronts[:3]
        ))
    if skill_line:
        parts.append(f"actingCharacterSheetSkills={skill_line}; use the actual rules sheet to open or tune a plausible approach, never to dictate the player’s choice")
    if equipment_line:
        parts.append(f"availableEquipment={equipment_line}")
    if lived_frame:
        parts.append('establishedCharacterDevelopment=' + lived_frame[:900])
    if temporal_frame:
        parts.append('actorScopedCanonicalHistory=' + temporal_frame[:1200])
    if action_text.strip():
        parts.append(f"currentPlayerDecision={_clean(action_text, 220)}")
    parts.append(
        'For a natural opening or scene transition, combine the chosen style with current world conditions, actors’ own goals, established events and relevant character facts. '
        'Give enough observable information to act and leave more than one plausible approach when the situation supports them. '
        'Compare conflict, stakes, pressure, approaches and resolution shape with recent scenes; avoid repeating the same structure under new names unless an established consequence has materially changed it. '
        'A return is welcome when it pays off a player choice or changed world state. Do not interrupt a useful conversation, force an incident, advance a tactical turn, or impose a choice just to create variety. '
        'A companion may offer or prepare a plan, but must leave consequential group commitment to the players unless they delegated it. Factions may act on their own established clocks and goals; show only evidence available to the characters and leave their response open. '
        'Treat only canonical, evidenced events as established history; keep a rumor, proposal or NPC claim at its actual certainty and visibility. The current player action controls what their character attempts; rules and world state control the outcome.'
    )
    return '\n'.join(parts)[:3000]


def split_gm_opportunity_directives(text: str, *, max_items: int = 2) -> tuple[str, list[dict[str, Any]]]:
    raw = str(text or '')
    match = _OPPORTUNITY_PATTERN.search(raw)
    if match is None:
        return raw.strip(), []
    public_text = (raw[:match.start()] + raw[match.end():]).strip()
    try:
        payload = json.loads(match.group(1))
    except Exception:
        return public_text or raw.strip(), []
    if isinstance(payload, dict):
        payload = [payload]
    rows = [deepcopy(row) for row in payload if isinstance(row, dict)] if isinstance(payload, list) else []
    return public_text, rows[: max(0, int(max_items or 0))]


def apply_gm_opportunity_directives(
    state: dict[str, Any],
    directives: list[dict[str, Any]],
    *,
    public_text: str,
    action_text: str,
) -> list[dict[str, Any]]:
    runtime = ensure_scene_opportunity_runtime(state)
    policy = scene_opportunity_policy(state)
    applied: list[dict[str, Any]] = []
    for directive in directives[:2]:
        if not isinstance(directive, dict):
            continue
        detail_id = str(directive.get('detailId') or '').strip()
        disposition = str(directive.get('disposition') or '').strip().lower()
        detail = runtime['details'].get(detail_id)
        if not isinstance(detail, dict) or disposition not in _ALLOWED_DISPOSITIONS:
            continue
        # The GM may disposition only a detail currently engaged by players or
        # one explicitly offered in the latest frame. This prevents arbitrary
        # hidden thread creation.
        offered_ids = {
            str(row.get('id') or '') for row in ((runtime.get('lastFrame') or {}).get('affordances') or [])
            if isinstance(row, dict)
        }
        if detail_id not in offered_ids and int(detail.get('interestCount') or 0) <= 0:
            continue
        reason = _clean(directive.get('reason') or '', 180)
        title = _clean(directive.get('title') or detail.get('summary') or '', 110)
        result = {'detailId': detail_id, 'disposition': disposition, 'applied': False, 'reason': reason}
        if disposition == 'side_thread':
            active = _active_threads(runtime)
            threshold = int(policy.get('promotionInterestThreshold') or 2)
            source = str(detail.get('source') or '')
            eligible = int(detail.get('interestCount') or 0) >= threshold or source in {'prepared_scene', 'player_consequence'}
            if eligible and len(active) < int(policy.get('maxActiveThreads') or 3):
                existing = next((row for row in runtime['threads'].values() if isinstance(row, dict) and row.get('detailId') == detail_id and row.get('status') != 'resolved'), None)
                created_thread = not isinstance(existing, dict)
                if created_thread:
                    thread_id = f"thread_{int(runtime.get('threadSeq') or 1):04d}"
                    runtime['threadSeq'] = int(runtime.get('threadSeq') or 1) + 1
                    current_phase = str(((runtime.get('lastFrame') or {}).get('phase') or 'development'))
                    thread_status = 'dormant' if current_phase in {'pressure', 'climax'} else 'active'
                    existing = {
                        'id': thread_id,
                        'detailId': detail_id,
                        'title': title,
                        'summary': _clean(detail.get('summary') or '', 240),
                        'status': thread_status,
                        'scope': 'optional_side_thread',
                        'createdBeat': int(((runtime.get('lastFrame') or {}).get('beat') or 0)),
                        'lastTouchedBeat': int(((runtime.get('lastFrame') or {}).get('beat') or 0)),
                        'interestCount': int(detail.get('interestCount') or 0),
                        'linkedFront': str(detail.get('linkedFront') or ''),
                        'originSource': source,
                        'optional': True,
                        'canonical': False,
                    }
                    runtime['threads'][thread_id] = existing
                was_promoted = detail.get('status') == 'promoted'
                detail['status'] = 'promoted'
                detail['disposition'] = 'side_thread'
                detail['threadId'] = str(existing.get('id') or '')
                if created_thread and not was_promoted:
                    runtime['stats']['promoted'] = int(runtime['stats'].get('promoted') or 0) + 1
                result.update({'applied': True, 'threadId': existing.get('id')})
            else:
                result['reason'] = 'side_thread_not_eligible_or_capacity_full'
        elif disposition == 'deepen':
            # Deepening a promoted affordance enriches its optional thread; it
            # must not silently erase the promotion state or its provenance.
            if detail.get('status') != 'promoted':
                detail['status'] = 'deepened'
            detail['disposition'] = 'deepen'
            detail['lastPublicElaboration'] = _clean(public_text, 280)
            linked = next((row for row in runtime['threads'].values() if isinstance(row, dict) and row.get('detailId') == detail_id and row.get('status') != 'resolved'), None)
            if isinstance(linked, dict):
                linked['lastTouchedBeat'] = int(((runtime.get('lastFrame') or {}).get('beat') or 0))
                linked['interestCount'] = int(detail.get('interestCount') or 0)
            runtime['stats']['deepened'] = int(runtime['stats'].get('deepened') or 0) + 1
            result['applied'] = True
        elif disposition == 'tie_existing':
            if str(detail.get('linkedLeadId') or detail.get('linkedFront') or ''):
                if detail.get('status') != 'promoted':
                    detail['status'] = 'deepened'
                detail['disposition'] = 'tie_existing'
                runtime['stats']['deepened'] = int(runtime['stats'].get('deepened') or 0) + 1
                result['applied'] = True
        elif disposition == 'texture':
            if detail.get('status') == 'promoted':
                result['reason'] = 'promoted_optional_thread_not_downgraded_to_texture'
            else:
                detail['status'] = 'texture'
                detail['disposition'] = 'texture'
                result['applied'] = True
        elif disposition == 'defer':
            linked = next((row for row in runtime['threads'].values() if isinstance(row, dict) and row.get('detailId') == detail_id and row.get('status') != 'resolved'), None)
            if isinstance(linked, dict):
                linked['status'] = 'dormant'
                linked['lastTouchedBeat'] = int(((runtime.get('lastFrame') or {}).get('beat') or 0))
                detail['status'] = 'promoted'
            else:
                detail['status'] = 'dormant'
            detail['disposition'] = 'defer'
            runtime['stats']['deferred'] = int(runtime['stats'].get('deferred') or 0) + 1
            result['applied'] = True
        elif disposition == 'close':
            linked = next((row for row in runtime['threads'].values() if isinstance(row, dict) and row.get('detailId') == detail_id and row.get('status') != 'resolved'), None)
            if isinstance(linked, dict):
                linked['status'] = 'resolved'
                linked['resolvedBeat'] = int(((runtime.get('lastFrame') or {}).get('beat') or 0))
            detail['status'] = 'closed'
            detail['disposition'] = 'close'
            runtime['stats']['closed'] = int(runtime['stats'].get('closed') or 0) + 1
            result['applied'] = True
        if result['applied']:
            detail['lastDispositionReason'] = reason
            detail['lastDispositionAction'] = _clean(action_text, 180)
        applied.append(result)
    state['sceneOpportunityRuntime'] = runtime
    return applied


def record_scene_opportunity_beat(state: dict[str, Any], *, text: str, action_text: str, resolution: Any) -> dict[str, Any]:
    runtime = ensure_scene_opportunity_runtime(state)
    frame = runtime.get('lastFrame') if isinstance(runtime.get('lastFrame'), dict) else {}
    public_tokens = _tokens(text)
    used: list[str] = []
    for offered in frame.get('affordances') or []:
        if not isinstance(offered, dict):
            continue
        detail_id = str(offered.get('id') or '')
        detail = runtime['details'].get(detail_id)
        if not isinstance(detail, dict):
            continue
        overlap = len(public_tokens & set(detail.get('keywords') or []))
        if overlap >= 2 or (detail.get('source') == 'player_consequence' and overlap >= 1):
            detail['presentedCount'] = int(detail.get('presentedCount') or 0) + 1
            detail['lastPresentedBeat'] = int(frame.get('beat') or 0)
            if detail.get('status') == 'latent':
                detail['status'] = 'observed'
            used.append(detail_id)
    runtime['recentPresented'] = (list(runtime.get('recentPresented') or []) + used)[-12:]
    runtime['stats']['presented'] = int(runtime['stats'].get('presented') or 0) + len(used)
    runtime['lastBeat'] = {
        'beat': int(frame.get('beat') or 0),
        'action': _clean(action_text, 180),
        'actionKind': str(getattr(resolution, 'action_kind', '') or ''),
        'outcome': str(getattr(resolution, 'outcome', '') or ''),
        'usedDetailIds': used,
        'wordCount': len(re.findall(r"\b[\wÀ-ÿ'-]+\b", str(text or ''))),
        'endedWithQuestion': str(text or '').rstrip().endswith('?'),
    }
    state['sceneOpportunityRuntime'] = runtime
    return deepcopy(runtime['lastBeat'])


def scene_opportunity_summary(state: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_scene_opportunity_runtime(state)
    details = [row for row in runtime.get('details', {}).values() if isinstance(row, dict)]
    threads = [row for row in runtime.get('threads', {}).values() if isinstance(row, dict)]
    return {
        'version': SCENE_AFFORDANCE_VERSION,
        'sceneKey': str(runtime.get('sceneKey') or ''),
        'detailCount': len(details),
        'observedCount': sum(1 for row in details if row.get('status') in {'observed', 'engaged', 'deepened', 'promoted', 'texture'}),
        'engagedCount': sum(1 for row in details if int(row.get('interestCount') or 0) > 0),
        'activeThreadCount': sum(1 for row in threads if row.get('status') == 'active'),
        'dormantThreadCount': sum(1 for row in threads if row.get('status') == 'dormant'),
        'resolvedThreadCount': sum(1 for row in threads if row.get('status') == 'resolved'),
        'stats': deepcopy(runtime.get('stats') or {}),
        'lastBeat': deepcopy(runtime.get('lastBeat') or {}),
        'lastFrame': {
            'narrative': deepcopy(((runtime.get('lastFrame') or {}).get('narrative') or {})),
            'affordanceSources': [str(row.get('source') or '') for row in ((runtime.get('lastFrame') or {}).get('affordances') or []) if isinstance(row, dict)],
            'promotionRecommendation': str(((runtime.get('lastFrame') or {}).get('promotionRecommendation') or 'none')),
        },
    }
