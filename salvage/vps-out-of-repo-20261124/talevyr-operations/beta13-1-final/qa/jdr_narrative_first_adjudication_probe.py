#!/usr/bin/env python3
"""v286 structural probe: narrative-first adjudication and generative economy.

This probe verifies routing and canonical behavior. It does not claim that a
scripted response measures human fun or real-model narrative quality.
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
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v286_narrative_first_probe.db')
    args = parser.parse_args()
    db = Path(args.db)
    db.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db)
    os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

    import branch_demo.engine as engine
    from branch_demo.generation_cost import generation_cost_summary, reserve_generation_call
    from db.database import init_db

    init_db()

    def session(profile='economy', *, pipeline='direct', adjudication='narrative_first'):
        return engine.create_game_session({
            'campaignName': f'v286 probe {profile} {pipeline}',
            'humanPlayers': 1,
            'aiPlayers': 0,
            'npcEnabled': False,
            'stagedLaunch': False,
            'gmMode': 'ai_gm',
            'provider': 'ollama',
            'model': 'qa-model',
            'providerValidationOk': True,
            'generationCostPolicy': {'profile': profile},
            'behaviorPolicy': {'gmTurnPipeline': pipeline, 'adjudicationMode': adjudication},
            'customPromptBundle': {'sceneStats': {'clockTarget': 20}},
            'seed': 286,
        })

    def resolution(outcome='success', p=1, t=0):
        return engine.TurnResolution(
            'resist', {'formula': '1d20', 'total': 15, 'band': outcome},
            p, t, outcome, 'Rules suggest this outcome.', {},
        )

    # The ordinary default: one GM call, not a local replacement and not a
    # rules/narrator/GM chain. The same response may adapt the ruling by one band.
    created = session('economy')
    state = created['state']
    actor = state['actors']['humans'][0]
    direct_calls = []

    def direct_provider(**kwargs):
        direct_calls.append({
            'system': str(kwargs.get('system_prompt') or ''),
            'user': str(kwargs.get('user_prompt') or ''),
        })
        return {
            'text': (
                'Tu tiens la porte, mais le gond cède avec un fracas qui rapproche les poursuivants. '
                'Que fais-tu ? '
                '<gm_ruling>{"mode":"adapt","outcome":"mixed success","progressDelta":1,'
                '"threatDelta":1,"reason":"progress is earned, noise creates pressure"}</gm_ruling>'
            ),
            'provider': 'qa', 'model': 'qa-model',
        }

    with patch.object(engine, 'call_chat_provider', direct_provider):
        text, source, ruling = engine._produce_gm_response_with_ruling(
            state, actor=actor, actor_name=actor['name'], action_text='Je tiens la porte.',
            resolution=resolution(), deterministic_exposition_available=True,
        )
    final = engine._resolution_after_gm_ruling(resolution(), ruling)

    # Narrative floor: an actor call may happen, but the last economy slot is
    # protected from another auxiliary and remains available to the GM beat.
    floor_state = session('economy')['state']
    actor_call = reserve_generation_call(floor_state, phase='live', role='companion_director', requested_tokens=180)
    auxiliary_blocked = reserve_generation_call(floor_state, phase='live', role='npc_director', requested_tokens=120)
    gm_reserved = reserve_generation_call(floor_state, phase='live', role='gm_presenter', requested_tokens=300)

    # Explicit layered legacy is retained for A/B and migration, but it costs
    # three provider calls under a rich budget. It is not the default.
    layered = session('rich', pipeline='layered_legacy')
    layered_state = layered['state']
    layered_actor = layered_state['actors']['humans'][0]
    layered_calls = []

    def layered_provider(**kwargs):
        user = str(kwargs.get('user_prompt') or '')
        layered_calls.append(user)
        if 'rules arbiter' in user.lower() or 'arbitr' in user.lower():
            return {'text': 'Rules arbiter: the action succeeds with pressure.', 'provider': 'qa', 'model': 'qa'}
        if 'narrator' in user.lower() or 'narr' in user.lower():
            return {'text': 'Narrator frame: metal bends and footsteps answer.', 'provider': 'qa', 'model': 'qa'}
        return {
            'text': 'Le métal ploie et les pas se rapprochent. <gm_ruling>{"mode":"accept","outcome":"success","progressDelta":1,"threatDelta":0,"reason":"fits"}</gm_ruling>',
            'provider': 'qa', 'model': 'qa',
        }

    with patch.object(engine, 'call_chat_provider', layered_provider):
        engine._produce_gm_response(
            layered_state, actor=layered_actor, actor_name=layered_actor['name'],
            action_text='Je force le passage.', resolution=resolution(),
            deterministic_exposition_available=True,
        )

    # Optional table_fiat authority can explicitly waive a current roll when
    # the fiction establishes that no roll should have applied. This is logged as
    # a ruling; it does not rewrite already committed history.
    fiat_state = session('balanced')['state']
    fiat_state['config']['narrativeAdjudicationPolicy']['gmRulingAuthority'] = 'table_fiat'
    from branch_demo.narrative_adjudication import validate_gm_ruling
    fiat_ruling = validate_gm_ruling(
        fiat_state,
        suggestion={'outcome': 'failure', 'progressDelta': 0, 'threatDelta': 1},
        proposed={'mode': 'waive', 'outcome': 'freeform', 'progressDelta': 0, 'threatDelta': 0,
                  'reason': 'The fiction established the obstacle was already removed; this roll was unnecessary.'},
    )

    # Integration: one public GM narrative row, ruling committed before the
    # canonical consequence, and no second deterministic exposition voice.
    integrated = session('balanced')
    istate = integrated['state']
    sid = integrated['sessionId']
    iactor = istate['actors']['humans'][0]
    before = len(istate.get('history') or [])
    fixed = resolution()
    integration_calls = []

    def integration_provider(**kwargs):
        integration_calls.append(str(kwargs.get('user_prompt') or ''))
        return {
            'text': (
                'Tu maintiens la porte, mais une plaque se détache avec fracas; les poursuivants accélèrent. '
                '<gm_ruling>{"mode":"adapt","outcome":"mixed success","progressDelta":1,'
                '"threatDelta":1,"reason":"earned progress with a noisy complication"}</gm_ruling>'
            ),
            'provider': 'qa', 'model': 'qa',
        }

    with patch.object(engine, '_resolve_turn', return_value=fixed), patch.object(engine, 'call_chat_provider', integration_provider):
        result = engine.submit_action(sid, {'actorId': iactor['id'], 'actionId': 'freeform', 'text': 'Je maintiens la porte.'})
    final_state = result['state']
    added = (final_state.get('history') or [])[before:]
    public_gm = [row for row in added if row.get('type') == 'gm']
    provider_rows = [row for row in public_gm if str(row.get('source') or '').startswith('director_stack:')]
    duplicate_sources = {'physical_world_exposition', 'social_world_exposition', 'scene_transition_frame', 'proactive_world_beat'}
    rulings = [row for row in (final_state.get('canonicalTimeline') or {}).get('events', []) if row.get('kind') == 'gm_ruling']

    summary = generation_cost_summary(state)
    results = {
        'defaultDirectProviderCalls': len(direct_calls),
        'defaultDirectSource': source,
        'defaultRulingAdapted': bool(ruling.get('adapted')),
        'defaultFinalOutcome': final.outcome,
        'defaultFinalThreatDelta': final.threat_delta,
        'rulingMetadataHiddenFromNarration': '<gm_ruling>' not in text,
        'directPromptContainsAuxiliaryFrames': bool(direct_calls and ('Rules arbiter notes:' in direct_calls[0]['user'] or 'Narrator frame:' in direct_calls[0]['user'])),
        'narrativeFloorActorAllowed': bool(actor_call.get('allowed')),
        'narrativeFloorAuxiliaryBlocked': not bool(auxiliary_blocked.get('allowed')),
        'narrativeFloorBlockReason': auxiliary_blocked.get('reason'),
        'narrativeFloorGmAllowed': bool(gm_reserved.get('allowed')),
        'layeredLegacyProviderCalls': len(layered_calls),
        'tableFiatWaiveAccepted': bool(fiat_ruling.get('valid')) and bool(fiat_ruling.get('rollIgnored')) and fiat_ruling.get('outcome') == 'freeform',
        'integrationProviderCalls': len(integration_calls),
        'integrationPublicGmRows': len(public_gm),
        'integrationProviderNarrativeRows': len(provider_rows),
        'integrationHasDuplicateDeterministicNarration': any(row.get('source') in duplicate_sources for row in public_gm),
        'integrationFinalOutcome': final_state.get('lastResolution', {}).get('outcome'),
        'integrationRulingEventCommitted': bool(rulings),
        'integrationRulingFinalOutcome': ((rulings[-1].get('details') or {}).get('finalOutcome') if rulings else None),
        'generationProfile': summary.get('profile'),
        'defaultPipeline': (state.get('config', {}).get('behaviorPolicy') or {}).get('gmTurnPipeline'),
        'defaultAdjudicationMode': (state.get('config', {}).get('behaviorPolicy') or {}).get('adjudicationMode'),
    }

    ok = all([
        results['defaultDirectProviderCalls'] == 1,
        str(results['defaultDirectSource']).startswith('director_stack:'),
        results['defaultRulingAdapted'] is True,
        results['defaultFinalOutcome'] == 'mixed success',
        results['defaultFinalThreatDelta'] == 1,
        results['rulingMetadataHiddenFromNarration'] is True,
        results['directPromptContainsAuxiliaryFrames'] is False,
        results['narrativeFloorActorAllowed'] is True,
        results['narrativeFloorAuxiliaryBlocked'] is True,
        results['narrativeFloorBlockReason'] == 'live_turn_narrative_floor_reserved',
        results['narrativeFloorGmAllowed'] is True,
        results['layeredLegacyProviderCalls'] == 3,
        results['tableFiatWaiveAccepted'] is True,
        results['integrationProviderCalls'] == 1,
        results['integrationProviderNarrativeRows'] == 1,
        results['integrationHasDuplicateDeterministicNarration'] is False,
        results['integrationFinalOutcome'] == 'mixed success',
        results['integrationRulingEventCommitted'] is True,
        results['integrationRulingFinalOutcome'] == 'mixed success',
        results['defaultPipeline'] == 'direct',
        results['defaultAdjudicationMode'] == 'narrative_first',
    ])

    payload = {
        'status': 'ok' if ok else 'failed',
        'scope': 'synthetic_structural_narrative_first_adjudication_regression',
        'realModelNarrativeQualityClaim': False,
        'actualBillingClaimedKnown': False,
        'economyDoctrine': 'preserve_one_gm_narrative_beat_reduce_auxiliary_calls',
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    db.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
