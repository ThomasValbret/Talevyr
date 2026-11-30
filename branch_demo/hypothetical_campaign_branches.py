"""Prospective hypothetical branches on campaign rules (M17 idea → Talevyr).

Source idea (read-only): nimagent_origine@1140710
  - cognitive_harness/m17_world_state.nim :: simulateTrajectory / evaluateTrajectory
  - lab/EXP-004 + lab/exp004/m17_prospective_lab.nim

The historical M17 world-state calculator and its lab witness remain in
CognitiveLab. This module only adapts the *prospective sandbox* idea to
Talevyr campaign-rule space: explore branches without mutating canon.

Constraints preserved from EXP-004:
- Simulation never mutates the live/canonical campaign state (sandbox).
- No LLM in the evaluation loop.
- Graded scores, not only binary pass/fail.
- Bounded graph (explicit small scenario, not a full world clone).
"""
from __future__ import annotations

import hashlib
import json
import math
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Sequence


HYPOTHETICAL_BRANCHES_VERSION = 'hypothetical_campaign_branches_v1'
SOURCE_PROVENANCE = {
    'origin': 'nimagent_origine',
    'commit': '1140710be042e09827f711d7b977a1fa6a7273d9',
    'symbols': ['simulateTrajectory', 'evaluateTrajectory'],
    'lab': ['EXP-004', 'm17_prospective_lab'],
    'ownerOfHistoricalCalc': 'CognitiveLab',
}

# Session keys treated as canonical for preservation checks.
_CANONICAL_KEYS = (
    'canonicalTimeline',
    'canonicalFacts',
    'campaignFrame',
    'content',
    'ruleSystem',
    'worldPrep',
)


@dataclass(frozen=True)
class RuleNode:
    id: str
    reward: float = 0.0
    obstacle: bool = False
    violates_invariant: str = ''
    label: str = ''
    kind: str = 'step'


@dataclass(frozen=True)
class RuleEdge:
    from_id: str
    to_id: str
    prob: float = 1.0
    branch_id: str = ''


@dataclass
class ProspectiveRuleGraph:
    nodes: dict[str, RuleNode] = field(default_factory=dict)
    edges: list[RuleEdge] = field(default_factory=list)

    def add_node(self, node: RuleNode) -> None:
        self.nodes[node.id] = node

    def add_edge(self, edge: RuleEdge) -> None:
        self.edges.append(edge)

    def successors(self, node_id: str, *, branch_id: str | None = None) -> list[RuleEdge]:
        out: list[RuleEdge] = []
        for edge in self.edges:
            if edge.from_id != node_id:
                continue
            if branch_id is not None and edge.branch_id and edge.branch_id != branch_id:
                continue
            out.append(edge)
        return out


@dataclass(frozen=True)
class Trajectory:
    nodes: tuple[str, ...]
    total_reward: float
    length: int
    branch_id: str = ''
    stopped_on_obstacle: bool = False


@dataclass(frozen=True)
class BranchVerdict:
    branch_id: str
    trajectory: Trajectory
    score: float
    accepted: bool
    rejection_reason: str = ''
    violated_invariant: str = ''


def _stable_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)


def fingerprint_canonical(state: Mapping[str, Any] | None) -> str:
    """Hash of the campaign-facing canonical slice — used as a non-mutation witness."""
    payload: dict[str, Any] = {}
    raw = state if isinstance(state, Mapping) else {}
    for key in _CANONICAL_KEYS:
        if key in raw:
            payload[key] = raw[key]
    # Also include explicit campaign rule anchors when present outside those keys.
    for key in ('campaignRules', 'campaignInvariants', 'ruleDoctrineBinding'):
        if key in raw:
            payload[key] = raw[key]
    digest = hashlib.sha256(_stable_json(payload).encode('utf-8')).hexdigest()
    return digest


def snapshot_canonical(state: Mapping[str, Any] | None) -> dict[str, Any]:
    """Deep-copy the canonical slice so callers can compare after simulation."""
    raw = state if isinstance(state, Mapping) else {}
    slice_: dict[str, Any] = {}
    for key in _CANONICAL_KEYS:
        if key in raw:
            slice_[key] = deepcopy(raw[key])
    for key in ('campaignRules', 'campaignInvariants', 'ruleDoctrineBinding'):
        if key in raw:
            slice_[key] = deepcopy(raw[key])
    return {
        'version': HYPOTHETICAL_BRANCHES_VERSION,
        'fingerprint': fingerprint_canonical(raw),
        'slice': slice_,
    }


def canonical_unchanged(before: Mapping[str, Any], after: Mapping[str, Any]) -> bool:
    return fingerprint_canonical(before) == fingerprint_canonical(after)


def simulate_trajectory(
    graph: ProspectiveRuleGraph,
    start_id: str,
    *,
    max_steps: int = 5,
    branch_id: str = '',
    forced_path: Sequence[str] | None = None,
    rng: Any | None = None,
) -> Trajectory:
    """Sandbox walk of the prospective rule graph (M17 simulateTrajectory analogue).

    When ``forced_path`` is given, edges are followed deterministically along that
    node sequence (useful for scenario witnesses). Otherwise weighted random walk
    among edges filtered by optional ``branch_id``.
    """
    if start_id not in graph.nodes:
        raise KeyError(f'unknown start node: {start_id}')

    nodes: list[str] = [start_id]
    total = float(graph.nodes[start_id].reward)
    stopped = False
    current = start_id

    if forced_path is not None:
        path = list(forced_path)
        if not path or path[0] != start_id:
            path = [start_id, *path]
        for nxt in path[1:max_steps]:
            if nxt not in graph.nodes:
                raise KeyError(f'unknown path node: {nxt}')
            # Require an edge exists for the declared branch (or any unlabeled edge).
            edges = [
                e for e in graph.successors(current, branch_id=branch_id or None)
                if e.to_id == nxt
            ]
            if not edges:
                edges = [e for e in graph.successors(current) if e.to_id == nxt]
            if not edges:
                break
            nodes.append(nxt)
            total += float(graph.nodes[nxt].reward)
            if graph.nodes[nxt].obstacle:
                stopped = True
                break
            current = nxt
        return Trajectory(
            nodes=tuple(nodes),
            total_reward=total,
            length=len(nodes),
            branch_id=branch_id,
            stopped_on_obstacle=stopped,
        )

    import random as _random

    picker = rng if rng is not None else _random
    for _ in range(1, max_steps):
        candidates = graph.successors(current, branch_id=branch_id or None)
        if not candidates:
            candidates = graph.successors(current)
        if not candidates:
            break
        probs = [max(0.0, float(e.prob)) for e in candidates]
        mass = sum(probs) or float(len(candidates))
        r = float(picker.random()) * mass
        cum = 0.0
        chosen = candidates[0]
        for edge, p in zip(candidates, probs):
            cum += p if mass != float(len(candidates)) else 1.0
            if r <= cum:
                chosen = edge
                break
        nxt = chosen.to_id
        nodes.append(nxt)
        total += float(graph.nodes[nxt].reward)
        if graph.nodes[nxt].obstacle:
            stopped = True
            break
        current = nxt

    return Trajectory(
        nodes=tuple(nodes),
        total_reward=total,
        length=len(nodes),
        branch_id=branch_id,
        stopped_on_obstacle=stopped,
    )


def evaluate_trajectory(
    graph: ProspectiveRuleGraph,
    traj: Trajectory,
    *,
    horizon: float = 10.0,
    campaign_invariants: Iterable[str] | None = None,
) -> BranchVerdict:
    """Score a simulated trajectory (M17 evaluateTrajectory analogue).

    A node that declares ``violates_invariant`` matching a campaign invariant
    causes rejection. Obstacles alone lower the score but do not auto-reject
    unless they also name an invariant breach.
    """
    raw = traj.total_reward / float(horizon if horizon else 10.0)
    obstacle_penalty = 0.0
    violated = ''
    invariant_set = {str(x).strip() for x in (campaign_invariants or []) if str(x).strip()}

    for nid in traj.nodes:
        node = graph.nodes.get(nid)
        if node is None:
            continue
        if node.obstacle:
            obstacle_penalty = -0.5
        inv = str(node.violates_invariant or '').strip()
        if inv and (not invariant_set or inv in invariant_set):
            violated = inv
            break

    score = math.tanh(raw + obstacle_penalty)
    if violated:
        return BranchVerdict(
            branch_id=traj.branch_id,
            trajectory=traj,
            score=score,
            accepted=False,
            rejection_reason=f'invariant_rejected:{violated}',
            violated_invariant=violated,
        )
    return BranchVerdict(
        branch_id=traj.branch_id,
        trajectory=traj,
        score=score,
        accepted=True,
        rejection_reason='',
        violated_invariant='',
    )


def build_campaign_rules_fork_scenario(
    *,
    campaign_invariants: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Two-branch campaign-rule fork used as the DEM-10 delivery scenario.

    Branch A (lawful_pressure): players act within sealed doctrine — accepted.
    Branch B (canon_rewrite): improvisation that would rewrite a sealed campaign
    invariant — rejected. Canonical state is never written by this builder.
    """
    invariants = list(campaign_invariants or [
        'sealed_world_baseline_immutable',
        'hidden_truth_not_flipped_by_table_fiat',
    ])
    forbidden = 'sealed_world_baseline_immutable'

    graph = ProspectiveRuleGraph()
    graph.add_node(RuleNode(id='fork', reward=0.1, label='Campaign rule fork', kind='fork'))
    graph.add_node(RuleNode(
        id='a_consult_doctrine',
        reward=0.8,
        label='Consult accepted rule doctrine',
        kind='rule_step',
    ))
    graph.add_node(RuleNode(
        id='a_apply_contingency',
        reward=1.2,
        label='Apply authored contingency route',
        kind='outcome',
    ))
    graph.add_node(RuleNode(
        id='b_ignore_seal',
        reward=0.4,
        label='Ignore sealed baseline to force a twist',
        kind='rule_step',
        obstacle=True,
        violates_invariant=forbidden,
    ))
    graph.add_node(RuleNode(
        id='b_rewrite_canon',
        reward=-1.0,
        label='Rewrite sealed world baseline',
        kind='obstacle',
        obstacle=True,
        violates_invariant=forbidden,
    ))

    graph.add_edge(RuleEdge('fork', 'a_consult_doctrine', prob=1.0, branch_id='lawful_pressure'))
    graph.add_edge(RuleEdge('a_consult_doctrine', 'a_apply_contingency', prob=1.0, branch_id='lawful_pressure'))
    graph.add_edge(RuleEdge('fork', 'b_ignore_seal', prob=1.0, branch_id='canon_rewrite'))
    graph.add_edge(RuleEdge('b_ignore_seal', 'b_rewrite_canon', prob=1.0, branch_id='canon_rewrite'))

    return {
        'version': HYPOTHETICAL_BRANCHES_VERSION,
        'provenance': deepcopy(SOURCE_PROVENANCE),
        'campaignInvariants': invariants,
        'forbiddenInvariant': forbidden,
        'branches': {
            'lawful_pressure': {
                'id': 'lawful_pressure',
                'label': 'Players press within sealed doctrine',
                'path': ['fork', 'a_consult_doctrine', 'a_apply_contingency'],
            },
            'canon_rewrite': {
                'id': 'canon_rewrite',
                'label': 'Improvised rewrite of sealed baseline',
                'path': ['fork', 'b_ignore_seal', 'b_rewrite_canon'],
            },
        },
        'graph': graph,
    }


def run_two_branch_campaign_scenario(
    canonical_state: Mapping[str, Any] | None,
    *,
    campaign_invariants: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Execute the DEM-10 scenario: two branches, one rejected, canon preserved.

    Returns a structured witness payload. The input ``canonical_state`` is never
    mutated; a before/after fingerprint pair proves preservation.
    """
    before_fp = fingerprint_canonical(canonical_state)
    before_snap = snapshot_canonical(canonical_state)
    scenario = build_campaign_rules_fork_scenario(campaign_invariants=campaign_invariants)
    graph: ProspectiveRuleGraph = scenario['graph']
    invariants = list(scenario['campaignInvariants'])

    verdicts: list[BranchVerdict] = []
    for branch_id, meta in scenario['branches'].items():
        traj = simulate_trajectory(
            graph,
            'fork',
            max_steps=5,
            branch_id=branch_id,
            forced_path=meta['path'],
        )
        verdicts.append(evaluate_trajectory(graph, traj, campaign_invariants=invariants))

    accepted = [v for v in verdicts if v.accepted]
    rejected = [v for v in verdicts if not v.accepted]

    # Defensive: ensure we did not receive a mutable alias and rewrite it.
    after_fp = fingerprint_canonical(canonical_state)
    preserved = before_fp == after_fp and before_snap['fingerprint'] == after_fp

    return {
        'version': HYPOTHETICAL_BRANCHES_VERSION,
        'provenance': deepcopy(SOURCE_PROVENANCE),
        'branchCount': len(verdicts),
        'acceptedBranches': [
            {
                'branchId': v.branch_id,
                'score': v.score,
                'nodes': list(v.trajectory.nodes),
                'totalReward': v.trajectory.total_reward,
            }
            for v in accepted
        ],
        'rejectedBranches': [
            {
                'branchId': v.branch_id,
                'score': v.score,
                'nodes': list(v.trajectory.nodes),
                'totalReward': v.trajectory.total_reward,
                'rejectionReason': v.rejection_reason,
                'violatedInvariant': v.violated_invariant,
            }
            for v in rejected
        ],
        'rejectedInvariant': rejected[0].violated_invariant if rejected else '',
        'canonicalPreserved': preserved,
        'canonicalFingerprintBefore': before_fp,
        'canonicalFingerprintAfter': after_fp,
        'campaignInvariants': invariants,
    }


def attach_hypothetical_preview(state: dict[str, Any]) -> dict[str, Any]:
    """Optional non-mutating preview attachment for GM tooling.

    Writes only under ``state['hypotheticalBranches']`` after computing against a
    snapshot; never alters canonical keys. Safe to call repeatedly.
    """
    if not isinstance(state, dict):
        raise TypeError('state must be a dict')
    result = run_two_branch_campaign_scenario(state)
    # Store only the public witness; drop nothing from canon.
    state['hypotheticalBranches'] = {
        'version': result['version'],
        'preview': {
            'acceptedBranches': result['acceptedBranches'],
            'rejectedBranches': result['rejectedBranches'],
            'rejectedInvariant': result['rejectedInvariant'],
            'canonicalPreserved': result['canonicalPreserved'],
            'canonicalFingerprint': result['canonicalFingerprintAfter'],
        },
        'provenance': result['provenance'],
    }
    return state
