#!/usr/bin/env python3
"""v285 structural probe: deterministic outcomes versus provider use.

This is a cost/routing regression, not a claim about human preference or model quality.
It verifies that profiles differ by deliberate semantic need, that skipped calls are
accounted for, and that a deterministic reaction can carry real causal metadata
without asking an LLM to infer the attacker.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v285_outcome_economy_probe.db')
    args = parser.parse_args()
    db = Path(args.db)
    db.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db)
    os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

    import branch_demo.engine as engine
    from branch_demo.generation_cost import generation_cost_summary
    from branch_demo.runtime_kernel import open_reaction_window
    from db.database import init_db

    init_db()

    def session(profile: str):
        return engine.create_game_session({
            'campaignName': f'v285 probe {profile}',
            'humanPlayers': 1,
            'aiPlayers': 1,
            'npcEnabled': False,
            'stagedLaunch': False,
            'gmMode': 'ai_gm',
            'provider': 'ollama',
            'model': 'qa-model',
            'providerValidationOk': True,
            'generationCostPolicy': {'profile': profile},
            # v285 remains a regression benchmark for the explicit local-outcome legacy mode.
            # v286 defaults to narrative-first adjudication and is measured by its own probe.
            'behaviorPolicy': {'adjudicationMode': 'deterministic_local_legacy'},
            'customPromptBundle': {'sceneStats': {'clockTarget': 30}},
            'seed': 285,
        })

    def resolution(kind: str, outcome: str):
        return engine.TurnResolution(
            action_kind=kind,
            roll={'formula': '1d20', 'total': 14},
            progress_delta=1 if outcome != 'failure' else 0,
            threat_delta=1 if outcome == 'failure' else 0,
            outcome=outcome,
            guidance=f'{kind}:{outcome}',
        )

    profile_rows = {}
    for profile in ('economy', 'balanced', 'rich'):
        created = session(profile)
        state = created['state']
        human = state['actors']['humans'][0]
        calls = []

        def provider(**kwargs):
            calls.append({'system': kwargs.get('system_prompt'), 'user': kwargs.get('user_prompt')})
            return {'text': 'Le MJ précise uniquement ce qui demande encore du sens.', 'provider': 'qa', 'model': 'qa'}

        cases = (
            ('resist', 'success', 'Je tiens la position.'),
            ('sneak', 'mixed success', 'Je progresse sans bruit.'),
            ('search', 'success', 'Je fouille méthodiquement les archives.'),
            ('force', 'failure', 'Je tente de forcer le verrou.'),
        )
        sources = []
        with patch.object(engine, 'call_chat_provider', provider):
            for kind, outcome, text in cases:
                _, source = engine._produce_gm_response(
                    state, actor=human, actor_name=human['name'], action_text=text,
                    resolution=resolution(kind, outcome), deterministic_exposition_available=True,
                )
                sources.append(source)
        cost = generation_cost_summary(state)
        profile_rows[profile] = {
            'providerCalls': len(calls),
            'avoidedCalls': int(cost['usage']['live'].get('avoidedCalls') or 0),
            'avoidedTokenCeiling': int(cost['usage']['live'].get('avoidedTokenCeiling') or 0),
            'sources': sources,
        }

    # Exercise a genuine engine path where the source actor is deterministically
    # known: a failed reaction to an explicit attack. Economy should not need the
    # GM to infer either the mechanical outcome or the attacker.
    created = session('economy')
    state = created['state']
    session_id = created['sessionId']
    human = state['actors']['humans'][0]
    attacker = state['actors']['aiPlayers'][0]
    turn_state = state['runtimeTurnState']
    turn_state['actors'][human['id']]['currentBudgets']['reactions'] = 1
    turn_state = open_reaction_window(
        turn_state,
        source_actor_id=attacker['id'],
        eligible_actor_ids=[human['id']],
        trigger='attack',
        reason='success',
    )
    state['runtimeTurnState'] = turn_state
    state['scene']['reactionWindow'] = engine._reaction_window_from_turn_state(turn_state)
    engine._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    failed = engine.TurnResolution(
        action_kind='resist', roll={'formula': '1d20', 'total': 1}, progress_delta=0,
        threat_delta=1, outcome='mishap', guidance='The attack overwhelms the reaction.',
    )
    with patch.object(engine, '_resolve_turn', return_value=failed), patch.object(engine, 'call_chat_provider') as provider:
        provider.side_effect = AssertionError('economy reaction must remain deterministic')
        reaction = engine.submit_reaction(session_id, {'actorId': human['id'], 'text': 'Je tente de parer.'})

    reaction_state = reaction['state']
    records = ((reaction_state.get('canonicalConsequenceLedger') or {}).get('records') or {})
    injuries = [
        row for row in records.values()
        if isinstance(row, dict) and row.get('family') == 'injury' and (row.get('value') or {}).get('incidentId')
    ]
    latest = max(injuries, key=lambda row: int(row.get('eventSeq') or 0)) if injuries else {}
    value = latest.get('value') or {}
    local_rows = [
        row for row in (reaction_state.get('history') or [])
        if str(row.get('source') or '') == 'deterministic_reaction_exposition'
    ]

    results = {
        'profiles': profile_rows,
        'economyCallsOnlyForSemanticSearch': profile_rows['economy']['providerCalls'] == 1 and profile_rows['economy']['avoidedCalls'] == 3,
        'balancedKeepsSemanticAndMajorOutcomes': profile_rows['balanced']['providerCalls'] == 2 and profile_rows['balanced']['avoidedCalls'] == 2,
        'richKeepsAllGmGeneration': profile_rows['rich']['providerCalls'] == 4 and profile_rows['rich']['avoidedCalls'] == 0,
        'economyAvoidanceIsMeasured': profile_rows['economy']['avoidedTokenCeiling'] > 0,
        'reactionProviderCalls': 0,
        'reactionHasLocalPublicExposition': bool(local_rows),
        'reactionCausalAttackerKnown': value.get('causedByActorId') == attacker['id'],
        'reactionCauseType': value.get('causeType'),
        'reactionIncidentId': value.get('incidentId'),
    }
    ok = all([
        results['economyCallsOnlyForSemanticSearch'],
        results['balancedKeepsSemanticAndMajorOutcomes'],
        results['richKeepsAllGmGeneration'],
        results['economyAvoidanceIsMeasured'],
        results['reactionHasLocalPublicExposition'],
        results['reactionCausalAttackerKnown'],
        results['reactionCauseType'] == 'hostile_actor',
    ])
    payload = {
        'status': 'ok' if ok else 'failed',
        'scope': 'synthetic_structural_deterministic_outcome_ai_economy_regression',
        'realModelQualityClaim': False,
        'actualBillingClaimedKnown': False,
        'extraInferenceCallsForDeterministicOutcome': 0,
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    db.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
