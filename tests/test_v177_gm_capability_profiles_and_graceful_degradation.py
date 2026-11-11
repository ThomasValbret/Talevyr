from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v177') -> TestClient:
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
    seed: int = 177,
    ruleset_id: str = 'd20_light',
    runtime_capability_hint: str = '',
    table_autonomy_hint: str = '',
    table_style_mode: str = 'heroic_adventure',
) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v177 proof',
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


def test_v177_prompt_dossier_exposes_capability_autonomy_and_degradation_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']
    assert kit['capabilityCalibrationRules']
    assert kit['tableAutonomyRules']
    assert kit['compatiblePatternRules']
    assert kit['gracefulDegradationRules']
    cards = [
        row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or [])
        if isinstance(row, dict) and str(row.get('when') or '') == 'hold_space'
    ]
    assert cards
    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'capacit' in hidden or 'capability' in hidden
    assert 'autonom' in hidden
    assert 'compiled pattern' in hidden or 'patron' in hidden
    assert 'degradation' in hidden or 'dégradation' in hidden


def test_v177_helper_profiles_and_policies_are_bounded(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'provider': {'provider': 'ollama', 'model': 'mistral-8b'},
        'config': {'tableAutonomyHint': 'high', 'tableStyleMode': 'heroic_adventure'},
        'history': [
            {'type': 'player', 'text': 'On en discute encore.', 'details': {'messageClass': 'table_talk'}},
            {'type': 'player', 'text': 'Je réponds à mon allié.', 'details': {'messageClass': 'roleplay_utterance'}},
            {'type': 'gm', 'text': 'La pluie frappe les vitres.', 'source': 'physical_world_exposition'},
        ],
    }
    capability = engine._build_runtime_capability_profile(state=state, scene_type='social_pressure', table_load_band='light')
    assert capability['tier'] in {'low', 'medium', 'high'}
    assert capability['regieMode'] in {'minimal', 'sober', 'structured', 'rich'}
    assert capability['memoryUse'] == 'reuse_provider_and_config_before_new_expectations'

    autonomy = engine._build_table_autonomy_profile(state=state, scene_type='social_pressure', scene_mode='freeform')
    assert autonomy['autonomyBand'] in {'low', 'medium', 'high'}
    assert autonomy['sceneAliveStatus'] in {'autonomous_roleplay', 'deliberation', 'needs_external_push', 'mixed_motion'}
    assert autonomy['memoryUse'] == 'reuse_recent_history_and_table_style_before_forcing_intervention'

    patterns = engine._build_compiled_pattern_policy(scene_type='social_pressure', capability_profile=capability, table_autonomy_profile=autonomy)
    assert patterns['gameIntegrityPolicy'] == 'same_game_rules_degraded_only_at_regie_layer'
    assert patterns['preferredPatternId']
    assert patterns['memoryUse'] == 'capability_plus_scenario_shape_compatible_compiled_patterns'

    degradation = engine._build_graceful_degradation_policy(
        scene_type='social_pressure',
        capability_profile=capability,
        table_autonomy_profile=autonomy,
        table_load_band='light',
        compiled_pattern_policy=patterns,
    )
    assert degradation['degradationMode'] in {'minimal', 'sober', 'structured', 'rich'}
    assert degradation['nonInterventionPolicy']['decision'] in {'hold', 'watch', 'nudge', 'intervene'}
    assert degradation['gameIntegrityNote'] == 'degrade orchestration, not the core game'



def test_v177_runtime_surfaces_keep_capability_and_table_profiles_visible(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    state = _action(client, session_id, actor_id, 'On continue à parler entre nous un instant avant de relancer la scène.')

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']
    assert prep['capabilityCalibrationPass'] == 'v177'
    assert prep['runtimeCapabilityProfile']['tier'] in {'low', 'medium', 'high'}
    assert prep['tableAutonomyProfile']['autonomyBand'] in {'low', 'medium', 'high'}
    assert prep['compiledPatternPolicy']['preferredPatternId']
    assert prep['gracefulDegradationPolicy']['nonInterventionPolicy']['decision'] in {'hold', 'watch', 'nudge', 'intervene'}
    assert prep['pipeline']['collect']['runtimeCapabilityProfile']['regieMode'] in {'minimal', 'sober', 'structured', 'rich'}
    assert prep['pipeline']['compact']['compiledPatternPolicy']['preferredPatternId']
    assert prep['pipeline']['tableOutput']['degradationPolicy']['gameIntegrityNote'] == 'degrade orchestration, not the core game'

    assert regie['capabilityCalibrationPass'] == 'v177'
    assert regie['runtimeCapabilityProfile']['regieMode'] in {'minimal', 'sober', 'structured', 'rich'}
    assert regie['tableAutonomyProfile']['sceneAliveStatus'] in {'autonomous_roleplay', 'deliberation', 'needs_external_push', 'mixed_motion'}
    assert regie['compiledPatternPolicy']['preferredPatternId']
    assert regie['gracefulDegradationPolicy']['nonInterventionPolicy']['decision'] in {'hold', 'watch', 'nudge', 'intervene'}



def test_v177_gm_regie_digest_exposes_capability_autonomy_patterns_and_hold_space(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='high', ruleset_id='rapid_d6')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _action(client, session_id, actor_id, 'On laisse encore un peu d\'air à la discussion avant de choisir.')

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['capability']
    assert regie['npcRegieDigest']['tableAutonomy']
    assert regie['npcRegieDigest']['compiledPatterns']
    assert regie['npcRegieDigest']['degradation']
    assert regie['rulesHoldSpaceCue']
