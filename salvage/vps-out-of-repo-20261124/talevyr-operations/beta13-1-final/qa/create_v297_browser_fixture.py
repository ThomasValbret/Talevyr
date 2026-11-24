#!/usr/bin/env python3
"""Create real v297 browser-QA fixtures in a caller-provided SQLite DB.

The generated file contains:
- one live table with a joined human seat and opaque player capability;
- one genuinely staged preparation room with an operator capability.

No provider network call is made.  The waiting fixture is persisted exactly as
an interrupted-but-healthy preparation state so the browser exercises the real
API and UI instead of an intercepted response.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    db_path = Path(args.db).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ('', '-shm', '-wal'):
        Path(f'{db_path}{suffix}').unlink(missing_ok=True)
    os.environ['DB_PATH'] = str(db_path)
    os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

    from db.database import init_db
    import branch_demo.engine as engine
    from branch_demo.session_authority import issue_capability

    init_db()

    def provider_stub(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        if '[CLARITY_GATE' in prompt:
            text = '{"status":"clear","confidence":0.99,"canonical_intent":"","question":"","reason":"clair"}'
        elif 'Actor:' in prompt:
            text = 'ACTION: observe\nTARGET:\nTEXT: Le compagnon observe la scène et laisse le MJ en préciser les conséquences.'
        else:
            text = (
                'La première scène existe déjà comme situation jouable. Les lieux, personnes et tensions '
                'restent cohérents, sans imposer une route unique aux joueurs.'
            )
        return {'text': text, 'provider': 'v297_fixture', 'model': 'scripted'}

    common = {
        'humanPlayers': 1,
        'aiPlayers': 2,
        'npcEnabled': True,
        'gmMode': 'ai_gm',
        'provider': 'ollama_cloud',
        'model': 'qa-cloud-model',
        'baseUrl': 'https://ollama.com/api',
        'apiKeyEnv': 'OLLAMA_API_KEY',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'balanced'},
        'scenarioMode': 'generate',
        'gameTypes': ['investigation', 'horror'],
        'settingGenre': 'realistic',
        'era': 'industrial',
        'language': 'fr',
    }

    with patch.object(engine, 'call_chat_provider', provider_stub):
        live = engine.create_game_session({
            **common,
            'campaignName': 'v297 — Table de test humain',
            'stagedLaunch': False,
            'seed': 29771,
            'customPromptBundle': {'sceneStats': {'clockTarget': 20}},
        })

        live_sid = str(live['sessionId'])
        live_state = live['state']
        live_actor = str(live_state['actors']['humans'][0]['id'])
        joined = engine.join_lobby_player(
            live_sid,
            seat_name='quentin_qa',
            password=str(live.get('joinCode') or ''),
            actor_id=live_actor,
        )
        live_seat = str(joined['joinedSeatId'])
        live_player = issue_capability(
            live_sid,
            role='player',
            seat_id=live_seat,
            actor_id=live_actor,
        )
        live_operator = issue_capability(live_sid, role='operator')

        # Keep the real staged-launch data model but suppress the background
        # worker so the fixture remains deterministically at character_build.
        with patch.object(engine, 'start_async_preparation_worker', lambda *a, **k: None):
            waiting = engine.create_game_session({
                **common,
                'campaignName': 'v297 — Salle de préparation',
                'stagedLaunch': True,
                'providerStreamingMode': 'enabled',
                'seed': 29772,
            })

    waiting_sid = str(waiting['sessionId'])
    waiting_state = waiting['state']
    waiting_state.setdefault('meta', {})['status'] = 'staged'
    waiting_state.setdefault('config', {})['stagedLaunch'] = True
    waiting_state['config']['providerStreamingMode'] = 'enabled'
    lobby = waiting_state.get('lobby') if isinstance(waiting_state.get('lobby'), dict) else {}
    lobby['enabled'] = True
    lobby['phase'] = 'character_build'
    lobby['managerValidated'] = {'world': True, 'ruleset': True, 'characters': False}
    lobby['updatedAt'] = engine._utc_stamp()
    waiting_state['lobby'] = lobby

    prep = waiting_state.get('asyncPreparation') if isinstance(waiting_state.get('asyncPreparation'), dict) else {}
    # Freeze only this persisted QA fixture: browser reads the real state,
    # while no provider call is allowed to mutate it during screenshot capture.
    prep['enabled'] = False
    prep['status'] = 'paused_for_browser_qa'
    prep['mode'] = 'qa_persisted_waiting_room'
    prep['worker'] = 'none_fixture_persisted'
    prep['guidance'] = (
        'Chaque étape est sauvegardée. La salle peut être fermée puis reprise sans perdre les résultats déjà obtenus.'
    )
    tasks = prep.get('tasks') if isinstance(prep.get('tasks'), dict) else {}
    done_ids = {'world_context', 'rules_context', 'scenario_plan', 'memory_seed'}
    now = engine._utc_stamp()
    for task_id, row in tasks.items():
        if not isinstance(row, dict):
            continue
        if task_id in done_ids:
            row.update({'status': 'done', 'progress': 1.0, 'startedAt': now, 'completedAt': now, 'updatedAt': now})
        elif task_id == 'npc_and_cast':
            row.update({'status': 'running', 'progress': 0.55, 'startedAt': now, 'completedAt': '', 'updatedAt': now})
        else:
            row.update({'status': 'queued', 'progress': 0.0, 'startedAt': '', 'completedAt': '', 'updatedAt': now})
        tasks[task_id] = row
    prep['tasks'] = tasks
    prep['events'] = [
        {'at': now, 'kind': 'task_done', 'taskId': 'world_context', 'summary': 'Le décor et ses tensions sont prêts.'},
        {'at': now, 'kind': 'task_done', 'taskId': 'scenario_plan', 'summary': 'Le scénario relie ses acteurs, lieux et pressions.'},
        {'at': now, 'kind': 'task_running', 'taskId': 'npc_and_cast', 'summary': 'Les personnages trouvent leur place dans le monde.'},
    ]
    waiting_state['asyncPreparation'] = prep
    waiting_state['preparationStream'] = {
        'version': 'provider_preparation_stream_v1',
        'status': 'streaming',
        'seq': 3,
        'activeTaskId': 'npc_and_cast',
        'events': [
            {'seq': 1, 'at': now, 'kind': 'task_status', 'taskId': 'scenario_plan', 'text': 'Scénario vivant prêt.'},
            {'seq': 2, 'at': now, 'kind': 'task_status', 'taskId': 'npc_and_cast', 'text': 'Les personnages trouvent leur place dans le monde.'},
            {'seq': 3, 'at': now, 'kind': 'token', 'taskId': 'npc_and_cast', 'text': 'Liens, motivations et informations privées sont en cours de préparation.'},
        ],
        'updatedAt': now,
    }
    engine._sessions_api().update_session_workspace_state(waiting_sid, json.dumps(waiting_state, ensure_ascii=False))
    waiting_operator = issue_capability(waiting_sid, role='operator')

    output = {
        'version': 'v297_browser_fixture_v1',
        'dbPath': str(db_path),
        'sessionId': live_sid,
        'seatId': live_seat,
        'actorId': live_actor,
        'token': str(live_player['token']),
        'operatorToken': str(live_operator['token']),
        'revision': int(live_player.get('revision') or 0),
        'joinCode': str(live.get('joinCode') or ''),
        'waitingSessionId': waiting_sid,
        'waitingOperatorToken': str(waiting_operator['token']),
        'waitingJoinCode': str(waiting.get('joinCode') or ''),
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
