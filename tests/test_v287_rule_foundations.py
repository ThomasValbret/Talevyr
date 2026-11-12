from __future__ import annotations

import os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v287.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

import branch_demo.engine as engine
from branch_demo.content import get_pack, list_catalog
from branch_demo.characters import generate_characters
from branch_demo.rule_systems import (
    actor_action_modifier,
    build_check_proposal,
    resolve_reference_roll,
    rule_system_contract,
)
from branch_demo.runtime_kernel import compile_actor_runtime_state
from db.database import init_db


def _session(ruleset_id: str):
    TEST_DB.unlink(missing_ok=True)
    init_db()
    return engine.create_game_session({
        'campaignName': f'v287 {ruleset_id}',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'},
        'rulesetId': ruleset_id,
        'worldId': 'sunfall_realms_high_fantasy',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'watchtower_relic',
        'seed': 287,
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })


def test_v287_catalog_exposes_two_first_party_rule_reference_systems():
    rows = {row['id']: row for row in list_catalog()['rulesets']}
    assert rows['graphwrite_adventure']['playRegime'] == 'structured'
    assert rows['graphwrite_freeform']['playRegime'] == 'freeform'
    assert rows['graphwrite_adventure']['ruleContractId'] == 'graphwrite_adventure'
    assert rows['graphwrite_freeform']['ruleContractId'] == 'graphwrite_freeform'


def test_v287_rule_contract_separates_structured_catalog_from_freeform_primary_intent():
    structured = rule_system_contract('graphwrite_adventure')
    free = rule_system_contract('graphwrite_freeform')
    assert structured['actionCatalog'] is True and structured['freeformIntent'] == 'fallback'
    assert structured['initiative'] == 'structured'
    assert free['actionCatalog'] is False and free['freeformIntent'] == 'primary'
    assert free['initiative'] == 'optional'
    assert structured['gmAuthority']['mayWaiveRoll'] is True
    assert free['gmAuthority']['defaultRulingAuthority'] == 'table_fiat'


def test_v287_graphwrite_adventure_uses_sheet_skill_as_rule_modifier():
    world = get_pack('worlds', 'sunfall_realms_high_fantasy')
    rules = get_pack('rulesets', 'graphwrite_adventure')
    actor = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=287)[0]
    grounded = actor_action_modifier(actor, 'graphwrite_adventure', 'attack')
    assert grounded['sheetGrounded'] is True
    assert grounded['source'].startswith('skill:')
    proposal = build_check_proposal('graphwrite_adventure', action_id='attack', actor_modifier=grounded['modifier'])
    assert proposal['formula'].startswith('1d20') and proposal['difficulty'] == '12'
    assert proposal['targetPolicy'] == 'other_actor'
    assert proposal['truth'] == 'rules_proposal_not_canon_until_gm_ruling_and_resolution'


def test_v287_graphwrite_adventure_runtime_exposes_structured_action_catalog():
    world = get_pack('worlds', 'sunfall_realms_high_fantasy')
    rules = get_pack('rulesets', 'graphwrite_adventure')
    actor = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=288)[0]
    runtime = compile_actor_runtime_state(actor=actor, ruleset_pack=rules, scene={'round': 1})
    actions = set(runtime['availableActions'])
    assert {'attack', 'defend', 'search', 'sneak', 'parley', 'resist', 'freeform'} <= actions


def test_v287_graphwrite_freeform_does_not_turn_sheet_into_mandatory_action_menu():
    world = get_pack('worlds', 'sunfall_realms_high_fantasy')
    rules = get_pack('rulesets', 'graphwrite_freeform')
    actor = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=289)[0]
    runtime = compile_actor_runtime_state(actor=actor, ruleset_pack=rules, scene={'round': 1})
    assert runtime['availableActions'] == ['freeform', 'resist']
    assert runtime['ruleSystemContract']['mode'] == 'freeform'


def test_v287_reference_resolvers_have_distinct_mechanical_semantics():
    adventure_roll = {'formula': '1d20+2', 'rolls': [10], 'modifier': 2, 'total': 12, 'natural': 10}
    a = resolve_reference_roll('graphwrite_adventure', action_id='attack', roll=adventure_roll)
    assert a['outcome'] == 'success' and a['progressDelta'] == 1
    free_roll = {'formula': '2d6+1', 'rolls': [3, 3], 'modifier': 1, 'total': 7, 'natural': None}
    f = resolve_reference_roll('graphwrite_freeform', action_id='freeform', roll=free_roll)
    assert f['outcome'] == 'mixed success' and f['threatDelta'] == 1


def test_v287_session_persists_rule_system_contract_and_regime():
    structured = _session('graphwrite_adventure')['state']
    assert structured['ruleSystem']['id'] == 'graphwrite_adventure'
    assert structured['meta']['playRegime'] == 'structured'
    assert structured['config']['ruleSystem']['actionCatalog'] is True
    free = _session('graphwrite_freeform')['state']
    assert free['ruleSystem']['mode'] == 'freeform'
    assert free['meta']['playRegime'] == 'freeform'


def test_v287_engine_resolves_reference_systems_without_replacing_gm_authority():
    state = _session('graphwrite_adventure')['state']
    actor = state['actors']['humans'][0]
    resolution = engine._resolve_turn(
        state,
        actor=actor,
        text='attack',
        requested_roll=None,
        resolved_roll={'formula': '1d20+2', 'rolls': [8], 'modifier': 2, 'total': 10, 'natural': 8, 'dc': 12},
        action_kind_hint='attack',
    )
    assert resolution.outcome == 'mixed success'
    assert resolution.details['ruleSystemId'] == 'graphwrite_adventure'
    assert state['config']['narrativeAdjudicationPolicy']['gmRulingAuthority'] in {'adaptive', 'table_fiat', 'advisory_only'}


def test_v287_rules_prompt_states_runtime_support_not_backend_supremacy():
    state = _session('graphwrite_adventure')['state']
    prompt = str(((state.get('promptDossier') or {}).get('roles') or {}).get('rules_arbiter') or '') + str(state.get('promptDossier') or '')
    assert 'GM remains the narrative adjudicator' in str(state.get('promptDossier'))
    assert 'Keep backend authority on dice' not in str(state.get('promptDossier'))


def test_v287_structured_action_costs_and_check_hints_come_from_active_rule_contract():
    state = _session('graphwrite_adventure')['state']
    actor_id = state['scene']['turnOrder'][0]['actorId']
    turn_actor = state['runtimeTurnState']['actors'][actor_id]
    catalog = {row['actionId']: row for row in turn_actor['actionCatalog']}
    assert catalog['attack']['costs'] == {'actions': 1}
    assert catalog['move']['costs'] == {'movement': 1}
    assert catalog['resist']['costs'] == {'reactions': 1}
    assert catalog['attack']['checkHint']['formula'].startswith('1d20')
    assert catalog['attack']['checkHint']['modifierSource']
    assert catalog['attack']['checkHint']['difficulty'] == '12'


def test_v287_compatibility_families_understand_new_rule_system_names():
    from branch_demo.compatibility import _rules_family
    assert _rules_family(get_pack('rulesets', 'graphwrite_adventure')) == 'd20'
    assert _rules_family(get_pack('rulesets', 'graphwrite_freeform')) == '2d6'


def test_v287_gm_prompt_sees_sheet_and_locks_the_completed_rule_check():
    state = _session('graphwrite_adventure')['state']
    actor = state['actors']['humans'][0]
    roll = engine._auto_roll_for_action('graphwrite_adventure', 'attack', __import__('random').Random(7), actor=actor)
    resolution = engine._resolve_turn(state, actor=actor, text='I attack the guard from higher ground', requested_roll=None, resolved_roll=roll, action_kind_hint='attack')
    prompt = engine._llm_user_prompt(state, actor=actor, actor_name=actor['name'], action_text='I attack the guard from higher ground', resolution=resolution, memory_context={})
    prompt += engine._live_turn_priority_context(state, actor=actor, actor_name=actor['name'], action_text='I attack the guard from higher ground', resolution=resolution)
    assert 'Épreuve verrouillée:' in prompt
    assert 'fiche' in prompt and 'situation' in prompt and 'difficulté' in prompt
    assert 'Respecte le résultat déjà obtenu' in prompt
    assert 'Rules are structured support under the active ruling policy' in prompt



def test_v287_reference_system_sets_default_gm_ruling_authority_without_blocking_override():
    adventure = _session('graphwrite_adventure')['state']
    assert adventure['config']['narrativeAdjudicationPolicy']['gmRulingAuthority'] == 'adaptive'
    free = _session('graphwrite_freeform')['state']
    assert free['config']['narrativeAdjudicationPolicy']['gmRulingAuthority'] == 'table_fiat'
    TEST_DB.unlink(missing_ok=True)
    init_db()
    explicit = engine.create_game_session({
        'campaignName': 'v287 strict override', 'humanPlayers': 1, 'aiPlayers': 0,
        'npcEnabled': False, 'stagedLaunch': False, 'gmMode': 'ai_gm',
        'provider': 'ollama', 'model': 'qa-model', 'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'}, 'rulesetId': 'graphwrite_freeform',
        'worldId': 'sunfall_realms_high_fantasy', 'castId': 'sunfall_adventuring_band',
        'scenarioId': 'watchtower_relic', 'seed': 2871,
        'narrativeAdjudicationPolicy': {'gmRulingAuthority': 'advisory_only'},
    })['state']
    assert explicit['config']['narrativeAdjudicationPolicy']['gmRulingAuthority'] == 'advisory_only'
