from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v185') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 185) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v185 proof',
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


def test_v185_prompt_dossier_and_manifest_expose_primary_line_lifecycle(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['primaryLineLifecycleRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'spent' in hidden or 'dépensée' in hidden
    assert 'successor' in hidden or 'successeure' in hidden or 'relève' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_primary_line_lifecycle_spend_retirement_and_successor_gate' in manifest
    assert 'jdr_gm_primary_line_lifecycle_spend_retirement_and_successor_gate_guide.md' in manifest


def test_v185_helper_layers_keep_primary_line_until_it_is_really_spent(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Le prévôt vous fixe. Qui répond à son accusation ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je cherche mes mots et je tourne autour de la question.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 14},
        'gmPrepRuntime': {'sceneNo': 14, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'clarify'}, 'interventionPolicy': {'primaryAction': 'clarify_lightly'}},
        'gmRegieMemory': {},
    }
    scene_posture = {'postureId': 'clarify', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'medium'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'maintained', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'}
    uptake = {'uptakeState': 'misdirected', 'closureState': 'reframe_window_open', 'playersAlreadyCarryingIt': False, 'partialUptakeKeepSpace': False, 'closureLikely': False}
    support = {'reentryLegitimate': True, 'reentryReason': 'line_needs_light_reanchor', 'supportShape': 'light_reanchor', 'supportDirective': 'light_reanchor_only'}
    arbitration = engine._build_intervention_line_arbitration(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support)
    lifecycle = engine._build_intervention_line_lifecycle(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration)
    policy = engine._build_intervention_policy(scene_posture=scene_posture, scene_type='inquiry', table_load_band='light', compiled_pattern_policy={'preferredPatternId': 'witness_chain_light'}, graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}}, non_recommended_thresholds={'status': 'recommended'}, table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle)
    contract = engine._build_mj_output_contract(scene_posture=scene_posture, intervention_policy=policy, scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': [], 'forbid': []}, output_calibration={'softness': 'soft'}, table_load_band='light', scene_mode='freeform', scene_type='inquiry', table_info_status={'band': 'partial'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle)

    assert lifecycle['primaryLineSpendState'] == 'live'
    assert lifecycle['keepPrimaryLineUntilSpent'] is True
    assert lifecycle['allowSuccessorLine'] is False
    assert lifecycle['successorLineMustWait'] is True
    assert policy['keepPrimaryLineUntilSpent'] is True
    assert contract['keepPrimaryLineUntilSpent'] is True
    assert 'keep_current_primary_line_until_it_is_really_spent' in contract['mustPreserve']
    assert 'open_a_successor_line_before_the_current_one_is_spent' in contract['forbid']


def test_v185_helper_layers_retire_spent_line_and_allow_successor(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Le sergent exige un nom. Qui le donne ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je donne enfin le nom de Varin et tout le monde rebondit dessus.', 'details': {'messageClass': 'roleplay_utterance'}},
            {'type': 'player', 'speaker': 'Bob', 'text': 'Parfait, alors j’enchaîne sur la cave et je prends les devants.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 15},
        'gmPrepRuntime': {'sceneNo': 15, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {},
    }
    scene_posture = {'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'landing', 'effectDirective': 'let_the_question_land'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True}
    support = {'reentryLegitimate': False, 'reentryReason': 'players_already_carrying', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'}
    arbitration = engine._build_intervention_line_arbitration(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support)
    lifecycle = engine._build_intervention_line_lifecycle(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration)
    policy = engine._build_intervention_policy(scene_posture=scene_posture, scene_type='inquiry', table_load_band='light', compiled_pattern_policy={'preferredPatternId': 'witness_chain_light'}, graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}}, non_recommended_thresholds={'status': 'recommended'}, table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle)
    contract = engine._build_mj_output_contract(scene_posture=scene_posture, intervention_policy=policy, scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': [], 'forbid': []}, output_calibration={'softness': 'soft'}, table_load_band='light', scene_mode='freeform', scene_type='inquiry', table_info_status={'band': 'clear'}, clarification_cost={'band': 'low'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle)

    assert lifecycle['primaryLineSpendState'] == 'spent'
    assert lifecycle['retirePrimaryLine'] is True
    assert lifecycle['allowSuccessorLine'] is True
    assert lifecycle['doNotDragSpentLine'] is True
    assert policy['retirePrimaryLine'] is True
    assert contract['retirePrimaryLine'] is True
    assert 'retire_a_spent_primary_line_cleanly' in contract['mustPreserve']
    assert 'successor_line_allowed_once_primary_is_spent' in contract['mustPreserve']
    assert 'drag_a_spent_primary_line_forward' in contract['forbid']
