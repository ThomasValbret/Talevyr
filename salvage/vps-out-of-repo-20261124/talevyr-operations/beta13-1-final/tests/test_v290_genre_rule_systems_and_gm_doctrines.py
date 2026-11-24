from __future__ import annotations

import os, sys, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v290.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

import branch_demo.engine as engine
from branch_demo.content import get_pack, list_catalog, load_content_bank
from branch_demo.characters import generate_characters
from branch_demo.rule_systems import actor_action_modifier, build_check_proposal, resolve_reference_roll, rule_system_contract, reference_rule_system_ids
from branch_demo.runtime_kernel import compile_actor_runtime_state
from db.database import init_db


def _session(ruleset_id: str, *, world_id: str, cast_id: str, scenario_id: str):
    TEST_DB.unlink(missing_ok=True)
    init_db()
    load_content_bank.cache_clear()
    return engine.create_game_session({
        'campaignName': f'v290 {ruleset_id}',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'},
        'rulesetId': ruleset_id,
        'worldId': world_id,
        'castId': cast_id,
        'scenarioId': scenario_id,
        'seed': 290,
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })['state']


def test_v290_catalog_promotes_three_genre_reference_systems_without_removing_legacy_packs():
    load_content_bank.cache_clear()
    rows = {row['id']: row for row in list_catalog()['rulesets']}
    for rid in ('graphwrite_investigation', 'graphwrite_gothic', 'graphwrite_edge'):
        assert rid in rows
        assert rows[rid]['ruleContractId'] == rid
    for legacy in ('investigator_d100', 'gothic_hunger_d10', 'edge_2d6'):
        assert legacy in rows
    refs = set(reference_rule_system_ids())
    assert {'graphwrite_adventure', 'graphwrite_freeform', 'graphwrite_investigation', 'graphwrite_gothic', 'graphwrite_edge'} <= refs


def test_v290_investigation_is_percentile_freeform_and_clue_forward():
    c = rule_system_contract('graphwrite_investigation')
    assert c['family'] == 'd100' and c['mode'] == 'freeform'
    assert c['actionCatalog'] is False and c['gmAuthority']['defaultRulingAuthority'] == 'table_fiat'
    doctrine = c['gmDoctrine']
    assert 'whole investigation' in doctrine['failureDoctrine']
    assert 'Core clues remain reachable' in doctrine['informationDoctrine']
    assert {'time', 'exposure', 'stress'} <= set(doctrine['resourcePressure'])


def test_v290_investigation_uses_real_percentile_sheet_target_and_failure_keeps_a_route():
    world = get_pack('worlds', 'black_lodge_mythos')
    rules = get_pack('rulesets', 'graphwrite_investigation')
    actor = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=290)[0]
    grounded = actor_action_modifier(actor, 'graphwrite_investigation', 'search')
    assert 20 <= grounded['modifier'] <= 95
    assert grounded['source'].startswith('skill:')
    proposal = build_check_proposal('graphwrite_investigation', action_id='search', actor_modifier=grounded['modifier'])
    assert proposal['formula'] == '1d100'
    assert proposal['targetNumber'] == grounded['modifier']
    failed = resolve_reference_roll('graphwrite_investigation', action_id='search', roll={'formula':'1d100','rolls':[90],'total':90,'target':grounded['modifier']})
    assert failed['outcome'] in {'failure', 'mishap', 'mixed success'}
    assert any(word in failed['guidance'].lower() for word in ('route', 'lead', 'investigation'))


def test_v290_gothic_builds_attribute_plus_skill_d10_pool_and_tracks_hunger_capacity():
    world = get_pack('worlds', 'velvet_nocturne_court')
    rules = get_pack('rulesets', 'graphwrite_gothic')
    actor = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=291)[0]
    grounded = actor_action_modifier(actor, 'graphwrite_gothic', 'parley')
    proposal = build_check_proposal('graphwrite_gothic', action_id='parley', actor_modifier=grounded['modifier'])
    assert grounded['source'].startswith('pool:')
    assert proposal['formula'].endswith('d10') and int(proposal['formula'].split('d')[0]) >= 2
    assert proposal['successThreshold'] == 6 and proposal['requiredSuccesses'] == 1
    hunger = next(row for row in actor['resources'] if row['id'] == 'hunger')
    humanity = next(row for row in actor['resources'] if row['id'] == 'humanity')
    assert hunger['current'] == 1 and hunger['max'] == 5
    assert humanity['max'] == 10


def test_v290_gothic_pool_resolution_and_doctrine_keep_relational_cost_audible():
    c = rule_system_contract('graphwrite_gothic')
    assert 'victories leave stains' in ' '.join(c['gmDoctrine']['gmPriorities'])
    strong = resolve_reference_roll('graphwrite_gothic', action_id='parley', roll={'formula':'5d10','rolls':[10,8,7,4,2],'total':31,'successThreshold':6,'requiredSuccesses':1})
    assert strong['outcome'] == 'strong success'
    assert strong['roll']['successes'] == 3
    failed = resolve_reference_roll('graphwrite_gothic', action_id='parley', roll={'formula':'4d10','rolls':[5,4,3,1],'total':13,'successThreshold':6,'requiredSuccesses':1})
    assert failed['outcome'] == 'failure'
    assert any(word in failed['guidance'].lower() for word in ('status', 'debt', 'appetite', 'weakness'))


def test_v290_edge_is_structured_light_with_mixed_success_and_pressure_variants():
    c = rule_system_contract('graphwrite_edge')
    assert c['mode'] == 'structured_light' and c['actionCatalog'] is True
    assert c['family'] == '2d6' and c['freeformIntent'] == 'fallback'
    assert {'cyberpunk_scifi', 'dark_industrial_steampunk', 'grim_medieval'} <= set(c['gmDoctrine']['genreVariants'])
    mixed = resolve_reference_roll('graphwrite_edge', action_id='study', roll={'formula':'2d6+1','rolls':[3,3],'modifier':1,'total':7})
    assert mixed['outcome'] == 'mixed success'
    assert any(word in mixed['guidance'].lower() for word in ('heat', 'trace', 'gear', 'time', 'exposure', 'position'))


def test_v290_edge_runtime_exposes_structured_light_actions_and_pressure_tracks():
    world = get_pack('worlds', 'voidfront_transhuman')
    rules = get_pack('rulesets', 'graphwrite_edge')
    actor = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=292)[0]
    runtime = compile_actor_runtime_state(actor=actor, ruleset_pack=rules, scene={'round':1})
    assert {'attack', 'study', 'sneak', 'parley', 'assist', 'resist', 'freeform'} <= set(runtime['availableActions'])
    assert runtime['playRegime'] == 'structured_light'
    assert {'fallout', 'heat', 'supply'} <= set(runtime['tracks'])


def test_v290_sessions_use_distinct_default_gm_authorities_and_genre_cues():
    investigation = _session('graphwrite_investigation', world_id='black_lodge_mythos', cast_id='noir_crew', scenario_id='debt_ledger')
    gothic = _session('graphwrite_gothic', world_id='velvet_nocturne_court', cast_id='velvet_coterie', scenario_id='the_blood_ledger')
    edge = _session('graphwrite_edge', world_id='voidfront_transhuman', cast_id='void_ops_cell', scenario_id='breach_at_burn_scar')
    assert investigation['config']['narrativeAdjudicationPolicy']['gmRulingAuthority'] == 'table_fiat'
    assert gothic['config']['narrativeAdjudicationPolicy']['gmRulingAuthority'] == 'table_fiat'
    assert edge['config']['narrativeAdjudicationPolicy']['gmRulingAuthority'] == 'adaptive'
    assert 'whole investigation' in investigation['promptDossier']['rulesFamilyCue']
    assert 'weakness' in gothic['promptDossier']['rulesFamilyCue'].lower() or 'failure' in gothic['promptDossier']['rulesFamilyCue'].lower()
    cards = [row for row in edge['promptDossier']['rulesCueCards'] if row.get('when') == 'genre_doctrine']
    assert cards and cards[0]['doctrineId'] == 'edge_pressure_and_resources'


def test_v290_live_gm_prompt_changes_management_doctrine_by_genre_without_extra_agent_layer():
    cases = [
        ('graphwrite_investigation','black_lodge_mythos','noir_crew','debt_ledger','Core clues remain reachable'),
        ('graphwrite_gothic','velvet_nocturne_court','velvet_coterie','the_blood_ledger','Secrets are social leverage'),
        ('graphwrite_edge','voidfront_transhuman','void_ops_cell','breach_at_burn_scar','Operational information should change options'),
    ]
    for rid,wid,cid,sid,needle in cases:
        state = _session(rid, world_id=wid, cast_id=cid, scenario_id=sid)
        actor = state['actors']['humans'][0]
        action = 'search' if rid == 'graphwrite_investigation' else ('parley' if rid == 'graphwrite_gothic' else 'study')
        roll = engine._auto_roll_for_action(rid, action, random.Random(290), actor=actor)
        resolution = engine._resolve_turn(state, actor=actor, text=action, requested_roll=None, resolved_roll=roll, action_kind_hint=action)
        prompt = engine._llm_user_prompt(state, actor=actor, actor_name=actor['name'], action_text=action, resolution=resolution, memory_context={})
        assert 'Genre GM doctrine:' in prompt
        assert needle in prompt
        assert 'rules_arbiter' not in prompt.lower()


def test_v290_legacy_genre_packs_remain_compatibility_not_silently_promoted():
    assert rule_system_contract('investigator_d100')['referenceSystem'] is False
    assert rule_system_contract('gothic_hunger_d10')['referenceSystem'] is False
    assert rule_system_contract('edge_2d6')['referenceSystem'] is False
