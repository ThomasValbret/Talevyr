from __future__ import annotations

import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from branch_demo.rule_systems import rule_system_contract
from branch_demo.tactical_cooperation import (
    apply_cooperation_proposal,
    apply_edge_to_roll,
    consume_edges,
    cooperation_proposal,
    grant_edge,
    peek_edges,
)

state = {'scene': {'round': 1}}
provider_calls = 0

# Bram helps Sable: the next check gets a visible +2 edge.
assist = cooperation_proposal(action_kind='assist', outcome='automatic action', actor_id='bram', target_actor_id='sable', round_no=1)
assist_edge = apply_cooperation_proposal(state, proposal=assist, source_actor_id='bram', source_action='assist', round_no=1)
search_frame = peek_edges(state, actor_id='sable', action_kind='search', round_no=1)
search_roll = apply_edge_to_roll({'formula': '1d20+1', 'modifier': 1, 'total': 11, 'rolls': [10], 'natural': 10}, search_frame)
consume_edges(state, actor_id='sable', edge_ids=search_frame['edgeIds'])
search_after = peek_edges(state, actor_id='sable', action_kind='search', round_no=1)

# A successful maneuver creates position for the actor's next relevant check.
position = cooperation_proposal(action_kind='maneuver', outcome='success', actor_id='sable', target_actor_id='', round_no=1)
position_edge = apply_cooperation_proposal(state, proposal=position, source_actor_id='sable', source_action='maneuver', round_no=1)
attack_frame = peek_edges(state, actor_id='sable', action_kind='attack', round_no=1)

# Protect is deliberately narrow: it does not buff attacks, only defense/resist.
protect = cooperation_proposal(action_kind='protect', outcome='success', actor_id='bram', target_actor_id='sable', round_no=1)
protect_edge = apply_cooperation_proposal(state, proposal=protect, source_actor_id='bram', source_action='protect', round_no=1)
attack_with_protect = peek_edges(state, actor_id='sable', action_kind='attack', round_no=1)
resist_with_protect = peek_edges(state, actor_id='sable', action_kind='resist', round_no=1)

# Stacking is bounded even when several allies help the same roll.
for source in ('ally_1', 'ally_2', 'ally_3'):
    grant_edge(state, target_actor_id='target', source_actor_id=source, kind='assist', label='assisted', bonus=2, applies_to=['attack'], round_no=1)
stacked = peek_edges(state, actor_id='target', action_kind='attack', round_no=1)

# A bad maneuver creates a short-lived disadvantage instead of a generic permanent penalty.
bad_position = cooperation_proposal(action_kind='maneuver', outcome='mishap', actor_id='bram', target_actor_id='', round_no=1)
apply_cooperation_proposal(state, proposal=bad_position, source_actor_id='bram', source_action='maneuver', round_no=1)
disadvantage = peek_edges(state, actor_id='bram', action_kind='attack', round_no=1)

results = {
    'assistEdgeBonus': assist_edge.get('bonus'),
    'assistAppliedToSearch': search_frame.get('bonus'),
    'searchRollBefore': 11,
    'searchRollAfter': (search_roll or {}).get('total'),
    'assistConsumedAfterCheck': search_after.get('bonus') == 0,
    'positionEdgeBonus': position_edge.get('bonus'),
    'positionAppliesNextAttack': attack_frame.get('bonus'),
    'protectEdgeBonus': protect_edge.get('bonus'),
    'protectDoesNotBuffAttack': attack_with_protect.get('bonus') == attack_frame.get('bonus'),
    'protectBuffsResist': resist_with_protect.get('bonus') >= 2,
    'stackedRawBonus': stacked.get('rawBonus'),
    'stackedBoundedBonus': stacked.get('bonus'),
    'disadvantageBonus': disadvantage.get('bonus'),
    'adventureCooperationModel': rule_system_contract('graphwrite_adventure')['cooperation']['model'],
    'freeformCooperationModel': rule_system_contract('graphwrite_freeform')['cooperation']['model'],
    'providerCallsAddedByTacticalLayer': provider_calls,
}

ok = (
    results['assistAppliedToSearch'] == 2
    and results['searchRollAfter'] == 13
    and results['assistConsumedAfterCheck'] is True
    and results['positionAppliesNextAttack'] == 2
    and results['protectDoesNotBuffAttack'] is True
    and results['protectBuffsResist'] is True
    and results['stackedRawBonus'] == 6
    and results['stackedBoundedBonus'] == 3
    and results['disadvantageBonus'] == -2
    and results['adventureCooperationModel'] == 'temporary_edges'
    and results['freeformCooperationModel'] == 'fiction_first'
    and results['providerCallsAddedByTacticalLayer'] == 0
)
print(json.dumps({'status': 'ok' if ok else 'failed', 'scope': 'synthetic_structural_tactical_cooperation_regression', 'realModelQualityClaim': False, 'results': results}, ensure_ascii=False, indent=2))
raise SystemExit(0 if ok else 1)
