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


def _fresh_client(tmp_path: Path, *, suffix: str = 'v179') -> TestClient:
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
    seed: int = 179,
    ruleset_id: str = 'investigator_d100',
    runtime_capability_hint: str = 'low',
    table_autonomy_hint: str = 'high',
    table_style_mode: str = 'intrigue_web',
) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v179 proof',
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



def test_v179_prompt_dossier_exposes_scene_posture_intervention_contract_and_breathe_cue(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']

    assert kit['scenePostureRules']
    assert kit['interventionPolicyRules']
    assert kit['mjOutputContractRules']
    assert kit['surInterventionRiskRules']

    cards = [
        row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or [])
        if isinstance(row, dict) and str(row.get('when') or '') == 'let_breathe'
    ]
    assert cards

    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'posture' in hidden
    assert 'intervention' in hidden
    assert 'contract' in hidden or 'contrat' in hidden
    assert 'sur-intervention' in hidden or 'over-intervention' in hidden or 'sur intervention' in hidden



def test_v179_helper_layers_turn_calibration_into_posture_policy_contract_and_risk(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    posture = engine._build_scene_posture(
        scene_type='social_pressure',
        tempo_band='measured',
        table_load_band='light',
        capability_profile={'regieMode': 'sober'},
        table_autonomy_profile={'sceneAliveStatus': 'autonomous_roleplay', 'nonInterventionPreference': 'high'},
        table_style_hierarchy={'styleDrift': {'severity': 'aligned'}},
        scenario_structure_profile={'dominantStructure': 'player_breath'},
        compiled_pattern_policy={'compiledFirst': False},
        non_recommended_thresholds={'status': 'recommended'},
        graceful_degradation_policy={'nonInterventionPolicy': {'decision': 'hold'}},
        table_info_status={'band': 'clear'},
        clarification_cost={'band': 'low'},
        front_density='focused',
    )
    policy = engine._build_intervention_policy(
        scene_posture=posture,
        scene_type='social_pressure',
        table_load_band='light',
        compiled_pattern_policy={'preferredPatternId': 'conversation_hold'},
        graceful_degradation_policy={'nonInterventionPolicy': {'resumeTrigger': 'next_playable_handle_blurs'}},
        non_recommended_thresholds={'status': 'recommended'},
        table_autonomy_profile={'sceneAliveStatus': 'autonomous_roleplay'},
        clarification_cost={'band': 'low'},
    )
    contract = engine._build_mj_output_contract(
        scene_posture=posture,
        intervention_policy=policy,
        scene_contract={'questionShape': 'named_handoff', 'mustPreserve': ['keep_public_goal_visible'], 'forbid': ['over_explain_hidden_regie']},
        output_calibration={'softness': 'soft'},
        table_load_band='light',
        scene_mode='freeform',
        scene_type='social_pressure',
        table_info_status={'band': 'clear'},
        clarification_cost={'band': 'low'},
    )
    risk = engine._build_sur_intervention_risk(
        scene_posture={'postureId': 'pressure'},
        intervention_policy={'injectPressure': True},
        table_autonomy_profile={'sceneAliveStatus': 'autonomous_roleplay'},
        table_style_hierarchy={'styleDrift': {'severity': 'aligned'}},
        scenario_structure_profile={'dominantStructure': 'player_breath'},
    )

    assert posture['postureId'] in POSTURES
    assert posture['postureId'] == 'release'
    assert posture['memoryUse'] == 'synthesize_existing_calibration_into_one_scene_regie_posture'

    assert policy['primaryAction'] == 'stay_silent'
    assert policy['staySilent'] is True
    assert policy['compactNow'] is True
    assert policy['memoryUse'] == 'convert_scene_posture_into_a_small_operational_regie_decision'

    assert contract['density'] == 'very_light'
    assert contract['nonInterventionRight'] is True
    assert contract['maxSentences'] == 1
    assert contract['questionShape'] == 'named_handoff'
    assert contract['memoryUse'] == 'derive_a_small_table_facing_contract_from_scene_posture'

    assert risk['level'] == 'high'
    assert risk['reasons']
    assert risk['memoryUse'] == 'warn_when_visible_regie_would_overrun_a_scene_that_is_still_alive'



def test_v179_runtime_surfaces_keep_posture_policy_contract_and_risk_visible(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    state = _action(
        client,
        session_id,
        actor_id,
        "On prend encore quelques secondes pour confronter les versions entre nous avant d'ajouter une nouvelle pression à la scène.",
    )

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']

    assert prep['scenePosturePass'] == 'v179'
    assert prep['scenePosture']['postureId'] in POSTURES
    assert prep['interventionPolicy']['primaryAction']
    assert prep['mjOutputContract']['density'] in {'very_light', 'light', 'medium'}
    assert prep['surInterventionRisk']['level'] in {'low', 'medium', 'high'}

    assert prep['pipeline']['compact']['scenePosture']['postureId'] in POSTURES
    assert prep['pipeline']['compact']['interventionPolicy']['primaryAction']
    assert prep['pipeline']['compact']['surInterventionRisk']['level'] in {'low', 'medium', 'high'}
    assert prep['pipeline']['tableOutput']['scenePosture']['postureId'] in POSTURES
    assert prep['pipeline']['tableOutput']['interventionPolicy']['primaryAction']
    assert prep['pipeline']['tableOutput']['mjOutputContract']['density'] in {'very_light', 'light', 'medium'}
    assert prep['pipeline']['tableOutput']['surInterventionRisk']['level'] in {'low', 'medium', 'high'}
    assert prep['pipeline']['tableOutput']['contract']['density'] in {'very_light', 'light', 'medium'}
    assert isinstance(prep['pipeline']['tableOutput']['contract']['maxSentences'], int)
    assert prep['pipeline']['tableOutput']['renderShape']

    assert regie['scenePosturePass'] == 'v179'
    assert regie['scenePosture']['postureId'] in POSTURES
    assert regie['scenePostureSummary']
    assert regie['interventionPolicy']['primaryAction']
    assert regie['interventionPolicySummary']
    assert regie['mjOutputContract']['density'] in {'very_light', 'light', 'medium'}
    assert regie['mjOutputContractSummary']
    assert regie['surInterventionRisk']['level'] in {'low', 'medium', 'high'}
    assert regie['surInterventionRiskSummary']



def test_v179_gm_regie_digest_exposes_posture_policy_contract_risk_and_let_breathe_cue(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _action(client, session_id, actor_id, "On laisse encore respirer la scène, puis on verra s'il faut resserrer.")

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['scenePosture']
    assert regie['npcRegieDigest']['interventionPolicy']
    assert regie['npcRegieDigest']['mjOutputContract']
    assert regie['npcRegieDigest']['surInterventionRisk']
    assert regie['rulesLetBreatheCue']
