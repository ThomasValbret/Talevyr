from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v187') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 187) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v187 proof',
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
    )
    return arbitration, lifecycle, succession, stabilization, policy, contract


def test_v187_prompt_dossier_and_manifest_expose_successor_stabilization(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['successorLineStabilizationRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'first uptake' in hidden or 'première prise en charge' in hidden or 'first successor uptake' in hidden
    assert 'oscillat' in hidden or 'relay twice' in hidden or 'relaierait deux fois' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard' in manifest
    assert 'jdr_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard_guide.md' in manifest


def test_v187_helper_layers_keep_a_fresh_relayed_successor_fragile_before_relaying_again(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Vous avez le nom ; qui reprend la piste ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'On hésite encore sur la suite.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 21},
        'gmPrepRuntime': {'sceneNo': 21, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'clarify'}, 'interventionPolicy': {'primaryAction': 'clarify_lightly'}},
        'gmRegieMemory': {},
    }
    scene_posture = {'postureId': 'clarify', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'medium'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True, 'decisiveRelayCount': 0, 'questionBackCount': 0}
    support = {'reentryLegitimate': True, 'reentryReason': 'line_needs_light_reanchor', 'supportShape': 'compact_then_return_floor', 'supportDirective': 'compact_then_return_floor'}

    _, lifecycle, succession, stabilization, policy, contract = _build_chain(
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
    assert succession['successorBirthState'] == 'gm_relay'
    assert stabilization['successorStabilizationState'] == 'fragile'
    assert stabilization['letFreshSuccessorBreathe'] is True
    assert stabilization['doNotOpenCompetingSuccessor'] is True
    assert policy['successorStabilizationState'] == 'fragile'
    assert 'let_a_fresh_successor_breathe_before_relaying_again' in contract['mustPreserve']
    assert 'bounce_back_to_a_retired_primary_line' in contract['forbid']


def test_v187_helper_layers_recognize_first_uptake_then_stable_successor(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    base_state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Très bien, qui ouvre maintenant la cave ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'J’ouvre la marche vers la cave.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 22},
        'gmPrepRuntime': {'sceneNo': 22, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'observe'}, 'interventionPolicy': {'primaryAction': 'stay_silent'}},
        'gmRegieMemory': {},
    }
    scene_posture = {'postureId': 'observe', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'low'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'landing', 'effectDirective': 'let_the_question_land'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True, 'decisiveRelayCount': 1, 'questionBackCount': 0}
    support = {'reentryLegitimate': False, 'reentryReason': 'players_already_carrying', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'}

    _, lifecycle, succession, stabilization, policy, contract = _build_chain(
        engine,
        state=base_state,
        scene_posture=scene_posture,
        transition=transition,
        continuity=continuity,
        effect=effect,
        uptake=uptake,
        support=support,
    )

    assert lifecycle['primaryLineSpendState'] == 'spent'
    assert succession['successorBirthState'] == 'player_borne'
    assert stabilization['successorStabilizationState'] == 'first_uptake'
    assert stabilization['letFirstSuccessorUptakeLand'] is True
    assert policy['primaryAction'] == 'stay_silent'
    assert 'let_first_successor_uptake_land_before_reframing_again' in contract['mustPreserve']

    stable_state = dict(base_state)
    stable_state['gmRegieMemory'] = {
        'interventionLineSuccession': succession,
        'interventionSuccessorStabilization': stabilization,
    }
    _, _, succession2, stabilization2, policy2, contract2 = _build_chain(
        engine,
        state=stable_state,
        scene_posture=scene_posture,
        transition=transition,
        continuity=continuity,
        effect=effect,
        uptake=uptake,
        support=support,
    )

    assert succession2['successorBirthState'] == 'player_borne'
    assert stabilization2['successorStabilizationState'] == 'stable'
    assert stabilization2['successorNowStable'] is True
    assert policy2['primaryAction'] == 'stay_silent'
    assert contract2['successorNowStable'] is True
    assert contract2['successorStabilizationState'] == 'stable'


def test_v187_helper_layers_activate_anti_oscillation_guard_on_second_relay_attempt(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    previous_succession = {
        'successorBirthState': 'gm_relay',
        'successorCandidate': {'candidateKind': 'clarification_line'},
    }
    previous_stabilization = {
        'successorStabilizationState': 'fragile',
        'successorStabilizationDirective': 'let_fresh_successor_breathe',
    }
    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Très bien, qui prend la suite ? ', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'On hésite encore.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 23},
        'gmPrepRuntime': {'sceneNo': 23, 'sceneType': 'inquiry', 'scenePosture': {'postureId': 'clarify'}, 'interventionPolicy': {'primaryAction': 'clarify_lightly'}},
        'gmRegieMemory': {
            'interventionLineSuccession': previous_succession,
            'interventionSuccessorStabilization': previous_stabilization,
        },
    }
    scene_posture = {'postureId': 'clarify', 'recommendationStatus': 'recommended', 'dominantStructure': 'clarification', 'directivity': 'medium'}
    transition = {'transitionKind': 'continue_same_scene'}
    continuity = {'continuityState': 'released', 'repeatGuard': 'allow'}
    effect = {'recentNudgeType': 'clarify', 'effectState': 'dissipated', 'effectDirective': 'fresh_gesture_allowed'}
    uptake = {'uptakeState': 'taken_up', 'closureState': 'ready_to_release', 'playersAlreadyCarryingIt': True, 'partialUptakeKeepSpace': False, 'closureLikely': True, 'decisiveRelayCount': 0, 'questionBackCount': 0}
    support = {'reentryLegitimate': True, 'reentryReason': 'line_needs_light_reanchor', 'supportShape': 'light_reanchor', 'supportDirective': 'light_reanchor_only'}

    _, lifecycle, succession, stabilization, policy, contract = _build_chain(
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
    assert succession['successorBirthState'] == 'gm_relay'
    assert stabilization['successorStabilizationState'] == 'oscillation_risk'
    assert stabilization['antiOscillationGuard'] is True
    assert stabilization['doNotRelayFreshSuccessorTwice'] is True
    assert policy['primaryAction'] == 'stay_silent'
    assert contract['antiOscillationGuard'] is True
    assert 'relay_the_same_fresh_successor_twice' in contract['forbid']
    assert 'open_a_competing_successor_before_the_first_one_stabilizes' in contract['forbid']
