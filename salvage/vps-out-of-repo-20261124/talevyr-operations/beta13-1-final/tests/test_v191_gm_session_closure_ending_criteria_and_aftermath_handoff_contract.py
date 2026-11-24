from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v191') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 191) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v191 proof',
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


def _build_chain(engine, *, state, transition, uptake, lifecycle, residual_decay, open_objectives, scenario_net_yield, short_forecast):
    closure = engine._build_session_closure_discipline(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_transition_discipline=transition,
        intervention_uptake_state=uptake,
        intervention_line_lifecycle=lifecycle,
        intervention_successor_residual_decay=residual_decay,
        open_scenario_objectives=open_objectives,
        scenario_net_yield=scenario_net_yield,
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
        scene_transition_discipline=transition,
        scene_posture_continuity={'continuityState': 'released', 'repeatGuard': 'allow'},
        intervention_effect_state={'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'},
        intervention_uptake_state=uptake,
        intervention_support_shape={'reentryLegitimate': False, 'reentryReason': 'players_already_carrying', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'},
        intervention_line_arbitration={'lineArbitrationReason': 'single_recent_line', 'lineArbitrationDirective': 'support_one_line_only'},
        intervention_line_lifecycle=lifecycle,
        intervention_line_succession={'successorBirthState': 'deferred', 'successorBirthDirective': 'do_not_open_successor'},
        intervention_successor_stabilization={'successorStabilizationState': 'none'},
        intervention_successor_normalization={'successorNormalizationState': 'normalized'},
        intervention_successor_residual_memory={'successorResidualState': 'minimal_trace'},
        intervention_successor_residual_decay=residual_decay,
        session_closure_discipline=closure,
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
        scene_transition_discipline=transition,
        scene_posture_continuity={'continuityState': 'released', 'repeatGuard': 'allow'},
        intervention_effect_state={'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'},
        intervention_uptake_state=uptake,
        intervention_support_shape={'reentryLegitimate': False, 'reentryReason': 'players_already_carrying', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'},
        intervention_line_arbitration={'lineArbitrationReason': 'single_recent_line', 'lineArbitrationDirective': 'support_one_line_only'},
        intervention_line_lifecycle=lifecycle,
        intervention_line_succession={'successorBirthState': 'deferred', 'successorBirthDirective': 'do_not_open_successor'},
        intervention_successor_stabilization={'successorStabilizationState': 'none'},
        intervention_successor_normalization={'successorNormalizationState': 'normalized'},
        intervention_successor_residual_memory={'successorResidualState': 'minimal_trace'},
        intervention_successor_residual_decay=residual_decay,
        session_closure_discipline=closure,
    )
    return closure, policy, contract


def test_v191_prompt_dossier_and_manifest_expose_session_closure_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['sessionClosureRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'scene end' in hidden or 'session end' in hidden or 'adventure end' in hidden or 'fin de séance' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_session_closure_ending_criteria_and_aftermath_handoff_contract' in manifest


def test_v191_scene_close_only_does_not_pretend_the_session_or_adventure_is_over(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'active'},
        'worldMemory': {'currentSceneNo': 51},
    }
    closure, policy, contract = _build_chain(
        engine,
        state=state,
        transition={'transitionKind': 'continue_same_scene'},
        uptake={'closureState': 'ready_to_release', 'closureLikely': True},
        lifecycle={'primaryLineSpendState': 'spent'},
        residual_decay={'successorResidualDecayState': 'linger_briefly'},
        open_objectives={'objectiveCount': 3, 'dominantObjective': 'Protect the witness'},
        scenario_net_yield={'band': 'high', 'scenarioUse': 'primary_objective'},
        short_forecast=[{'title': 'The guard captain arrives.'}, {'title': 'The archive shutters slam closed.'}],
    )

    assert closure['sessionClosureState'] == 'scene_close_only'
    assert closure['sceneClosureReady'] is True
    assert closure['sessionClosureReady'] is False
    assert closure['aftermathMode'] == 'scene_fallout'
    assert policy['sessionClosureState'] == 'scene_close_only'
    assert contract['sessionClosureState'] == 'scene_close_only'
    assert 'mark_scene_fallout_before_opening_a_new_exchange' in contract['mustPreserve']
    assert 'collapse_scene_closure_and_session_stop_into_the_same_claim' in contract['forbid']


def test_v191_session_soft_close_keeps_the_adventure_open_with_a_clear_stop_point(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'resolved'},
        'worldMemory': {'currentSceneNo': 52},
    }
    closure, policy, contract = _build_chain(
        engine,
        state=state,
        transition={'transitionKind': 'continue_same_scene'},
        uptake={'closureState': 'ready_to_release', 'closureLikely': True},
        lifecycle={'primaryLineSpendState': 'spent'},
        residual_decay={'successorResidualDecayState': 'merge_into_ordinary_memory'},
        open_objectives={'objectiveCount': 1, 'dominantObjective': 'Find where the ledger went'},
        scenario_net_yield={'band': 'medium', 'scenarioUse': 'continuation_objective'},
        short_forecast=[{'title': 'One more lead remains visible.'}],
    )

    assert closure['sessionClosureState'] == 'session_soft_close'
    assert closure['sessionClosureReady'] is True
    assert closure['adventureClosureReady'] is False
    assert closure['allowNextHookTease'] is True
    assert policy['aftermathMode'] == 'session_recap'
    assert contract['sessionClosureState'] == 'session_soft_close'
    assert 'end_on_a_clear_stop_point_if_the_session_closes_here' in contract['mustPreserve']
    assert 'pretend_a_session_stop_is_the_end_of_the_whole_adventure' in contract['forbid']


def test_v191_adventure_close_allows_only_a_minimal_epilogue(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'scene': {'status': 'resolved'},
        'worldMemory': {'currentSceneNo': 53},
    }
    closure, policy, contract = _build_chain(
        engine,
        state=state,
        transition={'transitionKind': 'continue_same_scene'},
        uptake={'closureState': 'ready_to_release', 'closureLikely': True},
        lifecycle={'primaryLineSpendState': 'spent'},
        residual_decay={'successorResidualDecayState': 'fully_dissipated'},
        open_objectives={'objectiveCount': 0, 'dominantObjective': ''},
        scenario_net_yield={'band': 'low', 'scenarioUse': 'decorative_or_reserve'},
        short_forecast=[],
    )

    assert closure['sessionClosureState'] == 'adventure_close'
    assert closure['adventureClosureReady'] is True
    assert closure['aftermathMode'] == 'adventure_epilogue'
    assert policy['sessionClosureState'] == 'adventure_close'
    assert contract['sessionClosureState'] == 'adventure_close'
    assert 'give_a_minimal_epilogue_that_names_what_changed' in contract['mustPreserve']
    assert 'open_a_fresh_major_front_while_closing' in contract['forbid']
