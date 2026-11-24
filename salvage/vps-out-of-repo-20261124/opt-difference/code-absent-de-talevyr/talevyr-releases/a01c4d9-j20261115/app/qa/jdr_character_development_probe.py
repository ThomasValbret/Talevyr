#!/usr/bin/env python3
"""Synthetic v283 character-development probe.

Structural regression only. It verifies that canonical commitments, injuries,
clues and directional relationships change the *derived* goal/posture projection
fed to an actor without adding a reflection/critic model call. It is not a claim
about real-model psychological quality.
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
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v283_character_development_probe.db')
    args = parser.parse_args()
    db = Path(args.db)
    db.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db)

    import branch_demo.engine as engine
    from branch_demo.canonical_consequences import apply_canonical_consequence
    from branch_demo.character_development import character_development_projection, relationship_perspective

    created = engine.create_game_session({
        'campaignName': 'v283 character development probe',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {
                'id': 'ai_bram', 'name': 'Bram', 'role': 'guardian',
                'temperament': 'protective, skeptical of reckless speed',
                'privateObjective': 'Reach the archive without losing the group.',
                'secret': 'BRAM_V283_PROBE_SECRET',
                'relationshipArcSeeds': [{
                    'pair': ['ai_bram', 'ai_sable'],
                    'baseline': 'working trust with different risk tolerance',
                    'phases': [
                        {'phase': 'initial_balance', 'question': 'Can Bram trust Sable to return?'},
                        {'phase': 'stress_test', 'question': 'Does speed now look like betrayal?'},
                        {'phase': 'reckoning', 'question': 'Can they recommit after the split?'},
                    ],
                }],
            },
            {
                'id': 'ai_sable', 'name': 'Sable', 'role': 'scout',
                'temperament': 'fast, curious, willing to split the route',
                'privateObjective': 'Reach the archive before the route closes.',
                'secret': 'SABLE_V283_PROBE_SECRET',
                'relationshipArcSeeds': [{
                    'pair': ['ai_bram', 'ai_sable'],
                    'baseline': 'working trust with different risk tolerance',
                    'phases': [
                        {'phase': 'initial_balance', 'question': 'Can Sable rely on Bram without feeling constrained?'},
                        {'phase': 'stress_test', 'question': 'Does Bram now look controlling rather than protective?'},
                        {'phase': 'reckoning', 'question': 'Can Sable recommit after the split?'},
                    ],
                }],
            },
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 28383,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'},
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })
    state = created['state']
    human, = state['actors']['humans']
    bram, sable = state['actors']['aiPlayers']

    calls: list[dict] = []
    def fake_provider(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        calls.append({'user': prompt, 'system': str(kwargs.get('system_prompt') or '')})
        if 'Honor the active commitment:' in prompt:
            text = 'Bram renonce à la course directe et couvre Alice pendant le repli.'
        elif 'Deal with the broken commitment:' in prompt:
            text = 'Bram cherche Alice pour réparer la promesse rompue avant de reprendre la route.'
        else:
            text = 'Bram reprend la marche vers les archives sans abandonner la voie de retour.'
        return {'text': text, 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', fake_provider):
        baseline_text = engine._auto_text_for_actor(state, bram)
        baseline_dev = character_development_projection(state, bram['id'])

        apply_canonical_consequence(
            state,
            family='commitment',
            consequence_id='bram-protect-alice',
            actor_id=bram['id'],
            data={
                'promisorActorId': bram['id'],
                'beneficiaryActorIds': [human['id']],
                'text': 'Protect Alice until the retreat is secure.',
                'status': 'active',
            },
        )
        apply_canonical_consequence(
            state,
            family='injury',
            consequence_id='bram-health',
            actor_id=bram['id'],
            data={'actorId': bram['id'], 'label': 'Cracked ribs', 'status': 'active', 'harm': 2, 'severity': 2},
        )
        state['turn'] = int(state.get('turn') or 0) + 1
        under_pressure_text = engine._auto_text_for_actor(state, bram)
        pressure_dev = character_development_projection(state, bram['id'])

        # Sable privately learns a route. Bram's development must not absorb it.
        apply_canonical_consequence(
            state,
            family='clue',
            consequence_id='private-maintenance-route',
            actor_id=sable['id'],
            visibility='actors',
            visible_actor_ids=[sable['id']],
            data={'label': 'Maintenance passage bypasses the sealed archive door.', 'status': 'discovered', 'discoveredByActorIds': [sable['id']]},
        )
        bram_after_private = character_development_projection(state, bram['id'])
        sable_after_private = character_development_projection(state, sable['id'])

        # A tense directional relationship should alter both roleplay framing and
        # the actual social posture when Sable resists Bram.
        apply_canonical_consequence(
            state,
            family='relationship',
            consequence_id='ai-bram-ai-sable',
            data={
                'actorIds': [bram['id'], sable['id']],
                'perspectives': {
                    bram['id']: {'trust': 1, 'stance': 'warm', 'source': 'probe'},
                    sable['id']: {'trust': -3, 'stance': 'strained', 'conflict': 'Bram keeps slowing her down', 'source': 'probe'},
                },
                'trust': -3,
                'stance': 'strained',
                'conflict': 'Bram keeps slowing her down',
            },
        )
        sable_dev = character_development_projection(state, sable['id'])
        social = engine._build_social_resolution_frame(
            state,
            actor=bram,
            target_actor=sable,
            text='Reste avec le groupe.',
            social_attempt={'kind': 'social_attempt'},
        )

        # Broken then fulfilled lifecycle: broken is a current repair priority;
        # fulfilled removes it and improves Alice's view of Bram deterministically.
        apply_canonical_consequence(
            state, family='commitment', consequence_id='bram-protect-alice',
            actor_id=bram['id'], data={'status': 'broken'}, summary='Bram abandons Alice during the retreat.'
        )
        state['turn'] = int(state.get('turn') or 0) + 1
        broken_text = engine._auto_text_for_actor(state, bram)
        broken_dev = character_development_projection(state, bram['id'])
        alice_after_break = relationship_perspective(state, human['id'], bram['id'])

        apply_canonical_consequence(
            state, family='commitment', consequence_id='bram-protect-alice',
            actor_id=bram['id'], data={'status': 'fulfilled'}, summary='Bram returns and completes the protection promise.'
        )
        apply_canonical_consequence(
            state, family='injury', consequence_id='bram-health', actor_id=bram['id'],
            data={'status': 'clear', 'harm': 0, 'severity': 0, 'wounds': []}, summary='Bram recovers.'
        )
        state['turn'] = int(state.get('turn') or 0) + 1
        recovered_text = engine._auto_text_for_actor(state, bram)
        recovered_dev = character_development_projection(state, bram['id'])
        alice_after_fulfill = relationship_perspective(state, human['id'], bram['id'])

    bram_private_route_leak = any('maintenance passage' in str(row.get('text') or '').lower() for row in bram_after_private.get('currentGoals') or [])
    sable_private_route_present = any('maintenance passage' in str(row.get('text') or '').lower() for row in sable_after_private.get('currentGoals') or [])
    sable_relationship = next((row for row in sable_dev.get('relationships') or [] if row.get('targetActorId') == bram['id']), {})

    results = {
        'providerCalls': len(calls),
        'oneCallPerDecision': len(calls) == 4,
        'baselineDominantGoal': (baseline_dev.get('dominantGoal') or {}).get('goalKind'),
        'pressureDominantGoal': (pressure_dev.get('dominantGoal') or {}).get('goalKind'),
        'brokenDominantGoal': (broken_dev.get('dominantGoal') or {}).get('goalKind'),
        'recoveredDominantGoal': (recovered_dev.get('dominantGoal') or {}).get('goalKind'),
        'pressureRiskPosture': (pressure_dev.get('posture') or {}).get('risk'),
        'recoveredRiskPosture': (recovered_dev.get('posture') or {}).get('risk'),
        'behaviorChangedUnderCommitment': baseline_text != under_pressure_text and 'couvre Alice' in under_pressure_text,
        'behaviorChangedAfterBreak': 'réparer la promesse rompue' in broken_text,
        'behaviorReturnsTowardBaseline': 'archives' in recovered_text.lower(),
        'privateClueHiddenFromBramDevelopment': not bram_private_route_leak,
        'privateCluePresentForSableDevelopment': sable_private_route_present,
        'sableRelationshipTrustTowardBram': sable_relationship.get('trust'),
        'sableRelationshipArcPhase': ((sable_relationship.get('arc') or {}).get('phase') if isinstance(sable_relationship.get('arc'), dict) else ''),
        'socialPostureUsesCanonicalRelationship': ((social.get('targetSocialPosture') or {}).get('canonicalRelationship') or {}).get('trust') == -3,
        'socialAttitudeAfterStrain': (social.get('targetSocialPosture') or {}).get('attitude'),
        'aliceTrustAfterBreak': alice_after_break.get('trust'),
        'aliceTrustAfterFulfill': alice_after_fulfill.get('trust'),
        'baselineObjectivePreserved': bram.get('privateObjective') == 'Reach the archive without losing the group.',
        'developmentTruth': (state.get('characterDevelopmentRuntime') or {}).get('truth'),
    }
    ok = (
        results['oneCallPerDecision']
        and results['baselineDominantGoal'] == 'baseline_goal'
        and results['pressureDominantGoal'] == 'commitment'
        and results['brokenDominantGoal'] == 'repair_or_reckon'
        and results['recoveredDominantGoal'] == 'baseline_goal'
        and results['pressureRiskPosture'] == 'cautious'
        and results['recoveredRiskPosture'] == 'steady'
        and results['behaviorChangedUnderCommitment']
        and results['behaviorChangedAfterBreak']
        and results['behaviorReturnsTowardBaseline']
        and results['privateClueHiddenFromBramDevelopment']
        and results['privateCluePresentForSableDevelopment']
        and results['sableRelationshipTrustTowardBram'] == -3
        and results['socialPostureUsesCanonicalRelationship']
        and results['socialAttitudeAfterStrain'] == 'hostile'
        and results['aliceTrustAfterBreak'] == -2
        and results['aliceTrustAfterFulfill'] == -1
        and results['baselineObjectivePreserved']
        and results['developmentTruth'] == 'derived_projection_not_independent_canon'
    )
    payload = {
        'status': 'ok' if ok else 'failed',
        'scope': 'synthetic_structural_character_development_regression',
        'realModelQualityClaim': False,
        'extraDevelopmentModelCalls': 0,
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
