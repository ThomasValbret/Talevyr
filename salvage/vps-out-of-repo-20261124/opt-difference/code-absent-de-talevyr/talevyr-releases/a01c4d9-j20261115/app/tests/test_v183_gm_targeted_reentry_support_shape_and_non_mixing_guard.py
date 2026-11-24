from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SUPPORT_SHAPES = {
    'no_reentry',
    'keep_breathing',
    'light_reanchor',
    'compact_then_return_floor',
    'handoff_relay',
    'pressure_already_sufficient',
    'firm_reentry',
}
SUPPORT_DIRECTIVES = {
    'do_not_reenter',
    'leave_more_room',
    'light_reanchor_only',
    'compact_then_return_floor',
    'relay_handoff_then_release',
    'do_not_add_more_pressure',
    'firm_reentry_single_purpose',
}


def _fresh_client(tmp_path: Path, *, suffix: str = 'v183') -> TestClient:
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
    seed: int = 183,
    ruleset_id: str = 'investigator_d100',
    runtime_capability_hint: str = 'low',
    table_autonomy_hint: str = 'high',
    table_style_mode: str = 'intrigue_web',
) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v183 proof',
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



def test_v183_prompt_dossier_and_manifest_expose_targeted_reentry_support_shape(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['interventionSupportShapeRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'support shape' in hidden or 'forme minimale de soutien' in hidden
    assert 'do not mix' in hidden or 'ne pas mélanger' in hidden
    assert 'reanchor' in hidden or 'réancr' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_targeted_reentry_support_shape_and_non_mixing_guard' in manifest
    assert 'jdr_gm_targeted_reentry_support_shape_and_non_mixing_guard_guide.md' in manifest



def test_v183_helper_layers_prefer_light_reanchor_without_mixing_pressure(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Qui, ici, te paraît vraiment dangereux ?', 'details': {'messageClass': 'gm_question'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'On peut redire juste les places autour de la table ?', 'details': {'messageClass': 'player_question'}},
        ],
        'worldMemory': {'currentSceneNo': 5},
        'gmPrepRuntime': {
            'sceneNo': 5,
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
    support = engine._build_intervention_support_shape(
        runtime_capability_profile={'regieMode': 'rich'},
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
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
        intervention_support_shape=support,
    )

    assert uptake['uptakeState'] == 'misdirected'
    assert support['reentryLegitimate'] is True
    assert support['reentryReason'] == 'line_needs_light_reanchor'
    assert support['supportShape'] == 'light_reanchor'
    assert support['supportDirective'] == 'light_reanchor_only'
    assert support['reentryShouldStaySinglePurpose'] is True
    assert support['doNotMixClarifyAndPressure'] is True

    assert policy['primaryAction'] == 'clarify_lightly'
    assert policy['supportShape'] == 'light_reanchor'
    assert policy['reentryReason'] == 'line_needs_light_reanchor'
    assert policy['injectPressure'] is False
    assert policy['doNotMixClarifyAndPressure'] is True

    assert contract['supportShape'] == 'light_reanchor'
    assert contract['reentryReason'] == 'line_needs_light_reanchor'
    assert contract['doNotMixClarifyAndPressure'] is True
    assert 'prefer_a_light_reanchor_over_a_new_push' in contract['mustPreserve']
    assert 'mix_clarification_and_pressure_in_the_same_gesture' in contract['forbid']



def test_v183_helper_layers_compact_then_return_floor_when_compaction_needs_reentry(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'En bref : la poterne, le garde, la pluie. Qui prend la poterne ?', 'details': {'messageClass': 'gm_output'}},
        ],
        'worldMemory': {'currentSceneNo': 8},
        'gmPrepRuntime': {
            'sceneNo': 8,
            'sceneType': 'conflict',
            'scenePosture': {'postureId': 'compress'},
            'interventionPolicy': {'primaryAction': 'compact_and_reframe'},
            'scenarioStructureProfile': {'dominantStructure': 'pressure'},
        },
        'gmRegieMemory': {
            'sceneType': 'conflict',
            'scenePosture': {'postureId': 'compress'},
            'interventionPolicy': {'primaryAction': 'compact_and_reframe'},
            'scenarioStructureProfile': {'dominantStructure': 'pressure'},
        },
    }
    scene_posture = {
        'postureId': 'compress',
        'recommendationStatus': 'recommended',
        'dominantStructure': 'pressure',
        'directivity': 'medium',
    }
    transition = engine._build_scene_transition_discipline(
        state=state,
        scene_type='conflict',
        scene_posture=scene_posture,
        scenario_structure_profile={'dominantStructure': 'pressure'},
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
    support = engine._build_intervention_support_shape(
        runtime_capability_profile={'regieMode': 'rich'},
        scene_posture=scene_posture,
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
    )
    policy = engine._build_intervention_policy(
        scene_posture=scene_posture,
        scene_type='conflict',
        table_load_band='light',
        compiled_pattern_policy={'preferredPatternId': 'objective_pressure_lane'},
        graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}},
        non_recommended_thresholds={'status': 'recommended'},
        table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'},
        clarification_cost={'band': 'medium'},
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
        intervention_support_shape=support,
    )
    contract = engine._build_mj_output_contract(
        scene_posture=scene_posture,
        intervention_policy=policy,
        scene_contract={'questionShape': 'conflict_choice', 'mustPreserve': ['keep_public_goal_visible'], 'forbid': ['over_explain_hidden_regie']},
        output_calibration={'softness': 'soft'},
        table_load_band='light',
        scene_mode='freeform',
        scene_type='conflict',
        table_info_status={'band': 'partial'},
        clarification_cost={'band': 'medium'},
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
        intervention_effect_state=effect,
        intervention_uptake_state=uptake,
        intervention_support_shape=support,
    )

    assert uptake['uptakeState'] == 'not_taken_up'
    assert support['reentryLegitimate'] is True
    assert support['supportShape'] == 'compact_then_return_floor'
    assert support['compactThenReturnFloor'] is True
    assert support['returnFloorAfterSupport'] is True

    assert policy['primaryAction'] == 'compact_and_reframe'
    assert policy['supportShape'] == 'compact_then_return_floor'
    assert policy['returnFloorAfterSupport'] is True
    assert policy['injectPressure'] is False

    assert contract['supportShape'] == 'compact_then_return_floor'
    assert contract['returnFloorAfterSupport'] is True
    assert 'compact_briefly_then_return_the_floor' in contract['mustPreserve']
    assert 'avoid_compact_and_hold_the_floor' in contract['forbid']



def test_v183_runtime_surfaces_expose_support_shape_and_digest(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _action(client, session_id, actor_id, 'On pose une question nette puis on laisse la table répondre sans tout reprendre.')
    state = _action(client, session_id, actor_id, 'Je recentre un peu la scène mais sans rajouter une deuxième poussée inutile.')

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']
    support = prep['interventionSupportShape']

    assert prep['interventionSupportShapePass'] == 'v183'
    assert support['supportShape'] in SUPPORT_SHAPES
    assert support['supportDirective'] in SUPPORT_DIRECTIVES
    assert prep['interventionPolicy']['supportShape'] in SUPPORT_SHAPES
    assert prep['interventionPolicy']['supportDirective'] in SUPPORT_DIRECTIVES
    assert prep['mjOutputContract']['supportShape'] in SUPPORT_SHAPES
    assert prep['mjOutputContract']['supportDirective'] in SUPPORT_DIRECTIVES

    assert prep['pipeline']['compact']['interventionSupportShape']['supportShape'] in SUPPORT_SHAPES
    assert prep['pipeline']['tableOutput']['interventionSupportShape']['supportShape'] in SUPPORT_SHAPES
    assert prep['pipeline']['tableOutput']['contract']['supportShape'] in SUPPORT_SHAPES

    assert regie['interventionSupportShapePass'] == 'v183'
    assert regie['interventionSupportShapeSummary']

    regie_view = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie_view['npcRegieDigest']['interventionSupport']
