from __future__ import annotations

import json
import os
import sys
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v278_provider_effects.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from db.database import get_db, init_db
from db.projects import create_project
from db.sessions import create_session, get_session, update_session_workspace_state
import branch_demo.engine as engine
import branch_demo.providers as providers
import branch_demo.session_authority as authority
from branch_demo.provider_effect_runtime import ProviderEffectConflict
from branch_demo.session_authority import execute_authoritative_command, issue_capability


@pytest.fixture(autouse=True)
def clean_db(monkeypatch: pytest.MonkeyPatch) -> None:
    TEST_DB.unlink(missing_ok=True)
    init_db()
    monkeypatch.setattr(authority, 'SESSION_AUTHORITY_BOOT_ID', f'boot-{uuid.uuid4().hex}')
    yield


def _session() -> tuple[str, dict]:
    project = create_project('v278 provider effect test')
    row = create_session(project['id'], json.dumps({'phase': 'before', 'history': []}))
    capability = issue_capability(row['id'], role='operator')
    return row['id'], capability


def _provider_kwargs(*, user_prompt: str = 'durable prompt secret-v278') -> dict:
    return {
        'provider': 'ollama',
        'model': 'qa-model',
        'system_prompt': 'system-v278',
        'user_prompt': user_prompt,
        'temperature': 0.2,
        'base_url': 'http://127.0.0.1:11434',
        'api_key_env': '',
        'timeout_seconds': 7.0,
        'max_tokens': 64,
    }


def _effects(session_id: str, command_id: str) -> list[dict]:
    conn = get_db()
    try:
        rows = conn.execute(
            '''SELECT * FROM provider_effects WHERE session_id = ? AND command_id = ? ORDER BY effect_index ASC''',
            (session_id, command_id),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _events(session_id: str, command_id: str) -> list[dict]:
    conn = get_db()
    try:
        rows = conn.execute(
            'SELECT * FROM session_events WHERE session_id = ? AND command_id = ? ORDER BY revision',
            (session_id, command_id),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def test_v278_completed_provider_response_replays_after_process_crash_without_second_call(monkeypatch: pytest.MonkeyPatch) -> None:
    sid, cap = _session()
    command_id = 'v278-crash-after-response-0001'
    raw_calls: list[str] = []

    def fake_provider(**kwargs):
        raw_calls.append(str(kwargs.get('user_prompt') or ''))
        return {'text': 'Réponse durable exacte v278', 'provider': 'qa', 'model': 'qa-model'}

    with patch.object(providers, 'call_chat_provider', fake_provider):
        def crash_after_provider():
            result = engine.call_chat_provider(**_provider_kwargs())
            assert result['text'] == 'Réponse durable exacte v278'
            update_session_workspace_state(sid, json.dumps({'phase': 'mutated-before-crash'}))
            raise SystemExit('simulated process death after durable provider response')

        with pytest.raises(SystemExit):
            execute_authoritative_command(
                sid,
                command_id=command_id,
                expected_revision=0,
                capability_token=cap['token'],
                command_type='AdvanceAI',
                required_scope='command:advance_ai',
                effect_kind='ai_turn',
                handler=crash_after_provider,
            )

        before_retry = _effects(sid, command_id)
        provider_row = next(row for row in before_retry if int(row['effect_index']) == 1)
        assert provider_row['status'] == 'completed'
        assert len(raw_calls) == 1
        assert json.loads(get_session(sid)['workspace_state'])['phase'] == 'mutated-before-crash'

        # A new process boot id makes the old command lease immediately orphaned.
        monkeypatch.setattr(authority, 'SESSION_AUTHORITY_BOOT_ID', f'restarted-{uuid.uuid4().hex}')
        recovered = authority.recover_stale_session_work(sid, capability_token=cap['token'])
        assert recovered['recovered'] is True
        assert recovered['previousActiveCommandId'] == command_id

        def retry_handler():
            result = engine.call_chat_provider(**_provider_kwargs())
            return {'providerText': result['text'], 'workspace': json.loads(get_session(sid)['workspace_state'])}

        result = execute_authoritative_command(
            sid,
            command_id=command_id,
            expected_revision=0,
            capability_token=cap['token'],
            command_type='AdvanceAI',
            required_scope='command:advance_ai',
            effect_kind='ai_turn',
            handler=retry_handler,
        )

    assert result['providerText'] == 'Réponse durable exacte v278'
    assert result['workspace']['phase'] == 'before'
    assert result['authority']['revision'] == 1
    assert len(raw_calls) == 1, 'completed provider output must be replayed, not called twice'
    provider_row = next(row for row in _effects(sid, command_id) if int(row['effect_index']) == 1)
    assert provider_row['status'] == 'applied'
    assert provider_row['attempt_count'] == 1
    assert provider_row['replay_count'] == 1
    assert provider_row['applied_revision'] == 1
    assert len(_events(sid, command_id)) == 1


def test_v278_crash_during_provider_call_becomes_interrupted_then_reissues_once(monkeypatch: pytest.MonkeyPatch) -> None:
    sid, cap = _session()
    command_id = 'v278-crash-during-provider-0001'
    raw_calls = [0]

    def unstable_provider(**kwargs):
        raw_calls[0] += 1
        if raw_calls[0] == 1:
            raise SystemExit('simulated process death while provider request is in flight')
        return {'text': 'second attempt survived', 'provider': 'qa', 'model': 'qa-model'}

    with patch.object(providers, 'call_chat_provider', unstable_provider):
        with pytest.raises(SystemExit):
            execute_authoritative_command(
                sid,
                command_id=command_id,
                expected_revision=0,
                capability_token=cap['token'],
                command_type='AdvanceAI',
                required_scope='command:advance_ai',
                effect_kind='ai_turn',
                handler=lambda: {'provider': engine.call_chat_provider(**_provider_kwargs())},
            )

        running = next(row for row in _effects(sid, command_id) if int(row['effect_index']) == 1)
        assert running['status'] == 'running'
        assert raw_calls[0] == 1

        monkeypatch.setattr(authority, 'SESSION_AUTHORITY_BOOT_ID', f'restarted-{uuid.uuid4().hex}')
        result = execute_authoritative_command(
            sid,
            command_id=command_id,
            expected_revision=0,
            capability_token=cap['token'],
            command_type='AdvanceAI',
            required_scope='command:advance_ai',
            effect_kind='ai_turn',
            handler=lambda: {'provider': engine.call_chat_provider(**_provider_kwargs())},
        )

    assert result['provider']['text'] == 'second attempt survived'
    assert result['authority']['revision'] == 1
    assert raw_calls[0] == 2, 'an in-flight call has uncertain completion and must be reissued'
    provider_row = next(row for row in _effects(sid, command_id) if int(row['effect_index']) == 1)
    assert provider_row['status'] == 'applied'
    assert provider_row['attempt_count'] == 2
    assert provider_row['replay_count'] == 0
    assert len(_events(sid, command_id)) == 1, 'reissue may cost twice but narrative state applies once'


def test_v278_completed_effect_refuses_replay_when_prompt_hash_changes(monkeypatch: pytest.MonkeyPatch) -> None:
    sid, cap = _session()
    command_id = 'v278-request-hash-guard-0001'
    raw_calls = [0]

    def fake_provider(**kwargs):
        raw_calls[0] += 1
        return {'text': 'stable response', 'provider': 'qa', 'model': 'qa-model'}

    with patch.object(providers, 'call_chat_provider', fake_provider):
        def crash_after_provider():
            engine.call_chat_provider(**_provider_kwargs(user_prompt='original prompt v278'))
            raise SystemExit('crash after response')

        with pytest.raises(SystemExit):
            execute_authoritative_command(
                sid,
                command_id=command_id,
                expected_revision=0,
                capability_token=cap['token'],
                command_type='AdvanceAI',
                required_scope='command:advance_ai',
                effect_kind='ai_turn',
                handler=crash_after_provider,
            )
        monkeypatch.setattr(authority, 'SESSION_AUTHORITY_BOOT_ID', f'restarted-{uuid.uuid4().hex}')
        with pytest.raises(ProviderEffectConflict):
            execute_authoritative_command(
                sid,
                command_id=command_id,
                expected_revision=0,
                capability_token=cap['token'],
                command_type='AdvanceAI',
                required_scope='command:advance_ai',
                effect_kind='ai_turn',
                handler=lambda: {'provider': engine.call_chat_provider(**_provider_kwargs(user_prompt='changed prompt v278'))},
            )

    assert raw_calls[0] == 1
    assert int(get_session(sid)['revision']) == 0
    provider_row = next(row for row in _effects(sid, command_id) if int(row['effect_index']) == 1)
    assert provider_row['status'] == 'completed'
    assert provider_row['attempt_count'] == 1


def test_v278_completed_stream_replays_exact_events_after_crash(monkeypatch: pytest.MonkeyPatch) -> None:
    sid, cap = _session()
    command_id = 'v278-stream-replay-0001'
    raw_stream_calls = [0]

    def fake_stream(**kwargs):
        raw_stream_calls[0] += 1
        yield {'type': 'start', 'provider': 'qa', 'model': 'qa-model'}
        yield {'type': 'token', 'text': 'Bonjour '}
        yield {'type': 'token', 'text': 'monde'}
        yield {'type': 'done'}

    with patch.object(providers, 'call_chat_provider_stream', fake_stream):
        def crash_after_stream():
            events = list(engine.call_chat_provider_stream(**_provider_kwargs()))
            assert ''.join(e.get('text', '') for e in events) == 'Bonjour monde'
            raise SystemExit('crash after completed stream')

        with pytest.raises(SystemExit):
            execute_authoritative_command(
                sid,
                command_id=command_id,
                expected_revision=0,
                capability_token=cap['token'],
                command_type='AdvanceAI',
                required_scope='command:advance_ai',
                effect_kind='ai_turn',
                handler=crash_after_stream,
            )
        monkeypatch.setattr(authority, 'SESSION_AUTHORITY_BOOT_ID', f'restarted-{uuid.uuid4().hex}')
        result = execute_authoritative_command(
            sid,
            command_id=command_id,
            expected_revision=0,
            capability_token=cap['token'],
            command_type='AdvanceAI',
            required_scope='command:advance_ai',
            effect_kind='ai_turn',
            handler=lambda: {'events': list(engine.call_chat_provider_stream(**_provider_kwargs()))},
        )

    assert raw_stream_calls[0] == 1
    assert ''.join(e.get('text', '') for e in result['events']) == 'Bonjour monde'
    provider_row = next(row for row in _effects(sid, command_id) if int(row['effect_index']) == 1)
    assert provider_row['transport'] == 'stream'
    assert provider_row['status'] == 'applied'
    assert provider_row['replay_count'] == 1


def test_v278_diagnostics_keep_prompts_out_of_request_metadata_and_hide_result_body() -> None:
    sid, cap = _session()
    command_id = 'v278-diagnostic-redaction-0001'
    prompt_secret = 'PROMPT_SECRET_SHOULD_NOT_APPEAR_V278'
    response_secret = 'MODEL_SECRET_SHOULD_NOT_APPEAR_IN_DIAGNOSTICS_V278'

    def fake_provider(**kwargs):
        return {'text': response_secret, 'provider': 'qa', 'model': 'qa-model'}

    with patch.object(providers, 'call_chat_provider', fake_provider):
        execute_authoritative_command(
            sid,
            command_id=command_id,
            expected_revision=0,
            capability_token=cap['token'],
            command_type='AdvanceAI',
            required_scope='command:advance_ai',
            effect_kind='ai_turn',
            handler=lambda: {'text': engine.call_chat_provider(**_provider_kwargs(user_prompt=prompt_secret))['text']},
        )

    rows = _effects(sid, command_id)
    provider_row = next(row for row in rows if int(row['effect_index']) == 1)
    assert prompt_secret not in str(provider_row['request_json'])
    assert json.loads(provider_row['request_json'])['userPromptChars'] == len(prompt_secret)
    assert response_secret in str(provider_row['result_json']), 'local durable DB must retain exact replay material'

    diagnostics = authority.command_diagnostics(sid)
    rendered = json.dumps(diagnostics, ensure_ascii=False)
    assert prompt_secret not in rendered
    assert response_secret not in rendered
    assert diagnostics['providerEffectSummary']['applied'] >= 1


def test_v278_handled_stream_failure_and_sync_fallback_replay_without_new_provider_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    sid, cap = _session()
    command_id = 'v278-fallback-replay-0001'
    stream_calls = [0]
    sync_calls = [0]

    def failing_stream(**kwargs):
        stream_calls[0] += 1
        raise providers.ProviderCallError('stream handshake unavailable')
        yield  # pragma: no cover

    def sync_provider(**kwargs):
        sync_calls[0] += 1
        return {'text': 'sync fallback durable', 'provider': 'qa', 'model': 'qa-model'}

    def flow(crash: bool):
        try:
            list(engine.call_chat_provider_stream(**_provider_kwargs()))
        except providers.ProviderCallError:
            pass
        result = engine.call_chat_provider(**_provider_kwargs())
        if crash:
            raise SystemExit('crash after successful fallback')
        return {'text': result['text']}

    with patch.object(providers, 'call_chat_provider_stream', failing_stream), patch.object(providers, 'call_chat_provider', sync_provider):
        with pytest.raises(SystemExit):
            execute_authoritative_command(
                sid,
                command_id=command_id,
                expected_revision=0,
                capability_token=cap['token'],
                command_type='AdvanceAI',
                required_scope='command:advance_ai',
                effect_kind='ai_turn',
                handler=lambda: flow(True),
            )

        first_rows = _effects(sid, command_id)
        stream_row = next(row for row in first_rows if int(row['effect_index']) == 1)
        sync_row = next(row for row in first_rows if int(row['effect_index']) == 2)
        assert stream_row['status'] == 'handled_failure'
        assert sync_row['status'] == 'completed'

        monkeypatch.setattr(authority, 'SESSION_AUTHORITY_BOOT_ID', f'restarted-{uuid.uuid4().hex}')
        result = execute_authoritative_command(
            sid,
            command_id=command_id,
            expected_revision=0,
            capability_token=cap['token'],
            command_type='AdvanceAI',
            required_scope='command:advance_ai',
            effect_kind='ai_turn',
            handler=lambda: flow(False),
        )

    assert result['text'] == 'sync fallback durable'
    assert stream_calls[0] == 1
    assert sync_calls[0] == 1
    rows = _effects(sid, command_id)
    stream_row = next(row for row in rows if int(row['effect_index']) == 1)
    sync_row = next(row for row in rows if int(row['effect_index']) == 2)
    assert stream_row['status'] == 'handled_failure'
    assert stream_row['replay_count'] == 1
    assert sync_row['status'] == 'applied'
    assert sync_row['replay_count'] == 1
    assert len(_events(sid, command_id)) == 1
