from __future__ import annotations

from copy import deepcopy
from typing import Any

TACTICAL_COOPERATION_VERSION = 'tactical_cooperation_v1'


def ensure_tactical_cooperation_runtime(state: dict[str, Any]) -> dict[str, Any]:
    runtime = state.get('tacticalCooperationRuntime') if isinstance(state.get('tacticalCooperationRuntime'), dict) else {}
    if str(runtime.get('version') or '') != TACTICAL_COOPERATION_VERSION:
        runtime = {
            'version': TACTICAL_COOPERATION_VERSION,
            'edgesByActorId': deepcopy(runtime.get('edgesByActorId') or {}) if isinstance(runtime, dict) else {},
            'history': list(runtime.get('history') or [])[-64:] if isinstance(runtime, dict) else [],
            'nextEdgeSeq': int(runtime.get('nextEdgeSeq') or 1) if isinstance(runtime, dict) else 1,
        }
    runtime.setdefault('edgesByActorId', {})
    runtime.setdefault('history', [])
    runtime.setdefault('nextEdgeSeq', 1)
    state['tacticalCooperationRuntime'] = runtime
    return runtime


def _edge_id(runtime: dict[str, Any]) -> str:
    seq = max(1, int(runtime.get('nextEdgeSeq') or 1))
    runtime['nextEdgeSeq'] = seq + 1
    return f'edge_{seq:05d}'


def grant_edge(
    state: dict[str, Any], *, target_actor_id: str, source_actor_id: str = '', kind: str,
    label: str, bonus: int, applies_to: list[str] | None = None, round_no: int = 1,
    expires_after_round: int | None = None, source_action: str = '',
) -> dict[str, Any]:
    runtime = ensure_tactical_cooperation_runtime(state)
    target_actor_id = str(target_actor_id or '').strip()
    if not target_actor_id:
        return {}
    edges = runtime['edgesByActorId'].setdefault(target_actor_id, [])
    edge = {
        'id': _edge_id(runtime),
        'targetActorId': target_actor_id,
        'kind': str(kind or 'edge'),
        'label': str(label or kind or 'edge'),
        'bonus': max(-3, min(3, int(bonus or 0))),
        'appliesTo': [str(item) for item in (applies_to or ['any']) if str(item)],
        'sourceActorId': str(source_actor_id or ''),
        'sourceAction': str(source_action or ''),
        'createdRound': max(1, int(round_no or 1)),
        'expiresAfterRound': int(expires_after_round) if expires_after_round is not None else max(1, int(round_no or 1)) + 1,
        'consumed': False,
    }
    edges.append(edge)
    runtime['history'].append({'event': 'granted', **deepcopy(edge)})
    runtime['history'] = runtime['history'][-64:]
    return deepcopy(edge)


def _applicable(edge: dict[str, Any], action_kind: str, round_no: int) -> bool:
    if bool(edge.get('consumed')):
        return False
    expires = edge.get('expiresAfterRound')
    if expires is not None and int(round_no or 1) > int(expires):
        return False
    applies = {str(item) for item in (edge.get('appliesTo') or []) if str(item)}
    return 'any' in applies or str(action_kind or '') in applies


def peek_edges(state: dict[str, Any], *, actor_id: str, action_kind: str, round_no: int = 1) -> dict[str, Any]:
    runtime = ensure_tactical_cooperation_runtime(state)
    rows = runtime.get('edgesByActorId', {}).get(str(actor_id or ''), [])
    applicable = [deepcopy(row) for row in rows if isinstance(row, dict) and _applicable(row, action_kind, round_no)]
    raw_bonus = sum(int(row.get('bonus') or 0) for row in applicable)
    bonus = max(-3, min(3, raw_bonus))
    if bonus > 0:
        advantage_state = 'advantage'
    elif bonus < 0:
        advantage_state = 'disadvantage'
    else:
        advantage_state = 'neutral'
    return {
        'version': TACTICAL_COOPERATION_VERSION,
        'actorId': str(actor_id or ''),
        'actionKind': str(action_kind or ''),
        'bonus': bonus,
        'rawBonus': raw_bonus,
        'advantageState': advantage_state,
        'edgeIds': [str(row.get('id') or '') for row in applicable],
        'labels': [str(row.get('label') or row.get('kind') or '') for row in applicable],
        'edges': applicable,
    }


def consume_edges(state: dict[str, Any], *, actor_id: str, edge_ids: list[str]) -> list[dict[str, Any]]:
    runtime = ensure_tactical_cooperation_runtime(state)
    wanted = {str(item) for item in edge_ids if str(item)}
    consumed: list[dict[str, Any]] = []
    rows = runtime.get('edgesByActorId', {}).get(str(actor_id or ''), [])
    for row in rows:
        if isinstance(row, dict) and str(row.get('id') or '') in wanted and not bool(row.get('consumed')):
            row['consumed'] = True
            consumed.append(deepcopy(row))
            runtime['history'].append({'event': 'consumed', **deepcopy(row)})
    runtime['history'] = runtime['history'][-64:]
    return consumed


def apply_edge_to_roll(roll: dict[str, Any] | None, frame: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(roll, dict) or not isinstance(frame, dict):
        return roll
    bonus = int(frame.get('bonus') or 0)
    if bonus == 0 and not frame.get('edgeIds'):
        return roll
    out = deepcopy(roll)
    out['modifier'] = int(out.get('modifier') or 0) + bonus
    out['total'] = int(out.get('total') or 0) + bonus
    out['tacticalModifier'] = bonus
    out['tacticalAdvantageState'] = str(frame.get('advantageState') or 'neutral')
    out['tacticalEdgeIds'] = list(frame.get('edgeIds') or [])
    out['tacticalEdgeLabels'] = list(frame.get('labels') or [])
    proposal = out.get('ruleCheckProposal') if isinstance(out.get('ruleCheckProposal'), dict) else None
    if proposal is not None:
        proposal = deepcopy(proposal)
        proposal['tacticalModifier'] = bonus
        proposal['tacticalAdvantageState'] = str(frame.get('advantageState') or 'neutral')
        proposal['tacticalEdgeLabels'] = list(frame.get('labels') or [])
        proposal['totalModifier'] = int(proposal.get('totalModifier') or 0) + bonus
        out['ruleCheckProposal'] = proposal
    return out


def cooperation_proposal(*, action_kind: str, outcome: str, actor_id: str, target_actor_id: str, round_no: int) -> dict[str, Any]:
    action = str(action_kind or '')
    outcome = str(outcome or '')
    positive = outcome in {'automatic action', 'success', 'strong success', 'critical success', 'mixed success'}
    strong = outcome in {'strong success', 'critical success', 'success', 'automatic action'}
    failed = outcome in {'failure', 'mishap'}
    if action == 'assist' and target_actor_id:
        return {'kind': 'assist', 'targetActorId': target_actor_id, 'bonus': 2, 'appliesTo': ['any'], 'label': 'assisted', 'apply': positive}
    if action == 'protect' and target_actor_id:
        return {'kind': 'protect', 'targetActorId': target_actor_id, 'bonus': 2 if strong else 1, 'appliesTo': ['resist', 'defend'], 'label': 'protected', 'apply': positive}
    if action == 'maneuver':
        if positive:
            return {'kind': 'position', 'targetActorId': actor_id, 'bonus': 2 if strong else 1, 'appliesTo': ['any'], 'label': 'favorable position', 'apply': True}
        if failed:
            return {'kind': 'position', 'targetActorId': actor_id, 'bonus': -2 if outcome == 'mishap' else -1, 'appliesTo': ['any'], 'label': 'exposed position', 'apply': True}
    if action == 'sneak':
        if positive:
            return {'kind': 'position', 'targetActorId': actor_id, 'bonus': 2 if strong else 1, 'appliesTo': ['attack', 'maneuver'], 'label': 'hidden angle', 'apply': True}
        if failed:
            return {'kind': 'position', 'targetActorId': actor_id, 'bonus': -1, 'appliesTo': ['resist', 'sneak'], 'label': 'exposed', 'apply': True}
    return {}


def apply_cooperation_proposal(state: dict[str, Any], *, proposal: dict[str, Any], source_actor_id: str, source_action: str, round_no: int) -> dict[str, Any]:
    if not isinstance(proposal, dict) or not bool(proposal.get('apply')):
        return {}
    return grant_edge(
        state,
        target_actor_id=str(proposal.get('targetActorId') or ''),
        source_actor_id=source_actor_id,
        kind=str(proposal.get('kind') or 'edge'),
        label=str(proposal.get('label') or 'edge'),
        bonus=int(proposal.get('bonus') or 0),
        applies_to=list(proposal.get('appliesTo') or ['any']),
        round_no=round_no,
        expires_after_round=round_no + 1,
        source_action=source_action,
    )


def public_actor_edges(state: dict[str, Any], *, actor_id: str, round_no: int = 1) -> list[dict[str, Any]]:
    runtime = ensure_tactical_cooperation_runtime(state)
    rows = runtime.get('edgesByActorId', {}).get(str(actor_id or ''), [])
    return [
        {
            'id': str(row.get('id') or ''), 'kind': str(row.get('kind') or ''), 'label': str(row.get('label') or ''),
            'bonus': int(row.get('bonus') or 0), 'appliesTo': list(row.get('appliesTo') or []),
            'sourceActorId': str(row.get('sourceActorId') or ''), 'expiresAfterRound': row.get('expiresAfterRound'),
        }
        for row in rows if isinstance(row, dict) and not bool(row.get('consumed')) and (row.get('expiresAfterRound') is None or round_no <= int(row.get('expiresAfterRound')))
    ][-8:]
