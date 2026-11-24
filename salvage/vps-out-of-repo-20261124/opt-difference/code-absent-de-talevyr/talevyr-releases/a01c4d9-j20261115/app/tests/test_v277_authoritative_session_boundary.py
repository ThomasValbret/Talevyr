from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v277_authority.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from main import app
import branch_demo.engine as engine
import branch_demo.providers as providers
from branch_demo.session_authority import AuthorityConflict, execute_authoritative_command, issue_capability
from db.database import init_db


@pytest.fixture(autouse=True)
def clean_db() -> None:
    TEST_DB.unlink(missing_ok=True)
    init_db()
    yield


def _fake_provider_factory(*, fail_ai_once: list[bool] | None = None, calls: list[str] | None = None):
    calls = calls if calls is not None else []

    def fake_provider(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        calls.append(prompt)
        if 'Provider validation probe' in prompt or 'Probe de récupération' in prompt:
            return {'text': 'OK', 'provider': 'qa', 'model': 'qa-model'}
        if '[CLARITY_GATE_STAGE_1]' in prompt:
            source = prompt.rsplit('Input:\n', 1)[-1].split('\nReturn exactly', 1)[0].strip().lower()
            if source in {'ça.', 'ça', 'là.', 'là'}:
                return {
                    'text': 'VERDICT: UNCLEAR\nCONFIDENCE: 0.99\nREASON: référent absent\nQUESTION: Peux-tu nommer précisément ce que tu veux examiner ?',
                    'provider': 'qa',
                    'model': 'qa-model',
                }
            return {'text': 'VERDICT: CLEAR\nCONFIDENCE: 0.98\nREASON: intention explicite\nQUESTION:', 'provider': 'qa', 'model': 'qa-model'}
        if '[CLARITY_GATE_STAGE_2]' in prompt:
            original = prompt.rsplit('Original input:\n', 1)[-1].split('\nReturn one concise', 1)[0].strip()
            return {'text': f'UNDERSTOOD: {original}', 'provider': 'qa', 'model': 'qa-model'}
        if 'Return one short third-person action line' in prompt:
            if fail_ai_once and fail_ai_once[0]:
                fail_ai_once[0] = False
                raise RuntimeError('injected provider timeout before AI action commit')
            actor_name = prompt.split('Actor:', 1)[1].splitlines()[0].strip() if 'Actor:' in prompt else 'Compagnon'
            if actor_name == 'Bram':
                text = 'Bram vérifie prudemment la structure du mécanisme et protège la retraite du groupe.'
            elif actor_name == 'Sable':
                text = 'Sable contourne le mécanisme, cherche le passage secret et prend de l’avance vers l’artefact.'
            else:
                text = f'{actor_name} agit selon son objectif propre et garde sa position.'
            return {'text': text, 'provider': 'qa', 'model': 'qa-model'}
        if 'one short in-character response' in prompt:
            return {'text': 'Je reformule ce que j’ai compris avant d’agir.', 'provider': 'qa', 'model': 'qa-model'}
        return {
            'text': 'Le MJ confirme la conséquence, maintient les faits établis et rend la main au prochain acteur.',
            'provider': 'qa',
            'model': 'qa-model',
        }

    return fake_provider


def _native_ai_roster(count: int, seed: int):
    # Lot 5 intentionally rejects old unvalidated sheets. Keep the same test
    # identities/secrets, with real current-format imported characters.
    from branch_demo.characters import generate_characters
    from branch_demo.content import resolve_selection
    rows = generate_characters(world_pack=resolve_selection('worlds', None),
        ruleset_pack=resolve_selection('rulesets', None), count=max(1,count), role_type='ai', seed=seed)
    for row, identity in zip(rows, [('ai_bram','Bram','protect-group-secret-v277'),
                                  ('ai_sable','Sable','artifact-before-bram-secret-v277')]):
        row.update(id=identity[0], name=identity[1], privateObjective=identity[2])
    return rows[:count]


def _validated_bootstrap(client: TestClient, *, humans: int = 1, ai: int = 0, seed: int = 27701) -> dict[str, Any]:
    validation = client.post('/api/play/provider/validate', json={
        'provider': 'ollama',
        'model': 'qa-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'apiKeyEnv': '',
        'worldSeed': f'v277-{seed}',
    })
    assert validation.status_code == 200, validation.text
    token = validation.json()['token']
    created = client.post('/api/play/bootstrap', json={
        'campaignName': f'Graphwrite-RPG v277 {seed}',
        'humanPlayers': humans,
        'aiPlayers': ai,
        'aiCharacterRoster': _native_ai_roster(ai, seed),
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': seed,
        'provider': 'ollama',
        'model': 'qa-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'providerValidationToken': token,
        'providerValidationOk': True,
        'joinCode': f'join{seed}',
        'managerCode': f'manager{seed}',
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
        'clarificationPolicy': {'enabled': True, 'maxAttempts': 3, 'skipVoteMode': 'majority'},
    })
    assert created.status_code == 200, created.text
    return created.json()


def _join(client: TestClient, created: dict[str, Any], actor_id: str, name: str = 'Alice') -> dict[str, Any]:
    sid = created['sessionId']
    joined = client.post(f'/api/play/sessions/{sid}/lobby/join', json={
        'seatName': name,
        'password': created['joinCode'],
        'actorId': actor_id,
    })
    assert joined.status_code == 200, joined.text
    return joined.json()


def _command(
    client: TestClient,
    sid: str,
    path: str,
    payload: dict[str, Any],
    *,
    token: str,
    revision: int,
    command_id: str,
    expected_status: int = 200,
) -> tuple[Any, int]:
    response = client.post(
        f'/api/play/sessions/{sid}/{path}',
        json=payload,
        headers={
            'X-Table-Capability': token,
            'X-Expected-Revision': str(revision),
            'X-Command-Id': command_id,
        },
    )
    assert response.status_code == expected_status, response.text
    if expected_status != 200:
        return response, revision
    data = response.json()
    return data, int((data.get('authority') or {}).get('revision') or revision)


def test_v277_capabilities_redaction_idempotence_stale_revision_and_actor_spoofing() -> None:
    calls: list[str] = []
    fake = _fake_provider_factory(calls=calls)
    with patch.object(engine, 'call_chat_provider', fake), patch.object(providers, 'call_chat_provider', fake):
        client = TestClient(app)
        created = _validated_bootstrap(client, humans=2, ai=0, seed=27711)
        sid = created['sessionId']
        actors = [row['id'] for row in created['state']['actors']['humans']]
        joined = _join(client, created, actors[0], 'Alice')
        player_token = joined['playerCapability']['token']
        seat_id = joined['joinedSeatId']
        revision = int(joined['authority']['revision'])

        # Public lobby no longer returns party/manager secrets.
        lobby = client.get(f'/api/play/sessions/{sid}/lobby')
        assert lobby.status_code == 200
        lobby_text = lobby.text
        assert created['joinCode'] not in lobby_text
        assert created['managerCode'] not in lobby_text

        assert client.get(f'/api/play/sessions/{sid}').status_code == 401
        assert client.get(f'/api/play/sessions/{sid}', headers={'X-Table-Capability': player_token}).status_code == 403
        assert client.get(f'/api/play/sessions/{sid}/view', params={'actorId': actors[0], 'seatId': seat_id}).status_code == 401
        view = client.get(
            f'/api/play/sessions/{sid}/view',
            params={'actorId': actors[0], 'seatId': seat_id},
            headers={'X-Table-Capability': player_token},
        )
        assert view.status_code == 200, view.text
        assert created['managerCode'] not in view.text
        assert created['joinCode'] not in view.text

        # Actor identity cannot be claimed by payload alone once a seat capability exists.
        spoof = client.post(
            f'/api/play/sessions/{sid}/action',
            json={'actorId': actors[1], 'text': 'Je prends le tour de l’autre joueur.'},
            headers={
                'X-Table-Capability': player_token,
                'X-Expected-Revision': str(revision),
                'X-Command-Id': 'v277-spoof-actor-0001',
            },
        )
        assert spoof.status_code == 403, spoof.text

        result, revision_after = _command(
            client,
            sid,
            'action',
            {'actorId': actors[0], 'text': 'J’examine le mécanisme sans le toucher.', 'expressionClass': 'declared_intent'},
            token=player_token,
            revision=revision,
            command_id='v277-idempotent-action-0001',
        )
        history_count = len(result['state']['history'])
        assert revision_after == revision + 1

        duplicate, duplicate_revision = _command(
            client,
            sid,
            'action',
            {'actorId': actors[0], 'text': 'J’examine le mécanisme sans le toucher.', 'expressionClass': 'declared_intent'},
            token=player_token,
            revision=revision,
            command_id='v277-idempotent-action-0001',
        )
        assert duplicate['authority']['duplicate'] is True
        assert duplicate_revision == revision_after
        assert len(duplicate['state']['history']) == history_count

        stale, _ = _command(
            client,
            sid,
            'action',
            {'actorId': actors[0], 'text': 'Cette commande part d’une vieille révision.'},
            token=player_token,
            revision=revision,
            command_id='v277-stale-action-0002',
            expected_status=409,
        )
        assert 'stale session revision' in stale.text


def test_v277_concurrent_commands_cannot_silently_overwrite_each_other() -> None:
    created = engine.create_game_session({
        'campaignName': 'v277 concurrency',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'human_gm',
        'seed': 27712,
        'customPromptBundle': {'clockTarget': 30},
    })
    sid = created['sessionId']
    actor_id = created['state']['actors']['humans'][0]['id']
    cap = issue_capability(sid, role='operator')

    def run(command_id: str):
        def handler():
            time.sleep(0.08)
            return engine.skip_current_turn(sid, actor_id=actor_id, reason=command_id)

        return execute_authoritative_command(
            sid,
            command_id=command_id,
            expected_revision=0,
            capability_token=cap['token'],
            command_type='SkipTurn',
            required_scope='command:skip_turn',
            actor_id=actor_id,
            handler=handler,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run, 'v277-concurrent-command-a'), pool.submit(run, 'v277-concurrent-command-b')]
        outcomes = []
        for future in futures:
            try:
                outcomes.append(('ok', future.result()))
            except AuthorityConflict as exc:
                outcomes.append(('conflict', str(exc)))

    assert sorted(kind for kind, _ in outcomes) == ['conflict', 'ok']
    row = engine._sessions_api().get_session(sid)
    assert int(row['revision']) == 1
    state = engine.get_game_session(sid)['state']
    skip_rows = [row for row in state['history'] if 'v277-concurrent-command-' in str(row.get('text') or '')]
    assert len(skip_rows) <= 1


def test_v277_failed_provider_effect_rolls_back_and_same_command_retries_once() -> None:
    fail_once = [True]
    calls: list[str] = []
    fake = _fake_provider_factory(fail_ai_once=fail_once, calls=calls)
    with patch.object(engine, 'call_chat_provider', fake), patch.object(providers, 'call_chat_provider', fake):
        client = TestClient(app, raise_server_exceptions=False)
        created = _validated_bootstrap(client, humans=1, ai=1, seed=27713)
        sid = created['sessionId']
        human_id = created['state']['actors']['humans'][0]['id']
        ai_id = created['state']['actors']['aiPlayers'][0]['id']
        joined = _join(client, created, human_id, 'Alice')
        player_token = joined['playerCapability']['token']
        operator_token = created['operatorCapability']['token']
        revision = int(joined['authority']['revision'])

        current = engine.get_game_session(sid)['state']
        if current['runtimeTurnState']['activeActorId'] == human_id:
            skipped, revision = _command(
                client,
                sid,
                'turn/skip',
                {'actorId': human_id, 'reason': 'laisser le compagnon agir'},
                token=player_token,
                revision=revision,
                command_id='v277-skip-to-ai-0001',
            )
            current = skipped['state']
        assert current['runtimeTurnState']['activeActorId'] == ai_id

        failed = client.post(
            f'/api/play/sessions/{sid}/advance-ai',
            json={'steps': 1},
            headers={
                'X-Table-Capability': player_token,
                'X-Expected-Revision': str(revision),
                'X-Command-Id': 'v277-provider-retry-0001',
            },
        )
        assert failed.status_code == 500
        row = engine._sessions_api().get_session(sid)
        assert int(row['revision']) == revision
        after_fail = engine.get_game_session(sid)['state']
        assert after_fail['runtimeTurnState']['activeActorId'] == ai_id
        assert not any((row.get('details') or {}).get('messageClass') == 'ai_turn_action' for row in after_fail['history'])

        retried, revision2 = _command(
            client,
            sid,
            'advance-ai',
            {'steps': 1},
            token=player_token,
            revision=revision,
            command_id='v277-provider-retry-0001',
        )
        ai_rows = [row for row in retried['state']['history'] if (row.get('details') or {}).get('messageClass') == 'ai_turn_action']
        assert len(ai_rows) == 1
        assert revision2 == revision + 1

        duplicate, duplicate_revision = _command(
            client,
            sid,
            'advance-ai',
            {'steps': 1},
            token=player_token,
            revision=revision,
            command_id='v277-provider-retry-0001',
        )
        assert duplicate['authority']['duplicate'] is True
        assert duplicate_revision == revision2
        duplicate_rows = [row for row in duplicate['state']['history'] if (row.get('details') or {}).get('messageClass') == 'ai_turn_action']
        assert len(duplicate_rows) == 1

        diagnostics = client.get(
            f'/api/play/sessions/{sid}/authority/diagnostics',
            headers={'X-Table-Capability': operator_token},
        )
        assert diagnostics.status_code == 200, diagnostics.text
        effect = next(row for row in diagnostics.json()['effects'] if row['command_id'] == 'v277-provider-retry-0001')
        command = next(row for row in diagnostics.json()['commands'] if row['command_id'] == 'v277-provider-retry-0001')
        assert effect['status'] == 'completed'
        assert effect['attempt_count'] == 2
        assert command['status'] == 'completed'
        assert command['attempt_count'] == 2


def test_v277_representative_one_human_two_ai_gm_reaches_round_five_roll_save_and_restart() -> None:
    calls: list[str] = []
    fake = _fake_provider_factory(calls=calls)
    with patch.object(engine, 'call_chat_provider', fake), patch.object(providers, 'call_chat_provider', fake):
        client = TestClient(app)
        created = _validated_bootstrap(client, humans=1, ai=2, seed=27714)
        sid = created['sessionId']
        human_id = created['state']['actors']['humans'][0]['id']
        joined = _join(client, created, human_id, 'Alice')
        player_token = joined['playerCapability']['token']
        operator_token = created['operatorCapability']['token']
        seat_id = joined['joinedSeatId']
        revision = int(joined['authority']['revision'])

        # Real v276 clarification state machine is crossed before any consequence.
        unclear, revision = _command(
            client,
            sid,
            'action',
            {'actorId': human_id, 'text': 'Ça.', 'expressionClass': 'declared_intent'},
            token=player_token,
            revision=revision,
            command_id='v277-round5-clarify-0001',
        )
        assert unclear['clarification']['status'] == 'awaiting_repeat'
        assert 'clarificationRuntime' not in unclear['state']
        assert unclear['state']['scene']['round'] == 1
        clear, revision = _command(
            client,
            sid,
            'action',
            {'actorId': human_id, 'text': 'J’examine précisément le verrou noir sans le forcer.', 'actionId': 'freeform', 'expressionClass': 'declared_intent'},
            token=player_token,
            revision=revision,
            command_id='v277-round5-clarify-0002',
        )
        # Inspect canonical state on the server; player command receipts are deliberately limited.
        state = engine._load_session_state(sid)
        assert state['clarificationRuntime']['pending'] is None

        pending = engine._pending_roll_requests(state)
        if pending:
            checked, revision = _command(client, sid, 'roll', {'actorId':human_id, 'requestId':pending[0]['id']}, token=player_token, revision=revision, command_id='v277-initial-human-click')
            state = engine._load_session_state(sid)
        seq = 2
        safety = 0
        while int((state.get('runtimeTurnState') or {}).get('round') or 1) < 5:
            safety += 1
            assert safety < 40, f'round-five loop stalled scene={state.get("scene")} turn={state.get("runtimeTurnState")}'
            turn = state.get('runtimeTurnState') or {}
            active_id = str(turn.get('activeActorId') or '')
            active = engine._get_actor_by_id(state, active_id) or {}
            seq += 1
            if active.get('type') == 'human':
                data, revision = _command(
                    client,
                    sid,
                    'action',
                    {
                        'actorId': human_id,
                        'text': f'Round {turn.get("round")}: je fais un signe convenu au groupe et me place près du mur sans rien forcer.',
                        'actionId': 'freeform',
                        'expressionClass': 'declared_intent',
                    },
                    token=player_token,
                    revision=revision,
                    command_id=f'v277-round5-human-{seq:04d}',
                )
            else:
                data, revision = _command(
                    client,
                    sid,
                    'advance-ai',
                    {'steps': 1},
                    token=player_token,
                    revision=revision,
                    command_id=f'v277-round5-ai-{seq:04d}',
                )
            state = engine._load_session_state(sid)
            pending_rows = [
                row for row in ((state.get('rollArbitration') or {}).get('pendingRequests') or [])
                if isinstance(row, dict) and str(row.get('status') or 'pending') == 'pending'
            ]
            if pending_rows:
                req = pending_rows[-1]
                seq += 1
                data, revision = _command(
                    client,
                    sid,
                    'roll',
                    {
                        'actorId': str(req.get('actorId') or ''),
                        'requestId': str(req.get('id') or ''),
                        'formula': str(req.get('formula') or '1d20'),
                        'label': str(req.get('label') or 'round-five continuation roll'),
                        'visibility': str(req.get('visibility') or 'public'),
                        'shareToHistory': True,
                    },
                    token=operator_token,
                    revision=revision,
                    command_id=f'v277-round5-auto-roll-{seq:04d}',
                )
                state = engine._load_session_state(sid)
            reaction = ((state.get('runtimeTurnState') or {}).get('reactionWindow') or {})
            if reaction.get('open'):
                seq += 1
                data, revision = _command(
                    client,
                    sid,
                    'reaction',
                    {'actorId': human_id, 'skip': True},
                    token=player_token,
                    revision=revision,
                    command_id=f'v277-round5-reaction-{seq:04d}',
                )
                state = engine._load_session_state(sid)

        assert int(state['runtimeTurnState']['round']) >= 5
        ai_actions = [row for row in state['history'] if (row.get('details') or {}).get('messageClass') == 'ai_turn_action']
        assert {row.get('speaker') for row in ai_actions} >= {'Bram', 'Sable'}
        bram_text = ' '.join(str(row.get('text') or '') for row in ai_actions if row.get('speaker') == 'Bram')
        sable_text = ' '.join(str(row.get('text') or '') for row in ai_actions if row.get('speaker') == 'Sable')
        assert 'prudemment' in bram_text
        assert 'passage secret' in sable_text

        view = client.get(
            f'/api/play/sessions/{sid}/view',
            params={'actorId': human_id, 'seatId': seat_id},
            headers={'X-Table-Capability': player_token},
        )
        assert view.status_code == 200, view.text
        assert 'protect-group-secret-v277' not in view.text
        assert 'artifact-before-bram-secret-v277' not in view.text
        assert created['managerCode'] not in view.text

        # Explicit GM roll request + player resolution use the same command boundary.
        seq += 1
        requested, revision = _command(
            client,
            sid,
            'roll-request',
            {
                'actorId': human_id,
                'formula': '1d20',
                'label': 'v277 significant roll',
                'visibility': 'public',
                'requestedBy': 'gm',
                'reason': 'tester la conséquence mécanique représentative',
            },
            token=operator_token,
            revision=revision,
            command_id=f'v277-round5-roll-request-{seq:04d}',
        )
        pending = (requested['state'].get('rollArbitration') or {}).get('pendingRequests') or []
        pending = [row for row in pending if row.get('status') == 'pending']
        assert pending
        req = pending[-1]
        seq += 1
        rolled, revision = _command(
            client,
            sid,
            'roll',
            {
                'actorId': human_id,
                'requestId': req['id'],
                'formula': req.get('formula') or '1d20',
                'label': req.get('label') or 'v277 roll',
                'visibility': 'public',
                'shareToHistory': True,
            },
            token=player_token,
            revision=revision,
            command_id=f'v277-round5-roll-resolve-{seq:04d}',
        )
        assert engine.get_game_view(sid, actor_id=human_id)['view']['lastOwnRoll']['requestId'] == req['id']

        seq += 1
        saved, source_revision = _command(
            client,
            sid,
            'save',
            {'slotName': 'v277 round five', 'note': 'representative authoritative gate'},
            token=operator_token,
            revision=revision,
            command_id=f'v277-round5-save-{seq:04d}',
        )
        saved_sid = saved['sessionId']
        assert saved_sid != sid
        saved_token = saved['operatorCapability']['token']
        assert int((saved.get('targetAuthority') or {}).get('revision', -1)) == 0
        assert source_revision == revision + 1

        # A new application client can resume the durable saved session with the persisted capability.
        restarted_client = TestClient(app)
        resumed = restarted_client.get(
            f'/api/play/sessions/{saved_sid}',
            headers={'X-Table-Capability': saved_token},
        )
        assert resumed.status_code == 200, resumed.text
        resumed_state = resumed.json()['state']
        assert int(resumed_state['runtimeTurnState']['round']) >= 5
        assert any(row.get('speaker') == 'Bram' for row in resumed_state['history'])
        assert any(row.get('speaker') == 'Sable' for row in resumed_state['history'])


def test_v277_docs_and_surface_contracts_exist() -> None:
    authority = (ROOT / 'branch_demo' / 'session_authority.py').read_text(encoding='utf-8')
    router = (ROOT / 'branch_demo' / 'router.py').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'session_commands' in (ROOT / 'db' / 'database.py').read_text(encoding='utf-8')
    assert 'provider_effects' in (ROOT / 'db' / 'database.py').read_text(encoding='utf-8')
    assert 'session_capabilities' in (ROOT / 'db' / 'database.py').read_text(encoding='utf-8')
    assert 'execute_authoritative_command' in authority
    assert "X-Expected-Revision" in router
    assert '/authority/diagnostics' in router
    assert 'graphwrite_rpg_player_capability' in table_js
    assert 'params.delete(\'joinCode\')' in table_js
    assert (ROOT / 'GraphwriteRPGLauncher.py').exists()
    assert (ROOT / 'GraphwriteRPGLauncher.sh').exists()
    assert (ROOT / 'GraphwriteRPGLauncher.bat').exists()
