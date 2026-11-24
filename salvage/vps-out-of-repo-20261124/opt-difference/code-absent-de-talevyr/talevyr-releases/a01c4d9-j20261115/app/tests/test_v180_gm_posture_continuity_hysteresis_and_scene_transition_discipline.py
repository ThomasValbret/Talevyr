from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

POSTURES = {'hold', 'observe', 'compress', 'clarify', 'pressure', 'escalate', 'release', 'handoff_to_players'}
TRANSITIONS = {'continue_same_scene', 'soft_shift', 'structural_pivot', 'scene_break', 'handoff_continuation'}
CONTINUITIES = {'maintained', 'softening', 'hardening', 'released', 'replaced', 'reinitialized'}
REPEAT_GUARDS = {'allow', 'avoid_repeat_clarify', 'avoid_repeat_pressure', 'avoid_repeat_compaction', 'preserve_handoff'}
STABILITY_DIRECTIVES = {
    'continue_soberly',
    'accompany_scene_break',
    'accompany_pivot',
    'do_not_reclarify_yet',
    'do_not_stack_pressure_yet',
    'do_not_recompact_yet',
    'preserve_handoff',
    'tighten_without_zigzag',
}


def _fresh_client(tmp_path: Path, *, suffix: str = 'v180') -> TestClient:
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
    seed: int = 180,
    ruleset_id: str = 'investigator_d100',
    runtime_capability_hint: str = 'low',
    table_autonomy_hint: str = 'high',
    table_style_mode: str = 'intrigue_web',
) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v180 proof',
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



def test_v180_prompt_dossier_exposes_transition_continuity_and_hysteresis_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['sceneTransitionDisciplineRules']
    assert kit['postureContinuityRules']
    assert kit['interventionHysteresisRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'transition' in hidden
    assert 'continuit' in hidden or 'continuity' in hidden
    assert 'hysteresis' in hidden or 'inertie' in hidden
    assert 'jitter' in hidden



def test_v180_helper_layers_keep_same_scene_from_repeating_the_same_clarification(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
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
    )
    jitter = engine._build_posture_jitter_risk(
        scene_posture_continuity=continuity,
        scene_transition_discipline=transition,
    )

    assert transition['transitionKind'] == 'continue_same_scene'
    assert continuity['continuityState'] == 'maintained'
    assert continuity['recentInterventionStillActive'] is True
    assert continuity['repeatGuard'] == 'avoid_repeat_clarify'

    assert policy['primaryAction'] == 'stay_silent'
    assert policy['repeatGuard'] == 'avoid_repeat_clarify'
    assert policy['recentInterventionStillActive'] is True

    assert contract['stabilityDirective'] == 'do_not_reclarify_yet'
    assert contract['nonInterventionRight'] is True
    assert contract['maxSentences'] == 1
    assert 'repeat_the_same_clarification_immediately' in contract['forbid']

    assert jitter['level'] == 'medium'
    assert jitter['memoryUse'] == 'warn_when_posture_changes_risk_becoming_nervous_or_redundant'



def test_v180_helper_layers_allow_partial_reset_on_real_scene_break(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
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
    policy = engine._build_intervention_policy(
        scene_posture=scene_posture,
        scene_type='conflict',
        table_load_band='light',
        compiled_pattern_policy={'preferredPatternId': 'objective_pressure_lane'},
        graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}},
        non_recommended_thresholds={'status': 'recommended'},
        table_autonomy_profile={'sceneAliveStatus': 'mixed_motion'},
        clarification_cost={'band': 'low'},
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
    )
    contract = engine._build_mj_output_contract(
        scene_posture=scene_posture,
        intervention_policy=policy,
        scene_contract={'questionShape': 'crisp_pressure', 'mustPreserve': ['keep_pressure_visible'], 'forbid': ['stall']},
        output_calibration={'softness': 'firm'},
        table_load_band='light',
        scene_mode='freeform',
        scene_type='conflict',
        table_info_status={'band': 'clear'},
        clarification_cost={'band': 'low'},
        scene_transition_discipline=transition,
        scene_posture_continuity=continuity,
    )

    assert transition['transitionKind'] == 'scene_break'
    assert continuity['continuityState'] == 'reinitialized'
    assert continuity['repeatGuard'] == 'allow'
    assert policy['primaryAction'] == 'inject_pressure'
    assert contract['stabilityDirective'] == 'accompany_scene_break'
    assert 'reseed_from_new_scene_break' in contract['mustPreserve']



def test_v180_runtime_surfaces_expose_transition_continuity_and_jitter_layers(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _action(client, session_id, actor_id, "On pose une première question précise puis on regarde encore une seconde si la scène répond d'elle-même.")
    state = _action(client, session_id, actor_id, "On n'en rajoute pas tout de suite ; on laisse la précédente relance faire son effet un instant.")

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']

    assert prep['postureContinuityPass'] == 'v180'
    assert prep['scenePosture']['postureId'] in POSTURES
    assert prep['sceneTransitionDiscipline']['transitionKind'] in TRANSITIONS
    assert prep['scenePostureContinuity']['continuityState'] in CONTINUITIES
    assert prep['scenePostureContinuity']['repeatGuard'] in REPEAT_GUARDS
    assert prep['postureJitterRisk']['level'] in {'low', 'medium', 'high'}
    assert prep['interventionPolicy']['repeatGuard'] in REPEAT_GUARDS
    assert prep['mjOutputContract']['stabilityDirective'] in STABILITY_DIRECTIVES

    assert prep['pipeline']['compact']['sceneTransitionDiscipline']['transitionKind'] in TRANSITIONS
    assert prep['pipeline']['compact']['scenePostureContinuity']['continuityState'] in CONTINUITIES
    assert prep['pipeline']['compact']['postureJitterRisk']['level'] in {'low', 'medium', 'high'}
    assert prep['pipeline']['tableOutput']['sceneTransitionDiscipline']['transitionKind'] in TRANSITIONS
    assert prep['pipeline']['tableOutput']['scenePostureContinuity']['continuityState'] in CONTINUITIES
    assert prep['pipeline']['tableOutput']['postureJitterRisk']['level'] in {'low', 'medium', 'high'}
    assert prep['pipeline']['tableOutput']['contract']['stabilityDirective'] in STABILITY_DIRECTIVES

    assert regie['postureContinuityPass'] == 'v180'
    assert regie['sceneTransitionSummary']
    assert regie['scenePostureContinuitySummary']
    assert regie['postureJitterRiskSummary']



def test_v180_gm_regie_digest_exposes_transition_continuity_and_jitter(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _action(client, session_id, actor_id, "On garde la scène sur sa ligne actuelle sans répéter immédiatement la même poussée.")

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['sceneTransition']
    assert regie['npcRegieDigest']['postureContinuity']
    assert regie['npcRegieDigest']['postureJitterRisk']
