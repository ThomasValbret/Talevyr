#!/usr/bin/env python3
"""v297 no-block / understandable-state readiness probe.

The provider is scripted and no network call is made.  The probe stresses one
representative 1 human + 2 AI session, one transient provider failure, a roll,
clarification-safe actions, save/reload and the final player projection.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DB = Path('/tmp/graphwrite_rpg_v297_readiness_probe.db')
DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from db.database import init_db
import branch_demo.engine as engine
from branch_demo.providers import ProviderCallError

init_db()

calls = {'total': 0, 'gm': 0, 'actors': 0, 'injectedFailures': 0}
failed_once = False


def scripted_provider(**kwargs):
    global failed_once
    prompt = str(kwargs.get('user_prompt') or '')
    calls['total'] += 1
    if '[CLARITY_GATE' in prompt:
        return {'text': '{"status":"clear","confidence":0.99,"canonical_intent":"","question":"","reason":"clair"}', 'provider': 'qa', 'model': 'qa'}
    if 'Actor:' in prompt and ('Structured turn:' in prompt or 'Return one short third-person action line' in prompt):
        calls['actors'] += 1
        actor_match = re.search(r'(?m)^Actor:\s*([^\n]+)', prompt)
        actor = actor_match.group(1).strip() if actor_match else 'Compagnon'
        legal = re.findall(r'^- ([a-z_]+):', prompt, re.M)
        action = next((row for row in ('observe', 'search', 'assist', 'protect', 'move', 'freeform') if row in legal), legal[0] if legal else 'freeform')
        target = ''
        if action in {'assist', 'protect'}:
            target_match = re.search(r'Known target ids:\s*([^\n]+)', prompt)
            pairs = re.findall(r'([\w_-]+)=([^,]+)', target_match.group(1) if target_match else '')
            target = pairs[0][0] if pairs else ''
        return {'text': f'ACTION: {action}\nTARGET: {target}\nTEXT: {actor} agit clairement, annonce son intention et laisse le MJ en décrire les conséquences.', 'provider': 'qa', 'model': 'qa'}
    calls['gm'] += 1
    if not failed_once:
        failed_once = True
        calls['injectedFailures'] += 1
        raise ProviderCallError('v297 injected transient provider failure')
    return {
        'text': (
            'La scène répond sans perdre l’action déclarée. Le monde conserve les faits déjà établis, '
            'rend la conséquence lisible et laisse plusieurs prises cohérentes pour la suite.\n\n'
            'Un détail du lieu, la réaction d’un témoin et la pression en cours restent disponibles sans imposer une seule route.'
        ),
        'provider': 'qa',
        'model': 'qa',
    }


with patch.object(engine, 'call_chat_provider', scripted_provider):
    created = engine.create_game_session({
        'campaignName': 'v297 human readiness',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'npcEnabled': False,
        'gmMode': 'ai_gm',
        'stagedLaunch': False,
        'provider': 'ollama_cloud',
        'model': 'qa-cloud-model',
        'baseUrl': 'https://ollama.com/api',
        'apiKeyEnv': 'OLLAMA_API_KEY',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'balanced'},
        'scenarioMode': 'generate',
        'gameTypes': ['adventure', 'investigation'],
        'settingGenre': 'steampunk',
        'era': 'industrial',
        'language': 'fr',
        'seed': 29711,
        'customPromptBundle': {'sceneStats': {'clockTarget': 30}},
    })
    sid = created['sessionId']
    turns = []
    guard = 0
    while len(turns) < 12 and guard < 100:
        guard += 1
        state = engine.get_game_session(sid)['state']
        turn_state = state.get('runtimeTurnState') if isinstance(state.get('runtimeTurnState'), dict) else {}
        reaction = turn_state.get('reactionWindow') if isinstance(turn_state.get('reactionWindow'), dict) else {}
        if reaction.get('open'):
            engine.submit_reaction(sid, {'skip': True})
            continue
        actor_id = str(turn_state.get('activeActorId') or '')
        actor = engine._get_actor_by_id(state, actor_id) or {}
        if not actor_id:
            break
        before = int(state.get('turn') or 0)
        if str(actor.get('type') or '') == 'human':
            result = engine.submit_action(sid, {
                'actorId': actor_id,
                'actionId': 'freeform',
                'expressionClass': 'declared_intent',
                'text': 'J’examine un détail concret de la scène, puis je demande aux autres ce qu’ils en déduisent.',
            })
            pending = list((((result['state'].get('rollArbitration') or {}).get('pendingRequests')) or []))
            request = next((row for row in pending if isinstance(row, dict) and str(row.get('actorId') or '') == actor_id), None)
            if request:
                result = engine.roll_dice_on_table(
                    sid,
                    formula=str(request.get('formula') or '1d20'),
                    actor_id=actor_id,
                    label=str(request.get('label') or 'action'),
                    share_to_history=True,
                    visibility='public',
                    request_id=str(request.get('id') or ''),
                )
        else:
            result = engine.advance_ai_table(sid, steps=1)
        after_state = result['state']
        after = int(after_state.get('turn') or 0)
        turns.append({
            'actor': str(actor.get('name') or actor_id),
            'type': str(actor.get('type') or ''),
            'before': before,
            'after': after,
            'advanced': after > before,
            'round': int(((after_state.get('runtimeTurnState') or {}).get('round') or 0)),
            'sceneStatus': str((after_state.get('scene') or {}).get('status') or ''),
        })
        if after <= before:
            break

    final = engine.get_game_session(sid)['state']
    saved = engine.save_game_session(sid, slot_name='v297-readiness', note='QA save/reload')
    actor_id = str(final['actors']['humans'][0]['id'])
    player_view = engine.get_game_view(sid, actor_id=actor_id)
    hidden_truth = str(final['preparedScenario']['hiddenTruth'])
    player_blob = json.dumps(player_view, ensure_ascii=False)
    history = final.get('history') if isinstance(final.get('history'), list) else []
    public_history = list((player_view.get('state') or {}).get('history') or [])
    output = {
        'status': 'ok',
        'scope': 'scripted_no_block_human_test_readiness',
        'realModelQualityClaim': False,
        'providerNetworkCalls': 0,
        'turnCount': len(turns),
        'allTurnsAdvanced': bool(turns and all(row['advanced'] for row in turns)),
        'participants': sorted({row['actor'] for row in turns}),
        'roundReached': max([row['round'] for row in turns] or [0]),
        'providerCalls': calls,
        'publicHistoryCount': len(public_history),
        'clarificationPending': bool(((final.get('clarificationRuntime') or {}).get('pending'))),
        'saveReloadOk': bool(saved.get('state') and saved['state'].get('meta', {}).get('currentSaveSlot') == 'v297-readiness'),
        'hiddenTruthInPlayerView': bool(hidden_truth and hidden_truth in player_blob),
        'gmBackstageKeysInPlayerState': sorted(set(player_view['state']) & {'preparedScenario', 'promptDossier', 'gmPrepRuntime', 'gmRegieMemory'}),
        'turns': turns,
    }
    output['status'] = 'ok' if (
        output['turnCount'] >= 12
        and output['allTurnsAdvanced']
        and len(output['participants']) >= 3
        and output['publicHistoryCount'] > 0
        and not output['clarificationPending']
        and output['saveReloadOk']
        and not output['hiddenTruthInPlayerView']
        and not output['gmBackstageKeysInPlayerState']
        and output['providerCalls']['injectedFailures'] == 1
    ) else 'failed'

print(json.dumps(output, ensure_ascii=False, indent=2))
DB.unlink(missing_ok=True)
if output['status'] != 'ok':
    raise SystemExit(1)
