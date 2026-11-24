from __future__ import annotations

from copy import deepcopy
import json
import re
from typing import Any


POLICY_VERSION = 'narrative_adjudication_policy_v1'
RULING_RUNTIME_VERSION = 'gm_ruling_runtime_v1'

_OUTCOME_ORDER = {
    'mishap': 0,
    'failure': 1,
    'mixed success': 2,
    'success': 3,
    'strong success': 4,
    'critical success': 4,
}
_ALLOWED_OUTCOMES = set(_OUTCOME_ORDER) | {'freeform'}
_RULING_PATTERN = re.compile(r"<gm_ruling>\s*(\{.*?\})\s*</gm_ruling>", re.IGNORECASE | re.DOTALL)


def normalize_narrative_adjudication_policy(payload: dict[str, Any] | None) -> dict[str, Any]:
    raw = payload if isinstance(payload, dict) else {}
    mode = str(raw.get('mode') or 'narrative_first').strip().lower()
    if mode not in {'narrative_first', 'rules_strict', 'deterministic_local_legacy'}:
        mode = 'narrative_first'
    authority = str(raw.get('gmRulingAuthority') or 'adaptive').strip().lower()
    if authority not in {'adaptive', 'table_fiat', 'advisory_only'}:
        authority = 'adaptive'
    return {
        'version': POLICY_VERSION,
        'mode': mode,
        'gmRulingAuthority': authority,
        'singleNarrativeBeat': bool(raw.get('singleNarrativeBeat', True)),
        'maxOutcomeBandShift': max(0, min(2, int(raw.get('maxOutcomeBandShift', 1) or 1))),
        'maxProgressAdjustment': max(0, min(2, int(raw.get('maxProgressAdjustment', 1) or 1))),
        'maxThreatAdjustment': max(0, min(2, int(raw.get('maxThreatAdjustment', 1) or 1))),
        'truth': (
            'rules_are_advisory_to_the_gm_in_narrative_first_mode; '
            'the_same_gm_call_may_accept_or_adapt_the_suggested_resolution; table_fiat may waive the current mechanical result; '
            'every departure is logged and cannot rewrite already committed canon; no auxiliary rules or narrator call is required'
        ),
    }


def narrative_adjudication_policy(state: dict[str, Any]) -> dict[str, Any]:
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    return normalize_narrative_adjudication_policy(
        config.get('narrativeAdjudicationPolicy') if isinstance(config.get('narrativeAdjudicationPolicy'), dict) else None
    )


def build_adjudication_instruction(
    state: dict[str, Any],
    *,
    action_kind: str,
    outcome: str,
    progress_delta: int,
    threat_delta: int,
    has_roll: bool,
    mechanical_lock: bool = False,
) -> str:
    policy = narrative_adjudication_policy(state)
    behavior = ((state.get('config') or {}).get('behaviorPolicy') or {}) if isinstance(state.get('config'), dict) else {}
    if str(policy.get('mode') or '') != 'narrative_first' or str(behavior.get('adjudicationMode') or 'narrative_first') != 'narrative_first':
        return ''
    suggested = f"{action_kind or 'freeform'} | {outcome or 'freeform'} | p{int(progress_delta or 0)} t{int(threat_delta or 0)}"
    authority = str(policy.get('gmRulingAuthority') or 'adaptive')
    if mechanical_lock or authority == 'advisory_only':
        return (
            f"\nGM ruling: narrate one coherent beat. Mechanical result is locked: {suggested}. "
            'Do not expose rules internals. End hidden <gm_ruling>{"mode":"accept","outcome":"same","progressDelta":0,"threatDelta":0,"reason":"locked"}</gm_ruling>.'
        )
    if authority == 'table_fiat':
        return (
            f"\nRuling {suggested}: rules advise, GM decides this beat. Accept, adapt, or waive the current mechanical result when fiction/fairness/pacing earns it; never force prepared plot. "
            'End hidden <gm_ruling>{"mode":"accept|adapt|waive","outcome":"final","progressDelta":0,"threatDelta":0,"reason":"short"}</gm_ruling>.'
        )
    return (
        f"\nRuling {suggested}: GM may adapt for fiction/fairness, never to force prep; bounded by session policy. One narrative beat. "
        'End hidden <gm_ruling>{"mode":"accept|adapt","outcome":"final","progressDelta":0,"threatDelta":0,"reason":"short"}</gm_ruling>.'
    )

def split_gm_ruling(text: str) -> tuple[str, dict[str, Any]]:
    raw = str(text or '')
    match = _RULING_PATTERN.search(raw)
    if match is None:
        return raw.strip(), {}
    public_text = (raw[:match.start()] + raw[match.end():]).strip()
    try:
        payload = json.loads(match.group(1))
    except Exception:
        return public_text or raw.strip(), {}
    return public_text, deepcopy(payload) if isinstance(payload, dict) else {}


def validate_gm_ruling(
    state: dict[str, Any],
    *,
    suggestion: dict[str, Any],
    proposed: dict[str, Any] | None,
) -> dict[str, Any]:
    policy = narrative_adjudication_policy(state)
    authority = str(policy.get('gmRulingAuthority') or 'adaptive')
    suggested_outcome = str(suggestion.get('outcome') or 'freeform').strip().lower()
    suggested_progress = int(suggestion.get('progressDelta') or 0)
    suggested_threat = int(suggestion.get('threatDelta') or 0)
    base = {
        'version': POLICY_VERSION,
        'mode': 'accept',
        'outcome': suggested_outcome,
        'progressDelta': suggested_progress,
        'threatDelta': suggested_threat,
        'reason': 'rules_suggestion_accepted',
        'adapted': False,
        'valid': True,
    }
    if str(policy.get('mode') or '') != 'narrative_first' or authority == 'advisory_only':
        return base
    row = proposed if isinstance(proposed, dict) else {}
    if bool(suggestion.get('mechanicalLock')):
        if row and str(row.get('mode') or 'accept').strip().lower() in {'adapt', 'waive'}:
            return {**base, 'valid': False, 'reason': 'mechanically_locked_resolution_cannot_be_adapted'}
        return base
    if not row:
        return base
    mode = str(row.get('mode') or 'accept').strip().lower()
    if mode not in {'accept', 'adapt', 'waive'}:
        return {**base, 'valid': False, 'reason': 'invalid_ruling_mode'}
    if mode == 'accept':
        return base
    reason = ' '.join(str(row.get('reason') or '').split())[:240]
    if not reason:
        return {**base, 'valid': False, 'reason': 'adaptation_requires_reason'}
    if mode == 'waive':
        if authority != 'table_fiat':
            return {**base, 'valid': False, 'reason': 'waive_requires_table_fiat_authority'}
        return {
            **base, 'mode': 'waive', 'outcome': 'freeform', 'progressDelta': 0, 'threatDelta': 0,
            'reason': reason, 'adapted': True, 'valid': True, 'rollIgnored': True,
        }

    final_outcome = str(row.get('outcome') or suggested_outcome).strip().lower()
    if final_outcome not in _ALLOWED_OUTCOMES:
        return {**base, 'valid': False, 'reason': 'invalid_ruling_outcome'}
    if authority != 'table_fiat':
        if suggested_outcome == 'freeform':
            if final_outcome != 'freeform':
                return {**base, 'valid': False, 'reason': 'freeform_cannot_be_upgraded_by_ruling'}
        elif final_outcome == 'freeform':
            return {**base, 'valid': False, 'reason': 'resolved_roll_cannot_be_erased'}
        else:
            shift = abs(_OUTCOME_ORDER.get(final_outcome, 0) - _OUTCOME_ORDER.get(suggested_outcome, 0))
            if shift > int(policy.get('maxOutcomeBandShift') or 1):
                return {**base, 'valid': False, 'reason': 'outcome_shift_exceeds_policy'}
    elif final_outcome == 'freeform':
        return {**base, 'valid': False, 'reason': 'use_waive_to_ignore_current_mechanical_result'}

    try:
        final_progress = int(row.get('progressDelta'))
        final_threat = int(row.get('threatDelta'))
    except Exception:
        return {**base, 'valid': False, 'reason': 'invalid_ruling_delta'}
    if authority != 'table_fiat':
        if abs(final_progress - suggested_progress) > int(policy.get('maxProgressAdjustment') or 1):
            return {**base, 'valid': False, 'reason': 'progress_adjustment_exceeds_policy'}
        if abs(final_threat - suggested_threat) > int(policy.get('maxThreatAdjustment') or 1):
            return {**base, 'valid': False, 'reason': 'threat_adjustment_exceeds_policy'}
    if not (0 <= final_progress <= 2 and 0 <= final_threat <= 2):
        return {**base, 'valid': False, 'reason': 'ruling_delta_out_of_range'}
    return {
        **base,
        'mode': 'adapt',
        'outcome': final_outcome,
        'progressDelta': final_progress,
        'threatDelta': final_threat,
        'reason': reason,
        'adapted': (final_outcome != suggested_outcome or final_progress != suggested_progress or final_threat != suggested_threat),
        'valid': True,
    }

def ensure_gm_ruling_runtime(state: dict[str, Any]) -> dict[str, Any]:
    runtime = state.get('gmRulingRuntime') if isinstance(state.get('gmRulingRuntime'), dict) else {}
    if runtime.get('version') != RULING_RUNTIME_VERSION:
        runtime = {'version': RULING_RUNTIME_VERSION, 'total': 0, 'adapted': 0, 'recent': []}
    runtime.setdefault('total', 0)
    runtime.setdefault('adapted', 0)
    runtime.setdefault('recent', [])
    state['gmRulingRuntime'] = runtime
    return runtime


def record_gm_ruling(state: dict[str, Any], *, ruling: dict[str, Any], suggestion: dict[str, Any], actor_id: str = '', action_text: str = '') -> dict[str, Any]:
    runtime = ensure_gm_ruling_runtime(state)
    runtime['total'] = int(runtime.get('total') or 0) + 1
    if bool(ruling.get('adapted')):
        runtime['adapted'] = int(runtime.get('adapted') or 0) + 1
    row = {
        'actorId': str(actor_id or ''),
        'actionText': str(action_text or '')[:240],
        'suggested': deepcopy(suggestion),
        'final': {
            'outcome': str(ruling.get('outcome') or ''),
            'progressDelta': int(ruling.get('progressDelta') or 0),
            'threatDelta': int(ruling.get('threatDelta') or 0),
        },
        'mode': str(ruling.get('mode') or 'accept'),
        'adapted': bool(ruling.get('adapted')),
        'valid': bool(ruling.get('valid', True)),
        'reason': str(ruling.get('reason') or '')[:240],
    }
    recent = runtime.get('recent') if isinstance(runtime.get('recent'), list) else []
    recent.append(row)
    runtime['recent'] = recent[-80:]
    state['gmRulingRuntime'] = runtime
    return row
