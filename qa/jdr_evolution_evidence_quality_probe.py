#!/usr/bin/env python3
"""Synthetic v284-2 evidence-quality probe.

This is a structural regression, not a claim of human psychological validity.
It verifies that durable evolution is driven by distinct, causally informative
canonical episodes (identified hostile injury, costly support, oscillating
relationship history) rather than generic failures or extra LLM interpretation.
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
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v284_2_evidence_probe.db')
    args = parser.parse_args()
    db = Path(args.db)
    db.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db)

    import branch_demo.engine as engine
    from branch_demo.canonical_consequences import apply_canonical_consequence
    from branch_demo.character_evolution import character_evolution_projection
    from branch_demo.temporal_memory import append_canonical_event

    created = engine.create_game_session({
        'campaignName': 'v284-2 evidence quality probe',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {'id': 'ai_bram', 'name': 'Bram', 'role': 'guardian', 'privateObjective': 'Protect the group.'},
            {'id': 'ai_sable', 'name': 'Sable', 'role': 'scout', 'privateObjective': 'Reach the relic.'},
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'},
        'characterEvolutionPolicy': {'mode': 'conservative_evidence'},
        'customPromptBundle': {'sceneStats': {'clockTarget': 20}},
    })
    state = created['state']
    bram, sable = state['actors']['aiPlayers']
    alice = state['actors']['humans'][0]
    state['actors']['npcs'].append({'id': 'npc_raider', 'name': 'Raider', 'role': 'enemy'})

    calls: list[str] = []

    def fake_provider(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        calls.append(prompt)
        if 'ambivalent relationship toward Sable' in prompt:
            text = 'Bram garde Sable proche mais exige une confirmation avant de lui confier le passage.'
        elif 'internalized debt' in prompt and 'Alice' in prompt:
            text = 'Bram choisit de rembourser la dette envers Alice avant de poursuivre son objectif.'
        elif 'aversion toward Raider' in prompt:
            text = 'Bram évite désormais de s’exposer directement au Raider et cherche un angle indirect.'
        else:
            text = 'Bram poursuit méthodiquement son objectif sans nouvelle aversion.'
        return {'text': text, 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', fake_provider):
        baseline_text = engine._auto_text_for_actor(state, bram)

        # Generic failures alone are not development evidence.
        for round_no in (1, 2, 3):
            state['runtimeTurnState']['round'] = round_no
            state['scene']['round'] = round_no
            append_canonical_event(
                state, kind='action_resolved', summary=f'Generic failure {round_no}', actor_id=bram['id'],
                source='deterministic_resolution', details={'outcome': 'failure'},
            )
        after_failures = character_evolution_projection(state, bram['id'])

        # Three distinct, identified hostile injury incidents are causal enough
        # to support an aversion candidate/consolidation.
        for round_no, severity in ((4, 2), (5, 1), (6, 2)):
            state['runtimeTurnState']['round'] = round_no
            state['scene']['round'] = round_no
            apply_canonical_consequence(
                state, family='injury', consequence_id=f'raider-hit-{round_no}', actor_id=bram['id'],
                data={
                    'actorId': bram['id'], 'label': f'Raider wound {round_no}', 'status': 'active',
                    'severity': severity, 'incidentId': f'raider-{round_no}',
                    'causedByActorId': 'npc_raider', 'causeType': 'hostile_actor',
                }, source='combat_resolution',
            )
        aversion_text = engine._auto_text_for_actor(state, bram)
        after_injuries = character_evolution_projection(state, bram['id'])

        # Two genuinely costly support episodes from Alice can create an
        # internalized debt; routine help would not enter this synthesis path.
        for round_no in (7, 8):
            state['runtimeTurnState']['round'] = round_no
            state['scene']['round'] = round_no
            apply_canonical_consequence(
                state, family='commitment', consequence_id=f'alice-sacrifice-{round_no}',
                actor_id=alice['id'], target_actor_ids=[bram['id']],
                data={
                    'promisorActorId': alice['id'], 'beneficiaryActorIds': [bram['id']],
                    'text': f'Alice pays a serious cost for Bram {round_no}', 'status': 'fulfilled',
                    'costLevel': 'high', 'costBearerActorId': alice['id'], 'sacrifice': True,
                    'supportType': 'sacrifice', 'supportEpisodeId': f'alice-sacrifice-{round_no}',
                }, source='deterministic_commitment_resolution',
            )
        debt_text = engine._auto_text_for_actor(state, bram)
        after_support = character_evolution_projection(state, bram['id'])

        # Oscillation in both directions with a near-neutral current relation is
        # represented as ambivalence rather than simultaneous loyalty+aversion.
        for round_no, trust, source in (
            (9, 0, 'character_frame'), (10, 2, 'episode'), (11, -1, 'episode'),
            (12, 1, 'episode'), (13, 0, 'episode'),
        ):
            state['runtimeTurnState']['round'] = round_no
            state['scene']['round'] = round_no
            apply_canonical_consequence(
                state, family='relationship', consequence_id='ai-bram-ai-sable',
                actor_id=bram['id'], target_actor_ids=[sable['id']],
                data={
                    'actorIds': [bram['id'], sable['id']],
                    'perspectives': {
                        bram['id']: {'trust': trust, 'stance': 'working', 'source': source},
                        sable['id']: {'trust': 0, 'stance': 'working', 'source': source},
                    },
                    'trust': trust, 'stance': 'working',
                }, source=source,
            )
        ambivalence_text = engine._auto_text_for_actor(state, bram)
        after_oscillation = character_evolution_projection(state, bram['id'])

    aversion = next((row for row in after_injuries.get('durableAdaptations') or [] if row.get('kind') == 'aversion' and row.get('targetActorId') == 'npc_raider'), {})
    debt = next((row for row in after_support.get('durableAdaptations') or [] if row.get('kind') == 'internalized_debt' and row.get('targetActorId') == alice['id']), {})
    ambivalence = next((row for row in after_oscillation.get('durableAdaptations') or [] if row.get('kind') == 'ambivalence' and row.get('targetActorId') == sable['id']), {})
    directional_sable = [row for row in (after_oscillation.get('durableAdaptations') or []) if row.get('kind') in {'loyalty', 'aversion'} and row.get('targetActorId') == sable['id']]

    results = {
        'providerCalls': len(calls),
        'oneCallPerDecision': len(calls) == 4,
        'genericFailuresCreatedNoEvolution': not after_failures.get('durableAdaptations') and not after_failures.get('candidates'),
        'hostileInjuryAversionConsolidated': aversion.get('status') == 'consolidated',
        'hostileInjuryEpisodeCount': aversion.get('episodeCount'),
        'hostileInjuryEvidenceScore': aversion.get('evidenceScore'),
        'costlySupportDebtConsolidated': debt.get('status') == 'consolidated',
        'costlySupportEpisodeCount': debt.get('episodeCount'),
        'ambivalenceConsolidated': ambivalence.get('status') == 'consolidated',
        'ambivalenceDirectionSwitches': ambivalence.get('directionSwitches'),
        'noSimultaneousDirectionalExtremeForSable': not directional_sable,
        'behaviorChangedAfterHostileInjuries': 'Raider' in aversion_text,
        'behaviorChangedAfterCostlySupport': 'dette envers Alice' in debt_text,
        'behaviorChangedUnderAmbivalence': 'Sable proche' in ambivalence_text,
        'baselineBehavior': baseline_text,
        'evolutionTruth': (state.get('characterEvolutionRuntime') or {}).get('truth'),
    }
    ok = (
        results['oneCallPerDecision']
        and results['genericFailuresCreatedNoEvolution']
        and results['hostileInjuryAversionConsolidated']
        and int(results['hostileInjuryEpisodeCount'] or 0) == 3
        and int(results['hostileInjuryEvidenceScore'] or 0) >= 5
        and results['costlySupportDebtConsolidated']
        and int(results['costlySupportEpisodeCount'] or 0) == 2
        and results['ambivalenceConsolidated']
        and int(results['ambivalenceDirectionSwitches'] or 0) >= 3
        and results['noSimultaneousDirectionalExtremeForSable']
        and results['behaviorChangedAfterHostileInjuries']
        and results['behaviorChangedAfterCostlySupport']
        and results['behaviorChangedUnderAmbivalence']
        and results['evolutionTruth'] == 'derived_from_canonical_history_with_structured_evidence_quality_not_independent_psychology'
    )
    payload = {
        'status': 'ok' if ok else 'failed',
        'scope': 'synthetic_structural_evolution_evidence_quality_regression',
        'realModelPsychologyClaim': False,
        'genericFailurePsychologyInference': False,
        'extraEvolutionModelCalls': 0,
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
