from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v193') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 193) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v193 proof',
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


def _build_chain(engine, *, state, closure, restart, open_objectives, short_forecast):
    carryover = engine._build_session_carryover_gate(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_closure_discipline=closure,
        session_restart_contract=restart,
        open_scenario_objectives=open_objectives,
        short_forecast=short_forecast,
    )
    policy = engine._build_intervention_policy(
        scene_posture={'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'},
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
        session_closure_discipline=closure,
        session_restart_contract=restart,
        session_carryover_gate=carryover,
    )
    contract = engine._build_mj_output_contract(
        scene_posture={'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'},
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
        session_closure_discipline=closure,
        session_restart_contract=restart,
        session_carryover_gate=carryover,
    )
    return carryover, policy, contract


def test_v193_prompt_dossier_and_manifest_expose_session_carryover_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['sessionCarryoverRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'carryover' in hidden or 'ancre explicite unique' in hidden or 'explicit anchor only' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_session_carryover_gate_explicit_anchor_selection_and_no_middle_state_rule' in manifest


def test_v193_carryover_anchor_selects_one_dominant_objective_only(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 57},
        'gmRegieMemory': {
            'frontPriorityLadder': [{'frontName': 'The Ashen Court', 'priorityScore': 8}],
        },
    }
    closure = {'sessionClosureState': 'session_soft_close'}
    restart = {'sessionRestartState': 'resume_from_stop_point', 'resumeHandleHint': 'Interrogate the sealed courier.'}
    carryover, policy, contract = _build_chain(
        engine,
        state=state,
        closure=closure,
        restart=restart,
        open_objectives={'objectiveCount': 1, 'dominantObjective': 'Recover the missing ledger'},
        short_forecast=[{'title': 'Interrogate the sealed courier.'}],
    )

    assert carryover['sessionCarryoverState'] == 'carryover_anchor'
    assert carryover['carryoverAnchorKind'] == 'objective'
    assert carryover['carryoverAnchorLabel'] == 'Recover the missing ledger'
    assert carryover['carryoverNextHandle'] == 'Interrogate the sealed courier.'
    assert policy['sessionCarryoverState'] == 'carryover_anchor'
    assert contract['sessionCarryoverState'] == 'carryover_anchor'
    assert 'between_sessions_keep_either_no_carryover_or_one_explicit_anchor' in contract['mustPreserve']
    assert 'if_a_carryover_anchor_exists_name_only_that_one_motor' in contract['mustPreserve']
    assert 'tie_the_restart_to_one_next_handle_only' in contract['mustPreserve']


def test_v193_carryover_can_anchor_on_one_front_when_no_objective_competes(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 58},
        'gmRegieMemory': {
            'frontPriorityLadder': [{'frontName': 'The Ashen Court', 'priorityScore': 8}],
        },
    }
    closure = {'sessionClosureState': 'session_soft_close'}
    restart = {'sessionRestartState': 'resume_with_light_recap', 'resumeHandleHint': 'See which envoy breaks first.'}
    carryover, policy, contract = _build_chain(
        engine,
        state=state,
        closure=closure,
        restart=restart,
        open_objectives={'objectiveCount': 0, 'dominantObjective': ''},
        short_forecast=[{'title': 'See which envoy breaks first.'}],
    )

    assert carryover['sessionCarryoverState'] == 'carryover_anchor'
    assert carryover['carryoverAnchorKind'] == 'front'
    assert carryover['carryoverAnchorLabel'] == 'The Ashen Court'
    assert contract['carryoverAnchorKind'] == 'front'
    assert contract['carryoverAnchorLabel'] == 'The Ashen Court'


def test_v193_no_carryover_when_more_than_one_motor_competes(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 59},
        'gmRegieMemory': {
            'frontPriorityLadder': [
                {'frontName': 'The Ashen Court', 'priorityScore': 8},
                {'frontName': 'The Harbor Ring', 'priorityScore': 7},
            ],
        },
    }
    closure = {'sessionClosureState': 'session_soft_close'}
    restart = {'sessionRestartState': 'resume_with_light_recap', 'resumeHandleHint': 'Decide who to chase first.'}
    carryover, policy, contract = _build_chain(
        engine,
        state=state,
        closure=closure,
        restart=restart,
        open_objectives={'objectiveCount': 2, 'dominantObjective': 'Choose the next suspect'},
        short_forecast=[{'title': 'The harbor informant vanishes.'}, {'title': 'The court clerk asks for safe conduct.'}],
    )

    assert carryover['sessionCarryoverState'] == 'no_carryover'
    assert carryover['carryoverAnchorReady'] is False
    assert policy['sessionCarryoverState'] == 'no_carryover'
    assert contract['sessionCarryoverState'] == 'no_carryover'
    assert 'leave_the_restart_unanchored_rather_than_inventing_a_diffuse_carryover' in contract['mustPreserve']
    assert 'imply_diffuse_inter_session_continuity_without_single_anchor' in contract['forbid']
    assert 'name_more_than_one_session_carryover_anchor' in contract['forbid']


def test_v193_adventure_close_refuses_any_session_carryover(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 60},
        'gmRegieMemory': {
            'frontPriorityLadder': [{'frontName': 'The Ashen Court', 'priorityScore': 8}],
        },
    }
    closure = {'sessionClosureState': 'adventure_close'}
    restart = {'sessionRestartState': 'fresh_start_after_adventure_close', 'resumeHandleHint': ''}
    carryover, policy, contract = _build_chain(
        engine,
        state=state,
        closure=closure,
        restart=restart,
        open_objectives={'objectiveCount': 0, 'dominantObjective': ''},
        short_forecast=[],
    )

    assert carryover['sessionCarryoverState'] == 'fresh_start_after_adventure_close'
    assert policy['sessionCarryoverState'] == 'fresh_start_after_adventure_close'
    assert contract['sessionCarryoverState'] == 'fresh_start_after_adventure_close'
    assert 'pretend_a_closed_adventure_still_has_session_carryover' in contract['forbid']
