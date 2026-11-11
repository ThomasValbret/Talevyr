from __future__ import annotations

from copy import deepcopy
from typing import Any


POLICY_VERSION = 'deterministic_outcome_policy_v1'

# Actions whose useful result is usually the *meaning* of new information or
# negotiation, not merely the already-known mechanical band.  Balanced mode
# keeps the GM generation for these so economy does not flatten the game.
SEMANTICALLY_RICH_ACTIONS = {'search', 'parley', 'investigate', 'interrogate'}
MAJOR_OUTCOMES = {'critical success', 'strong success', 'failure', 'mishap'}


def normalize_deterministic_outcome_policy(payload: dict[str, Any] | None) -> dict[str, Any]:
    raw = payload if isinstance(payload, dict) else {}
    mode = str(raw.get('mode') or 'profile_adaptive').strip().lower()
    if mode not in {'profile_adaptive', 'prefer_local', 'selective', 'gm_always'}:
        mode = 'profile_adaptive'
    return {
        'version': POLICY_VERSION,
        'mode': mode,
        'balancedSemanticActions': [str(v) for v in (raw.get('balancedSemanticActions') or sorted(SEMANTICALLY_RICH_ACTIONS)) if str(v)],
        'balancedGmOnMajorOutcome': bool(raw.get('balancedGmOnMajorOutcome', True)),
        'economyGmOnFreeform': bool(raw.get('economyGmOnFreeform', True)),
        'truth': 'deterministic_resolution_suppresses_generation_only_when_the_runtime_already_knows_the_mechanical_outcome; it does_not_invent_semantic_world_facts',
    }


def _profile(state: dict[str, Any]) -> str:
    policy = ((state.get('config') or {}).get('generationCostPolicy') or {}) if isinstance(state.get('config'), dict) else {}
    profile = str(policy.get('profile') or 'balanced').strip().lower()
    return profile if profile in {'economy', 'balanced', 'rich', 'custom'} else 'balanced'


def deterministic_outcome_policy(state: dict[str, Any]) -> dict[str, Any]:
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    raw = config.get('deterministicOutcomePolicy') if isinstance(config.get('deterministicOutcomePolicy'), dict) else None
    policy = normalize_deterministic_outcome_policy(raw)
    if policy['mode'] == 'profile_adaptive':
        profile = _profile(state)
        policy['effectiveMode'] = 'prefer_local' if profile == 'economy' else 'gm_always' if profile == 'rich' else 'selective'
    else:
        policy['effectiveMode'] = policy['mode']
    policy['generationCostProfile'] = _profile(state)
    return policy


def gm_generation_decision(
    state: dict[str, Any],
    *,
    action_kind: str,
    outcome: str,
    has_resolved_roll: bool = False,
    social_opposed: bool = False,
    deterministic_exposition_available: bool = True,
) -> dict[str, Any]:
    """Return whether a GM provider generation adds enough information to pay for.

    This decision never changes the mechanical outcome.  It only decides whether
    the already-computed outcome needs generative enrichment.  Economy can use
    the deterministic exposition path; balanced preserves generation where the
    semantic content itself matters; rich always enriches.
    """
    policy = deterministic_outcome_policy(state)
    mode = str(policy.get('effectiveMode') or 'selective')
    kind = str(action_kind or 'freeform').strip().lower()
    band = str(outcome or 'freeform').strip().lower()

    if mode == 'gm_always':
        return {'useProvider': True, 'reason': 'policy_gm_always', 'policy': deepcopy(policy)}

    if not deterministic_exposition_available:
        return {'useProvider': True, 'reason': 'no_complete_local_exposition_available', 'policy': deepcopy(policy)}

    # Freeform has no sufficiently complete deterministic result to narrate.
    if band == 'freeform' or kind in {'', 'freeform'}:
        if mode == 'prefer_local' and not bool(policy.get('economyGmOnFreeform', True)):
            return {'useProvider': False, 'reason': 'economy_freeform_local_override', 'policy': deepcopy(policy)}
        return {'useProvider': True, 'reason': 'freeform_requires_semantic_resolution', 'policy': deepcopy(policy)}

    semantic_actions = {str(v).strip().lower() for v in (policy.get('balancedSemanticActions') or []) if str(v).strip()}
    if mode == 'prefer_local':
        # Economy removes redundant narration, not the semantic work required to
        # discover a clue or negotiate content the mechanics do not determine.
        if kind in semantic_actions or social_opposed:
            return {'useProvider': True, 'reason': 'economy_semantic_information_still_requires_generation', 'policy': deepcopy(policy)}
        return {
            'useProvider': False,
            'reason': 'economy_mechanical_outcome_already_known',
            'policy': deepcopy(policy),
            'deterministicCoverage': 'mechanical_outcome_and_local_exposition',
        }

    if kind in semantic_actions or social_opposed:
        return {'useProvider': True, 'reason': 'balanced_semantic_information_value', 'policy': deepcopy(policy)}
    if bool(policy.get('balancedGmOnMajorOutcome', True)) and band in MAJOR_OUTCOMES:
        return {'useProvider': True, 'reason': 'balanced_major_outcome_enrichment', 'policy': deepcopy(policy)}

    # A normal success/failure/mixed result for a non-semantic action is already
    # represented by resolution guidance + physical exposition + scene clocks.
    return {
        'useProvider': False,
        'reason': 'balanced_routine_mechanical_outcome_already_known',
        'policy': deepcopy(policy),
        'deterministicCoverage': 'mechanical_outcome_and_local_exposition',
    }


def local_resolution_bridge(*, actor_name: str, action_kind: str, outcome: str, guidance: str = '') -> str:
    """Compact non-generative bridge used internally when the GM call is skipped.

    The richer public wording is still produced by engine deterministic exposition.
    This bridge exists for conversation/momentum state; it should not be emitted as
    a second public GM paragraph.
    """
    kind = str(action_kind or 'action').replace('_', ' ')
    band = str(outcome or 'resolved')
    base = f'{actor_name} · {kind}: {band}.'
    guidance = ' '.join(str(guidance or '').split())[:220]
    return f'{base} {guidance}'.strip()
