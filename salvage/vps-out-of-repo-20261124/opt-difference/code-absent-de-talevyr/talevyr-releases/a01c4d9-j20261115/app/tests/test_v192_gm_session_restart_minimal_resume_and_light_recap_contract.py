from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v192') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 192) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v192 proof',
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


def _build_chain(engine, *, state, posture, current_closure, open_objectives, short_forecast):
    restart = engine._build_session_restart_contract(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_closure_discipline=current_closure,
        open_scenario_objectives=open_objectives,
        short_forecast=short_forecast,
        graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}},
    )
    policy = engine._build_intervention_policy(
        scene_posture=posture,
        scene_type='inquiry',
        table_load_band='light',
        compiled_pattern_policy={'preferredPatternId': 'witness_chain_light'},
        graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}},
        non_recommended_thresholds={'status': 'recommended'},
        table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'},
        clarification_cost={'band': 'medium'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        scene_posture_continuity={'continuityState': 'released', 'repeatGuard': 'allow'},
        intervention_effect_state={'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'},
        intervention_uptake_state={'closureState': 'no_line', 'closureLikely': False},
        intervention_support_shape={'reentryLegitimate': False, 'reentryReason': 'no_recent_line', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'},
        intervention_line_arbitration={'lineArbitrationReason': 'no_recent_line', 'lineArbitrationDirective': 'do_not_force_line'},
        intervention_line_lifecycle={'primaryLineSpendState': 'live'},
        intervention_line_succession={'successorBirthState': 'deferred', 'successorBirthDirective': 'do_not_open_successor'},
        intervention_successor_stabilization={'successorStabilizationState': 'none'},
        intervention_successor_normalization={'successorNormalizationState': 'normalized'},
        intervention_successor_residual_memory={'successorResidualState': 'none'},
        intervention_successor_residual_decay={'successorResidualDecayState': 'fully_dissipated'},
        session_closure_discipline=current_closure,
        session_restart_contract=restart,
    )
    contract = engine._build_mj_output_contract(
        scene_posture=posture,
        intervention_policy=policy,
        scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': [], 'forbid': []},
        output_calibration={'softness': 'soft'},
        table_load_band='light',
        scene_mode='freeform',
        scene_type='inquiry',
        table_info_status={'band': 'partial'},
        clarification_cost={'band': 'medium'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        scene_posture_continuity={'continuityState': 'released', 'repeatGuard': 'allow'},
        intervention_effect_state={'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'},
        intervention_uptake_state={'closureState': 'no_line', 'closureLikely': False},
        intervention_support_shape={'reentryLegitimate': False, 'reentryReason': 'no_recent_line', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'},
        intervention_line_arbitration={'lineArbitrationReason': 'no_recent_line', 'lineArbitrationDirective': 'do_not_force_line'},
        intervention_line_lifecycle={'primaryLineSpendState': 'live'},
        intervention_line_succession={'successorBirthState': 'deferred', 'successorBirthDirective': 'do_not_open_successor'},
        intervention_successor_stabilization={'successorStabilizationState': 'none'},
        intervention_successor_normalization={'successorNormalizationState': 'normalized'},
        intervention_successor_residual_memory={'successorResidualState': 'none'},
        intervention_successor_residual_decay={'successorResidualDecayState': 'fully_dissipated'},
        session_closure_discipline=current_closure,
        session_restart_contract=restart,
    )
    return restart, policy, contract


def test_v192_prompt_dossier_and_manifest_expose_session_restart_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['sessionRestartRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'soft session stop' in hidden or 'reprise' in hidden or 'resume' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_session_restart_minimal_resume_and_light_recap_contract' in manifest


def test_v192_resume_from_stop_point_reuses_one_clear_handle_without_heavy_recap(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 54},
        'gmRegieMemory': {
            'sessionClosureDiscipline': {
                'sessionClosureState': 'session_soft_close',
                'sessionClosureReady': True,
                'sessionClosureDirective': 'end_the_session_on_a_clear_stop_point',
                'closureStep': 'close_session_keep_adventure_open',
            }
        },
    }
    restart, policy, contract = _build_chain(
        engine,
        state=state,
        posture={'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'},
        current_closure={'sessionClosureState': 'continue_play'},
        open_objectives={'objectiveCount': 1, 'dominantObjective': 'Find where the ledger went'},
        short_forecast=[{'title': 'The ledger trail resumes at dawn.'}],
    )

    assert restart['sessionRestartState'] == 'resume_from_stop_point'
    assert restart['restartFromStopPoint'] is True
    assert restart['recapMustStayLight'] is True
    assert policy['sessionRestartState'] == 'resume_from_stop_point'
    assert contract['sessionRestartState'] == 'resume_from_stop_point'
    assert 'resume_from_the_last_clear_stop_point' in contract['mustPreserve']
    assert 'replay_the_whole_previous_session_before_play_resumes' in contract['forbid']


def test_v192_resume_with_light_recap_softens_a_fresh_pressure_spike(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 55},
        'gmRegieMemory': {
            'sessionClosureDiscipline': {
                'sessionClosureState': 'session_soft_close',
                'sessionClosureReady': True,
                'sessionClosureDirective': 'end_the_session_on_a_clear_stop_point',
                'closureStep': 'close_session_keep_adventure_open',
            }
        },
    }
    restart, policy, contract = _build_chain(
        engine,
        state=state,
        posture={'postureId': 'pressure', 'recommendationStatus': 'recommended', 'dominantStructure': 'pressure', 'directivity': 'high'},
        current_closure={'sessionClosureState': 'continue_play'},
        open_objectives={'objectiveCount': 2, 'dominantObjective': 'Choose which suspect to follow first'},
        short_forecast=[{'title': 'The guard captain waits.'}, {'title': 'The apothecary shutters creak open.'}],
    )

    assert restart['sessionRestartState'] == 'resume_with_light_recap'
    assert restart['restartOverridesFreshPressure'] is True
    assert policy['sessionRestartState'] == 'resume_with_light_recap'
    assert policy['primaryAction'] == 'clarify_lightly'
    assert contract['sessionRestartState'] == 'resume_with_light_recap'
    assert 'keep_restart_recap_to_one_light_anchor' in contract['mustPreserve']
    assert 'name_only_one_open_thread_or_resume_handle' in contract['mustPreserve']


def test_v192_adventure_close_refuses_fake_resume_contract(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 56},
        'gmRegieMemory': {
            'sessionClosureDiscipline': {
                'sessionClosureState': 'adventure_close',
                'adventureClosureReady': True,
                'closureStep': 'close_adventure',
            }
        },
    }
    restart, policy, contract = _build_chain(
        engine,
        state=state,
        posture={'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'},
        current_closure={'sessionClosureState': 'continue_play'},
        open_objectives={'objectiveCount': 0, 'dominantObjective': ''},
        short_forecast=[],
    )

    assert restart['sessionRestartState'] == 'fresh_start_after_adventure_close'
    assert restart['doNotPretendAdventureStillOpen'] is True
    assert policy['sessionRestartState'] == 'fresh_start_after_adventure_close'
    assert contract['sessionRestartState'] == 'fresh_start_after_adventure_close'
    assert 'pretend_a_closed_adventure_is_only_paused' in contract['forbid']
