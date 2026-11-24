from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v194') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 194) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v194 proof',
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
    decay = engine._build_session_carryover_decay(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_restart_contract=restart,
        session_carryover_gate=carryover,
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
        session_carryover_decay=decay,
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
        session_carryover_decay=decay,
    )
    return carryover, decay, policy, contract


def test_v194_prompt_dossier_and_manifest_expose_session_carryover_decay_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['sessionCarryoverDecayRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'carryover anchor' in hidden or 'ancre de carryover' in hidden or 'merge it into ordinary current-state memory' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_session_carryover_decay_brief_explicit_anchor_and_ordinary_state_merge' in manifest


def test_v194_first_resume_beat_keeps_one_explicit_anchor_only_briefly(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 61},
        'gmRegieMemory': {},
    }
    closure = {'sessionClosureState': 'session_soft_close'}
    restart = {'sessionRestartState': 'resume_from_stop_point', 'resumeHandleHint': 'Interrogate the sealed courier.', 'restartOpensAtNextDecision': True}
    carryover, decay, policy, contract = _build_chain(
        engine,
        state=state,
        closure=closure,
        restart=restart,
        open_objectives={'objectiveCount': 1, 'dominantObjective': 'Recover the missing ledger'},
        short_forecast=[{'title': 'Interrogate the sealed courier.'}],
    )

    assert carryover['sessionCarryoverState'] == 'carryover_anchor'
    assert decay['sessionCarryoverDecayState'] == 'keep_explicit_anchor'
    assert policy['keepCarryoverAnchorExplicitly'] is True
    assert contract['keepCarryoverAnchorExplicitly'] is True
    assert 'if_a_carryover_anchor_exists_name_only_that_one_motor' in contract['mustPreserve']
    assert 'tie_the_restart_to_one_next_handle_only' in contract['mustPreserve']



def test_v194_same_anchor_on_next_beat_merges_into_ordinary_current_state(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 62},
        'gmRegieMemory': {
            'sessionCarryoverGate': {
                'carryoverAnchorKind': 'objective',
                'carryoverAnchorLabel': 'Recover the missing ledger',
                'carryoverNextHandle': 'Interrogate the sealed courier.',
            },
        },
    }
    closure = {'sessionClosureState': 'session_soft_close'}
    restart = {'sessionRestartState': 'resume_from_stop_point', 'resumeHandleHint': 'Interrogate the sealed courier.', 'restartOpensAtNextDecision': True}
    carryover, decay, policy, contract = _build_chain(
        engine,
        state=state,
        closure=closure,
        restart=restart,
        open_objectives={'objectiveCount': 1, 'dominantObjective': 'Recover the missing ledger'},
        short_forecast=[{'title': 'Interrogate the sealed courier.'}],
    )

    assert decay['sessionCarryoverDecayState'] == 'merge_into_ordinary_state'
    assert policy['mergeCarryoverIntoOrdinaryState'] is True
    assert contract['mergeCarryoverIntoOrdinaryState'] is True
    assert 'treat_the_old_carryover_anchor_as_ordinary_current_state_now' in contract['mustPreserve']
    assert 'if_a_carryover_anchor_exists_name_only_that_one_motor' not in contract['mustPreserve']
    assert 'keep_reannouncing_an_old_carryover_anchor_after_it_has_merged' in contract['forbid']



def test_v194_already_merged_anchor_fully_dissipates_on_following_beat(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 63},
        'gmRegieMemory': {
            'sessionCarryoverGate': {
                'carryoverAnchorKind': 'objective',
                'carryoverAnchorLabel': 'Recover the missing ledger',
                'carryoverNextHandle': 'Interrogate the sealed courier.',
            },
            'sessionCarryoverDecay': {
                'sessionCarryoverDecayState': 'merge_into_ordinary_state',
            },
        },
    }
    closure = {'sessionClosureState': 'session_soft_close'}
    restart = {'sessionRestartState': 'resume_from_stop_point', 'resumeHandleHint': 'Interrogate the sealed courier.', 'restartOpensAtNextDecision': True}
    carryover, decay, policy, contract = _build_chain(
        engine,
        state=state,
        closure=closure,
        restart=restart,
        open_objectives={'objectiveCount': 1, 'dominantObjective': 'Recover the missing ledger'},
        short_forecast=[{'title': 'Interrogate the sealed courier.'}],
    )

    assert decay['sessionCarryoverDecayState'] == 'fully_dissipated'
    assert policy['fullyDissipateCarryoverAnchor'] is True
    assert contract['fullyDissipateCarryoverAnchor'] is True
    assert 'drop_the_explicit_carryover_contract_once_it_has_done_its_job' in contract['mustPreserve']
    assert 'if_a_carryover_anchor_exists_name_only_that_one_motor' not in contract['mustPreserve']
