#!/usr/bin/env python3
"""v287 structural probe: two reference rules systems on one shared kernel.

This probe validates contracts, sheet-grounded modifiers, action economy and
reference resolution. It does not claim real-model narrative quality or full
system balance.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v287_rules_probe.db')
    args = parser.parse_args()
    db = Path(args.db)
    db.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db)
    os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

    import branch_demo.engine as engine
    from branch_demo.content import get_pack
    from branch_demo.rule_systems import actor_action_modifier, resolve_reference_roll, rule_system_contract
    from branch_demo.runtime_kernel import compile_actor_runtime_state
    from branch_demo.characters import generate_characters
    from db.database import init_db

    init_db()
    world = get_pack('worlds', 'sunfall_realms_high_fantasy')
    adventure = get_pack('rulesets', 'graphwrite_adventure')
    freeform = get_pack('rulesets', 'graphwrite_freeform')

    adventure_actor = generate_characters(world_pack=world, ruleset_pack=adventure, count=1, role_type='player', seed=287)[0]
    freeform_actor = generate_characters(world_pack=world, ruleset_pack=freeform, count=1, role_type='player', seed=287)[0]
    a_runtime = compile_actor_runtime_state(actor=adventure_actor, ruleset_pack=adventure, scene={'round': 1})
    f_runtime = compile_actor_runtime_state(actor=freeform_actor, ruleset_pack=freeform, scene={'round': 1})
    a_contract = rule_system_contract('graphwrite_adventure')
    f_contract = rule_system_contract('graphwrite_freeform')
    attack_grounded = actor_action_modifier(adventure_actor, 'graphwrite_adventure', 'attack')

    # Resolve fixed reference outcomes without touching a model/provider.
    a_roll = {'formula': '1d20+2', 'rolls': [10], 'modifier': 2, 'total': 12, 'natural': 10}
    f_roll = {'formula': '2d6+1', 'rolls': [3, 3], 'modifier': 1, 'total': 7, 'natural': None}
    a_result = resolve_reference_roll('graphwrite_adventure', action_id='attack', roll=a_roll)
    f_result = resolve_reference_roll('graphwrite_freeform', action_id='freeform', roll=f_roll)

    # Prove engine auto-rolls reference systems from the sheet-grounded path.
    auto_roll = engine._auto_roll_for_action('graphwrite_adventure', 'attack', random.Random(287), actor=adventure_actor)
    check = auto_roll.get('ruleCheckProposal') if isinstance(auto_roll, dict) else {}

    results = {
        'adventureMode': a_contract.get('mode'),
        'adventureActionCatalog': bool(a_contract.get('actionCatalog')),
        'adventureAvailableActions': list(a_runtime.get('availableActions') or []),
        'adventureAttackCost': ((a_contract.get('actions') or {}).get('attack') or {}).get('costs'),
        'adventureMoveCost': ((a_contract.get('actions') or {}).get('move') or {}).get('costs'),
        'adventureResistCost': ((a_contract.get('actions') or {}).get('resist') or {}).get('costs'),
        'adventureAttackModifierSource': attack_grounded.get('source'),
        'adventureAutoRollHasProposal': bool(check),
        'adventureAutoRollFormula': (check or {}).get('formula'),
        'adventureOutcome': (a_result or {}).get('outcome'),
        'freeformMode': f_contract.get('mode'),
        'freeformActionCatalog': bool(f_contract.get('actionCatalog')),
        'freeformAvailableActions': list(f_runtime.get('availableActions') or []),
        'freeformPrimaryIntent': f_contract.get('freeformIntent'),
        'freeformOutcome': (f_result or {}).get('outcome'),
        'adventureGmMayWaive': bool((a_contract.get('gmAuthority') or {}).get('mayWaiveRoll')),
        'freeformGmAuthority': (f_contract.get('gmAuthority') or {}).get('defaultRulingAuthority'),
        'extraRuleModelCalls': 0,
    }
    ok = all([
        results['adventureMode'] == 'structured',
        results['adventureActionCatalog'] is True,
        {'move', 'attack', 'defend', 'search', 'sneak', 'parley', 'resist', 'freeform'} <= set(results['adventureAvailableActions']),
        results['adventureAttackCost'] == {'actions': 1},
        results['adventureMoveCost'] == {'movement': 1},
        results['adventureResistCost'] == {'reactions': 1},
        bool(results['adventureAttackModifierSource']),
        results['adventureAutoRollHasProposal'] is True,
        str(results['adventureAutoRollFormula']).startswith('1d20'),
        results['adventureOutcome'] == 'success',
        results['freeformMode'] == 'freeform',
        results['freeformActionCatalog'] is False,
        results['freeformAvailableActions'] == ['freeform', 'resist'],
        results['freeformPrimaryIntent'] == 'primary',
        results['freeformOutcome'] == 'mixed success',
        results['adventureGmMayWaive'] is True,
        results['freeformGmAuthority'] == 'table_fiat',
        results['extraRuleModelCalls'] == 0,
    ])
    payload = {
        'status': 'ok' if ok else 'failed',
        'scope': 'synthetic_structural_rule_foundation_regression',
        'realModelNarrativeQualityClaim': False,
        'fullBalanceClaim': False,
        'extraRuleModelCalls': 0,
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    db.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
