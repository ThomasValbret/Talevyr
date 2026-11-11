from __future__ import annotations

from branch_demo.launch_game_generation import (
    normalize_launch_intent, recommended_ruleset_id,
    generate_world_from_minimal_intent, generate_scenario_from_minimal_intent,
    generation_preview,
)
from branch_demo.rule_systems import rule_system_contract


def test_minimal_intent_generates_rich_investigation_horror_world_and_scenario():
    intent = normalize_launch_intent({
        'gameTypes': ['investigation', 'horror'],
        'settingGenre': 'realistic',
        'era': 'industrial',
        'scenarioMode': 'generate',
        'generationCostPolicy': {'profile': 'economy'},
        'humanPlayers': 1,
        'aiPlayers': 2,
    })
    ruleset_id = recommended_ruleset_id(intent)
    assert ruleset_id == 'graphwrite_investigation'
    world = generate_world_from_minimal_intent(intent, seed=292, language='fr')
    scenario = generate_scenario_from_minimal_intent(intent, world=world, ruleset_id=ruleset_id, seed=292, language='fr')
    preview = generation_preview(intent, world, scenario, ruleset_id)
    assert preview['completeMinimum'] is True
    assert preview['world']['regions'] >= 3
    assert preview['world']['factions'] >= 3
    assert preview['scenario']['fronts'] >= 2
    assert preview['scenario']['routes'] >= 2
    assert preview['scenario']['leads'] >= 3
    foundry = scenario.game['campaignFoundry']
    assert foundry['hiddenTruth']
    assert foundry['entryFrames']
    assert foundry['generationMaturity'] == 'prepared'
    assert foundry['ruleDoctrineBinding']['rulesetId'] == 'graphwrite_investigation'
    assert 'lead_web' in foundry['ruleDoctrineBinding']['scenarioDoctrine']['requiredElements']


def test_minimal_intent_maps_genres_to_reference_rules_without_llm():
    cases = [
        ({'gameTypes': ['adventure'], 'settingGenre': 'fantasy'}, 'graphwrite_adventure'),
        ({'gameTypes': ['investigation'], 'settingGenre': 'realistic'}, 'graphwrite_investigation'),
        ({'gameTypes': ['adventure'], 'settingGenre': 'cyberpunk'}, 'graphwrite_edge'),
        ({'gameTypes': ['adventure'], 'settingGenre': 'hard_science'}, 'graphwrite_edge'),
    ]
    for payload, expected in cases:
        intent = normalize_launch_intent(payload)
        assert recommended_ruleset_id(intent) == expected
        assert rule_system_contract(expected, {})['referenceSystem'] is True


def test_generation_profile_changes_depth_not_minimum_completeness():
    counts = {}
    for profile in ('economy', 'balanced', 'rich'):
        intent = normalize_launch_intent({'gameTypes': ['adventure'], 'settingGenre': 'steampunk', 'generationCostPolicy': {'profile': profile}})
        world = generate_world_from_minimal_intent(intent, seed=100 + len(counts), language='fr')
        scenario = generate_scenario_from_minimal_intent(intent, world=world, ruleset_id='graphwrite_edge', seed=100 + len(counts), language='fr')
        preview = generation_preview(intent, world, scenario, 'graphwrite_edge')
        assert preview['completeMinimum'] is True
        counts[profile] = preview['scenario']['fronts'] + preview['scenario']['routes'] + preview['world']['regions']
    assert counts['economy'] <= counts['balanced'] <= counts['rich']


def test_new_world_genres_do_not_fall_back_to_fantasy_blueprint():
    for setting in ('realistic', 'cyberpunk', 'steampunk', 'hard_science', 'science_fiction'):
        intent = normalize_launch_intent({'settingGenre': setting, 'gameTypes': ['adventure']})
        world = generate_world_from_minimal_intent(intent, seed=500, language='fr')
        frame = world.game.get('frame') or {}
        assert frame.get('genre') == setting
        assert setting in set(world.game.get('sceneTags') or []) or setting.replace('_', ' ') in str(world.game.get('summary') or '').lower()

def test_create_session_from_minimal_game_choices_uses_generated_world_rules_and_scenario(tmp_path, monkeypatch):
    import os
    from pathlib import Path
    db = tmp_path / 'v292.db'
    os.environ['DB_PATH'] = str(db)
    import db.database as database
    database.init_db()
    import branch_demo.engine as engine
    result = engine.create_game_session({
        'campaignName': 'v292 minimal',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'gmMode': 'ai_gm',
        'stagedLaunch': False,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'},
        'scenarioMode': 'generate',
        'gameTypes': ['investigation', 'horror'],
        'settingGenre': 'realistic',
        'era': 'industrial',
        'language': 'fr',
        'seed': 292,
    })
    state = result['state']
    assert state['content']['ruleset']['id'] == 'graphwrite_investigation'
    assert state['automaticGameGeneration']['completeMinimum'] is True
    assert state['config']['launchIntent']['gameTypes'] == ['investigation', 'horror']
    assert len(state['preparedScenario']['fronts']) >= 2
    assert len(state['preparedScenario']['leadWeb']) >= 3
    assert state['preparedScenario']['hiddenTruth']
    assert state['preparedScenario']['entryFrames']
    assert state['preparedScenario']['partyIntegration']['partySize'] == 2
    assert len(state['preparedScenario']['partyIntegration']['spotlightOrder']) == 2


def test_provider_scenario_plan_merges_into_live_prepared_scenario_and_summary():
    import branch_demo.engine as engine
    prepared = {
        'fronts': [{'name': 'Local front', 'pressure': 'clock'}],
        'narrativeBeats': [{'name': 'Opening pressure', 'purpose': 'start'}],
        'scenarioGenerationPlan': {'summary': 'base'},
    }
    plan = engine._normalize_provider_scenario_plan({
        'summary': 'Provider deepens the prepared scenario.',
        'openingPressure': 'The witness vanishes tonight.',
        'fronts': [{'name': 'Institutional cleanup', 'pressure': 'records disappear'}],
        'beats': [{'name': 'Witness clock', 'purpose': 'force a costly choice'}],
        'npcHooks': ['A clerk knows too much'],
        'memorySeeds': ['The archive was altered before the party arrived'],
    })
    merged = engine._merge_provider_scenario_plan(prepared, plan)
    text = engine._summarize_generation_plan(merged['scenarioGenerationPlan'])
    assert 'Provider deepens' in text
    assert 'Institutional cleanup' in text
    assert any(row.get('source') == 'provider_enrichment' for row in merged['fronts'])
    assert any(row.get('source') == 'provider_enrichment' for row in merged['narrativeBeats'])

def test_launch_ui_separates_game_choices_from_provider_configuration_and_defaults_to_generation():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    html = (root / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    js = (root / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'Choix de jeu' in html
    assert 'IA & génération' in html
    assert 'name="gameType"' in html
    assert 'name="settingGenre"' in html
    assert 'name="scenarioMode"' in html and 'value="generate" selected' in html
    assert "scenarioMode: String(form.get('scenarioMode') || 'generate')" in js
    assert "prependAutoOption('ruleset-select'" in js
    assert "scenarioMode === 'library'" in js


def test_npc_preparation_waits_for_scenario_plan():
    import branch_demo.engine as engine
    spec = next(row for row in engine._ASYNC_PREPARATION_TASK_SPECS if row['id'] == 'npc_and_cast')
    assert spec['dependsOn'] == ['scenario_plan']
