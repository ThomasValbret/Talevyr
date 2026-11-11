from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v184') -> TestClient:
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
    seed: int = 184,
    ruleset_id: str = 'investigator_d100',
    runtime_capability_hint: str = 'low',
    table_autonomy_hint: str = 'high',
    table_style_mode: str = 'intrigue_web',
) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v184 proof',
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



def test_v184_prompt_dossier_and_manifest_expose_line_arbitration(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['interventionLineArbitrationRules']

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'primary line' in hidden or 'ligne primaire' in hidden
    assert 'background' in hidden or 'arrière-plan' in hidden
    assert 'dormant' in hidden or 'dormante' in hidden

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    assert 'gm_line_arbitration_primary_line_selection_and_dormant_line_guard' in manifest
    assert 'jdr_gm_line_arbitration_primary_line_selection_and_dormant_line_guard_guide.md' in manifest



def test_v184_helper_layers_keep_new_handoff_primary_and_old_clarification_in_background(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    previous_line = {
        'lineKey': 's9:clarification_line:clarify:light_reanchor',
        'lineKind': 'clarification_line',
        'lineLabel': 'line_needs_light_reanchor',
        'sceneNo': 9,
        'recentNudgeType': 'clarify',
        'supportShape': 'light_reanchor',
        'supportDirective': 'light_reanchor_only',
        'reentryReason': 'line_needs_light_reanchor',
        'uptakeState': 'misdirected',
        'closureState': 'reframe_window_open',
        'transitionKind': 'continue_same_scene',
        'status': 'primary_reentry',
    }
    state = {
        'history': [
            {'type': 'gm', 'speaker': 'MJ', 'text': 'Vous voyez le garde, la poterne et la pluie. Qui prend la parole ?', 'details': {'messageClass': 'gm_output'}},
            {'type': 'player', 'speaker': 'Alice', 'text': 'Je regarde encore la cour et je ne réponds pas tout de suite.', 'details': {'messageClass': 'roleplay_utterance'}},
        ],
        'worldMemory': {'currentSceneNo': 9},
        'gmPrepRuntime': {
            'sceneNo': 9,
            'sceneType': 'inquiry',
            'scenePosture': {'postureId': 'handoff_to_players'},
            'interventionPolicy': {'primaryAction': 'handoff_to_players'},
            'scenarioStructureProfile': {'dominantStructure': 'clarification'},
        },
        'gmRegieMemory': {
            'sceneType': 'inquiry',
            'scenePosture': {'postureId': 'handoff_to_players'},
            'interventionPolicy': {'primaryAction': 'handoff_to_players'},
            'scenarioStructureProfile': {'dominantStructure': 'clarification'},
            'interventionLineArbitration': {
                'primaryRecentLine': previous_line,
                'secondaryLines': [],
            },
        },
    }
    scene_posture = {
        'postureId': 'handoff_to_players',
        'recommendationStatus': 'recommended',
        'dominantStructure': 'clarification',
        'directivity': 'low',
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
        intervention_line_arbitration=arbitration,
    )

    assert arbitration['primaryRecentLine']['lineKind'] == 'handoff_line'
    assert arbitration['primaryRecentLine']['status'] in {'primary_hold', 'primary_reentry', 'primary_carried'}
    assert arbitration['supportPrimaryLineOnly'] is True
    assert arbitration['doNotReviveBackgroundLine'] is True
    assert arbitration['secondaryLineWouldBeExcessive'] is True
    assert arbitration['secondaryLines']
    assert arbitration['secondaryLines'][0]['lineKind'] == 'clarification_line'
    assert arbitration['secondaryLines'][0]['status'] in {'background', 'dormant'}

    assert policy['supportPrimaryLineOnly'] is True
    assert policy['doNotReviveBackgroundLine'] is True
    assert policy['secondaryLineWouldBeExcessive'] is True

    assert contract['supportPrimaryLineOnly'] is True
    assert contract['doNotReviveBackgroundLine'] is True
    assert 'support_one_primary_line_only' in contract['mustPreserve']
    assert 'leave_secondary_lines_in_the_background' in contract['mustPreserve']
    assert 'revive_a_background_or_dormant_line_without_need' in contract['forbid']
    assert 'split_the_reentry_between_competing_recent_lines' in contract['forbid']



def test_v184_helper_layers_refuse_reviving_dormant_line_when_no_line_merits_reentry(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'history': [],
        'worldMemory': {'currentSceneNo': 11},
        'gmPrepRuntime': {
            'sceneNo': 11,
            'sceneType': 'transition',
            'scenePosture': {'postureId': 'observe'},
            'interventionPolicy': {'primaryAction': 'stay_silent'},
            'scenarioStructureProfile': {'dominantStructure': 'player_breath'},
        },
        'gmRegieMemory': {
            'sceneType': 'transition',
            'scenePosture': {'postureId': 'clarify'},
            'interventionPolicy': {'primaryAction': 'clarify_lightly'},
            'interventionLineArbitration': {
                'primaryRecentLine': {
                    'lineKey': 's10:clarification_line:clarify:light_reanchor',
                    'lineKind': 'clarification_line',
                    'sceneNo': 10,
                    'status': 'background',
                    'lineLabel': 'old_question',
                },
                'secondaryLines': [],
            },
        },
    }
    arbitration = engine._build_intervention_line_arbitration(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_posture={'postureId': 'observe'},
        scene_transition_discipline={'transitionKind': 'scene_break'},
        scene_posture_continuity={'continuityState': 'reinitialized'},
        intervention_effect_state={'recentNudgeType': '', 'effectState': 'reset_by_scene_break'},
        intervention_uptake_state={'uptakeState': 'none', 'closureState': 'no_line'},
        intervention_support_shape={'reentryLegitimate': False, 'reentryReason': 'no_recent_line', 'supportShape': 'no_reentry', 'supportDirective': 'do_not_reenter'},
    )

    assert arbitration['arbitrationInferenceMode'] == 'simple'
    assert arbitration['noLineMeritsReentry'] is True
    assert arbitration['doNotReviveBackgroundLine'] is True
    assert arbitration['dormantLineGuard'] is True
    assert arbitration['secondaryLines']
    assert arbitration['secondaryLines'][0]['status'] == 'dormant'
