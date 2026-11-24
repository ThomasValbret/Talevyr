from __future__ import annotations

import json
import math
import re
from copy import deepcopy
from typing import Any


DEFAULT_CLARIFICATION_POLICY = {
    'version': 'recipient_clarification_policy_v2',
    'enabled': True,
    'mode': 'hybrid_single_pass',
    'maxAttempts': 3,
    'skipVoteMode': 'majority',
    'onMaxAttempts': 'skip_current_turn',
    'minimumConfidence': 0.65,
}


_VAGUE_ONLY_PATTERNS = {
    'ça',
    'ca',
    'ce truc',
    'le truc',
    'là',
    'la',
    'là-bas',
    'la-bas',
    'comme ça',
    'comme ca',
    'fais-le',
    'fait-le',
    'tu sais',
    'pareil',
    'that',
    'that thing',
    'there',
    'over there',
    'do it',
    'you know',
    'same',
}


def normalize_clarification_policy(payload: dict[str, Any] | None) -> dict[str, Any]:
    row = payload if isinstance(payload, dict) else {}
    try:
        maximum = int(row.get('maxAttempts', DEFAULT_CLARIFICATION_POLICY['maxAttempts']))
    except (TypeError, ValueError):
        maximum = int(DEFAULT_CLARIFICATION_POLICY['maxAttempts'])
    try:
        confidence = float(row.get('minimumConfidence', DEFAULT_CLARIFICATION_POLICY['minimumConfidence']))
    except (TypeError, ValueError):
        confidence = float(DEFAULT_CLARIFICATION_POLICY['minimumConfidence'])
    vote_mode = str(row.get('skipVoteMode') or DEFAULT_CLARIFICATION_POLICY['skipVoteMode']).strip()
    if vote_mode not in {'majority', 'unanimous'}:
        vote_mode = str(DEFAULT_CLARIFICATION_POLICY['skipVoteMode'])
    mode = str(row.get('mode') or DEFAULT_CLARIFICATION_POLICY['mode']).strip()
    if mode not in {'hybrid_single_pass', 'deterministic_only', 'legacy_two_stage'}:
        mode = str(DEFAULT_CLARIFICATION_POLICY['mode'])
    return {
        'version': 'recipient_clarification_policy_v2',
        'enabled': bool(row.get('enabled', True)),
        'mode': mode,
        'maxAttempts': max(1, min(8, maximum)),
        'skipVoteMode': vote_mode,
        'onMaxAttempts': 'skip_current_turn',
        'minimumConfidence': max(0.5, min(0.95, confidence)),
    }


def initial_clarification_runtime(policy: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        'version': 'recipient_clarification_runtime_v2',
        'policy': normalize_clarification_policy(policy),
        'status': 'idle',
        'pending': None,
        'lastOutcome': None,
        'history': [],
    }


def required_skip_votes(human_count: int, vote_mode: str) -> int:
    count = max(0, int(human_count or 0))
    if count <= 1:
        return 1
    if str(vote_mode or '') == 'unanimous':
        return count
    return math.floor(count / 2) + 1


def deterministic_clarity_verdict(text: str, *, recipient_name: str = '', french: bool = True) -> dict[str, Any]:
    raw = str(text or '').strip()
    compact = re.sub(r'\s+', ' ', raw).strip()
    normalized = re.sub(r'[^\wÀ-ÿ\-\'’ ]+', '', compact.lower()).strip()
    words = [part for part in re.split(r'\s+', normalized) if part]
    unclear_reason = ''
    if not compact:
        unclear_reason = 'empty_input'
    elif normalized in _VAGUE_ONLY_PATTERNS:
        unclear_reason = 'vague_reference_without_anchor'
    elif len(words) <= 2 and any(token in {'ça', 'ca', 'cela', 'ceci', 'là', 'la-bas', 'that', 'there', 'it', 'this'} for token in words):
        unclear_reason = 'short_deictic_input'
    elif len(compact) < 4:
        unclear_reason = 'near_empty_input'
    clear = not unclear_reason
    name = str(recipient_name or ('le MJ' if french else 'the GM'))
    question = ''
    if not clear:
        question = (
            f"{name} n’a pas compris. Peux-tu répéter en précisant ce que tu fais, demandes ou désignes ?"
            if french
            else f"{name} did not understand. Please repeat and specify what you do, ask, or point to."
        )
    return {
        'clear': clear,
        'confidence': 0.72 if clear else 0.92,
        'reason': 'deterministic_clear_enough' if clear else unclear_reason,
        'question': question,
        'source': 'deterministic_fallback',
    }



_SEMANTIC_CHECK_PATTERNS = (
    r"\b(?:ça|ca|cela|ceci|celui|celle|ceux|celles|lui|leur|eux|elle|elles)\b",
    r"\b(?:là|la-bas|là-bas|ici|comme avant|comme ça|comme ca|pareil)\b",
    r"(?:-(?:le|la|les|lui|leur)\b|\bl['’]autre\b)",
    r"\b(?:it|this|that|those|these|him|her|them|there|same as before|like before)\b",
)


def local_clarity_triage(text: str, *, recipient_name: str = '', french: bool = True) -> dict[str, Any]:
    """Cheap first-pass triage for comprehension.

    It only settles inputs that are obviously clear or obviously unusable.
    Short/deictic lines with enough surrounding language to *possibly* be
    recoverable are sent to one semantic check instead of two LLM stages.
    """
    raw = str(text or '').strip()
    deterministic = deterministic_clarity_verdict(raw, recipient_name=recipient_name, french=french)
    if not deterministic.get('clear'):
        return {**deterministic, 'triage': 'obvious_unclear', 'needsSemanticCheck': False, 'source': 'local_triage'}
    compact = re.sub(r'\s+', ' ', raw).strip()
    words = [part for part in re.split(r'\s+', compact) if part]
    has_deictic = any(re.search(pattern, compact.lower(), flags=re.IGNORECASE) for pattern in _SEMANTIC_CHECK_PATTERNS)
    # A longer, explicit sentence is accepted untouched.  Deictic shorthand is
    # checked only when it is short enough that the missing anchor can matter.
    if has_deictic and len(words) <= 12:
        return {
            'clear': None,
            'confidence': 0.5,
            'reason': 'short_context_dependent_reference',
            'question': '',
            'triage': 'semantic_check',
            'needsSemanticCheck': True,
            'source': 'local_triage',
        }
    return {
        **deterministic,
        'confidence': max(0.90, float(deterministic.get('confidence') or 0.0)),
        'reason': 'local_obvious_clear',
        'triage': 'obvious_clear',
        'needsSemanticCheck': False,
        'source': 'local_triage',
    }


def parse_single_pass_clarity_response(text: str) -> dict[str, Any] | None:
    raw = str(text or '').strip()
    if not raw:
        return None
    candidate = raw
    match = re.search(r'\{.*\}', raw, flags=re.DOTALL)
    if match:
        candidate = match.group(0)
    try:
        payload = json.loads(candidate)
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    status = str(payload.get('status') or '').strip().lower()
    if status not in {'clear', 'needs_clarification'}:
        return None
    try:
        confidence = float(payload.get('confidence') if payload.get('confidence') is not None else 0.75)
    except (TypeError, ValueError):
        confidence = 0.75
    canonical = str(payload.get('canonical_intent') or '').strip()[:1200]
    question = str(payload.get('question') or '').strip()[:500]
    reason = str(payload.get('reason') or ('provider_clear' if status == 'clear' else 'provider_unclear'))[:240]
    return {
        'clear': status == 'clear',
        'confidence': max(0.0, min(1.0, confidence)),
        'reason': reason,
        'question': question,
        'canonicalIntent': canonical,
        'source': 'provider_single_pass',
    }

def parse_clarity_response(text: str) -> dict[str, Any] | None:
    raw = str(text or '').strip()
    if not raw:
        return None
    fields: dict[str, str] = {}
    for line in raw.splitlines():
        if ':' not in line:
            continue
        key, value = line.split(':', 1)
        fields[key.strip().upper()] = value.strip()
    verdict = str(fields.get('VERDICT') or '').upper()
    if verdict not in {'CLEAR', 'UNCLEAR'}:
        first = raw.splitlines()[0].strip().upper()
        if first in {'CLEAR', 'UNCLEAR'}:
            verdict = first
        else:
            return None
    try:
        confidence = float(fields.get('CONFIDENCE') or 0.75)
    except (TypeError, ValueError):
        confidence = 0.75
    return {
        'clear': verdict == 'CLEAR',
        'confidence': max(0.0, min(1.0, confidence)),
        'reason': str(fields.get('REASON') or ('provider_clear' if verdict == 'CLEAR' else 'provider_unclear'))[:240],
        'question': str(fields.get('QUESTION') or '')[:500],
        'source': 'provider_prompt_1',
    }


def strip_reformulation_prefix(text: str) -> str:
    raw = str(text or '').strip()
    raw = re.sub(r'^(?:UNDERSTOOD|REFORMULATION|INTERPRETATION)\s*:\s*', '', raw, flags=re.IGNORECASE)
    return raw.strip()


def public_clarification_runtime(runtime: dict[str, Any] | None, *, viewer_actor_id: str = '') -> dict[str, Any]:
    row = runtime if isinstance(runtime, dict) else initial_clarification_runtime()
    pending = row.get('pending') if isinstance(row.get('pending'), dict) else None
    public_pending = None
    if pending is not None:
        votes = [str(item) for item in (pending.get('skipVotes') or []) if str(item)]
        public_pending = {
            'id': str(pending.get('id') or ''),
            'sourceActorId': str(pending.get('sourceActorId') or ''),
            'sourceActorName': str(pending.get('sourceActorName') or ''),
            'sourceActorType': str(pending.get('sourceActorType') or ''),
            'recipientKind': str(pending.get('recipientKind') or ''),
            'recipientActorId': str(pending.get('recipientActorId') or ''),
            'recipientName': str(pending.get('recipientName') or ''),
            'attemptCount': int(pending.get('attemptCount') or 0),
            'maxAttempts': int(pending.get('maxAttempts') or 0),
            'attemptsRemaining': max(0, int(pending.get('maxAttempts') or 0) - int(pending.get('attemptCount') or 0)),
            'question': str(pending.get('question') or ''),
            'skipVotesCast': len(votes),
            'skipVotesRequired': int(pending.get('skipVotesRequired') or 1),
            'viewerHasVoted': bool(viewer_actor_id and viewer_actor_id in votes),
            'viewerCanRepeat': bool(viewer_actor_id and viewer_actor_id == str(pending.get('sourceActorId') or '')),
            'viewerCanVote': bool(viewer_actor_id and viewer_actor_id in {str(item) for item in (pending.get('eligibleHumanVoterIds') or [])}),
            'openedAt': str(pending.get('openedAt') or ''),
            'updatedAt': str(pending.get('updatedAt') or ''),
        }
    last = row.get('lastOutcome') if isinstance(row.get('lastOutcome'), dict) else {}
    public_last = {
        key: deepcopy(value)
        for key, value in last.items()
        if key not in {'contextualizedInput', 'recipientContext', 'attempts'}
    }
    return {
        'version': 'recipient_clarification_public_v1',
        'status': str(row.get('status') or 'idle'),
        'policy': normalize_clarification_policy(row.get('policy') if isinstance(row.get('policy'), dict) else None),
        'pending': public_pending,
        'lastOutcome': public_last or None,
    }
