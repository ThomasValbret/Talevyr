#!/usr/bin/env python3
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branch_demo.content import get_pack, load_content_bank
from branch_demo.characters import generate_characters
from branch_demo.rule_systems import actor_action_modifier, build_check_proposal, resolve_reference_roll, rule_system_contract
from branch_demo.runtime_kernel import compile_actor_runtime_state

load_content_bank.cache_clear()
results = {}

# Investigation: use the real generated percentile sheet.
world = get_pack('worlds', 'black_lodge_mythos'); rules = get_pack('rulesets', 'graphwrite_investigation')
inv = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=290)[0]
g = actor_action_modifier(inv, 'graphwrite_investigation', 'search')
p = build_check_proposal('graphwrite_investigation', action_id='search', actor_modifier=g['modifier'])
fail_roll = {'formula':'1d100','rolls':[90],'total':90,'target':p['targetNumber']}
r = resolve_reference_roll('graphwrite_investigation', action_id='search', roll=fail_roll)
results['investigation'] = {
    'sheetTarget': p['targetNumber'], 'formula': p['formula'], 'failureOutcome': r['outcome'],
    'failureKeepsRoute': any(w in r['guidance'].lower() for w in ('route','lead','investigation')),
    'resources': {x['id']:[x['current'],x['max']] for x in inv['resources']},
    'doctrineId': rule_system_contract('graphwrite_investigation')['gmDoctrine']['id'],
}

# Gothic: real pool from generated attribute + skill.
world = get_pack('worlds', 'velvet_nocturne_court'); rules = get_pack('rulesets', 'graphwrite_gothic')
got = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=291)[0]
g = actor_action_modifier(got, 'graphwrite_gothic', 'parley')
p = build_check_proposal('graphwrite_gothic', action_id='parley', actor_modifier=g['modifier'])
rolls = [10,8,7,4,2,1][:int(p['formula'].split('d')[0])]
while len(rolls) < int(p['formula'].split('d')[0]): rolls.append(6)
r = resolve_reference_roll('graphwrite_gothic', action_id='parley', roll={'formula':p['formula'],'rolls':rolls,'total':sum(rolls),'successThreshold':6,'requiredSuccesses':1})
results['gothic'] = {
    'pool': p['formula'], 'successes': r['roll']['successes'], 'outcome': r['outcome'],
    'hunger': next([x['current'],x['max']] for x in got['resources'] if x['id']=='hunger'),
    'humanity': next([x['current'],x['max']] for x in got['resources'] if x['id']=='humanity'),
    'doctrineId': rule_system_contract('graphwrite_gothic')['gmDoctrine']['id'],
}

# Edge: structured-light, mixed success and actual pressure tracks.
world = get_pack('worlds', 'voidfront_transhuman'); rules = get_pack('rulesets', 'graphwrite_edge')
ed = generate_characters(world_pack=world, ruleset_pack=rules, count=1, role_type='player', seed=292)[0]
runtime = compile_actor_runtime_state(actor=ed, ruleset_pack=rules, scene={'round':1})
r = resolve_reference_roll('graphwrite_edge', action_id='study', roll={'formula':'2d6+1','rolls':[3,3],'modifier':1,'total':7})
contract = rule_system_contract('graphwrite_edge')
results['edge'] = {
    'mode': contract['mode'], 'actionCatalog': contract['actionCatalog'], 'mixedOutcome': r['outcome'],
    'pressureGuidance': r['guidance'], 'tracks': sorted(runtime['tracks']),
    'variants': sorted(contract['gmDoctrine']['genreVariants']), 'doctrineId': contract['gmDoctrine']['id'],
}

results['legacyPreserved'] = all(not rule_system_contract(x)['referenceSystem'] for x in ('investigator_d100','gothic_hunger_d10','edge_2d6'))
results['referenceCount'] = sum(1 for x in ('graphwrite_adventure','graphwrite_freeform','graphwrite_investigation','graphwrite_gothic','graphwrite_edge') if rule_system_contract(x)['referenceSystem'])

assert results['investigation']['failureKeepsRoute']
assert results['investigation']['sheetTarget'] >= 20
assert results['gothic']['pool'].endswith('d10')
assert results['gothic']['hunger'][1] == 5
assert results['edge']['mixedOutcome'] == 'mixed success'
assert {'fallout','heat','supply'} <= set(results['edge']['tracks'])
assert results['legacyPreserved'] and results['referenceCount'] == 5
print(json.dumps({'status':'ok','scope':'synthetic_structural_genre_rule_regression','realModelQualityClaim':False,'extraRuleModelCalls':0,'results':results}, ensure_ascii=False, indent=2))
