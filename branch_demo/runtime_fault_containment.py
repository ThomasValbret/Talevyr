from __future__ import annotations

import json
import re
from copy import deepcopy
from typing import Any

ROLE_FAULT_CONTAINMENT_LADDERS = {
    'gm_presenter': [
        'normal_attempt',
        'repair_normalize_if_possible',
        'single_retry_same_slot_if_needed',
        'fallback_to_other_configured_slot_if_available',
        'fallback_to_minimum_continuity_output',
    ],
    'narrator': [
        'normal_attempt',
        'repair_normalize_if_possible',
        'single_retry_same_slot_if_needed',
        'fallback_to_other_configured_slot_if_available',
        'drop_to_empty_narrator_frame',
    ],
    'npc_director': [
        'normal_attempt',
        'repair_normalize_if_possible',
        'single_retry_same_slot_if_needed',
        'fallback_to_other_configured_slot_if_available',
        'fallback_to_deterministic_actor_line',
    ],
    'companion_director': [
        'normal_attempt',
        'repair_normalize_if_possible',
        'single_retry_same_slot_if_needed',
        'fallback_to_other_configured_slot_if_available',
        'fallback_to_deterministic_actor_line',
    ],
    'rules_arbiter': [
        'normal_attempt',
        'repair_normalize_if_possible',
        'single_retry_same_slot_if_needed',
        'drop_rules_overlay_if_unusable',
    ],
}

_TEXT_KEYS = (
    'text',
    'content',
    'message',
    'response',
    'output',
    'narration',
    'action',
    'line',
    'gm_text',
)
_CODE_FENCE_RE = re.compile(r'^```(?:json|text|markdown)?\s*|\s*```$', re.IGNORECASE)
_WHITESPACE_RE = re.compile(r'[ \t\r\f\v]+')
_GM_DEBUG_MARKERS = (
    'hidden prep:',
    'gm system must do',
    'gm system must not do',
    'rules arbiter notes:',
    'retrieved memory:',
    'providerrouting',
    'roleassignments',
    'mustpreserve',
    'world:',
    'scenario:',
    'return only',
    'respond as the gm',
)
_ACTOR_DEBUG_MARKERS = _GM_DEBUG_MARKERS + (
    'what do you do next',
    'que faites-vous ensuite',
)


def ladder_for_role(role: str) -> list[str]:
    return list(ROLE_FAULT_CONTAINMENT_LADDERS.get(str(role or ''), ['normal_attempt', 'fallback_to_deterministic_output']))


def build_playable_continuity_anchor(*, state: dict[str, Any], actor_name: str, action_text: str, outcome: str, guidance: str = '') -> dict[str, Any]:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    world = ((state.get('content') or {}).get('world') or {}).get('title') or 'the current world'
    scenario = ((state.get('content') or {}).get('scenario') or {}).get('title') or 'the current scenario'
    return {
        'worldTitle': str(world),
        'scenarioTitle': str(scenario),
        'location': str(scene.get('location') or ''),
        'objective': str(scene.get('objective') or ''),
        'danger': str(scene.get('danger') or ''),
        'actorName': str(actor_name or ''),
        'actionText': str(action_text or ''),
        'outcome': str(outcome or ''),
        'guidance': str(guidance or ''),
    }


def render_minimum_continuity_output(anchor: dict[str, Any], *, french: bool, failure_reason: str = '') -> str:
    row = anchor if isinstance(anchor, dict) else {}
    world = str(row.get('worldTitle') or ('le monde en cours' if french else 'the current world'))
    scenario = str(row.get('scenarioTitle') or ('le scénario en cours' if french else 'the current scenario'))
    actor_name = str(row.get('actorName') or ('Quelqu’un' if french else 'Someone'))
    action_text = str(row.get('actionText') or ('agit avec prudence' if french else 'acts cautiously')).strip()
    outcome = str(row.get('outcome') or '')
    objective = str(row.get('objective') or ('tenir la ligne' if french else 'hold the line'))
    danger = str(row.get('danger') or ('la pression en cours' if french else 'the current pressure'))
    prefix = ''
    if failure_reason:
        prefix = f"Repli runtime ({failure_reason}). " if french else f"Runtime fallback ({failure_reason}). "
    if outcome in {'critical success', 'strong success', 'success'}:
        turn_line = (
            f"{actor_name} {action_text}, et la situation s’ouvre enfin un peu en faveur de la table."
            if french else
            f"{actor_name} {action_text}, and the situation finally opens a little in the table's favor."
        )
    elif outcome == 'mixed success':
        turn_line = (
            f"{actor_name} {action_text}, et quelque chose cède, mais au prix d’une nouvelle friction immédiate."
            if french else
            f"{actor_name} {action_text}, and something gives way, but at the price of new immediate friction."
        )
    elif outcome in {'failure', 'mishap'}:
        turn_line = (
            f"{actor_name} {action_text}, mais la pression répond avant que la table ne stabilise la scène."
            if french else
            f"{actor_name} {action_text}, but the pressure answers before the table can stabilize the scene."
        )
    else:
        turn_line = (
            f"{actor_name} {action_text}, et la scène reste ouverte juste assez pour exiger une nouvelle décision nette."
            if french else
            f"{actor_name} {action_text}, and the scene stays open just enough to demand a clear next decision."
        )
    tail = (
        f"L’objectif immédiat reste {objective}. Le danger actif reste {danger}. Que faites-vous ensuite ?"
        if french else
        f"The immediate objective remains {objective}. The active danger remains {danger}. What do you do next?"
    )
    return f"[{world} — {scenario}] {prefix}{turn_line} {tail}".strip()


def normalize_role_output(role: str, text: Any) -> dict[str, Any]:
    raw = '' if text is None else str(text)
    repairs: list[str] = []
    candidate = raw.strip()
    if not candidate:
        return {'text': '', 'repairs': repairs}
    if candidate.startswith('```'):
        candidate = _CODE_FENCE_RE.sub('', candidate).strip()
        repairs.append('strip_code_fence')
    extracted = _extract_structured_text(candidate)
    if extracted and extracted != candidate:
        candidate = extracted.strip()
        repairs.append('extract_structured_text')
    candidate = candidate.replace('\r\n', '\n').replace('\r', '\n')
    normalized_lines = [_WHITESPACE_RE.sub(' ', line).strip() for line in candidate.split('\n')]
    if role in {'gm_presenter', 'narrator'}:
        kept: list[str] = []
        previous_blank = False
        for line in normalized_lines:
            if line:
                kept.append(line)
                previous_blank = False
            elif kept and not previous_blank:
                kept.append('')
                previous_blank = True
        candidate = '\n'.join(kept).strip()
    else:
        candidate = '\n'.join(line for line in normalized_lines if line)
    if role in {'npc_director', 'companion_director'}:
        candidate = ' '.join(part.strip() for part in candidate.split('\n') if part.strip())
    return {'text': candidate.strip(), 'repairs': repairs}


def validate_role_output(role: str, text: str, *, max_chars: int | None = None, max_lines: int | None = None, conversation: bool = False) -> dict[str, Any]:
    candidate = str(text or '').strip()
    lowered = candidate.lower()
    if not candidate or len(candidate) < 12:
        return {'ok': False, 'reason': 'empty_or_near_empty'}
    if any(marker in lowered for marker in (_ACTOR_DEBUG_MARKERS if role in {'npc_director', 'companion_director'} else _GM_DEBUG_MARKERS)):
        return {'ok': False, 'reason': 'mixed_layer_garbage'}
    if candidate.startswith('{') or candidate.startswith('['):
        return {'ok': False, 'reason': 'malformed_structure'}
    if role == 'gm_presenter':
        gm_max_chars = int(max_chars or 1400)
        gm_max_lines = int(max_lines or 8)
        if len(candidate) > gm_max_chars or len(candidate.split('\n')) > gm_max_lines:
            return {'ok': False, 'reason': 'overlong_or_noisy'}
        if candidate.count(':') >= 8 and candidate.count('\n') >= 4:
            return {'ok': False, 'reason': 'wrong_role_shape'}
    elif role == 'narrator':
        if len(candidate) > 900 or len(candidate.split('\n')) > 8:
            return {'ok': False, 'reason': 'overlong_or_noisy'}
    elif role in {'npc_director', 'companion_director'}:
        if len(candidate) > (900 if conversation else 260):
            return {'ok': False, 'reason': 'overlong_or_noisy'}
        if '\n' in candidate:
            return {'ok': False, 'reason': 'wrong_role_shape'}
        if '?' in candidate and not conversation:
            return {'ok': False, 'reason': 'wrong_role_shape'}
        if candidate.startswith('-') or candidate.startswith('*'):
            return {'ok': False, 'reason': 'wrong_role_shape'}
    elif role == 'rules_arbiter':
        if len(candidate) > 1200:
            return {'ok': False, 'reason': 'overlong_or_noisy'}
    return {'ok': True, 'reason': ''}


def append_fault_event(existing: dict[str, Any] | None, *, event: dict[str, Any], keep: int = 24) -> dict[str, Any]:
    row = deepcopy(existing) if isinstance(existing, dict) else {}
    log = row.get('recentEvents') if isinstance(row.get('recentEvents'), list) else []
    log.append(deepcopy(event))
    row['recentEvents'] = log[-keep:]
    row['lastEvent'] = deepcopy(event)
    row.setdefault('version', 'runtime_fault_containment_v1')
    return row


def _extract_structured_text(candidate: str) -> str:
    stripped = candidate.strip()
    parsed: Any | None = None
    if stripped.startswith('{') or stripped.startswith('['):
        try:
            parsed = json.loads(stripped)
        except Exception:
            parsed = None
    if parsed is not None:
        extracted = _extract_from_obj(parsed)
        if extracted:
            return extracted
    if '"text"' in stripped or '"content"' in stripped or '"message"' in stripped:
        for key in _TEXT_KEYS:
            match = re.search(rf'"{re.escape(key)}"\s*:\s*"([^"]+)"', stripped)
            if match:
                return match.group(1)
    return stripped


def _extract_from_obj(obj: Any) -> str:
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        for key in _TEXT_KEYS:
            value = obj.get(key)
            extracted = _extract_from_obj(value)
            if extracted:
                return extracted
        for value in obj.values():
            extracted = _extract_from_obj(value)
            if extracted:
                return extracted
    if isinstance(obj, list):
        for value in obj:
            extracted = _extract_from_obj(value)
            if extracted:
                return extracted
    return ''
