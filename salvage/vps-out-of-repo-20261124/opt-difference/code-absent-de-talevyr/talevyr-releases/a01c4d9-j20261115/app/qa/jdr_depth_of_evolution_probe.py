#!/usr/bin/env python3
"""Synthetic v284-1 depth-of-evolution probe.

This is a structural regression, not a claim about human-like psychological
validity. It verifies that temporary v283 pressures remain temporary while
repeated or explicitly major canonical evidence can create durable-but-revisable
adaptations that influence the next actor prompt without extra model calls.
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
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v284_1_depth_probe.db')
    args = parser.parse_args()
    db = Path(args.db)
    db.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db)

    import branch_demo.engine as engine
    from branch_demo.canonical_consequences import apply_canonical_consequence
    from branch_demo.character_development import character_development_projection
    from branch_demo.character_evolution import character_evolution_projection

    created = engine.create_game_session({
        'campaignName': 'v284-1 depth of evolution probe',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {
                'id': 'ai_bram', 'name': 'Bram', 'role': 'guardian',
                'temperament': 'protective, methodical, skeptical of reckless speed',
                'privateObjective': 'Reach the archive without losing the group.',
                'secret': 'BRAM_V2841_SECRET',
            },
            {
                'id': 'ai_sable', 'name': 'Sable', 'role': 'scout',
                'temperament': 'fast, curious, willing to split the route',
                'privateObjective': 'Reach the archive before the route closes.',
                'secret': 'SABLE_V2841_SECRET',
            },
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 28401,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'},
        'characterEvolutionPolicy': {'mode': 'conservative_evidence'},
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })
    state = created['state']
    bram, sable = state['actors']['aiPlayers']

    calls: list[str] = []

    def fake_provider(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        calls.append(prompt)
        if 'Baseline objective was explicitly replaced by:' in prompt:
            text = 'Bram renonce aux archives et organise le retour des survivants vers la ville.'
        elif 'aversion toward underground fire' in prompt:
            text = 'Bram refuse le tunnel en flammes et cherche une route sans feu ouvert.'
        elif 'loyalty toward Sable' in prompt:
            text = 'Bram fait confiance à Sable pour ouvrir la marche et couvre son repli.'
        else:
            text = 'Bram poursuit méthodiquement sa route vers les archives.'
        return {'text': text, 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', fake_provider):
        baseline_text = engine._auto_text_for_actor(state, bram)
        baseline_evo = character_evolution_projection(state, bram['id'])

        # A current injury changes v283 posture but is not automatically a durable trait.
        apply_canonical_consequence(
            state, family='injury', consequence_id='bram-health', actor_id=bram['id'],
            data={'actorId': bram['id'], 'label': 'Cracked ribs', 'status': 'active', 'harm': 1, 'severity': 1},
        )
        temporary_evo = character_evolution_projection(state, bram['id'])

        # Two distinct positive relationship transitions over separate rounds consolidate loyalty.
        state['runtimeTurnState']['round'] = 1
        apply_canonical_consequence(
            state, family='relationship', consequence_id='ai-bram-ai-sable', actor_id=bram['id'], target_actor_ids=[sable['id']],
            data={'actorIds': [bram['id'], sable['id']], 'perspectives': {
                bram['id']: {'trust': 0, 'stance': 'working', 'source': 'character_frame'},
                sable['id']: {'trust': 0, 'stance': 'working', 'source': 'character_frame'},
            }, 'trust': 0, 'stance': 'working'},
        )
        state['runtimeTurnState']['round'] = 2
        apply_canonical_consequence(
            state, family='relationship', consequence_id='ai-bram-ai-sable', actor_id=bram['id'], target_actor_ids=[sable['id']],
            data={'perspectives': {
                bram['id']: {'trust': 2, 'stance': 'warm', 'source': 'shared_risk_episode'},
                sable['id']: {'trust': 0, 'stance': 'working', 'source': 'shared_risk_episode'},
            }, 'trust': 2, 'stance': 'warm'},
        )
        state['runtimeTurnState']['round'] = 3
        apply_canonical_consequence(
            state, family='relationship', consequence_id='ai-bram-ai-sable', actor_id=bram['id'], target_actor_ids=[sable['id']],
            data={'perspectives': {
                bram['id']: {'trust': 3, 'stance': 'trusted', 'source': 'second_shared_risk_episode'},
                sable['id']: {'trust': 0, 'stance': 'working', 'source': 'second_shared_risk_episode'},
            }, 'trust': 3, 'stance': 'trusted'},
        )
        state['turn'] = 3
        loyalty_text = engine._auto_text_for_actor(state, bram)
        loyalty_evo = character_evolution_projection(state, bram['id'])

        # One explicitly major canonical burn can consolidate a specific aversion.
        state['runtimeTurnState']['round'] = 4
        apply_canonical_consequence(
            state, family='injury', consequence_id='bram-fire-trauma', actor_id=bram['id'],
            data={
                'actorId': bram['id'], 'label': 'Severe underground burn', 'status': 'active', 'harm': 3, 'severity': 3,
                'developmentSignals': [{
                    'actorId': bram['id'], 'kind': 'aversion', 'subject': 'underground fire',
                    'salience': 'major', 'weight': 1, 'durableHint': True,
                    'note': 'Explicitly marked durable consequence of a severe canonical event.',
                }],
            },
        )
        state['turn'] = 4
        aversion_text = engine._auto_text_for_actor(state, bram)
        aversion_evo = character_evolution_projection(state, bram['id'])

        # Goal change is explicit; non-pursuit alone never inferred it.
        state['runtimeTurnState']['round'] = 5
        apply_canonical_consequence(
            state, family='location_state', consequence_id='archive-lost', actor_id=bram['id'],
            data={
                'locationId': 'archive', 'accessible': False, 'condition': 'destroyed',
                'developmentSignals': [{
                    'actorId': bram['id'], 'kind': 'goal_revision', 'operation': 'replace_baseline',
                    'replacementText': 'Get the survivors safely back to the city.',
                    'salience': 'transformative', 'weight': 1, 'durableHint': True,
                }],
            },
        )
        state['turn'] = 5
        replaced_text = engine._auto_text_for_actor(state, bram)
        replaced_evo = character_evolution_projection(state, bram['id'])
        replaced_dev = character_development_projection(state, bram['id'])

    loyalty = next((row for row in loyalty_evo.get('durableAdaptations') or [] if row.get('kind') == 'loyalty'), {})
    aversion = next((row for row in aversion_evo.get('durableAdaptations') or [] if row.get('kind') == 'aversion' and row.get('subject') == 'underground fire'), {})
    results = {
        'providerCalls': len(calls),
        'oneCallPerDecision': len(calls) == 4,
        'baselineHasNoDurableAdaptation': not baseline_evo.get('durableAdaptations'),
        'temporaryInjuryDidNotBecomeDurable': not temporary_evo.get('durableAdaptations'),
        'loyaltyConsolidated': loyalty.get('status') == 'consolidated',
        'loyaltyPromotedBy': loyalty.get('promotedBy'),
        'loyaltyEvidenceCount': loyalty.get('evidenceCount'),
        'majorAversionConsolidated': aversion.get('status') == 'consolidated',
        'majorAversionPromotedBy': aversion.get('promotedBy'),
        'baselineGoalStateAfterTransformativeEvent': (replaced_evo.get('baselineGoalState') or {}).get('status'),
        'replacementGoal': (replaced_evo.get('baselineGoalState') or {}).get('replacementText'),
        'developmentDominantGoalAfterReplacement': (replaced_dev.get('dominantGoal') or {}).get('goalKind'),
        'baselineObjectiveStillStored': replaced_dev.get('baselineObjective'),
        'behaviorChangedAfterLoyalty': 'fait confiance à Sable' in loyalty_text,
        'behaviorChangedAfterAversion': 'tunnel en flammes' in aversion_text,
        'behaviorChangedAfterGoalRevision': 'retour des survivants' in replaced_text,
        'baselineBehavior': baseline_text,
        'evolutionTruth': (state.get('characterEvolutionRuntime') or {}).get('truth'),
    }
    ok = (
        results['oneCallPerDecision']
        and results['baselineHasNoDurableAdaptation']
        and results['temporaryInjuryDidNotBecomeDurable']
        and results['loyaltyConsolidated']
        and results['loyaltyPromotedBy'] == 'repeated_directional_relationship_history'
        and int(results['loyaltyEvidenceCount'] or 0) == 2
        and results['majorAversionConsolidated']
        and results['majorAversionPromotedBy'] == 'major_canonical_event'
        and results['baselineGoalStateAfterTransformativeEvent'] == 'replaced'
        and results['replacementGoal'] == 'Get the survivors safely back to the city.'
        and results['developmentDominantGoalAfterReplacement'] == 'injury_pressure'  # active severe injury still outranks the adopted long-term goal
        and results['baselineObjectiveStillStored'] == 'Reach the archive without losing the group.'
        and results['behaviorChangedAfterLoyalty']
        and results['behaviorChangedAfterAversion']
        and results['behaviorChangedAfterGoalRevision']
        and results['evolutionTruth'] == 'derived_from_canonical_history_with_structured_evidence_quality_not_independent_psychology'
    )
    payload = {
        'status': 'ok' if ok else 'failed',
        'scope': 'synthetic_structural_depth_of_evolution_regression',
        'realModelPsychologyClaim': False,
        'extraEvolutionModelCalls': 0,
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
