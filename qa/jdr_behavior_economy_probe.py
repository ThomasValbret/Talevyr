#!/usr/bin/env python3
"""Deterministic v279 probe for model-call economy on representative table paths."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _kind(prompt: str) -> str:
    if '[CLARITY_GATE_SINGLE_PASS]' in prompt:
        return 'clarity_single'
    if '[CLARITY_GATE_STAGE_1]' in prompt:
        return 'clarity_stage_1'
    if '[CLARITY_GATE_STAGE_2]' in prompt:
        return 'clarity_stage_2'
    if 'one short in-character response' in prompt:
        return 'responder'
    if 'mechanical interpretation and GM constraints' in prompt:
        return 'rules'
    if 'public scene framing' in prompt:
        return 'narrator'
    if 'Respond as the GM' in prompt or 'GM system must do' in prompt or 'Return a short public GM reaction' in prompt:
        return 'gm'
    return 'other'


def _provider(calls: list[dict]):
    def fake(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        calls.append({'kind': _kind(prompt), 'userChars': len(prompt), 'systemChars': len(str(kwargs.get('system_prompt') or ''))})
        if '[CLARITY_GATE_SINGLE_PASS]' in prompt:
            return {'text': '{"status":"clear","confidence":0.94,"reason":"context","canonical_intent":"Je place l’objet près de l’autre repère déjà évoqué.","question":""}'}
        if '[CLARITY_GATE_STAGE_1]' in prompt:
            return {'text': 'VERDICT: CLEAR\nCONFIDENCE: 0.96\nREASON: clear\nQUESTION:'}
        if '[CLARITY_GATE_STAGE_2]' in prompt:
            return {'text': 'UNDERSTOOD: Sable, tiens le câble rouge pendant que je vérifie le signal.'}
        if 'one short in-character response' in prompt:
            return {'text': 'Tu veux vraiment que je le fasse maintenant ?'}
        return {'text': 'Le MJ cadre la conséquence sans détour. Que faites-vous ?'}
    return fake


def _summarize(calls: list[dict]) -> dict:
    return {
        'calls': len(calls),
        'kinds': [row['kind'] for row in calls],
        'userPromptChars': sum(int(row['userChars']) for row in calls),
        'systemPromptChars': sum(int(row['systemChars']) for row in calls),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='/tmp/graphwrite_rpg_v279_behavior_probe.db')
    args = parser.parse_args()
    db_path = Path(args.db)
    db_path.unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db_path)

    import branch_demo.engine as engine

    def make_session(*, legacy: bool = False, seed: int = 27901):
        payload = {
            'campaignName': 'v279 behavior economy probe',
            'humanPlayers': 1,
            'aiPlayers': 1,
            'aiCharacterRoster': [{
                'id': 'ai_sable', 'name': 'Sable', 'role': 'scout',
                'biography': 'Audacieuse, attentive aux détails visibles.',
                'privateObjective': 'SECRET_PROBE_OBJECTIVE',
            }],
            'npcEnabled': False,
            'stagedLaunch': False,
            'gmMode': 'ai_gm',
            'language': 'fr',
            'seed': seed,
            'provider': 'ollama',
            'model': 'qa-model',
            'providerValidationOk': True,
            'customPromptBundle': {'clockTarget': 12},
            'clarificationPolicy': {
                'enabled': True,
                'mode': 'legacy_two_stage' if legacy else 'hybrid_single_pass',
                'maxAttempts': 3,
                'skipVoteMode': 'majority',
            },
            'behaviorPolicy': ({
                'gmTurnPipeline': 'layered_legacy',
                'conversationResponseMode': 'gm_then_responder_legacy',
                'gmOverlayOnManualContinue': True,
            } if legacy else {
                'gmTurnPipeline': 'direct',
                'conversationResponseMode': 'recipient_first',
                'gmOverlayOnManualContinue': True,
            }),
        }
        return engine.create_game_session(payload)

    results: dict[str, dict] = {}
    for label, legacy, seed in [('clear_addressed_default', False, 27901), ('clear_addressed_legacy', True, 27902)]:
        created = make_session(legacy=legacy, seed=seed)
        state = created['state']
        human = state['actors']['humans'][0]
        ai = state['actors']['aiPlayers'][0]
        calls: list[dict] = []
        with patch.object(engine, 'call_chat_provider', _provider(calls)):
            engine.submit_action(created['sessionId'], {
                'actorId': human['id'],
                'text': 'Sable, peux-tu tenir le câble rouge pendant que je vérifie le signal ?',
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': ai['id'],
            })
        results[label] = _summarize(calls)

    created = make_session(legacy=False, seed=27903)
    state = created['state']
    human = state['actors']['humans'][0]
    ai = state['actors']['aiPlayers'][0]
    calls = []
    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        engine.submit_action(created['sessionId'], {
            'actorId': human['id'],
            'text': 'Mets-le près de l’autre.',
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': ai['id'],
        })
    results['contextual_ambiguity_default'] = _summarize(calls)

    for label, legacy, seed in [('gm_resolution_default', False, 27904), ('gm_resolution_legacy', True, 27905)]:
        created = make_session(legacy=legacy, seed=seed)
        state = created['state']
        human = state['actors']['humans'][0]
        calls = []
        resolution = engine.TurnResolution(
            action_kind='search',
            roll={'formula': '1d20', 'total': 15, 'band': 'success'},
            progress_delta=1,
            threat_delta=0,
            outcome='success',
            guidance='Reveal a useful clue.',
            details={},
        )
        with patch.object(engine, 'call_chat_provider', _provider(calls)):
            engine._produce_gm_response(
                state,
                actor=human,
                actor_name=str(human.get('name') or 'Player'),
                action_text='J’examine la serrure et les traces autour.',
                resolution=resolution,
            )
        results[label] = _summarize(calls)

    print(json.dumps({'status': 'ok', 'version': 'v279', 'results': results}, ensure_ascii=False, indent=2))
    db_path.unlink(missing_ok=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
