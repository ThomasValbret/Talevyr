"""DEM-10 — hypothetical campaign-rule branches (M17 idea → Talevyr).

Witnesses:
- two branches simulated
- one invariant rejected
- canonical campaign state fingerprint unchanged
"""
from __future__ import annotations

from copy import deepcopy

from branch_demo.hypothetical_campaign_branches import (
    HYPOTHETICAL_BRANCHES_VERSION,
    SOURCE_PROVENANCE,
    attach_hypothetical_preview,
    build_campaign_rules_fork_scenario,
    canonical_unchanged,
    evaluate_trajectory,
    fingerprint_canonical,
    run_two_branch_campaign_scenario,
    simulate_trajectory,
    snapshot_canonical,
)


def _canonical_fixture() -> dict:
    return {
        'campaignFrame': {
            'version': 1,
            'choices': {'settingGenre': 'fantasy', 'gameTypes': ['investigation']},
            'sceneLocationId': 'watchtower',
        },
        'content': {
            'ruleset': {'id': 'graphwrite_adventure'},
            'scenario': {
                'id': 'watchtower_relic',
                'campaignFoundry': {
                    'invariants': [
                        'sealed_world_baseline_immutable',
                        'hidden_truth_not_flipped_by_table_fiat',
                    ],
                },
            },
        },
        'ruleSystem': {'id': 'graphwrite_adventure', 'mode': 'structured'},
        'canonicalTimeline': {'events': [{'id': 'evt_1', 'summary': 'Party arrives'}], 'seq': 1},
        'canonicalFacts': {
            'facts': {
                'location.watchtower': {
                    'key': 'location.watchtower',
                    'value': 'occupied',
                    'validFromEventId': 'evt_1',
                }
            }
        },
        'worldPrep': {'acceptedWorld': {'id': 'sunfall', 'sealed': True}},
        'campaignInvariants': [
            'sealed_world_baseline_immutable',
            'hidden_truth_not_flipped_by_table_fiat',
        ],
    }


def test_scenario_exposes_exactly_two_named_branches():
    scenario = build_campaign_rules_fork_scenario()
    assert scenario['version'] == HYPOTHETICAL_BRANCHES_VERSION
    assert set(scenario['branches']) == {'lawful_pressure', 'canon_rewrite'}
    assert scenario['provenance']['ownerOfHistoricalCalc'] == 'CognitiveLab'
    assert 'simulateTrajectory' in scenario['provenance']['symbols']


def test_two_branches_one_invariant_rejected_canon_preserved():
    state = _canonical_fixture()
    before = deepcopy(state)
    before_fp = fingerprint_canonical(state)

    result = run_two_branch_campaign_scenario(state)

    assert result['branchCount'] == 2
    assert len(result['acceptedBranches']) == 1
    assert len(result['rejectedBranches']) == 1
    assert result['acceptedBranches'][0]['branchId'] == 'lawful_pressure'
    rejected = result['rejectedBranches'][0]
    assert rejected['branchId'] == 'canon_rewrite'
    assert rejected['violatedInvariant'] == 'sealed_world_baseline_immutable'
    assert rejected['rejectionReason'].startswith('invariant_rejected:')
    assert result['rejectedInvariant'] == 'sealed_world_baseline_immutable'
    assert result['canonicalPreserved'] is True
    assert result['canonicalFingerprintBefore'] == before_fp
    assert result['canonicalFingerprintAfter'] == before_fp
    assert canonical_unchanged(before, state)
    assert state == before  # deep equality: no incidental mutation


def test_accepted_branch_scores_higher_than_rejected_obstacle_path():
    result = run_two_branch_campaign_scenario(_canonical_fixture())
    accepted_score = result['acceptedBranches'][0]['score']
    rejected_score = result['rejectedBranches'][0]['score']
    assert accepted_score > rejected_score
    assert accepted_score > 0.0
    assert rejected_score < 0.5


def test_simulate_and_evaluate_forced_paths_match_m17_shape():
    scenario = build_campaign_rules_fork_scenario()
    graph = scenario['graph']
    invariants = scenario['campaignInvariants']

    good = simulate_trajectory(
        graph, 'fork', branch_id='lawful_pressure',
        forced_path=scenario['branches']['lawful_pressure']['path'],
    )
    bad = simulate_trajectory(
        graph, 'fork', branch_id='canon_rewrite',
        forced_path=scenario['branches']['canon_rewrite']['path'],
    )
    assert good.length == 3 and bad.stopped_on_obstacle is True

    good_v = evaluate_trajectory(graph, good, campaign_invariants=invariants)
    bad_v = evaluate_trajectory(graph, bad, campaign_invariants=invariants)
    assert good_v.accepted is True
    assert bad_v.accepted is False
    assert bad_v.violated_invariant == 'sealed_world_baseline_immutable'


def test_attach_preview_does_not_touch_canonical_slice():
    state = _canonical_fixture()
    snap = snapshot_canonical(state)
    attach_hypothetical_preview(state)
    assert 'hypotheticalBranches' in state
    preview = state['hypotheticalBranches']['preview']
    assert preview['canonicalPreserved'] is True
    assert len(preview['acceptedBranches']) == 1
    assert len(preview['rejectedBranches']) == 1
    assert fingerprint_canonical(state) == snap['fingerprint']
    # New key is outside the canonical slice fingerprint contract.
    assert SOURCE_PROVENANCE['lab'] == ['EXP-004', 'm17_prospective_lab']
