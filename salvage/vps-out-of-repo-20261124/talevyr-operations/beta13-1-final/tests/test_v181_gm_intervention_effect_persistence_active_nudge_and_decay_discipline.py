from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EFFECT_STATES = {'inactive', 'propagating', 'landing', 'dissipated', 'contradicted', 'reset_by_scene_break'}
EFFECT_DIRECTIVES = {
    'effect_inactive',
    'let_the_question_land',
    'pressure_already_in_play',
    'let_handoff_breathe',
    'do_not_restack_same_nudge',
    'effect_contradicted_reassess',
    'effect_reset_on_scene_break',
    'effect_dissipated_new_gesture_allowed',
}
TABLE_RELAYS = {'none', 'pending', 'relayed', 'not_relayed', 'overtaken', 'reset'}


def _fresh_client(tmp_path: Path, *, suffix: str = 'v181') -> TestClient:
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
    seed: int = 181,
    ruleset_id: str = 'investigator_d100',
    runtime_capability_hint: str = 'low',
    table_autonomy_hint: str = 'high',
    table_style_mode: str = 'intrigue_web',
) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v181 proof',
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



def test_v181_prompt_dossier_exposes_effect_persistence_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['interventionEffectRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'propagating' in hidden or 'propagation' in hidden
    assert 'landing' in hidden or 'atterr' in hidden
    assert 'dissipat' in hidden
    assert 'active' in hidden



def test_v181_helper_layers_let_a_recent_question_land_before_repeating_it(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Que cherches-tu exactement ?', 'details': {'messageClass': 'gm_question'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'On suit précisément la piste du témoin.', 'details': {'messageClass': 'declared_intent'}},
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
    )

    assert effect['effectInferenceMode'] == 'simple'
    assert effect['effectState'] == 'landing'
    assert effect['tableRelay'] == 'relayed'
    assert effect['letQuestionLand'] is True
    assert effect['effectDirective'] == 'let_the_question_land'

    assert policy['primaryAction'] == 'stay_silent'
    assert policy['recentEffectStillRunning'] is True
    assert policy['effectDirective'] == 'let_the_question_land'

    assert contract['effectState'] == 'landing'
    assert contract['effectDirective'] == 'let_the_question_land'
    assert contract['recentEffectStillRunning'] is True
    assert 'interrupt_a_question_that_is_still_landing' in contract['forbid']



def test_v181_helper_layers_reset_recent_pressure_on_real_scene_break(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Le garde accélère et vous pousse à agir.', 'details': {'messageClass': 'gm_output'}},
        ],
        'worldMemory': {'currentSceneNo': 4},
        'gmPrepRuntime': {
            'sceneNo': 3,
            'sceneType': 'conflict',
            'scenePosture': {'postureId': 'pressure'},
            'interventionPolicy': {'primaryAction': 'inject_pressure'},
            'scenarioStructureProfile': {'dominantStructure': 'pressure'},
        },
        'gmRegieMemory': {
            'sceneType': 'conflict',
            'scenePosture': {'postureId': 'pressure'},
            'interventionPolicy': {'primaryAction': 'inject_pressure'},
            'scenarioStructureProfile': {'dominantStructure': 'pressure'},
        },
    }
    scene_posture = {
        'postureId': 'pressure',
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

    assert transition['transitionKind'] == 'scene_break'
    assert continuity['continuityState'] == 'reinitialized'
    assert effect['effectState'] == 'reset_by_scene_break'
    assert effect['tableRelay'] == 'reset'
    assert effect['effectDirective'] == 'effect_reset_on_scene_break'



def test_v181_runtime_surfaces_expose_effect_persistence_and_decay_layers(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _action(client, session_id, actor_id, "On pose une question serrée puis on laisse la table réagir un instant.")
    state = _action(client, session_id, actor_id, "On répond sans relancer tout de suite ; on laisse la scène encaisser la question déjà posée.")

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']
    effect = prep['interventionEffectState']

    assert prep['interventionEffectPass'] == 'v181'
    assert effect['effectState'] in EFFECT_STATES
    assert effect['effectDirective'] in EFFECT_DIRECTIVES
    assert effect['tableRelay'] in TABLE_RELAYS
    assert prep['interventionPolicy']['effectState'] in EFFECT_STATES
    assert prep['interventionPolicy']['effectDirective'] in EFFECT_DIRECTIVES
    assert prep['mjOutputContract']['effectState'] in EFFECT_STATES
    assert prep['mjOutputContract']['effectDirective'] in EFFECT_DIRECTIVES

    assert prep['pipeline']['compact']['interventionEffectState']['effectState'] in EFFECT_STATES
    assert prep['pipeline']['tableOutput']['interventionEffectState']['effectState'] in EFFECT_STATES
    assert prep['pipeline']['tableOutput']['contract']['effectDirective'] in EFFECT_DIRECTIVES

    assert regie['interventionEffectPass'] == 'v181'
    assert regie['interventionEffectSummary']



def test_v181_gm_regie_digest_exposes_intervention_effect_line(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _action(client, session_id, actor_id, "On laisse clairement la question précédente atterrir avant de pousser autre chose.")

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['interventionEffect']
