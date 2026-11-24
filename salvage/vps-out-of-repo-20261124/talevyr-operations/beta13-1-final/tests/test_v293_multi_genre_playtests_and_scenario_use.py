from __future__ import annotations

from branch_demo.launch_game_generation import (
    generate_scenario_from_minimal_intent,
    generate_world_from_minimal_intent,
    normalize_launch_intent,
    recommended_ruleset_id,
)
from branch_demo.rule_systems import rule_system_contract
import branch_demo.engine as engine


def _generated(game_types, setting, *, seed=293):
    intent = normalize_launch_intent({
        'gameTypes': list(game_types),
        'settingGenre': setting,
        'scenarioMode': 'generate',
        'generationCostPolicy': {'profile': 'economy'},
        'humanPlayers': 1,
        'aiPlayers': 2,
        'language': 'fr',
    })
    rules = recommended_ruleset_id(intent)
    world = generate_world_from_minimal_intent(intent, seed=seed, language='fr')
    scenario = generate_scenario_from_minimal_intent(intent, world=world, ruleset_id=rules, seed=seed, language='fr')
    return intent, rules, world, scenario


def test_minimal_generation_is_genre_specific_not_generic_campaign_filler():
    _, inv_rules, _, investigation = _generated(['investigation', 'horror'], 'realistic', seed=2931)
    _, adv_rules, _, fantasy = _generated(['adventure'], 'fantasy', seed=2932)
    _, edge_rules, _, cyber = _generated(['adventure'], 'cyberpunk', seed=2933)

    assert inv_rules == 'graphwrite_investigation'
    assert adv_rules == 'graphwrite_adventure'
    assert edge_rules == 'graphwrite_edge'

    inv = investigation.game['campaignFoundry']
    adv = fantasy.game['campaignFoundry']
    edg = cyber.game['campaignFoundry']
    for foundry in (inv, adv, edg):
        assert foundry['genreSpecialization']['version'] == 'launch_genre_specialization_v1'
        assert len(foundry['fronts']) >= 3
        assert len(foundry['leadWeb']) >= 4
        assert len(foundry['contingencyRoutes']) >= 3
        assert foundry['hiddenTruth']

    inv_text = str(investigation.raw).lower()
    edge_text = str(cyber.raw).lower()
    adv_text = str(fantasy.raw).lower()
    assert any(token in inv_text for token in ('témoin', 'temoin', 'archive', 'preuve', 'dossier'))
    assert any(token in edge_text for token in ('réseau', 'reseau', 'trace', 'biométr', 'biometr', 'broker'))
    assert any(token in adv_text for token in ('route', 'site', 'convoi', 'pacte', 'gardien'))
    # Regression for the first v292 playtest contamination.
    assert 'proof or plunder' not in edge_text
    assert 'ritual deadline' not in edge_text


def test_edge_structured_light_uses_same_structured_ai_action_contract_as_adventure():
    contract = rule_system_contract('graphwrite_edge', {})
    assert contract['mode'] == 'structured_light'
    assert contract['actionCatalog'] is True
    state = {
        'content': {'ruleset': {'id': 'graphwrite_edge'}},
        'ruleSystem': contract,
        'actors': {
            'humans': [{'id': 'human_1', 'name': 'Soren'}],
            'aiPlayers': [{'id': 'ai_1', 'name': 'Nyx', 'role': 'scout'}],
            'npcs': [],
        },
        'scene': {'round': 1},
        'turnLoop': {'actors': {'ai_1': {'currentLegalActionIds': ['observe', 'study', 'sneak', 'assist']}}},
    }
    actor = state['actors']['aiPlayers'][0]
    frame = engine._structured_ai_turn_prompt_frame(state, actor)
    assert 'ACTION:' in frame and 'TARGET:' in frame and 'TEXT:' in frame
    parsed = engine._parse_structured_ai_turn_choice(
        state, actor,
        'ACTION: study\nTARGET:\nTEXT: Nyx analyse les journaux du relais.',
    )
    assert parsed['actionId'] == 'study'
    assert parsed['source'] == 'provider_structured_choice'


def test_french_action_inference_recognizes_investigation_and_social_play():
    assert engine._infer_action_kind('Mira fouille les archives et examine les registres.') == 'search'
    assert engine._infer_action_kind('Mira interroge le témoin et négocie son accès au dossier.') == 'parley'
    assert engine._infer_action_kind('Bram résiste et tient bon malgré la pression.') == 'resist'


def _reservoir_state(scenario, *, turn=0):
    foundry = scenario.game['campaignFoundry']
    return {
        'preparedScenario': {
            'fronts': foundry['fronts'],
            'leadWeb': foundry['leadWeb'],
            'hiddenTruth': foundry['hiddenTruth'],
            'genreSpecialization': foundry['genreSpecialization'],
        },
        'automaticGameGeneration': {'completeMinimum': True},
        'turn': turn,
    }


def test_live_gm_reservoir_contains_truth_handles_and_strict_anti_railroad_instruction():
    _, _, _, scenario = _generated(['investigation', 'horror'], 'realistic', seed=2934)
    state = _reservoir_state(scenario)
    frame = engine._compact_live_scenario_reservoir(state, 'Je fouille les archives pour trouver une trace.')
    assert 'Hidden scenario reservoir' in frame
    assert 'truth=' in frame
    assert 'handles=' in frame
    assert 'not a script' in frame
    assert 'Use at most one prepared handle/front' in frame
    assert 'Do not reveal hidden truth' in frame
    assert 'Do not force beat order or steer back to prep' in frame
    assert 'let the branch stand' in frame


def test_live_gm_reservoir_is_contextual_and_rotates_instead_of_pushing_one_fixed_lead():
    _, _, _, scenario = _generated(['investigation', 'horror'], 'realistic', seed=2935)
    state = _reservoir_state(scenario, turn=0)
    social = engine._compact_live_scenario_reservoir(state, 'Je questionne le témoin et lui parle calmement.')
    search = engine._compact_live_scenario_reservoir(state, 'Je fouille les archives et analyse les traces.')
    state['turn'] = 1
    rotated = engine._compact_live_scenario_reservoir(state, 'Je regarde autour de moi.')
    state['turn'] = 2
    rotated_2 = engine._compact_live_scenario_reservoir(state, 'Je regarde autour de moi.')
    assert social != search
    assert rotated != rotated_2


def test_generated_scenario_truth_is_backstage_not_inserted_into_structured_actor_prompt():
    _, _, _, scenario = _generated(['adventure'], 'cyberpunk', seed=2936)
    foundry = scenario.game['campaignFoundry']
    contract = rule_system_contract('graphwrite_edge', {})
    state = {
        'content': {'ruleset': {'id': 'graphwrite_edge'}},
        'ruleSystem': contract,
        'actors': {
            'humans': [{'id': 'human_1', 'name': 'Soren'}],
            'aiPlayers': [{'id': 'ai_1', 'name': 'Nyx', 'role': 'scout'}],
            'npcs': [],
        },
        'scene': {'round': 1},
        'turnLoop': {'actors': {'ai_1': {'currentLegalActionIds': ['observe', 'study', 'sneak']}}},
        'preparedScenario': {
            'hiddenTruth': foundry['hiddenTruth'],
            'fronts': foundry['fronts'],
            'leadWeb': foundry['leadWeb'],
            'genreSpecialization': foundry['genreSpecialization'],
        },
        'automaticGameGeneration': {'completeMinimum': True},
    }
    actor_prompt = engine._structured_ai_turn_prompt_frame(state, state['actors']['aiPlayers'][0])
    gm_frame = engine._compact_live_scenario_reservoir(state, 'Je m’infiltre dans le relais.')
    assert foundry['hiddenTruth'] not in actor_prompt
    assert foundry['hiddenTruth'] in gm_frame


def test_multi_genre_playtest_probe_is_declared_structural_not_real_model_quality():
    from pathlib import Path
    probe = (Path(__file__).resolve().parents[1] / 'qa' / 'jdr_multi_genre_ten_turn_playtest_probe.py').read_text(encoding='utf-8')
    assert 'synthetic_structural_multi_genre_ten_turn_playtest' in probe
    assert 'realModelQualityClaim' in probe
    assert "'investigation_horror_realistic'" in probe
    assert "'fantasy_adventure'" in probe
    assert "'cyberpunk'" in probe
