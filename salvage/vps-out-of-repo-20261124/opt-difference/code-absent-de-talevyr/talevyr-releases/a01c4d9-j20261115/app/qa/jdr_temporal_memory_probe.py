#!/usr/bin/env python3
"""Synthetic v281 canonical timeline / role-belief / temporal adaptation probe.

This probe validates runtime wiring and privacy, not real-model psychological
fidelity.  It deliberately uses a scripted provider whose behavior changes only
when the expected actor-scoped temporal facts appear in the prompt.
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

PRIVATE_ROUTE = 'sealed; maintenance passage still viable'


def scripted_provider(calls: list[dict]):
    def fake(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        calls.append({'user': prompt, 'system': str(kwargs.get('system_prompt') or '')})
        if 'Return one short third-person action line' in prompt:
            actor = prompt.split('Actor:', 1)[1].splitlines()[0].strip()
            if actor == 'Bram':
                if 'Human 1 harm: 2' in prompt:
                    text = 'Bram abandonne son plan de tenue statique, rejoint le blessé et organise une retraite protégée.'
                else:
                    text = 'Bram verrouille la jonction et maintient une voie de retraite avant toute progression.'
            else:
                if f'Archive route: {PRIVATE_ROUTE}' in prompt:
                    text = 'Sable abandonne la galerie désormais scellée et bascule vers le passage de maintenance encore viable.'
                else:
                    text = 'Sable poursuit la galerie haute vers les archives avant que les accès ne se ferment.'
            return {'text': text, 'provider': 'qa', 'model': 'qa'}
        return {
            'text': 'Le MJ respecte les faits canoniques récents, conserve la conséquence acquise et ouvre une prise jouable.',
            'provider': 'qa', 'model': 'qa',
        }
    return fake


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v281_temporal_probe.db')
    args = parser.parse_args()
    db = Path(args.db)
    db.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db)

    import branch_demo.engine as engine
    from branch_demo.temporal_memory import (
        actor_temporal_projection,
        actor_temporal_prompt_frame,
        append_canonical_event,
    )

    created = engine.create_game_session({
        'campaignName': 'v281 temporal adaptation probe',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {
                'id': 'ai_bram', 'name': 'Bram', 'role': 'shield-bearer',
                'temperament': 'protective and cautious',
                'privateObjective': 'Keep the whole group alive.',
                'secret': 'BRAM_V281_PROBE_SECRET',
                'policy': 'shield_resist',
            },
            {
                'id': 'ai_sable', 'name': 'Sable', 'role': 'scout',
                'temperament': 'curious and opportunistic',
                'privateObjective': 'Reach the archive before it is sealed.',
                'secret': 'SABLE_V281_PROBE_SECRET',
                'policy': 'scout_search',
            },
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 28180,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })
    state = created['state']
    sid = created['sessionId']
    human = state['actors']['humans'][0]
    bram, sable = state['actors']['aiPlayers']
    calls: list[dict] = []

    with patch.object(engine, 'call_chat_provider', scripted_provider(calls)):
        bram_before = engine._auto_text_for_actor(state, bram)
        sable_before = engine._auto_text_for_actor(state, sable)

        injury = append_canonical_event(
            state,
            kind='injury_committed',
            summary='Human 1 suffers a serious injury and can no longer keep the same pace.',
            actor_id=human['id'],
            facts=[{'key': f"actor.{human['id']}.harm", 'value': 2, 'label': 'Human 1 harm'}],
            source='probe_canonical_change',
            canonicality='resolved_consequence',
        )
        route = append_canonical_event(
            state,
            kind='private_route_discovery',
            summary='Sable alone sees the archive gallery seal while a maintenance passage remains usable.',
            actor_id=sable['id'],
            visibility='actors',
            visible_actor_ids=[sable['id']],
            facts=[{
                'key': 'route.archive',
                'value': PRIVATE_ROUTE,
                'label': 'Archive route',
                'visibility': 'actors',
                'visibleActorIds': [sable['id']],
            }],
            source='probe_private_discovery',
            canonicality='private_observation',
        )

        bram_after = engine._auto_text_for_actor(state, bram)
        sable_after = engine._auto_text_for_actor(state, sable)

        # A later shared correction should supersede the hidden route truth and
        # become known to both actors without deleting the old version history.
        reopened = append_canonical_event(
            state,
            kind='route_reopened',
            summary='The archive route is reopened from the control room.',
            facts=[{'key': 'route.archive', 'value': 'reopened', 'label': 'Archive route'}],
            source='probe_shared_correction',
            canonicality='resolved_consequence',
        )

        gm_start = len(calls)
        failure = engine.TurnResolution(
            action_kind='search', roll=None, progress_delta=0, threat_delta=1,
            outcome='failure', guidance='The group loses time and the pressure rises.', details={},
        )
        engine._produce_gm_response(
            state, actor=human, actor_name=human['name'],
            action_text='Je tente quand même de reprendre le contrôle de la route.',
            resolution=failure,
        )
        gm_calls = calls[gm_start:]

    # Prove long-campaign prompt boundedness independently from model calls.
    for idx in range(140):
        append_canonical_event(
            state,
            kind='campaign_tick',
            summary=(f'Long-campaign event {idx}: ' + ('context ' * 80)).strip(),
            source='probe_long_campaign',
            canonicality='witnessed_event',
        )
    bounded_frame = actor_temporal_prompt_frame(state, bram['id'], max_events=5, max_facts=8)

    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    reloaded = engine.get_game_session(sid)['state']
    human_view = engine.get_game_view(sid, actor_id=human['id'])
    view_json = json.dumps(human_view, ensure_ascii=False)

    bram_projection = actor_temporal_projection(reloaded, bram['id'])
    sable_projection = actor_temporal_projection(reloaded, sable['id'])
    bram_route = next((row for row in bram_projection['facts'] if row['key'] == 'route.archive'), {})
    sable_route = next((row for row in sable_projection['facts'] if row['key'] == 'route.archive'), {})
    private_route_seen_by_bram_before_correction = any(
        row.get('id') == route['id'] for row in actor_temporal_projection(state, bram['id'])['events']
    )

    actor_calls = [row for row in calls if 'Return one short third-person action line' in row['user']]
    bram_prompts = [row['user'] for row in actor_calls if 'Actor: Bram' in row['user']]
    sable_prompts = [row['user'] for row in actor_calls if 'Actor: Sable' in row['user']]
    versions = [row for row in reloaded['canonicalFacts']['versions'] if row.get('key') == 'route.archive']

    results = {
        'initialTimelineEvents': 1,
        'timelineEventsAfterLongRun': len(reloaded['canonicalTimeline']['events']),
        'canonicalFactCount': len(reloaded['canonicalFacts']['facts']),
        'routeFactVersionsArchived': len(versions),
        'bramBehaviorChangedAfterInjury': bram_before != bram_after and 'blessé' in bram_after.lower(),
        'sableBehaviorChangedAfterPrivateRouteFact': sable_before != sable_after and 'maintenance' in sable_after.lower(),
        'bramPromptSawSharedInjury': len(bram_prompts) >= 2 and 'Human 1 harm: 2' in bram_prompts[-1],
        'bramPromptDidNotSeePrivateRoute': len(bram_prompts) >= 2 and f'Archive route: {PRIVATE_ROUTE}' not in bram_prompts[-1],
        'sablePromptSawPrivateRoute': len(sable_prompts) >= 2 and f'Archive route: {PRIVATE_ROUTE}' in sable_prompts[-1],
        'privateRouteEventSeenByBram': private_route_seen_by_bram_before_correction,
        'sharedCorrectionKnownByBram': bram_route.get('value') == 'reopened',
        'sharedCorrectionKnownBySable': sable_route.get('value') == 'reopened',
        'providerCallsForFourActorDecisions': len(actor_calls),
        'noExtraTemporalModelCalls': len(actor_calls) == 4,
        'gmCalls': len(gm_calls),
        'gmPromptContainsCanonicalTimeline': len(gm_calls) == 1 and 'Canonical campaign timeline (authoritative' in gm_calls[0]['user'],
        'humanViewLeaksPrivateRouteDiscovery': PRIVATE_ROUTE in view_json or route['summary'] in view_json,
        'humanViewHasOwnTemporalProjection': (human_view.get('view') or {}).get('temporalMemory', {}).get('actorId') == human['id'],
        'longCampaignPromptFrameChars': len(bounded_frame),
        'longCampaignPromptBounded': len(bounded_frame) < 3500,
        'reloadedLatestSeq': int(reloaded['canonicalTimeline'].get('nextSeq') or 1) - 1,
        'injuryEventPersisted': any(row.get('id') == injury['id'] for row in reloaded['canonicalTimeline']['events']),
        'routeReopenEventPersisted': any(row.get('id') == reopened['id'] for row in reloaded['canonicalTimeline']['events']),
    }

    ok = (
        results['timelineEventsAfterLongRun'] >= 144
        and results['routeFactVersionsArchived'] >= 1
        and results['bramBehaviorChangedAfterInjury']
        and results['sableBehaviorChangedAfterPrivateRouteFact']
        and results['bramPromptSawSharedInjury']
        and results['bramPromptDidNotSeePrivateRoute']
        and results['sablePromptSawPrivateRoute']
        and not results['privateRouteEventSeenByBram']
        and results['sharedCorrectionKnownByBram']
        and results['sharedCorrectionKnownBySable']
        and results['noExtraTemporalModelCalls']
        and results['gmCalls'] == 1
        and results['gmPromptContainsCanonicalTimeline']
        and not results['humanViewLeaksPrivateRouteDiscovery']
        and results['humanViewHasOwnTemporalProjection']
        and results['longCampaignPromptBounded']
        and results['injuryEventPersisted']
        and results['routeReopenEventPersisted']
    )
    payload = {
        'status': 'ok' if ok else 'failed',
        'version': 'v281',
        'scope': 'synthetic_structural_temporal_memory_regression',
        'realModelQualityClaim': False,
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    db.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
