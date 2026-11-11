from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v190') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 190) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v190 proof',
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
    decay = engine._build_intervention_successor_residual_decay(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline=transition,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
        intervention_successor_residual_memory=residual,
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
        intervention_successor_residual_decay=decay,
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
        intervention_successor_residual_decay=decay,
    )
    return normalization, residual, decay, policy, contract


def test_v190_prompt_dossier_and_manifest_expose_successor_residual_decay(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['successorResidualDecayRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'terminal residual decay' in hidden or 'ordinary regie memory' in hidden or 'pseudo-status' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge' in manifest


def test_v190_brief_recall_window_lingers_only_while_the_wobble_is_real(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Continuez.', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je repars de travers sur la même ligne.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 41},
        'gmPrepRuntime': {'sceneNo': 41, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {
            'interventionSuccessorNormalization': {
                'successorNormalizationState': 'normalized',
                'successorCandidate': {'candidateKind': 'clarification_line'},
            },
            'interventionSuccessorResidualMemory': {
                'successorResidualState': 'minimal_trace',
                'successorCandidate': {'candidateKind': 'clarification_line'},
                'mergedOriginCue': 'merged_from_clarification_line',
            },
        },
    }
    scene_posture = {'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'contradicted', 'effectDirective': 'reassess_after_local_wobble'}
    uptake = {'uptakeState': 'misdirected', 'closureState': 'reframe_window_open', 'playersAlreadyCarryingIt': False, 'partialUptakeKeepSpace': False, 'closureLikely': False, 'decisiveRelayCount': 0, 'questionBackCount': 1}
    support = {'reentryLegitimate': True, 'reentryReason': 'line_needs_light_reanchor', 'supportShape': 'light_reanchor', 'supportDirective': 'light_reanchor_only'}

    normalization, residual, decay, policy, contract = _build_chain(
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
    assert decay['successorResidualDecayState'] == 'linger_briefly'
    assert decay['keepResidualCueBriefly'] is True
    assert policy['successorResidualDecayState'] == 'linger_briefly'
    assert 'keep_the_residual_cue_only_briefly_before_folding_it_down' in contract['mustPreserve']


def test_v190_residual_trace_demotes_into_ordinary_memory_then_fully_dissipates(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    scene_posture = {'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True, 'decisiveRelayCount': 1, 'questionBackCount': 0}
    support = {'reentryLegitimate': False, 'reentryReason': 'players_already_carrying', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'}

    state_merge = {
        'history': [],
        'worldMemory': {'currentSceneNo': 42},
        'gmPrepRuntime': {'sceneNo': 42, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {
            'interventionSuccessorResidualDecay': {
                'successorResidualDecayState': 'linger_briefly',
                'mergedOriginCue': 'merged_from_clarification_line',
            },
            'interventionSuccessorNormalization': {
                'successorNormalizationState': 'normalized',
                'successorCandidate': {'candidateKind': 'clarification_line'},
            },
        },
    }
    normalization, residual, decay, policy, contract = _build_chain(
        engine,
        state=state_merge,
        scene_posture=scene_posture,
        transition=transition,
        continuity=continuity,
        effect=effect,
        uptake=uptake,
        support=support,
    )
    assert normalization['successorNormalizationState'] == 'normalized'
    assert residual['successorResidualState'] == 'minimal_trace'
    assert decay['successorResidualDecayState'] == 'merge_into_ordinary_memory'
    assert decay['demoteResidualToOrdinaryMemory'] is True
    assert policy['demoteResidualToOrdinaryMemory'] is True
    assert 'merge_the_residual_trace_into_ordinary_regie_memory' in contract['mustPreserve']

    state_clear = {
        'history': [],
        'worldMemory': {'currentSceneNo': 43},
        'gmPrepRuntime': {'sceneNo': 43, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {
            'interventionSuccessorResidualDecay': {
                'successorResidualDecayState': 'merge_into_ordinary_memory',
                'mergedOriginCue': 'merged_from_clarification_line',
            },
            'interventionSuccessorNormalization': {
                'successorNormalizationState': 'normalized',
                'successorCandidate': {'candidateKind': 'clarification_line'},
            },
        },
    }
    _, residual2, decay2, policy2, contract2 = _build_chain(
        engine,
        state=state_clear,
        scene_posture=scene_posture,
        transition=transition,
        continuity=continuity,
        effect=effect,
        uptake=uptake,
        support=support,
    )
    assert residual2['successorResidualState'] == 'minimal_trace'
    assert decay2['successorResidualDecayState'] == 'fully_dissipated'
    assert decay2['fullyDissipateResidualTrace'] is True
    assert policy2['fullyDissipateResidualTrace'] is True
    assert 'let_a_post_merge_residual_trace_stay_recallable_longer_than_needed' in contract2['forbid']
