from __future__ import annotations

from copy import deepcopy
from typing import Any


DEFAULT_GAME_BEHAVIOR_POLICY = {
    'version': 'game_behavior_policy_v3',
    # One authoritative GM generation is the normal path. The historical
    # rules->narrator->GM chain remains available only as an explicit experiment.
    'gmTurnPipeline': 'direct',
    # Narrative is the table-facing centre. Deterministic rules suggest outcomes;
    # the GM may adapt them in the same narrative call, within logged bounds.
    'adjudicationMode': 'narrative_first',
    # When a player plainly addresses an AI/NPC, let that character answer
    # instead of making the GM speak first and then the character repeat it.
    'conversationResponseMode': 'recipient_first',
    # Retain the GM overlay for manual recovery/continue operations only.
    'gmOverlayOnManualContinue': True,
    # AI companions are characters with their own objectives, risk appetite,
    # knowledge and right to disagree; they are not generic affirmation bots.
    'companionAgencyMode': 'independent_character',
    # Reuse public trajectory information to discourage same-action loops and
    # companion convergence without adding another model call.
    'companionDiversityGuard': True,
    # AI players and NPCs already own explicit turns; legacy ambient support/
    # pressure effects would otherwise make them act a second time in the
    # background after somebody else's resolution.
    'backgroundActorEffects': 'turn_owned_only',
    # Prepared scenario material is a reservoir.  The current player choice
    # wins when it opens a different playable route.
    'gmBranchPolicy': 'follow_player_branch',
    # A mechanical failure/mishap is canonical and must not be narratively
    # erased in the same response.
    'gmFailurePolicy': 'commit_consequence',
}


def normalize_game_behavior_policy(payload: dict[str, Any] | None) -> dict[str, Any]:
    row = payload if isinstance(payload, dict) else {}
    gm_pipeline = str(row.get('gmTurnPipeline') or DEFAULT_GAME_BEHAVIOR_POLICY['gmTurnPipeline']).strip()
    if gm_pipeline not in {'direct', 'layered_legacy'}:
        gm_pipeline = str(DEFAULT_GAME_BEHAVIOR_POLICY['gmTurnPipeline'])

    adjudication_mode = str(row.get('adjudicationMode') or DEFAULT_GAME_BEHAVIOR_POLICY['adjudicationMode']).strip()
    if adjudication_mode not in {'narrative_first', 'deterministic_local_legacy'}:
        adjudication_mode = str(DEFAULT_GAME_BEHAVIOR_POLICY['adjudicationMode'])
    conversation_mode = str(row.get('conversationResponseMode') or DEFAULT_GAME_BEHAVIOR_POLICY['conversationResponseMode']).strip()
    if conversation_mode not in {'recipient_first', 'gm_then_responder_legacy'}:
        conversation_mode = str(DEFAULT_GAME_BEHAVIOR_POLICY['conversationResponseMode'])
    companion_agency = str(row.get('companionAgencyMode') or DEFAULT_GAME_BEHAVIOR_POLICY['companionAgencyMode']).strip()
    if companion_agency not in {'independent_character', 'supportive_legacy'}:
        companion_agency = str(DEFAULT_GAME_BEHAVIOR_POLICY['companionAgencyMode'])
    background_effects = str(row.get('backgroundActorEffects') or DEFAULT_GAME_BEHAVIOR_POLICY['backgroundActorEffects']).strip()
    if background_effects not in {'turn_owned_only', 'ambient_legacy'}:
        background_effects = str(DEFAULT_GAME_BEHAVIOR_POLICY['backgroundActorEffects'])
    gm_branch = str(row.get('gmBranchPolicy') or DEFAULT_GAME_BEHAVIOR_POLICY['gmBranchPolicy']).strip()
    if gm_branch not in {'follow_player_branch', 'scenario_guided_legacy'}:
        gm_branch = str(DEFAULT_GAME_BEHAVIOR_POLICY['gmBranchPolicy'])
    gm_failure = str(row.get('gmFailurePolicy') or DEFAULT_GAME_BEHAVIOR_POLICY['gmFailurePolicy']).strip()
    if gm_failure not in {'commit_consequence', 'soft_failure_legacy'}:
        gm_failure = str(DEFAULT_GAME_BEHAVIOR_POLICY['gmFailurePolicy'])
    return {
        'version': 'game_behavior_policy_v3',
        'gmTurnPipeline': gm_pipeline,
        'adjudicationMode': adjudication_mode,
        'conversationResponseMode': conversation_mode,
        'gmOverlayOnManualContinue': bool(row.get('gmOverlayOnManualContinue', True)),
        'companionAgencyMode': companion_agency,
        'companionDiversityGuard': bool(row.get('companionDiversityGuard', True)),
        'backgroundActorEffects': background_effects,
        'gmBranchPolicy': gm_branch,
        'gmFailurePolicy': gm_failure,
    }


def public_game_behavior_policy(payload: dict[str, Any] | None) -> dict[str, Any]:
    return deepcopy(normalize_game_behavior_policy(payload))
