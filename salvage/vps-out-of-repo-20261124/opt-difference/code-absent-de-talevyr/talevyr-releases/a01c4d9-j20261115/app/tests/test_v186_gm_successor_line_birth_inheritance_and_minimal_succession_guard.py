from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v186') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 186) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v186 proof',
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


def test_v186_prompt_dossier_and_manifest_expose_line_succession(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['interventionLineSuccessionRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'successor' in hidden or 'successeure' in hidden or 'relève' in hidden
    assert 'table-led' in hidden or 'portée par la table' in hidden or 'scene break' in hidden or 'rupture de scène' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_successor_line_birth_inheritance_and_minimal_succession_guard' in manifest
    assert 'jdr_gm_successor_line_birth_inheritance_and_minimal_succession_guard_guide.md' in manifest


def test_v186_helper_layers_defer_successor_while_primary_is_still_live(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Le prévôt vous fixe. Qui répond à son accusation ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je cherche mes mots et je tourne autour de la question.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 16},
        'gmPrepRuntime': {'sceneNo': 16, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'clarify'}, 'interventionPolicy': {'primaryAction': 'clarify_lightly'}},
        'gmRegieMemory': {},
    }
    scene_posture = {'postureId': 'clarify', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'medium'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'maintained', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'}
    uptake = {'uptakeState': 'misdirected', 'closureState': 'reframe_window_open', 'playersAlreadyCarryingIt': False, 'partialUptakeKeepSpace': False, 'closureLikely': False, 'decisiveRelayCount': 0, 'questionBackCount': 1}
    support = {'reentryLegitimate': True, 'reentryReason': 'line_needs_light_reanchor', 'supportShape': 'light_reanchor', 'supportDirective': 'light_reanchor_only'}
    arbitration = engine._build_intervention_line_arbitration(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support)
    lifecycle = engine._build_intervention_line_lifecycle(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration)
    succession = engine._build_intervention_line_succession(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=transition, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle)
    policy = engine._build_intervention_policy(scene_posture=scene_posture, scene_type='inquiry', table_load_band='light', compiled_pattern_policy={'preferredPatternId': 'witness_chain_light'}, graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}}, non_recommended_thresholds={'status': 'recommended'}, table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle, intervention_line_succession=succession)
    contract = engine._build_mj_output_contract(scene_posture=scene_posture, intervention_policy=policy, scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': [], 'forbid': []}, output_calibration={'softness': 'soft'}, table_load_band='light', scene_mode='freeform', scene_type='inquiry', table_info_status={'band': 'partial'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle, intervention_line_succession=succession)

    assert lifecycle['primaryLineSpendState'] == 'live'
    assert succession['successorBirthState'] == 'deferred'
    assert succession['successorBirthAllowed'] is False
    assert succession['doNotForceSuccessorFromRetiredPrimary'] is True
    assert policy['successorBirthState'] == 'deferred'
    assert contract['successorBirthState'] == 'deferred'
    assert 'force_a_successor_before_it_is_legible' in contract['forbid']


def test_v186_helper_layers_recognize_player_borne_successor(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Le sergent exige un nom. Qui le donne ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je donne enfin le nom de Varin.', 'details': {'messageClass': 'roleplay_utterance'}},
            {'type': 'player', 'speaker': 'Bob', 'text': 'Parfait, alors j’enchaîne sur la cave et je prends les devants.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 17},
        'gmPrepRuntime': {'sceneNo': 17, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {},
    }
    scene_posture = {'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'landing', 'effectDirective': 'let_the_question_land'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True, 'decisiveRelayCount': 1, 'questionBackCount': 0}
    support = {'reentryLegitimate': False, 'reentryReason': 'players_already_carrying', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'}
    arbitration = engine._build_intervention_line_arbitration(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support)
    lifecycle = engine._build_intervention_line_lifecycle(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration)
    succession = engine._build_intervention_line_succession(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=transition, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle)
    policy = engine._build_intervention_policy(scene_posture=scene_posture, scene_type='inquiry', table_load_band='light', compiled_pattern_policy={'preferredPatternId': 'witness_chain_light'}, graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}}, non_recommended_thresholds={'status': 'recommended'}, table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'}, clarification_cost={'band': 'low'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle, intervention_line_succession=succession)
    contract = engine._build_mj_output_contract(scene_posture=scene_posture, intervention_policy=policy, scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': [], 'forbid': []}, output_calibration={'softness': 'soft'}, table_load_band='light', scene_mode='freeform', scene_type='inquiry', table_info_status={'band': 'clear'}, clarification_cost={'band': 'low'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle, intervention_line_succession=succession)

    assert lifecycle['primaryLineSpendState'] == 'spent'
    assert succession['successorBirthState'] == 'player_borne'
    assert succession['successorBirthAllowed'] is True
    assert succession['successorShouldInheritCurrentHandle'] is True
    assert policy['primaryAction'] == 'stay_silent'
    assert policy['handoffToPlayers'] is True
    assert contract['successorBirthState'] == 'player_borne'
    assert 'let_a_player_borne_successor_stay_table_led' in contract['mustPreserve']
    assert 'use_successor_birth_as_excuse_for_extra_pressure' in contract['forbid']


def test_v186_helper_layers_allow_one_light_named_relay_or_reset_on_scene_break(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Vous avez le nom ; qui reprend la piste ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'On hésite un instant sur la suite.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 18},
        'gmPrepRuntime': {'sceneNo': 18, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'clarify'}, 'interventionPolicy': {'primaryAction': 'clarify_lightly'}},
        'gmRegieMemory': {},
    }
    scene_posture = {'postureId': 'clarify', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'medium'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True, 'decisiveRelayCount': 0, 'questionBackCount': 0}
    support = {'reentryLegitimate': True, 'reentryReason': 'line_needs_light_reanchor', 'supportShape': 'compact_then_return_floor', 'supportDirective': 'compact_then_return_floor'}
    arbitration = engine._build_intervention_line_arbitration(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support)
    lifecycle = engine._build_intervention_line_lifecycle(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration)
    succession = engine._build_intervention_line_succession(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=transition, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle)
    policy = engine._build_intervention_policy(scene_posture=scene_posture, scene_type='inquiry', table_load_band='light', compiled_pattern_policy={'preferredPatternId': 'witness_chain_light'}, graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}}, non_recommended_thresholds={'status': 'recommended'}, table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle, intervention_line_succession=succession)
    contract = engine._build_mj_output_contract(scene_posture=scene_posture, intervention_policy=policy, scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': [], 'forbid': []}, output_calibration={'softness': 'soft'}, table_load_band='light', scene_mode='freeform', scene_type='inquiry', table_info_status={'band': 'partial'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=transition, scene_posture_continuity=continuity, intervention_effect_state=effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=arbitration, intervention_line_lifecycle=lifecycle, intervention_line_succession=succession)

    assert lifecycle['primaryLineSpendState'] == 'spent'
    assert succession['successorBirthState'] == 'gm_relay'
    assert succession['successorRequiresNamedRelay'] is True
    assert succession['successorMustStayLight'] is True
    assert policy['primaryAction'] in {'compact_and_reframe', 'handoff_to_players', 'clarify_lightly'}
    assert 'successor_requires_one_named_relay_then_floor_return' in contract['mustPreserve']
    assert 'if_a_successor_is_named_keep_it_light_and_inherit_the_current_handle' in contract['mustPreserve']

    break_transition = {'transitionKind': 'scene_break'}
    break_effect = {'recentNudgeType': 'clarify', 'effectState': 'reset_by_scene_break', 'effectDirective': 'scene_break_reset'}
    break_arbitration = engine._build_intervention_line_arbitration(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=break_transition, scene_posture_continuity=continuity, intervention_effect_state=break_effect, intervention_uptake_state=uptake, intervention_support_shape=support)
    break_lifecycle = engine._build_intervention_line_lifecycle(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_transition_discipline=break_transition, scene_posture_continuity=continuity, intervention_effect_state=break_effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=break_arbitration)
    break_succession = engine._build_intervention_line_succession(state=state, runtime_capability_profile={'regieMode': 'rich'}, scene_posture=scene_posture, scene_transition_discipline=break_transition, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=break_arbitration, intervention_line_lifecycle=break_lifecycle)
    break_policy = engine._build_intervention_policy(scene_posture=scene_posture, scene_type='inquiry', table_load_band='light', compiled_pattern_policy={'preferredPatternId': 'witness_chain_light'}, graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}}, non_recommended_thresholds={'status': 'recommended'}, table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=break_transition, scene_posture_continuity=continuity, intervention_effect_state=break_effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=break_arbitration, intervention_line_lifecycle=break_lifecycle, intervention_line_succession=break_succession)
    break_contract = engine._build_mj_output_contract(scene_posture=scene_posture, intervention_policy=break_policy, scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': [], 'forbid': []}, output_calibration={'softness': 'soft'}, table_load_band='light', scene_mode='freeform', scene_type='inquiry', table_info_status={'band': 'partial'}, clarification_cost={'band': 'medium'}, scene_transition_discipline=break_transition, scene_posture_continuity=continuity, intervention_effect_state=break_effect, intervention_uptake_state=uptake, intervention_support_shape=support, intervention_line_arbitration=break_arbitration, intervention_line_lifecycle=break_lifecycle, intervention_line_succession=break_succession)

    assert break_lifecycle['primaryLineSpendState'] == 'retired_by_scene_break'
    assert break_succession['successorBirthState'] == 'fresh_scene_reset'
    assert break_succession['sceneBreakStartsFreshLine'] is True
    assert break_contract['sceneBreakStartsFreshLine'] is True
    assert 'treat_a_scene_break_as_a_fresh_line_not_a_successor' in break_contract['mustPreserve']
    assert 'treat_a_scene_break_line_as_continuation_of_the_previous_primary' in break_contract['forbid']
