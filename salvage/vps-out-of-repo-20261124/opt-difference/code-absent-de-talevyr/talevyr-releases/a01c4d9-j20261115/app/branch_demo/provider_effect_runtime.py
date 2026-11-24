from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Iterator

from db.database import get_db
from branch_demo.providers import ProviderCallError


DEFAULT_PROVIDER_EFFECT_LEASE_SECONDS = 180
PROVIDER_EFFECT_BOOT_ID = uuid.uuid4().hex


class ProviderEffectError(RuntimeError):
    """Base error for the durable provider-effect ledger."""


class ProviderEffectConflict(ProviderEffectError):
    """Raised when the same durable effect slot is reused with different input."""


class ProviderEffectInProgress(ProviderEffectError):
    """Raised when another live attempt still owns the same provider-effect slot."""


@dataclass
class ProviderEffectCommandContext:
    session_id: str
    command_id: str
    command_type: str
    effect_group: str = ''
    _ordinal: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def next_effect(self, transport: str) -> tuple[int, str]:
        with self._lock:
            self._ordinal += 1
            ordinal = self._ordinal
        group = (self.effect_group or self.command_type or 'provider').strip().replace(' ', '_')
        return ordinal, f'{group}:provider:{ordinal:03d}:{transport}'


_EFFECT_CONTEXT: ContextVar[ProviderEffectCommandContext | None] = ContextVar('graphwrite_rpg_provider_effect_context', default=None)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _parse_sqlite_utc(value: str | None) -> datetime | None:
    raw = str(value or '').strip()
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace(' ', 'T')).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _json_dumps(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _request_material(kwargs: dict[str, Any]) -> dict[str, Any]:
    # The hash covers the full prompts so a retry cannot silently replay a result
    # against different input. Diagnostics persist only hashes/lengths, not prompt
    # bodies or API-key values.
    return {
        'provider': str(kwargs.get('provider') or ''),
        'model': str(kwargs.get('model') or ''),
        'system_prompt': str(kwargs.get('system_prompt') or ''),
        'user_prompt': str(kwargs.get('user_prompt') or ''),
        'temperature': kwargs.get('temperature'),
        'base_url': str(kwargs.get('base_url') or ''),
        'api_key_env': str(kwargs.get('api_key_env') or ''),
        'timeout_seconds': kwargs.get('timeout_seconds'),
        'max_tokens': kwargs.get('max_tokens'),
    }


def _safe_request_metadata(kwargs: dict[str, Any], *, transport: str, ordinal: int) -> dict[str, Any]:
    system_prompt = str(kwargs.get('system_prompt') or '')
    user_prompt = str(kwargs.get('user_prompt') or '')
    return {
        'transport': transport,
        'effectIndex': ordinal,
        'provider': str(kwargs.get('provider') or ''),
        'model': str(kwargs.get('model') or ''),
        'baseUrl': str(kwargs.get('base_url') or ''),
        'apiKeyEnv': str(kwargs.get('api_key_env') or ''),
        'temperature': kwargs.get('temperature'),
        'timeoutSeconds': kwargs.get('timeout_seconds'),
        'maxTokens': kwargs.get('max_tokens'),
        'systemPromptSha256': _sha256_text(system_prompt),
        'systemPromptChars': len(system_prompt),
        'userPromptSha256': _sha256_text(user_prompt),
        'userPromptChars': len(user_prompt),
    }


def _effect_request_hash(kwargs: dict[str, Any]) -> str:
    return _sha256_text(_json_dumps(_request_material(kwargs)))


def _response_hash(result: Any) -> str:
    return _sha256_text(_json_dumps(result))


@contextmanager
def provider_effect_command_scope(*, session_id: str, command_id: str, command_type: str, effect_group: str = ''):
    context = ProviderEffectCommandContext(
        session_id=str(session_id),
        command_id=str(command_id),
        command_type=str(command_type),
        effect_group=str(effect_group or ''),
    )
    token = _EFFECT_CONTEXT.set(context)
    try:
        yield context
    finally:
        _EFFECT_CONTEXT.reset(token)


def active_provider_effect_context() -> ProviderEffectCommandContext | None:
    return _EFFECT_CONTEXT.get()


def _claim_effect(
    context: ProviderEffectCommandContext,
    *,
    effect_kind: str,
    ordinal: int,
    transport: str,
    kwargs: dict[str, Any],
    lease_seconds: int = DEFAULT_PROVIDER_EFFECT_LEASE_SECONDS,
) -> tuple[str, dict[str, Any] | list[Any] | None, str]:
    request_hash = _effect_request_hash(kwargs)
    safe_request = _safe_request_metadata(kwargs, transport=transport, ordinal=ordinal)
    lease_token = uuid.uuid4().hex
    effect_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f'graphwrite-rpg:{context.session_id}:{context.command_id}:{effect_kind}'))
    conn = get_db()
    try:
        conn.execute('BEGIN IMMEDIATE')
        if int(ordinal) > 1:
            conn.execute(
                '''UPDATE provider_effects
                   SET status = 'handled_failure', updated_at = datetime('now')
                   WHERE session_id = ? AND command_id = ? AND effect_index > 0 AND effect_index < ? AND status = 'failed' ''',
                (context.session_id, context.command_id, int(ordinal)),
            )
        row = conn.execute(
            '''SELECT id, status, request_hash, result_json, updated_at, lease_owner, error_text, error_type
               FROM provider_effects
               WHERE session_id = ? AND command_id = ? AND effect_kind = ?''',
            (context.session_id, context.command_id, effect_kind),
        ).fetchone()
        if row is not None:
            prior_hash = str(row['request_hash'] or '')
            if prior_hash and prior_hash != request_hash:
                raise ProviderEffectConflict(
                    f'provider effect input changed for {effect_kind}; refusing to replay a result against different prompts'
                )
            status = str(row['status'] or '')
            if status in {'completed', 'applied'} and row['result_json']:
                cached = json.loads(row['result_json'])
                conn.execute(
                    '''UPDATE provider_effects
                       SET replay_count = replay_count + 1, updated_at = datetime('now')
                       WHERE id = ?''',
                    (row['id'],),
                )
                conn.commit()
                return 'replay', cached, str(row['id'])
            if status == 'handled_failure':
                payload = {'errorType': str(row['error_type'] or ''), 'errorText': str(row['error_text'] or '')}
                conn.execute(
                    "UPDATE provider_effects SET replay_count = replay_count + 1, updated_at = datetime('now') WHERE id = ?",
                    (row['id'],),
                )
                conn.commit()
                return 'replay_failure', payload, str(row['id'])
            if status == 'running':
                updated = _parse_sqlite_utc(row['updated_at'])
                same_process = str(row['lease_owner'] or '') == PROVIDER_EFFECT_BOOT_ID
                if same_process and (updated is None or (_utcnow() - updated).total_seconds() < max(1, int(lease_seconds))):
                    raise ProviderEffectInProgress(f'provider effect {effect_kind} is already running')
                conn.execute(
                    '''UPDATE provider_effects
                       SET status = 'interrupted', error_text = ?, lease_token = '', lease_owner = '', updated_at = datetime('now')
                       WHERE id = ?''',
                    ('stale provider-effect lease recovered before retry', row['id']),
                )
        conn.execute(
            '''INSERT INTO provider_effects
               (id, session_id, command_id, effect_kind, effect_index, transport, status,
                attempt_count, request_hash, request_json, provider, model, lease_token, lease_owner,
                started_at, last_attempt_at, error_text)
               VALUES (?, ?, ?, ?, ?, ?, 'running', 1, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'), '')
               ON CONFLICT(session_id, command_id, effect_kind) DO UPDATE SET
                 effect_index = excluded.effect_index,
                 transport = excluded.transport,
                 status = 'running',
                 attempt_count = provider_effects.attempt_count + 1,
                 request_hash = excluded.request_hash,
                 request_json = excluded.request_json,
                 provider = excluded.provider,
                 model = excluded.model,
                 lease_token = excluded.lease_token,
                 lease_owner = excluded.lease_owner,
                 started_at = datetime('now'),
                 last_attempt_at = datetime('now'),
                 completed_at = NULL,
                 error_text = '',
                 error_type = '',
                 updated_at = datetime('now')''',
            (
                effect_id,
                context.session_id,
                context.command_id,
                effect_kind,
                int(ordinal),
                transport,
                request_hash,
                _json_dumps(safe_request),
                str(kwargs.get('provider') or ''),
                str(kwargs.get('model') or ''),
                lease_token,
                PROVIDER_EFFECT_BOOT_ID,
            ),
        )
        conn.commit()
        return 'execute', None, effect_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _complete_effect(effect_id: str, result: Any) -> None:
    payload = _json_dumps(result)
    conn = get_db()
    try:
        conn.execute(
            '''UPDATE provider_effects
               SET status = 'completed', result_json = ?, response_hash = ?, lease_token = '', lease_owner = '',
                   completed_at = datetime('now'), error_text = '', updated_at = datetime('now')
               WHERE id = ?''',
            (payload, _response_hash(result), effect_id),
        )
        conn.commit()
    finally:
        conn.close()


def _fail_effect(effect_id: str, error: BaseException) -> None:
    conn = get_db()
    try:
        conn.execute(
            '''UPDATE provider_effects
               SET status = 'failed', error_text = ?, error_type = ?, lease_token = '', lease_owner = '', updated_at = datetime('now')
               WHERE id = ?''',
            (str(error)[:4000], error.__class__.__name__, effect_id),
        )
        conn.commit()
    finally:
        conn.close()



def _raise_replayed_failure(payload: Any) -> None:
    row = payload if isinstance(payload, dict) else {}
    error_type = str(row.get('errorType') or '')
    message = str(row.get('errorText') or 'replayed provider failure')
    if error_type == 'TypeError':
        raise TypeError(message)
    if error_type in {'ProviderCallError', 'URLError', 'HTTPError'}:
        raise ProviderCallError(message)
    raise RuntimeError(message)

def durable_call_chat_provider(raw_call: Callable[..., dict[str, Any]], **kwargs: Any) -> dict[str, Any]:
    context = active_provider_effect_context()
    if context is None:
        return raw_call(**kwargs)
    ordinal, effect_kind = context.next_effect('sync')
    mode, cached, effect_id = _claim_effect(
        context,
        effect_kind=effect_kind,
        ordinal=ordinal,
        transport='sync',
        kwargs=kwargs,
    )
    if mode == 'replay_failure':
        _raise_replayed_failure(cached)
    if mode == 'replay':
        if isinstance(cached, dict):
            return dict(cached)
        raise ProviderEffectConflict(f'cached provider result for {effect_kind} is not an object')
    try:
        result = raw_call(**kwargs)
        if not isinstance(result, dict):
            result = {'result': result}
        # Persist the provider response before returning it to the engine. A crash
        # after this line can replay the exact response without a second provider call.
        _complete_effect(effect_id, result)
        return result
    except Exception as exc:
        _fail_effect(effect_id, exc)
        raise


def durable_call_chat_provider_stream(raw_call: Callable[..., Iterator[dict[str, Any]]], **kwargs: Any) -> Iterator[dict[str, Any]]:
    context = active_provider_effect_context()
    if context is None:
        yield from raw_call(**kwargs)
        return
    ordinal, effect_kind = context.next_effect('stream')
    mode, cached, effect_id = _claim_effect(
        context,
        effect_kind=effect_kind,
        ordinal=ordinal,
        transport='stream',
        kwargs=kwargs,
    )
    if mode == 'replay_failure':
        _raise_replayed_failure(cached)
    if mode == 'replay':
        if not isinstance(cached, list):
            raise ProviderEffectConflict(f'cached stream result for {effect_kind} is not an event list')
        for event in cached:
            if isinstance(event, dict):
                yield dict(event)
        return
    events: list[dict[str, Any]] = []
    try:
        for event in raw_call(**kwargs):
            normalized = dict(event) if isinstance(event, dict) else {'type': 'warning', 'warning': str(event)}
            events.append(normalized)
            yield normalized
        # Streaming remains live: events are yielded immediately, then the exact
        # completed stream is made durable for crash replay before the engine commits.
        _complete_effect(effect_id, events)
    except Exception as exc:
        _fail_effect(effect_id, exc)
        raise


def mark_provider_effects_applied(conn: sqlite3.Connection, *, session_id: str, command_id: str, revision: int) -> None:
    conn.execute(
        '''UPDATE provider_effects
           SET status = 'applied', applied_revision = ?, applied_at = datetime('now'), updated_at = datetime('now')
           WHERE session_id = ? AND command_id = ? AND effect_index > 0 AND status = 'completed' ''',
        (int(revision), session_id, command_id),
    )


def provider_effect_summary(session_id: str, *, limit: int = 100) -> dict[str, Any]:
    conn = get_db()
    try:
        rows = conn.execute(
            '''SELECT id, command_id, effect_kind, effect_index, transport, status, attempt_count, replay_count,
                      provider, model, request_hash, response_hash, error_text, error_type, started_at, completed_at,
                      applied_at, applied_revision, created_at, updated_at
               FROM provider_effects
               WHERE session_id = ?
               ORDER BY updated_at DESC, effect_index DESC
               LIMIT ?''',
            (session_id, int(limit)),
        ).fetchall()
        counts: dict[str, int] = {}
        for row in rows:
            status = str(row['status'] or 'unknown')
            counts[status] = counts.get(status, 0) + 1
        return {
            'sessionId': session_id,
            'counts': counts,
            'effects': [dict(row) for row in rows],
        }
    finally:
        conn.close()
