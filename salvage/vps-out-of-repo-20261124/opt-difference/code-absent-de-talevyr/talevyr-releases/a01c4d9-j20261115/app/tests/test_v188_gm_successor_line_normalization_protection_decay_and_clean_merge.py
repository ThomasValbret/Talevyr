from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v188') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 188) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v188 proof',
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
    )
    return arbitration, lifecycle, succession, stabilization, normalization, policy, contract


def test_v188_prompt_dossier_and_manifest_expose_successor_normalization(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['successorLineNormalizationRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'normaliz' in hidden or 'merge' in hidden or 'protection decay' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_successor_line_normalization_protection_decay_and_clean_merge' in manifest
    assert 'jdr_gm_successor_line_normalization_protection_decay_and_clean_merge_guide.md' in manifest


def test_v188_successor_normalization_starts_with_protection_decay_before_clean_merge(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Très bien, la cave est à vous ; qui ouvre ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'J’ouvre et je prends la suite.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 23},
        'gmPrepRuntime': {'sceneNo': 23, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {'interventionSuccessorNormalization': {'successorNormalizationState': 'protected', 'successorCandidate': {'candidateKind': 'clarification_line'}}, 'interventionSuccessorStabilization': {'successorStabilizationState': 'stable', 'successorCandidate': {'candidateKind': 'clarification_line'}}},
    }
    scene_posture = {'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'landing', 'effectDirective': 'let_the_question_land'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True, 'decisiveRelayCount': 1, 'questionBackCount': 0}
    support = {'reentryLegitimate': False, 'reentryReason': 'players_already_carrying', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'}

    _, lifecycle, succession, stabilization, normalization, policy, contract = _build_chain(
        engine,
        state=state,
        scene_posture=scene_posture,
        transition=transition,
        continuity=continuity,
        effect=effect,
        uptake=uptake,
        support=support,
    )

    assert lifecycle['primaryLineSpendState'] == 'spent'
    assert succession['successorBirthState'] == 'player_borne'
    assert stabilization['successorStabilizationState'] == 'stable'
    assert normalization['successorNormalizationState'] == 'decaying'
    assert normalization['successorProtectionDecaying'] is True
    assert policy['successorNormalizationState'] == 'decaying'
    assert 'let_successor_protection_decay_without_reopening_the_same_question' in contract['mustPreserve']


def test_v188_successor_normalization_merges_cleanly_and_does_not_reopen_special_protection(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Très bien, allez-y.', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je prends la ligne et je continue.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 24},
        'gmPrepRuntime': {'sceneNo': 24, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {
            'interventionSuccessorNormalization': {
                'successorNormalizationState': 'decaying',
                'successorNormalizationDirective': 'let_successor_protection_decay',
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

    _, _, _, stabilization, normalization, policy, contract = _build_chain(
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
    assert normalization['mergeSuccessorIntoCurrentLine'] is True
    assert normalization['doNotReopenSuccessorProtection'] is True
    assert policy['successorNowNormalized'] is True
    assert 'treat_the_successor_as_the_current_line_without_special_label' in contract['mustPreserve']
    assert 'reopen_special_successor_protection_without_a_real_new_break' in contract['forbid']
