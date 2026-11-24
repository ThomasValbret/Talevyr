from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v178') -> TestClient:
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
    seed: int = 178,
    ruleset_id: str = 'investigator_d100',
    runtime_capability_hint: str = 'low',
    table_autonomy_hint: str = 'medium',
    table_style_mode: str = 'intrigue_web',
) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v178 proof',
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


def test_v178_prompt_dossier_exposes_style_hierarchy_scenario_structure_and_non_recommended_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']
    assert kit['styleHierarchyRules']
    assert kit['scenarioStructureRules']
    assert kit['nonRecommendedModeRules']
    cards = [
        row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or [])
        if isinstance(row, dict) and str(row.get('when') or '') == 'style_shift'
    ]
    assert cards
    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'style' in hidden or 'campagne' in hidden
    assert 'scenario' in hidden or 'scénar' in hidden
    assert 'non-recommended' in hidden or 'non recommandé' in hidden or 'non recommande' in hidden



def test_v178_helper_layers_link_style_structure_patterns_and_thresholds(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    state = {
        'provider': {'provider': 'ollama', 'model': 'mistral-7b'},
        'config': {
            'runtimeCapabilityHint': 'low',
            'tableAutonomyHint': 'medium',
            'tableStyleMode': 'intrigue_web',
        },
        'history': [
            {'type': 'player', 'text': 'On garde un ton prudent et on soupèse les alliances.', 'details': {'messageClass': 'table_talk'}},
            {'type': 'player', 'text': 'Je teste la cohérence du témoin avant de parler au notable.', 'details': {'messageClass': 'roleplay_utterance'}},
            {'type': 'gm', 'text': 'Plusieurs versions se contredisent dans la salle.', 'source': 'social_world_exposition'},
        ],
    }
    capability = engine._build_runtime_capability_profile(state=state, scene_type='social_pressure', table_load_band='compressed')
    autonomy = engine._build_table_autonomy_profile(state=state, scene_type='social_pressure', scene_mode='freeform')
    hierarchy = engine._build_table_style_hierarchy(state=state, scene_type='social_pressure', tempo_band='pressured', scene_mode='freeform', table_autonomy_profile=autonomy)
    structure = engine._build_scenario_structure_profile(
        state=state,
        scene_type='social_pressure',
        tempo_band='pressured',
        scene_mode='freeform',
        table_autonomy_profile=autonomy,
        table_style_hierarchy=hierarchy,
    )
    patterns = engine._build_compiled_pattern_policy(
        scene_type='social_pressure',
        capability_profile=capability,
        table_autonomy_profile=autonomy,
        scenario_structure_profile=structure,
        table_style_hierarchy=hierarchy,
    )
    thresholds = engine._build_non_recommended_mode_thresholds(
        scene_type='social_pressure',
        capability_profile=capability,
        table_autonomy_profile=autonomy,
        table_style_hierarchy=hierarchy,
        scenario_structure_profile=structure,
        front_density='dense',
        compiled_pattern_policy=patterns,
    )
    degradation = engine._build_graceful_degradation_policy(
        scene_type='social_pressure',
        capability_profile=capability,
        table_autonomy_profile=autonomy,
        table_load_band='compressed',
        compiled_pattern_policy=patterns,
        non_recommended_thresholds=thresholds,
    )

    assert hierarchy['campaignStyleMode'] == 'intrigue_web'
    assert hierarchy['sceneStyleProfile']['localBias']
    assert hierarchy['styleDrift']['severity'] in {'aligned', 'local_shift', 'strong_shift'}
    assert hierarchy['memoryUse'] == 'reuse_campaign_style_plus_recent_scene_motion_before_reframing'

    assert structure['dominantStructure'] in {'entry', 'pressure', 'clarification', 'light_inquiry', 'pivot', 'survival', 'conflict', 'player_breath'}
    assert structure['structureWhy']
    assert structure['memoryUse'] == 'link_compiled_support_to_actual_scenario_shape_not_only_scene_label'

    assert patterns['scenarioStructureId'] == structure['dominantStructure']
    assert patterns['campaignStyleMode'] == hierarchy['campaignStyleMode']
    assert patterns['scenarioLinkedPatterns']
    assert patterns['gameIntegrityPolicy'] == 'same_game_rules_degraded_only_at_regie_layer'

    assert thresholds['status'] in {'recommended', 'costly', 'non_recommended'}
    assert thresholds['memoryUse'] == 'budget_plus_style_plus_structure_honesty_thresholds'
    assert degradation['recommendationStatus'] == thresholds['status']
    assert degradation['gameIntegrityNote'] == 'degrade orchestration, not the core game'



def test_v178_runtime_surfaces_keep_style_hierarchy_scenario_structure_and_thresholds_visible(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='medium', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    state = _action(
        client,
        session_id,
        actor_id,
        "Avant d'agir, on compare les versions, on lit l'ambiance politique de la pièce et on garde une marge de repli.",
    )

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']

    assert prep['styleHierarchyPass'] == 'v178'
    assert prep['tableStyleHierarchy']['campaignStyleMode'] == 'intrigue_web'
    assert prep['tableStyleHierarchy']['sceneStyleProfile']['localBias']
    assert prep['scenarioStructureProfile']['dominantStructure']
    assert prep['compiledPatternPolicy']['scenarioStructureId'] == prep['scenarioStructureProfile']['dominantStructure']
    assert prep['nonRecommendedModeThresholds']['status'] in {'recommended', 'costly', 'non_recommended'}
    assert prep['gracefulDegradationPolicy']['recommendationStatus'] == prep['nonRecommendedModeThresholds']['status']

    assert prep['pipeline']['collect']['tableStyleHierarchy']['campaignStyleMode'] == 'intrigue_web'
    assert prep['pipeline']['collect']['scenarioStructureProfile']['dominantStructure']
    assert prep['pipeline']['compact']['scenarioStructureProfile']['dominantStructure']
    assert prep['pipeline']['compact']['nonRecommendedModeThresholds']['status'] in {'recommended', 'costly', 'non_recommended'}
    assert prep['pipeline']['tableOutput']['nonRecommendedModeThresholds']['status'] in {'recommended', 'costly', 'non_recommended'}

    assert regie['styleHierarchyPass'] == 'v178'
    assert regie['tableStyleHierarchy']['campaignStyleMode'] == 'intrigue_web'
    assert regie['tableStyleHierarchySummary']
    assert regie['scenarioStructureProfile']['dominantStructure']
    assert regie['scenarioStructureSummary']
    assert regie['nonRecommendedModeThresholds']['status'] in {'recommended', 'costly', 'non_recommended'}
    assert regie['nonRecommendedModeSummary']



def test_v178_gm_regie_digest_exposes_style_structure_recommendation_and_style_shift_cue(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, runtime_capability_hint='low', table_autonomy_hint='medium', table_style_mode='intrigue_web')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _action(client, session_id, actor_id, "On retient encore notre geste et on jauge la salle avant d'accuser qui que ce soit.")

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['styleHierarchy']
    assert regie['npcRegieDigest']['scenarioStructure']
    assert regie['npcRegieDigest']['recommendation']
    assert regie['rulesStyleShiftCue']
