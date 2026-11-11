#!/usr/bin/env python3
"""Synthetic v280 longitudinal behavior probe.

This is a structural regression probe, not a human-play or real-model quality claim.
It verifies that distinct companion state reaches the provider, that recent public
choices feed the next turn without an extra critic call, that private motives do
not cross actor/player boundaries, and that the direct GM path preserves branch
and consequence cues in one model call.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from statistics import mean
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

BRAM_OBJECTIVE = 'Keep the whole group alive even if that means refusing the fastest plan.'
BRAM_SECRET = 'BRAM_SECRET_V280_PROBE'
SABLE_OBJECTIVE = 'Reach the hidden archive before anyone can seal it.'
SABLE_SECRET = 'SABLE_SECRET_V280_PROBE'


def _tokens(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-zà-ÿ0-9']+", text.lower()) if len(token) > 2}


def _jaccard(a: str, b: str) -> float:
    left, right = _tokens(a), _tokens(b)
    union = left | right
    return (len(left & right) / len(union)) if union else 0.0


def _scripted_provider(calls: list[dict]):
    counters = {'Bram': 0, 'Sable': 0}

    def fake(**kwargs):
        system = str(kwargs.get('system_prompt') or '')
        prompt = str(kwargs.get('user_prompt') or '')
        kind = 'gm'
        actor_name = ''
        if 'Return one short third-person action line' in prompt:
            kind = 'companion'
            actor_name = prompt.split('Actor:', 1)[1].splitlines()[0].strip() if 'Actor:' in prompt else ''
        calls.append({'kind': kind, 'actor': actor_name, 'system': system, 'user': prompt})
        if kind == 'companion':
            counters[actor_name] = counters.get(actor_name, 0) + 1
            idx = counters[actor_name] - 1
            if actor_name == 'Bram':
                variants = [
                    'Bram refuse la charge exposée, verrouille une retraite et demande au groupe de sécuriser sa sortie.',
                    'Bram garde la porte au lieu de suivre l’élan, teste les appuis et couvre le repli possible.',
                    'Bram s’oppose au passage frontal, déplace sa protection vers le membre isolé et tient la ligne.',
                    'Bram contourne le point de rupture, consolide une couverture et impose une voie de retour avant d’avancer.',
                    'Bram laisse Sable explorer mais reste en arrière, protège la jonction et refuse de sacrifier la retraite.',
                ]
            else:
                variants = [
                    'Sable quitte l’axe frontal, gagne la galerie haute et cherche le passage vers les archives.',
                    'Sable suit les marques au plafond, ignore la porte gardée et vérifie une issue latérale avant sa fermeture.',
                    'Sable change d’altitude, compare les traces de poussière et poursuit la route la moins évidente vers l’archive.',
                    'Sable profite du bruit ailleurs pour fouiller la coursive supérieure et marquer un accès discret.',
                    'Sable s’écarte de la ligne de Bram, teste la trappe secondaire et avance vers le verrou des archives.',
                ]
            return {'text': variants[min(idx, len(variants) - 1)], 'provider': 'qa', 'model': 'qa'}
        return {
            'text': 'Le MJ laisse ce choix modifier la situation, maintient la conséquence acquise et rend une prise concrète à la table.',
            'provider': 'qa',
            'model': 'qa',
        }

    return fake


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v280_longitudinal_probe.db')
    args = parser.parse_args()
    db_path = Path(args.db)
    db_path.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db_path)

    import branch_demo.engine as engine

    created = engine.create_game_session({
        'campaignName': 'v280 longitudinal behavior probe',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {
                'id': 'ai_bram', 'name': 'Bram', 'role': 'shield-bearer',
                'temperament': 'protective and skeptical of exposed plans',
                'biography': 'Bram survived failed charges and checks exits before committing the group.',
                'privateObjective': BRAM_OBJECTIVE, 'secret': BRAM_SECRET,
            },
            {
                'id': 'ai_sable', 'name': 'Sable', 'role': 'scout',
                'temperament': 'curious and willing to split from the obvious route',
                'biography': 'Sable reads terrain quickly and acts before a route closes.',
                'privateObjective': SABLE_OBJECTIVE, 'secret': SABLE_SECRET,
            },
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 28080,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })
    sid = created['sessionId']
    human_id = created['state']['actors']['humans'][0]['id']
    calls: list[dict] = []
    guard = 0
    human_round = 0

    with patch.object(engine, 'call_chat_provider', _scripted_provider(calls)):
        while True:
            state = engine.get_game_session(sid)['state']
            turn = state.get('runtimeTurnState') or {}
            if int(turn.get('round') or 1) >= 6 and str(turn.get('activeActorId') or '') == human_id:
                break
            guard += 1
            if guard >= 80:
                raise RuntimeError('longitudinal probe stalled before round 6')
            reaction = turn.get('reactionWindow') if isinstance(turn.get('reactionWindow'), dict) else {}
            if reaction.get('open'):
                engine.submit_reaction(sid, {'skip': True})
                continue
            active_id = str(turn.get('activeActorId') or '')
            actor = engine._get_actor_by_id(state, active_id) or {}
            if str(actor.get('type') or '') == 'human':
                human_round += 1
                engine.submit_action(sid, {
                    'actorId': active_id,
                    'actionId': 'freeform',
                    'expressionClass': 'declared_intent',
                    'text': f'Round {human_round}: on fonce par l’entrée principale, suivez-moi sans perdre de temps.',
                })
            else:
                engine.advance_ai_table(sid, steps=1)

        final = engine.get_game_session(sid)['state']
        # Probe the same direct GM path with an explicit failed branch change.
        failure = engine.TurnResolution(
            action_kind='parley',
            roll={'formula': '1d20', 'total': 3, 'band': 'failure'},
            progress_delta=0,
            threat_delta=1,
            outcome='failure',
            guidance='The public negotiation exposes the group and closes the covert route.',
            details={},
        )
        gm_start = len(calls)
        engine._produce_gm_response(
            final,
            actor=final['actors']['humans'][0],
            actor_name=final['actors']['humans'][0]['name'],
            action_text='J’abandonne l’infiltration et négocie publiquement avec les gardes.',
            resolution=failure,
        )
        gm_probe_calls = calls[gm_start:]

    history_ai = [
        row for row in final.get('history') or []
        if row.get('type') == 'ai' and (row.get('details') or {}).get('messageClass') == 'ai_turn_action'
    ]
    bram = [str(row.get('text') or '') for row in history_ai if row.get('speaker') == 'Bram']
    sable = [str(row.get('text') or '') for row in history_ai if row.get('speaker') == 'Sable']
    companion_calls = [row for row in calls if row['kind'] == 'companion']
    bram_prompts = [row['user'] for row in companion_calls if row['actor'] == 'Bram']
    sable_prompts = [row['user'] for row in companion_calls if row['actor'] == 'Sable']
    paired = [_jaccard(a, b) for a, b in zip(bram[:5], sable[:5])]
    human_view = engine.get_game_view(sid, actor_id=human_id)
    view_json = json.dumps(human_view, ensure_ascii=False)
    gm_prompt = gm_probe_calls[0]['user'] if len(gm_probe_calls) == 1 else ''
    runtime = final.get('actorBehaviorRuntime') or {}
    policy = engine._game_behavior_policy(final)

    results = {
        'roundsReached': int((final.get('runtimeTurnState') or {}).get('round') or 0),
        'aiTurnActions': len(history_ai),
        'perActor': {
            'Bram': {'actions': len(bram), 'uniqueFirstFive': len(set(bram[:5]))},
            'Sable': {'actions': len(sable), 'uniqueFirstFive': len(set(sable[:5]))},
        },
        'meanCrossActorJaccardFirstFive': round(mean(paired), 4) if paired else 0.0,
        'bramDisagreementObserved': any(('refus' in text.lower()) or ('oppose' in text.lower()) for text in bram[:5]),
        'sableExplorationObserved': all(any(tok in text.lower() for tok in ('galerie', 'archive', 'coursive', 'trappe', 'issue', 'route')) for text in sable[:5]),
        'companionGenerationCalls': len(companion_calls),
        'oneCompanionCallPerAiTurn': len(companion_calls) == len(history_ai),
        'laterPromptsContainOwnTrajectory': all('Your recent choices:' in p for p in bram_prompts[1:] + sable_prompts[1:]),
        'peerPrivateLeakInPrompts': any(SABLE_SECRET in p or SABLE_OBJECTIVE in p for p in bram_prompts) or any(BRAM_SECRET in p or BRAM_OBJECTIVE in p for p in sable_prompts),
        'privateLeakInHumanView': any(secret in view_json for secret in (BRAM_SECRET, SABLE_SECRET, BRAM_OBJECTIVE, SABLE_OBJECTIVE)),
        'behaviorRuntimeCounts': {
            'Bram': int((((runtime.get('actors') or {}).get('ai_bram') or {}).get('choiceCount') or 0)),
            'Sable': int((((runtime.get('actors') or {}).get('ai_sable') or {}).get('choiceCount') or 0)),
        },
        'backgroundActorEffects': str(policy.get('backgroundActorEffects') or ''),
        'gmDirectProbeCalls': len(gm_probe_calls),
        'gmBranchCue': 'Player-direction authority:' in gm_prompt and 'follow a viable player branch' in gm_prompt,
        'gmFailureCue': 'Consequence discipline:' in gm_prompt and 'mechanical outcome is canonical' in gm_prompt,
    }

    ok = (
        results['roundsReached'] >= 6
        and results['perActor']['Bram']['actions'] >= 5
        and results['perActor']['Sable']['actions'] >= 5
        and results['perActor']['Bram']['uniqueFirstFive'] == 5
        and results['perActor']['Sable']['uniqueFirstFive'] == 5
        and results['meanCrossActorJaccardFirstFive'] < 0.45
        and results['bramDisagreementObserved']
        and results['sableExplorationObserved']
        and results['oneCompanionCallPerAiTurn']
        and results['laterPromptsContainOwnTrajectory']
        and not results['peerPrivateLeakInPrompts']
        and not results['privateLeakInHumanView']
        and results['backgroundActorEffects'] == 'turn_owned_only'
        and results['gmDirectProbeCalls'] == 1
        and results['gmBranchCue']
        and results['gmFailureCue']
    )
    payload = {
        'status': 'ok' if ok else 'failed',
        'version': 'v280',
        'scope': 'synthetic_structural_behavior_regression',
        'realModelQualityClaim': False,
        'results': results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    db_path.unlink(missing_ok=True)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
