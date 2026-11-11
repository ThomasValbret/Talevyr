from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v189') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 189) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v189 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'investigator_d100',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': seed,
        'language': 'fr',
        'worldMemoryPolicy': 'harvest',
        'runtimeCapabilityHint': 'low',
        'tableAutonomyHint': 'high',
        'tableStyleMode': 'intrigue_web',
    })
    assert response.status_code == 200, response.text
    return response.json()


def _build_chain(engine, *, state, scene_posture, transition, continuity, effect, uptake, support):
    arbitration = engine._build_intervention_line_arbitration(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
        intervention_support_shape=support,
    )
    lifecycle = engine._build_intervention_line_lifecycle(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
        intervention_support_shape=support,
        intervention_line_arbitration=arbitration,
    )
    succession = engine._build_intervention_line_succession(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        intervention_uptake_state=uptake,
        intervention_support_shape=support,
        intervention_line_arbitration=arbitration,
        intervention_line_lifecycle=lifecycle,
    )
    stabilization = engine._build_intervention_successor_stabilization(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline=transition,
        intervention_uptake_state=uptake,
        intervention_line_lifecycle=lifecycle,
        intervention_line_succession=succession,
    )
    normalization = engine._build_intervention_successor_normalization(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline=transition,
        intervention_uptake_state=uptake,
        intervention_line_lifecycle=lifecycle,
        intervention_line_succession=succession,
        intervention_successor_stabilization=stabilization,
    )
    residual = engine._build_intervention_successor_residual_memory(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline=transition,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
        intervention_line_lifecycle=lifecycle,
        intervention_successor_normalization=normalization,
    )
    policy = engine._build_intervention_policy(
        scene_posture=scene_posture,
        scene_type='inquiry',
        table_load_band='light',
        compiled_pattern_policy={'preferredPatternId': 'witness_chain_light'},
        graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}},
        non_recommended_thresholds={'status': 'recommended'},
        table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'},
        clarification_cost={'band': 'medium'},
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
        intervention_support_shape=support,
        intervention_line_arbitration=arbitration,
        intervention_line_lifecycle=lifecycle,
        intervention_line_succession=succession,
        intervention_successor_stabilization=stabilization,
        intervention_successor_normalization=normalization,
        intervention_successor_residual_memory=residual,
    )
    contract = engine._build_mj_output_contract(
        scene_posture=scene_posture,
        intervention_policy=policy,
        scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': [], 'forbid': []},
        output_calibration={'softness': 'soft'},
        table_load_band='light',
        scene_mode='freeform',
        scene_type='inquiry',
        table_info_status={'band': 'partial'},
        clarification_cost={'band': 'medium'},
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
        intervention_support_shape=support,
        intervention_line_arbitration=arbitration,
        intervention_line_lifecycle=lifecycle,
        intervention_line_succession=succession,
        intervention_successor_stabilization=stabilization,
        intervention_successor_normalization=normalization,
        intervention_successor_residual_memory=residual,
    )
    return arbitration, lifecycle, succession, stabilization, normalization, residual, policy, contract


def test_v189_prompt_dossier_and_manifest_expose_successor_residual_memory(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['successorResidualMemoryRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'residual' in hidden or 'merged origin' in hidden or 'second live successor status' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_successor_residual_memory_minimal_recall_and_no_double_status_guard' in manifest


def test_v189_normalized_successor_keeps_only_a_minimal_trace(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Très bien, continuez.', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je poursuis la même piste.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 31},
        'gmPrepRuntime': {'sceneNo': 31, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {
            'interventionSuccessorNormalization': {
                'successorNormalizationState': 'decaying',
                'successorCandidate': {'candidateKind': 'clarification_line'},
            },
            'interventionSuccessorStabilization': {
                'successorStabilizationState': 'stable',
                'successorCandidate': {'candidateKind': 'clarification_line'},
            },
        },
    }
    scene_posture = {'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'landing', 'effectDirective': 'let_the_question_land'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True, 'decisiveRelayCount': 1, 'questionBackCount': 0}
    support = {'reentryLegitimate': False, 'reentryReason': 'players_already_carrying', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'}

    _, _, _, stabilization, normalization, residual, policy, contract = _build_chain(
        engine,
        state=state,
        scene_posture=scene_posture,
        transition=transition,
        continuity=continuity,
        effect=effect,
        uptake=uptake,
        support=support,
    )

    assert stabilization['successorStabilizationState'] == 'stable'
    assert normalization['successorNormalizationState'] == 'normalized'
    assert residual['successorResidualState'] == 'minimal_trace'
    assert residual['keepMergedOriginCue'] is True
    assert residual['residualTraceIsNotSpecialHandling'] is True
    assert policy['successorResidualState'] == 'minimal_trace'
    assert 'keep_only_a_silent_minimal_trace_of_the_merged_origin' in contract['mustPreserve']
    assert 'carry_current_line_and_special_successor_status_in_parallel' in contract['forbid']


def test_v189_current_line_wobble_allows_brief_recall_without_reinflating_successor_status(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Très bien, allez-y.', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je continue mais je pars un peu de travers.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 32},
        'gmPrepRuntime': {'sceneNo': 32, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {
            'interventionSuccessorNormalization': {
                'successorNormalizationState': 'normalized',
                'successorCandidate': {'candidateKind': 'clarification_line'},
            },
            'interventionSuccessorResidualMemory': {
                'successorResidualState': 'minimal_trace',
                'successorCandidate': {'candidateKind': 'clarification_line'},
            },
            'interventionSuccessorStabilization': {
                'successorStabilizationState': 'stable',
                'successorCandidate': {'candidateKind': 'clarification_line'},
            },
        },
    }
    scene_posture = {'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'contradicted', 'effectDirective': 'reassess_after_local_wobble'}
    uptake = {'uptakeState': 'misdirected', 'closureState': 'reframe_window_open', 'playersAlreadyCarryingIt': False, 'partialUptakeKeepSpace': False, 'closureLikely': False, 'decisiveRelayCount': 0, 'questionBackCount': 1}
    support = {'reentryLegitimate': True, 'reentryReason': 'line_needs_light_reanchor', 'supportShape': 'light_reanchor', 'supportDirective': 'light_reanchor_only'}

    _, _, _, stabilization, normalization, residual, policy, contract = _build_chain(
        engine,
        state=state,
        scene_posture=scene_posture,
        transition=transition,
        continuity=continuity,
        effect=effect,
        uptake=uptake,
        support=support,
    )

    assert normalization['successorNormalizationState'] == 'normalized'
    assert residual['successorResidualState'] == 'recall_if_needed'
    assert residual['recallMergedOriginOnlyIfNeeded'] is True
    assert policy['doNotReinflateMergedSuccessor'] is True
    assert 'recall_merged_origin_only_if_the_current_line_really_needs_it' in contract['mustPreserve']
    assert 'reinflate_a_merged_successor_into_fresh_special_status_from_memory_alone' in contract['forbid']
