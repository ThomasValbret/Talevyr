#!/usr/bin/env python3
"""Synthetic v282 consequence/cost probe.

Validates deterministic canonical consequence families, role-scoped visibility,
and enforceable generation-call ceilings.  It does not claim real-provider price
or real-model behavioral quality.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v282_consequence_cost_probe.db')
    args = parser.parse_args()
    db = Path(args.db)
    db.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db)

    import branch_demo.engine as engine
    from branch_demo.canonical_consequences import apply_canonical_consequence, consequence_summary
    from branch_demo.generation_cost import generation_cost_summary, reserve_generation_call, update_generation_cost_policy
    from branch_demo.temporal_memory import actor_temporal_projection

    created = engine.create_game_session({
        'campaignName': 'v282 consequence + cost probe',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {'id': 'ai_bram', 'name': 'Bram', 'role': 'guardian', 'privateObjective': 'Protect the group.'},
            {'id': 'ai_sable', 'name': 'Sable', 'role': 'scout', 'privateObjective': 'Reach the archive.'},
        ],
        'npcEnabled': True,
        'npcDensity': 'low',
        'stagedLaunch': False,
        'gmMode': 'human_gm',
        'seed': 28280,
        'generationCostPolicy': {'profile': 'economy'},
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })
    state = created['state']
    human = state['actors']['humans'][0]
    bram, sable = state['actors']['aiPlayers']
    npc = (state['actors'].get('npcs') or [{'id': 'npc_probe', 'name': 'Probe NPC'}])[0]

    # All seven consequence families.  Most are explicit structured changes;
    # none requires a model call to become canonical.
    apply_canonical_consequence(state, family='commitment', consequence_id='bram-protect-human', actor_id=bram['id'], data={
        'promisorActorId': bram['id'], 'beneficiaryActorIds': [human['id']], 'text': 'Get the human back alive.', 'status': 'active',
    })
    apply_canonical_consequence(state, family='possession', consequence_id='black-key', actor_id=sable['id'], visibility='actors', visible_actor_ids=[sable['id']], data={
        'itemLabel': 'Black key', 'ownerActorId': sable['id'], 'holderActorId': sable['id'], 'quantity': 1, 'status': 'held',
    })
    apply_canonical_consequence(state, family='injury', consequence_id='human-arm', actor_id=human['id'], data={
        'actorId': human['id'], 'label': 'Arm wound', 'severity': 2, 'status': 'active',
    })
    apply_canonical_consequence(state, family='clue', consequence_id='service-passage', actor_id=sable['id'], visibility='actors', visible_actor_ids=[sable['id']], data={
        'label': 'Service passage', 'status': 'discovered', 'discoveredByActorIds': [sable['id']],
    })
    apply_canonical_consequence(state, family='relationship', consequence_id='bram-sable', actor_id=bram['id'], target_actor_ids=[sable['id']], data={
        'actorIds': [bram['id'], sable['id']], 'stance': 'tense', 'trust': -1, 'conflict': 'protect versus rush',
    })
    apply_canonical_consequence(state, family='npc_status', consequence_id=str(npc.get('id') or 'npc_probe'), actor_id=str(npc.get('id') or ''), data={
        'npcId': str(npc.get('id') or 'npc_probe'), 'lifeStatus': 'alive', 'presence': 'present', 'attitude': 'hostile',
    })
    apply_canonical_consequence(state, family='location_state', consequence_id='archive', data={
        'locationId': 'archive', 'accessible': False, 'condition': 'sealed', 'transformations': ['outer door collapsed'],
    })

    before = consequence_summary(state)
    sable_view = consequence_summary(state, actor_id=sable['id'])
    bram_view = consequence_summary(state, actor_id=bram['id'])

    # Update several families to prove temporal supersession.
    apply_canonical_consequence(state, family='commitment', consequence_id='bram-protect-human', actor_id=bram['id'], data={'status': 'fulfilled'}, summary='Bram kept the promise.')
    apply_canonical_consequence(state, family='possession', consequence_id='black-key', actor_id=sable['id'], visibility='shared', data={
        'holderActorId': bram['id'], 'status': 'transferred',
    }, summary='Sable hands the black key to Bram.')
    apply_canonical_consequence(state, family='injury', consequence_id='human-arm', actor_id=human['id'], data={'status': 'healed', 'severity': 0}, summary='The arm wound is treated.')
    apply_canonical_consequence(state, family='npc_status', consequence_id=str(npc.get('id') or 'npc_probe'), data={'presence': 'departed', 'attitude': 'hostile'}, summary='The hostile NPC leaves the scene.')
    apply_canonical_consequence(state, family='location_state', consequence_id='archive', data={'accessible': True, 'condition': 'breached', 'transformations': ['outer door collapsed', 'maintenance opening exposed']}, summary='The archive becomes accessible through the maintenance opening.')

    # Economy: a first live generation is allowed, the second in the same turn is denied.
    economy_first = reserve_generation_call(state, phase='live', role='gm_presenter', requested_tokens=300)
    economy_second = reserve_generation_call(state, phase='live', role='companion_director', requested_tokens=200)
    economy_summary = generation_cost_summary(state)

    # Mid-game switch: usage is preserved.  We advance the logical turn to make
    # the new rich profile's per-turn budget observable without resetting totals.
    update_generation_cost_policy(state, {'profile': 'rich'})
    state['turn'] = int(state.get('turn') or 0) + 1
    rich_first = reserve_generation_call(state, phase='live', role='gm_presenter', requested_tokens=900)
    rich_second = reserve_generation_call(state, phase='live', role='companion_director', requested_tokens=500)
    rich_summary = generation_cost_summary(state)

    # Same-call semantic capture: balanced mode may ask the existing GM call
    # for one bounded *proposal*.  The proposal is stripped from public prose
    # and remains non-canonical until the deterministic kernel/operator commits it.
    proposal_created = engine.create_game_session({
        'campaignName': 'v282 same-call proposal probe',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'balanced'},
        'seed': 28281,
    })
    proposal_state = proposal_created['state']
    proposal_human = proposal_state['actors']['humans'][0]
    proposal_calls: list[str] = []
    original_provider = engine.call_chat_provider

    def _proposal_provider(**kwargs):
        proposal_calls.append(str(kwargs.get('user_prompt') or ''))
        return {
            'text': (
                'Le garde accepte la parole donnée et ouvre le passage. '
                '<canonical_consequences>[{"family":"commitment","consequenceId":"return-before-midnight",'
                '"summary":"Promesse de retour.","evidence":"Je promets de revenir avant minuit.","data":{"promisorActorId":"' + proposal_human['id'] + '",'
                '"text":"Revenir avant minuit.","status":"active"}}]</canonical_consequences>'
            ),
            'provider': 'qa',
            'model': 'qa-model',
        }

    engine.call_chat_provider = _proposal_provider
    try:
        proposal_resolution = engine.TurnResolution(
            action_kind='parley', roll=None, progress_delta=1, threat_delta=0,
            outcome='success', guidance='The guard yields.'
        )
        proposal_public_text, _ = engine._produce_gm_response(
            proposal_state, actor=proposal_human, actor_name=proposal_human['name'],
            action_text='Je promets de revenir avant minuit.', resolution=proposal_resolution
        )
    finally:
        engine.call_chat_provider = original_provider
    proposal_rows = ((proposal_state.get('canonicalConsequenceProposals') or {}).get('rows') or [])
    proposal_fact_key = 'consequence.commitment.return-before-midnight'

    canonical = consequence_summary(state)
    fact_versions = state['canonicalFacts']['versions']
    black_key_versions = [row for row in fact_versions if row.get('key') == 'consequence.possession.black-key']
    commitment_versions = [row for row in fact_versions if row.get('key') == 'consequence.commitment.bram-protect-human']
    sable_fact_keys = {row['key'] for row in actor_temporal_projection(state, sable['id'])['facts']}
    bram_fact_keys = {row['key'] for row in actor_temporal_projection(state, bram['id'])['facts']}

    results = {
        'familiesPresent': sorted(canonical['counts']),
        'allSevenFamiliesPresent': len(canonical['counts']) == 7 and all(canonical['counts'].get(name) for name in ('commitment','possession','injury','clue','relationship','npc_status','location_state')),
        'initialPrivateKeyVisibleToSable': any(row['consequenceId'] == 'black-key' for row in sable_view['records']),
        'initialPrivateKeyHiddenFromBram': not any(row['consequenceId'] == 'black-key' for row in bram_view['records']),
        'privateClueKnownBySable': 'consequence.clue.service-passage' in sable_fact_keys,
        'privateClueHiddenFromBram': 'consequence.clue.service-passage' not in bram_fact_keys,
        'commitmentVersioned': len(commitment_versions) >= 1,
        'possessionTransferVersioned': len(black_key_versions) >= 1,
        'commitmentNowFulfilled': state['canonicalFacts']['facts']['consequence.commitment.bram-protect-human']['value']['status'] == 'fulfilled',
        'keyNowHeldByBram': state['canonicalFacts']['facts']['consequence.possession.black-key']['value']['holderActorId'] == bram['id'],
        'injuryNowHealed': state['canonicalFacts']['facts']['consequence.injury.human-arm']['value']['status'] == 'healed',
        'npcNowDeparted': state['canonicalFacts']['facts'][f"consequence.npc_status.{str(npc.get('id') or 'npc_probe').replace('_','-')}"]['value']['presence'] == 'departed',
        'archiveNowAccessible': state['canonicalFacts']['facts']['consequence.location_state.archive']['value']['accessible'] is True,
        'economyProfile': economy_summary['policy']['profile'],
        'economyFirstAllowed': economy_first['allowed'],
        'economySecondDenied': not economy_second['allowed'],
        'richProfileAfterRuntimeSwitch': rich_summary['policy']['profile'],
        'usagePreservedAfterSwitch': rich_summary['usage']['live']['calls'] >= economy_summary['usage']['live']['calls'],
        'richTwoCallsAllowedNextTurn': rich_first['allowed'] and rich_second['allowed'],
        'actualBillingClaimedKnown': rich_summary['truth']['actualBillingKnown'],
        'promptTokensClaimedMeasured': rich_summary['truth']['promptTokensMeasured'],
        'sameCallGmProviderCalls': len(proposal_calls),
        'sameCallProposalQueued': len(proposal_rows) == 1,
        'sameCallProposalCommitted': len(proposal_rows) == 1 and proposal_rows[0].get('truth') == 'grounded_shared_model_proposal_committed_by_kernel',
        'sameCallProposalCanonical': proposal_fact_key in ((proposal_state.get('canonicalFacts') or {}).get('facts') or {}),
        'sameCallProposalHiddenFromPublic': '<canonical_consequences>' not in proposal_public_text,
        'sameCallPublicProsePreserved': 'Le garde accepte' in proposal_public_text,
        'providerCallsAddedByCanonicalization': max(0, len(proposal_calls) - 1),
    }
    ok = (
        results['allSevenFamiliesPresent']
        and results['initialPrivateKeyVisibleToSable']
        and results['initialPrivateKeyHiddenFromBram']
        and results['privateClueKnownBySable']
        and results['privateClueHiddenFromBram']
        and results['commitmentVersioned']
        and results['possessionTransferVersioned']
        and results['commitmentNowFulfilled']
        and results['keyNowHeldByBram']
        and results['injuryNowHealed']
        and results['npcNowDeparted']
        and results['archiveNowAccessible']
        and results['economyProfile'] == 'economy'
        and results['economyFirstAllowed']
        and results['economySecondDenied']
        and results['richProfileAfterRuntimeSwitch'] == 'rich'
        and results['usagePreservedAfterSwitch']
        and results['richTwoCallsAllowedNextTurn']
        and results['actualBillingClaimedKnown'] is False
        and results['promptTokensClaimedMeasured'] is False
        and results['sameCallGmProviderCalls'] == 1
        and results['sameCallProposalQueued']
        and results['sameCallProposalCommitted']
        and results['sameCallProposalCanonical']
        and results['sameCallProposalHiddenFromPublic']
        and results['sameCallPublicProsePreserved']
        and results['providerCallsAddedByCanonicalization'] == 0
    )
    payload = {
        'status': 'ok' if ok else 'failed',
        'version': 'v282',
        'scope': 'synthetic_structural_consequence_and_generation_cost_regression',
        'realModelQualityClaim': False,
        'realProviderPriceClaim': False,
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    db.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
