from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v271_full_launch_corridor_turn2.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
import branch_demo.providers as providers


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _provider_payload(prompt: str) -> str:
    if 'Provider validation probe' in prompt:
        return 'Validation QA provider OK.'
    if 'enrich_or_replace_scenario_plan_for_launch_preparation' in prompt:
        return json.dumps({
            'title': 'Le Signal de Cendre',
            'summary': 'Une première scène compacte avec enquête, tension sociale et indice instable.',
            'openingPressure': 'La foule panique pendant qu’une balise brouillée accuse à tort le mauvais témoin.',
            'fronts': [{'name': 'sécurité orbitale', 'pressure': 'fermer la plateforme avant que les PJ aient compris'}],
            'beats': [
                {'label': 'arrivée', 'purpose': 'poser la panique et le premier choix'},
                {'label': 'témoin anxieux', 'purpose': 'faire parler la table avant résolution'},
                {'label': 'premier indice', 'purpose': 'ouvrir une action mécanique claire'},
            ],
            'npcHooks': ['Mira a entendu deux morts du signal, pas une seule.'],
            'memorySeeds': ['La balise de transit a été brouillée deux fois.'],
        }, ensure_ascii=False)
    if 'refine_npc_and_cast_for_launch_preparation' in prompt:
        return json.dumps({
            'npcUpdates': [
                {
                    'id': 'npc_1',
                    'name': 'Mira Cendre',
                    'role': 'témoin fragile',
                    'voice': 'nerveuse mais attentive',
                    'hook': 'elle a entendu deux extinctions du signal',
                    'agenda': 'être crue sans être accusée',
                    'secret': 'elle a déjà vu le technicien disparu',
                }
            ],
            'castNotes': ['Mira doit relancer la parole sans résoudre la scène.'],
            'memorySeeds': ['Mira connaît le bruit exact produit par la balise avant la panne.'],
        }, ensure_ascii=False)
    if 'write_opening_frame_for_launch_preparation' in prompt:
        return json.dumps({
            'title': 'Salle des arrivées en panne',
            'text': 'Les néons de la plateforme de transit vacillent pendant que la foule retient son souffle. Une odeur de métal chaud traverse la salle, et Mira Cendre serre son badge comme si le simple fait de parler pouvait la désigner coupable. Le MJ pose clairement la scène puis rend la main à la table.',
            'openingPressure': 'La sécurité peut fermer les portes avant que les PJ ne comparent les témoignages.',
            'firstChoices': ['calmer la foule', 'interroger Mira', 'examiner le panneau de balise'],
            'memorySeeds': ['La première scène commence par une panne publique et un témoin fragile.']
        }, ensure_ascii=False)
    if 'one short in-character response' in prompt:
        return '« Je ne veux pas être mêlée à ça… mais j’ai entendu le signal mourir deux fois. »'
    if 'Return one short third-person action line' in prompt or 'Actor:' in prompt:
        return 'Le compagnon IA inspecte le panneau latéral et signale une piste au groupe.'
    return 'Le MJ cadre la scène, conserve la tension, puis laisse un choix clair à la table.'


def _install_fake_provider(monkeypatch) -> None:
    def fake_sync_provider(**kwargs):
        text = _provider_payload(str(kwargs.get('user_prompt') or ''))
        return {'text': text, 'provider': kwargs.get('provider'), 'model': kwargs.get('model')}

    def fake_stream_provider(**kwargs):
        text = _provider_payload(str(kwargs.get('user_prompt') or ''))
        yield {'type': 'start', 'provider': kwargs.get('provider'), 'model': kwargs.get('model')}
        cut = max(1, len(text) // 2)
        yield {'type': 'token', 'text': text[:cut]}
        yield {'type': 'token', 'text': text[cut:]}
        yield {'type': 'done'}

    monkeypatch.setattr(providers, 'call_chat_provider', fake_sync_provider)
    monkeypatch.setattr(engine, 'call_chat_provider', fake_sync_provider)
    monkeypatch.setattr(providers, 'call_chat_provider_stream', fake_stream_provider)
    monkeypatch.setattr(engine, 'call_chat_provider_stream', fake_stream_provider)


def _active_actor(turn_loop: dict[str, Any]) -> dict[str, Any]:
    actor_id = turn_loop.get('activeActorId')
    for row in turn_loop.get('turnOrder') or []:
        if row.get('actorId') == actor_id:
            return row
    return {}


def _active_legal_action(turn_loop: dict[str, Any]) -> str:
    row = _active_actor(turn_loop)
    legal = list(row.get('legalActionIds') or [])
    for preferred in ['search', 'observe', 'interact', 'freeform', 'study', 'parley']:
        if preferred in legal:
            return preferred
    return legal[0] if legal else 'freeform'


def _resolve_pending_rolls(client: TestClient, session_id: str, sync: dict[str, Any]) -> dict[str, Any]:
    if 'turnLoop' not in sync:
        sync = _json(client.get(f'/api/play/sessions/{session_id}/sync'))
    pending = list((sync.get('turnLoop') or {}).get('pendingRolls') or [])
    for roll in pending:
        _json(client.post(f'/api/play/sessions/{session_id}/roll', json={
            'requestId': roll.get('id') or roll.get('requestId') or '',
            'actorId': roll.get('actorId') or '',
            'formula': roll.get('formula') or '1d20',
            'label': roll.get('label') or 'Jet QA déterministe',
            'visibility': roll.get('visibility') or 'public',
            'shareToHistory': True,
            'forcedRolls': [17],
        }))
        sync = _json(client.get(f'/api/play/sessions/{session_id}/sync'))
    return sync


def _advance_until_human_turn(client: TestClient, session_id: str, limit: int = 12) -> dict[str, Any]:
    sync = _json(client.get(f'/api/play/sessions/{session_id}/sync'))
    for _ in range(limit):
        turn_loop = sync.get('turnLoop') or {}
        row = _active_actor(turn_loop)
        if not row.get('isAutomatable'):
            return sync
        advanced = _json(client.post(f'/api/play/sessions/{session_id}/advance-ai', json={'steps': 1}))
        sync = advanced.get('state') or advanced
        sync = _resolve_pending_rolls(client, session_id, sync)
    raise AssertionError('QA could not reach a human turn after automating AI actors.')


def test_v271_full_provider_lobby_generation_turn_corridor_reaches_round_two(monkeypatch) -> None:
    _install_fake_provider(monkeypatch)
    client = TestClient(app)

    validation = _json(client.post('/api/play/provider/validate', json={
        'provider': 'ollama',
        'model': 'qa-local-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'worldSeed': 'v271-full-corridor',
    }))
    assert validation['ok'] is True
    assert validation['token']

    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v271 full QA corridor',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': True,
        'randomize': True,
        'joinCode': 'qa271',
        'managerCode': 'host271',
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 27171,
        'provider': 'ollama',
        'model': 'qa-local-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'providerValidationToken': validation['token'],
        'providerStreamingMode': 'enabled',
        'turnProviderStreamingMode': 'enabled',
        'asyncPreparationSpeed': 'test',
        'parameterDecisionModes': {
            'simpleCharacterProfile': 'random',
            'adversityMode': 'player_vote',
        },
        'randomCharacterCategories': ['simpleCharacterProfile'],
        'voteCategoriesAllowed': ['adversityMode'],
        'turnComputationPolicy': {
            'preGameAcceptedMinutes': 180,
            'turnSliceSeconds': 2,
            'targetVisibleWaitSeconds': 30,
            'pulseEverySlices': 1,
            'tableBufferEvents': {
                'enabled': True,
                'preferPlayerTalkFirst': True,
                'allowLowLoadSceneEvents': True,
                'tableTalkBufferEverySlices': 1,
            },
        },
    }))
    sid = created['sessionId']
    state = created['state']
    assert state['scene']['status'] == 'staged'
    assert state['lobby']['phase'] == 'world_vote'
    assert state['provider']['validationOk'] is True
    assert len(state['actors']['humans']) == 1
    assert len(state['actors']['aiPlayers']) == 2

    joined = _json(client.post(f'/api/play/sessions/{sid}/lobby/join', json={
        'seatName': 'Quentin QA',
        'password': 'qa271',
        'bio': 'Joueur humain de QA, prudent mais actif.',
    }))
    seat_id = joined['joinedSeatId']
    assert joined['lobby']['joinedSeats'] == 1

    voted_world = _json(client.post(f'/api/play/sessions/{sid}/lobby/vote', json={
        'seatId': seat_id,
        'category': 'world',
        'optionId': 'fantasy_realm',
    }))
    assert voted_world['lobby']['votes']['world'][seat_id] == 'fantasy_realm'
    _json(client.post(f'/api/play/sessions/{sid}/lobby/advance', json={'managerCode': 'host271', 'phase': 'rules_vote'}))
    voted_rules = _json(client.post(f'/api/play/sessions/{sid}/lobby/vote', json={
        'seatId': seat_id,
        'category': 'ruleset',
        'optionId': 'fiction_first',
    }))
    assert voted_rules['lobby']['votes']['ruleset'][seat_id] == 'fiction_first'
    _json(client.post(f'/api/play/sessions/{sid}/lobby/vote', json={
        'seatId': seat_id,
        'category': 'adversityMode',
        'optionId': 'optional',
    }))
    _json(client.post(f'/api/play/sessions/{sid}/lobby/advance', json={'managerCode': 'host271', 'phase': 'character_build'}))
    ready = _json(client.post(f'/api/play/sessions/{sid}/lobby/ready', json={'seatId': seat_id, 'ready': True}))
    assert ready['lobby']['readySeats'] == 1

    prep = _json(client.post(f'/api/play/sessions/{sid}/preparation/tick', json={'forceComplete': True}))
    assert prep['asyncPreparation']['status'] == 'done'
    assert prep['asyncPreparation']['percent'] == 100
    assert prep['asyncPreparation'].get('providerRecovery', {}).get('needed') is not True

    _json(client.post(f'/api/play/sessions/{sid}/lobby/advance', json={'managerCode': 'host271', 'phase': 'ready_check'}))
    opened = _json(client.post(f'/api/play/sessions/{sid}/lobby/advance', json={'managerCode': 'host271', 'phase': 'in_play'}))
    assert opened['lobby']['phase'] == 'in_play'

    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    assert sync['turnStreaming']['enabled'] is True
    assert sync['turnLoop']['round'] == 1
    assert sync['tableNarrative']['feed']

    sync = _advance_until_human_turn(client, sid)
    human_actor = _active_actor(sync['turnLoop'])
    human_actor_id = human_actor['actorId']
    assert human_actor.get('kind') == 'human' or human_actor.get('bucket') == 'humans'
    same_actor_before = sync['turnLoop']['activeActorId']

    spoken = _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': human_actor_id,
        'text': 'Je m’adresse au compagnon IA et au témoin : « On se calme, chacun dit ce qu’il a entendu avant la panne. »',
        'expressionClass': 'roleplay_utterance',
    }))
    assert spoken['state']['runtimeTurnState']['activeActorId'] == same_actor_before
    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    assert sync['turnLoop']['activeActorId'] == same_actor_before
    assert sync['turnLoop']['conversationLoop']['lastBeat']
    assert sync['turnLoop']['turnComputation']['completedCount'] >= 1
    assert any(row.get('kind') == 'table_buffer_event' for row in sync['tableNarrative']['feed'])

    action_id = _active_legal_action(sync['turnLoop'])
    _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': human_actor_id,
        'actionId': action_id,
        'text': 'Je transforme la discussion en action concrète : je vérifie la source du brouillage et je montre le panneau aux autres.',
    }))
    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    sync = _resolve_pending_rolls(client, sid, sync)

    seen_round_two = sync['turnLoop']['round'] >= 2
    for _ in range(24):
        if seen_round_two:
            break
        sync = _resolve_pending_rolls(client, sid, sync)
        turn_loop = sync['turnLoop']
        if turn_loop.get('round', 1) >= 2:
            seen_round_two = True
            break
        row = _active_actor(turn_loop)
        if row.get('isAutomatable'):
            advanced = _json(client.post(f'/api/play/sessions/{sid}/advance-ai', json={'steps': 1}))
            sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
            continue
        _json(client.post(f'/api/play/sessions/{sid}/turn/skip', json={
            'actorId': turn_loop.get('activeActorId') or '',
            'reason': 'QA avance jusqu’au deuxième round après avoir validé parole, action et génération.',
        }))
        sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))

    final = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    assert final['turnLoop']['round'] >= 2
    assert final['turnLoop']['turnComputation']['completedCount'] >= 1
    assert final['turnLoop']['turnComputation']['hiddenRegie']['tableNarrativeHiddenByDefault'] is True
    assert final['turnLoop']['turnComputation']['tableBufferEvents']['manifest']['version'] == 'table_buffer_events_v1'
    assert any(event.get('kind') == 'turn_token' for event in final['turnStream']['events'])
    assert any(row.get('kind') == 'table_buffer_event' for row in final['tableNarrative']['feed'])


def test_v271_docs_record_full_launch_corridor_qa() -> None:
    report = (ROOT / 'v271_full_launch_corridor_turn2_qa_pass_report.md').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_full_launch_corridor_turn2_qa_guide.md').read_text(encoding='utf-8')
    notebook = (ROOT / 'docs' / 'jdr_lab_notebook.md').read_text(encoding='utf-8')
    assert 'provider → lobby → préparation → in_play → tour 2' in report
    assert '/api/play/sessions/{sessionId}/lobby/advance' in guide
    assert 'v271' in notebook
