from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

UPTAKE_STATES = {'none', 'not_taken_up', 'partially_taken_up', 'taken_up', 'misdirected', 'abandoned', 'overtaken'}
CLOSURE_STATES = {'no_line', 'open', 'keep_space', 'ready_to_release', 'reframe_window_open', 'reopen_support', 'closed_as_overtaken'}
UPTAKE_DIRECTIVES = {
    'no_uptake_constraint',
    'wait_for_uptake',
    'partial_uptake_keep_space',
    'let_players_carry',
    'allow_single_reframe',
    'uptake_misdirected_reassess',
    'uptake_abandoned_reopen_carefully',
    'close_line_as_overtaken',
}


def _fresh_client(tmp_path: Path, *, suffix: str = 'v182') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(
    client: TestClient,
    *,
    seed: int = 182,
    ruleset_id: str = 'investigator_d100',
    runtime_capability_hint: str = 'low',
    table_autonomy_hint: str = 'high',
    table_style_mode: str = 'intrigue_web',
) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v182 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': ruleset_id,
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': seed,
        'language': 'fr',
        'worldMemoryPolicy': 'harvest',
        'runtimeCapabilityHint': runtime_capability_hint,
        'tableAutonomyHint': table_autonomy_hint,
        'tableStyleMode': table_style_mode,
    })
    assert response.status_code == 200, response.text
    return response.json()


def _action(client: TestClient, session_id: str, actor_id: str, text: str) -> dict:
    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': text,
        'expressionClass': 'roleplay_utterance',
    })
    assert response.status_code == 200, response.text
    return response.json()['state']


def test_v182_prompt_dossier_and_manifest_expose_uptake_discipline(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['interventionUptakeRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'uptake' in hidden or 'prise en charge' in hidden
    assert 'reframe' in hidden or 'reformulation' in hidden
    assert 'carry' in hidden or 'porter' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_intervention_uptake_closure_and_release_discipline' in manifest
    assert 'jdr_gm_intervention_uptake_closure_and_release_discipline_guide.md' in manifest


def test_v182_helper_layers_release_a_taken_up_clarification_line(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Que fais-tu exactement maintenant ?', 'details': {'messageClass': 'gm_question'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je contourne la tour et je rejoins la poterne avant que le garde revienne.', 'details': {'messageClass': 'declared_intent'}},
        ],
        'worldMemory': {'currentSceneNo': 3},
        'gmPrepRuntime': {
            'sceneNo': 3,
            'sceneType': 'inquiry',
            'scenePosture': {'postureId': 'clarify'},
            'interventionPolicy': {'primaryAction': 'clarify_lightly'},
            'scenarioStructureProfile': {'dominantStructure': 'clarification'},
        },
        'gmRegieMemory': {
            'sceneType': 'inquiry',
            'scenePosture': {'postureId': 'clarify'},
            'interventionPolicy': {'primaryAction': 'clarify_lightly'},
            'scenarioStructureProfile': {'dominantStructure': 'clarification'},
        },
    }
    scene_posture = {
        'postureId': 'clarify',
        'recommendationStatus': 'recommended',
        'dominantStructure': 'clarification',
        'directivity': 'medium',
    }
    transition = engine._build_scene_transition_discipline(
        state=state,
        scene_type='inquiry',
        scene_posture=scene_posture,
        scenario_structure_profile={'dominantStructure': 'clarification'},
        table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'},
        table_style_hierarchy={'styleDrift': {'severity': 'aligned'}},
    )
    continuity = engine._build_scene_posture_continuity(
        state=state,
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'},
    )
    effect = engine._build_intervention_effect_state(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
    )
    uptake = engine._build_intervention_uptake_state(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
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
    )
    contract = engine._build_mj_output_contract(
        scene_posture=scene_posture,
        intervention_policy=policy,
        scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': ['keep_public_goal_visible'], 'forbid': ['over_explain_hidden_regie']},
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
    )

    assert uptake['uptakeInferenceMode'] == 'simple'
    assert uptake['uptakeState'] == 'taken_up'
    assert uptake['closureState'] == 'ready_to_release'
    assert uptake['uptakeDirective'] == 'let_players_carry'
    assert uptake['playersAlreadyCarryingIt'] is True
    assert uptake['doNotRestateTakenUpQuestion'] is True
    assert uptake['closureLikely'] is True

    assert policy['primaryAction'] == 'stay_silent'
    assert policy['playersAlreadyCarryingIt'] is True
    assert policy['uptakeDirective'] == 'let_players_carry'

    assert contract['uptakeState'] == 'taken_up'
    assert contract['closureState'] == 'ready_to_release'
    assert contract['uptakeDirective'] == 'let_players_carry'
    assert contract['playersAlreadyCarryingIt'] is True
    assert 'restate_a_question_the_table_has_already_taken_up' in contract['forbid']
    assert 'let_players_carry_the_line_before_reentering' in contract['mustPreserve']


def test_v182_helper_layers_allow_one_light_reframe_when_uptake_is_misdirected(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Qui, dans cette salle, t’inquiète vraiment ?', 'details': {'messageClass': 'gm_question'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Euh… on peut redire l’ordre exact des personnes autour de la table ?', 'details': {'messageClass': 'player_question'}},
        ],
        'worldMemory': {'currentSceneNo': 7},
        'gmPrepRuntime': {
            'sceneNo': 7,
            'sceneType': 'inquiry',
            'scenePosture': {'postureId': 'clarify'},
            'interventionPolicy': {'primaryAction': 'clarify_lightly'},
            'scenarioStructureProfile': {'dominantStructure': 'clarification'},
        },
        'gmRegieMemory': {
            'sceneType': 'inquiry',
            'scenePosture': {'postureId': 'clarify'},
            'interventionPolicy': {'primaryAction': 'clarify_lightly'},
            'scenarioStructureProfile': {'dominantStructure': 'clarification'},
        },
    }
    scene_posture = {
        'postureId': 'clarify',
        'recommendationStatus': 'recommended',
        'dominantStructure': 'clarification',
        'directivity': 'medium',
    }
    transition = engine._build_scene_transition_discipline(
        state=state,
        scene_type='inquiry',
        scene_posture=scene_posture,
        scenario_structure_profile={'dominantStructure': 'clarification'},
        table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'},
        table_style_hierarchy={'styleDrift': {'severity': 'aligned'}},
    )
    continuity = engine._build_scene_posture_continuity(
        state=state,
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'},
    )
    effect = engine._build_intervention_effect_state(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
    )
    uptake = engine._build_intervention_uptake_state(
        state=state,
        runtime_capability_profile={'regieMode': 'rich'},
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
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
    )
    contract = engine._build_mj_output_contract(
        scene_posture=scene_posture,
        intervention_policy=policy,
        scene_contract={'questionShape': 'clarifying_handle', 'mustPreserve': ['keep_public_goal_visible'], 'forbid': ['over_explain_hidden_regie']},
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
    )

    assert uptake['uptakeInferenceMode'] == 'rich'
    assert uptake['uptakeState'] == 'misdirected'
    assert uptake['closureState'] == 'reframe_window_open'
    assert uptake['uptakeDirective'] == 'allow_single_reframe'
    assert uptake['allowSingleReframe'] is True
    assert uptake['uptakeStillInsufficient'] is True

    assert policy['primaryAction'] == 'clarify_lightly'
    assert policy['allowSingleReframe'] is True
    assert policy['uptakeDirective'] == 'allow_single_reframe'

    assert contract['uptakeState'] == 'misdirected'
    assert contract['closureState'] == 'reframe_window_open'
    assert contract['allowSingleReframe'] is True
    assert 'at_most_one_light_reframe_if_needed' in contract['mustPreserve']


def test_v182_runtime_surfaces_expose_uptake_release_and_digest(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _action(client, session_id, actor_id, 'On pose une question serrée puis on laisse un joueur reprendre la main.')
    state = _action(client, session_id, actor_id, 'Je propose un plan précis, sans redemander la même chose, pour voir si la scène repart toute seule.')

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']
    uptake = prep['interventionUptakeState']

    assert prep['interventionUptakePass'] == 'v182'
    assert uptake['uptakeState'] in UPTAKE_STATES
    assert uptake['closureState'] in CLOSURE_STATES
    assert uptake['uptakeDirective'] in UPTAKE_DIRECTIVES
    assert prep['interventionPolicy']['uptakeState'] in UPTAKE_STATES
    assert prep['interventionPolicy']['uptakeDirective'] in UPTAKE_DIRECTIVES
    assert prep['mjOutputContract']['uptakeState'] in UPTAKE_STATES
    assert prep['mjOutputContract']['uptakeDirective'] in UPTAKE_DIRECTIVES

    assert prep['pipeline']['compact']['interventionUptakeState']['uptakeState'] in UPTAKE_STATES
    assert prep['pipeline']['tableOutput']['interventionUptakeState']['uptakeState'] in UPTAKE_STATES
    assert prep['pipeline']['tableOutput']['contract']['uptakeDirective'] in UPTAKE_DIRECTIVES

    assert regie['interventionUptakePass'] == 'v182'
    assert regie['interventionUptakeSummary']

    regie_view = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie_view['npcRegieDigest']['interventionUptake']
