from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from db.database import get_db
from branch_demo.provider_effect_runtime import mark_provider_effects_applied, provider_effect_command_scope, provider_effect_summary


DEFAULT_COMMAND_LEASE_SECONDS = 180
SESSION_AUTHORITY_BOOT_ID = uuid.uuid4().hex


class AuthorityError(RuntimeError):
    status_code = 400


class AuthorityUnauthorized(AuthorityError):
    status_code = 401


class AuthorityForbidden(AuthorityError):
    status_code = 403


class AuthorityConflict(AuthorityError):
    status_code = 409


class AuthorityNotFound(AuthorityError):
    status_code = 404


@dataclass(frozen=True)
class Capability:
    id: str
    session_id: str
    role: str
    seat_id: str
    actor_id: str
    scopes: tuple[str, ...]

    def allows(self, scope: str) -> bool:
        return '*' in self.scopes or scope in self.scopes


PLAYER_SCOPES = (
    'view:player',
    'command:action',
    'command:reaction',
    'command:roll',
    'command:roll_request',
    'command:clarification_vote',
    'command:skip_turn',
    'command:advance_ai',
    'command:conversation_continue',
)

# Human GM cockpit: may view assist bundles and manage proposals, never plain player tokens.
HUMAN_GM_SCOPES = (
    'view:player',
    'view:canonical',
    'command:gm_assist',
    'command:gm_assist_apply',
    'command:gm_npc_create',
)

OPERATOR_SCOPES = ('*',)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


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


def authority_snapshot(session_id: str) -> dict[str, Any]:
    conn = get_db()
    try:
        row = conn.execute(
            'SELECT id, revision, active_command_id, active_command_started_at, active_command_owner FROM sessions WHERE id = ?',
            (session_id,),
        ).fetchone()
        if row is None:
            raise AuthorityNotFound('play session not found')
        return {
            'revision': int(row['revision'] or 0),
            'activeCommandId': str(row['active_command_id'] or ''),
            'activeCommandStartedAt': str(row['active_command_started_at'] or ''),
            'activeCommandOwner': str(row['active_command_owner'] or ''),
        }
    finally:
        conn.close()


def issue_capability(
    session_id: str,
    *,
    role: str,
    seat_id: str = '',
    actor_id: str = '',
    scopes: tuple[str, ...] | list[str] | None = None,
) -> dict[str, Any]:
    capability_id = str(uuid.uuid4())
    token = secrets.token_urlsafe(36)
    normalized_scopes = tuple(scopes or (OPERATOR_SCOPES if role == 'operator' else PLAYER_SCOPES))
    conn = get_db()
    try:
        exists = conn.execute('SELECT 1 FROM sessions WHERE id = ?', (session_id,)).fetchone()
        if exists is None:
            raise AuthorityNotFound('play session not found')
        conn.execute(
            '''INSERT INTO session_capabilities
               (id, session_id, token_hash, role, seat_id, actor_id, scopes_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (capability_id, session_id, _token_hash(token), role, seat_id, actor_id, json.dumps(list(normalized_scopes))),
        )
        conn.commit()
    finally:
        conn.close()
    snapshot = authority_snapshot(session_id)
    return {
        'token': token,
        'capabilityId': capability_id,
        'role': role,
        'seatId': seat_id,
        'actorId': actor_id,
        'scopes': list(normalized_scopes),
        'revision': snapshot['revision'],
    }


def validate_capability(
    session_id: str,
    token: str,
    *,
    required_scope: str,
    actor_id: str = '',
    seat_id: str = '',
) -> Capability:
    raw = str(token or '').strip()
    if not raw:
        raise AuthorityUnauthorized('missing X-Table-Capability')
    conn = get_db()
    try:
        row = conn.execute(
            '''SELECT id, session_id, role, seat_id, actor_id, scopes_json, revoked
               FROM session_capabilities WHERE token_hash = ? AND session_id = ?''',
            (_token_hash(raw), session_id),
        ).fetchone()
        if row is None or int(row['revoked'] or 0):
            raise AuthorityUnauthorized('invalid or revoked table capability')
        scopes = tuple(json.loads(row['scopes_json'] or '[]'))
        capability = Capability(
            id=str(row['id']),
            session_id=str(row['session_id']),
            role=str(row['role']),
            seat_id=str(row['seat_id'] or ''),
            actor_id=str(row['actor_id'] or ''),
            scopes=scopes,
        )
        # Earlier Auto joins issued an empty actor id. Bind those tokens to the
        # current owned seat, so recovery never grants another player's actor.
        if capability.role == 'player' and capability.seat_id:
            session = conn.execute('SELECT workspace_state FROM sessions WHERE id = ?', (session_id,)).fetchone()
            state = json.loads(session['workspace_state'] or '{}') if session else {}
            claim = next((c for c in (state.get('tableSync') or {}).get('seatClaims', [])
                          if isinstance(c, dict) and str(c.get('seatId') or '') == capability.seat_id), None)
            if not claim:
                raise AuthorityForbidden('this player seat is no longer available')
            current_actor = str(claim.get('actorId') or '')
            if capability.actor_id and current_actor != capability.actor_id:
                raise AuthorityForbidden('the character assigned to this seat has changed')
            if not capability.actor_id:
                capability = Capability(capability.id, capability.session_id, capability.role,
                                        capability.seat_id, current_actor, capability.scopes)
        if not capability.allows(required_scope):
            raise AuthorityForbidden(f'capability lacks scope {required_scope}')
        if capability.role != 'operator':
            if actor_id and str(actor_id) != capability.actor_id:
                raise AuthorityForbidden('capability cannot act for this actor')
            if seat_id and str(seat_id) != capability.seat_id:
                raise AuthorityForbidden('capability cannot act for this seat')
        conn.execute("UPDATE session_capabilities SET last_used_at = datetime('now') WHERE id = ?", (capability.id,))
        conn.commit()
        return capability
    finally:
        conn.close()


def authorize_manager(session_id: str, manager_code: str) -> dict[str, Any]:
    conn = get_db()
    try:
        row = conn.execute('SELECT workspace_state FROM sessions WHERE id = ?', (session_id,)).fetchone()
        if row is None:
            raise AuthorityNotFound('play session not found')
        try:
            state = json.loads(row['workspace_state'] or '{}')
        except Exception:
            state = {}
        lobby = state.get('lobby') if isinstance(state.get('lobby'), dict) else {}
        expected = str(lobby.get('managerCode') or '')
        supplied = str(manager_code or '').strip()
        if not expected or not secrets.compare_digest(expected, supplied):
            raise AuthorityForbidden('invalid manager code')
    finally:
        conn.close()
    return issue_capability(session_id, role='operator')


def _recover_stale_active_command(conn: sqlite3.Connection, session_id: str, *, lease_seconds: int) -> bool:
    row = conn.execute(
        'SELECT revision, active_command_id, active_command_started_at, active_command_owner FROM sessions WHERE id = ?',
        (session_id,),
    ).fetchone()
    if row is None:
        raise AuthorityNotFound('play session not found')
    active_id = str(row['active_command_id'] or '')
    if not active_id:
        return False
    started = _parse_sqlite_utc(row['active_command_started_at'])
    same_process = str(row['active_command_owner'] or '') == SESSION_AUTHORITY_BOOT_ID
    if same_process and started is not None and (_utcnow() - started).total_seconds() < max(1, lease_seconds):
        return False
    cmd = conn.execute(
        'SELECT before_workspace_state FROM session_commands WHERE session_id = ? AND command_id = ?',
        (session_id, active_id),
    ).fetchone()
    if cmd is not None and cmd['before_workspace_state'] is not None:
        conn.execute(
            'UPDATE sessions SET workspace_state = ? WHERE id = ? AND active_command_id = ?',
            (cmd['before_workspace_state'], session_id, active_id),
        )
    conn.execute(
        '''UPDATE session_commands SET status = 'abandoned', error_text = ?, lease_owner = '', updated_at = datetime('now')
           WHERE session_id = ? AND command_id = ? AND status = 'running' ''',
        ('stale command lease recovered before a new command', session_id, active_id),
    )
    conn.execute(
        "UPDATE sessions SET active_command_id = NULL, active_command_started_at = NULL, active_command_owner = '' WHERE id = ? AND active_command_id = ?",
        (session_id, active_id),
    )
    conn.execute(
        """UPDATE provider_effects
           SET status = CASE WHEN effect_index > 0 THEN 'interrupted' ELSE 'abandoned' END,
               error_text = ?, lease_token = '', lease_owner = '', updated_at = datetime('now')
           WHERE session_id = ? AND command_id = ? AND status IN ('requested','running')""",
        ('stale command lease recovered', session_id, active_id),
    )
    return True


def _begin_command(
    *,
    session_id: str,
    command_id: str,
    command_type: str,
    expected_revision: int,
    capability: Capability,
    effect_kind: str = '',
    lease_seconds: int = DEFAULT_COMMAND_LEASE_SECONDS,
) -> tuple[str, dict[str, Any] | None]:
    if len(command_id.strip()) < 8 or len(command_id.strip()) > 160:
        raise AuthorityConflict('command id must be a stable id between 8 and 160 characters')
    conn = get_db()
    try:
        conn.execute('BEGIN IMMEDIATE')
        _recover_stale_active_command(conn, session_id, lease_seconds=lease_seconds)
        session = conn.execute(
            'SELECT workspace_state, revision, active_command_id FROM sessions WHERE id = ?',
            (session_id,),
        ).fetchone()
        if session is None:
            raise AuthorityNotFound('play session not found')
        existing = conn.execute(
            '''SELECT status, result_json, expected_revision, resulting_revision, capability_id, command_type
               FROM session_commands WHERE session_id = ? AND command_id = ?''',
            (session_id, command_id),
        ).fetchone()
        if existing is not None and str(existing['capability_id']) != capability.id:
            raise AuthorityForbidden('command belongs to another capability')
        if existing is not None and str(existing['command_type']) != command_type:
            raise AuthorityConflict('command id already used for another operation')
        if existing is not None and str(existing['status']) == 'completed':
            payload = json.loads(existing['result_json'] or '{}')
            conn.commit()
            return 'duplicate', payload
        current_revision = int(session['revision'] or 0)
        if current_revision != int(expected_revision):
            raise AuthorityConflict(f'stale session revision: expected {expected_revision}, current {current_revision}')
        active_id = str(session['active_command_id'] or '')
        if active_id and active_id != command_id:
            raise AuthorityConflict(f'session is executing command {active_id}')
        if existing is not None and str(existing['status']) == 'running':
            raise AuthorityConflict('command is already in progress')
        if existing is None:
            conn.execute(
                '''INSERT INTO session_commands
                   (session_id, command_id, command_type, capability_id, expected_revision, status, before_workspace_state, lease_owner)
                   VALUES (?, ?, ?, ?, ?, 'running', ?, ?)''',
                (session_id, command_id, command_type, capability.id, int(expected_revision), session['workspace_state'], SESSION_AUTHORITY_BOOT_ID),
            )
        else:
            conn.execute(
                '''UPDATE session_commands
                   SET command_type = ?, capability_id = ?, expected_revision = ?, status = 'running',
                       before_workspace_state = ?, result_json = NULL, error_text = '', lease_owner = ?,
                       attempt_count = attempt_count + 1, updated_at = datetime('now')
                   WHERE session_id = ? AND command_id = ?''',
                (command_type, capability.id, int(expected_revision), session['workspace_state'], SESSION_AUTHORITY_BOOT_ID, session_id, command_id),
            )
        cur = conn.execute(
            '''UPDATE sessions SET active_command_id = ?, active_command_started_at = datetime('now'), active_command_owner = ?
               WHERE id = ? AND revision = ? AND (active_command_id IS NULL OR active_command_id = '' OR active_command_id = ?)''',
            (command_id, SESSION_AUTHORITY_BOOT_ID, session_id, int(expected_revision), command_id),
        )
        if cur.rowcount != 1:
            raise AuthorityConflict('session command lease could not be acquired')
        if effect_kind:
            effect_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f'graphwrite-rpg:{session_id}:{command_id}:{effect_kind}'))
            conn.execute(
                '''INSERT INTO provider_effects
                   (id, session_id, command_id, effect_kind, status, attempt_count, lease_owner)
                   VALUES (?, ?, ?, ?, 'running', 1, ?)
                   ON CONFLICT(session_id, command_id, effect_kind) DO UPDATE SET
                       status = 'running', attempt_count = provider_effects.attempt_count + 1,
                       lease_owner = excluded.lease_owner, error_text = '', updated_at = datetime('now')''',
                (effect_id, session_id, command_id, effect_kind, SESSION_AUTHORITY_BOOT_ID),
            )
        conn.commit()
        return 'execute', None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _finish_command(
    *,
    session_id: str,
    command_id: str,
    command_type: str,
    expected_revision: int,
    capability: Capability,
    result: dict[str, Any],
    actor_id: str,
    seat_id: str,
    effect_kind: str,
) -> dict[str, Any]:
    conn = get_db()
    try:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute(
            'SELECT revision, active_command_id FROM sessions WHERE id = ?',
            (session_id,),
        ).fetchone()
        if row is None:
            raise AuthorityNotFound('play session not found')
        current_revision = int(row['revision'] or 0)
        if str(row['active_command_id'] or '') != command_id:
            raise AuthorityConflict('command lease was lost before commit')
        if current_revision != int(expected_revision):
            raise AuthorityConflict(f'session revision changed while command was running: {current_revision}')
        new_revision = current_revision + 1
        enriched = dict(result or {})
        enriched['authority'] = {
            'revision': new_revision,
            'commandId': command_id,
            'commandType': command_type,
            'duplicate': False,
        }
        conn.execute(
            '''UPDATE sessions SET revision = ?, active_command_id = NULL, active_command_started_at = NULL, active_command_owner = ''
               WHERE id = ? AND active_command_id = ? AND revision = ?''',
            (new_revision, session_id, command_id, current_revision),
        )
        conn.execute(
            '''UPDATE session_commands SET status = 'completed', resulting_revision = ?, result_json = ?,
               error_text = '', lease_owner = '', updated_at = datetime('now') WHERE session_id = ? AND command_id = ?''',
            (new_revision, json.dumps(enriched), session_id, command_id),
        )
        event_id = str(uuid.uuid4())
        conn.execute(
            '''INSERT INTO session_events
               (id, session_id, revision, command_id, event_type, actor_id, seat_id, event_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                event_id,
                session_id,
                new_revision,
                command_id,
                command_type,
                actor_id,
                seat_id,
                json.dumps({'capabilityId': capability.id, 'role': capability.role}),
            ),
        )
        if effect_kind:
            conn.execute(
                '''UPDATE provider_effects SET status = 'completed', result_json = ?, error_text = '', updated_at = datetime('now')
                   WHERE session_id = ? AND command_id = ? AND effect_kind = ? AND effect_index = 0''',
                (json.dumps({'resultingRevision': new_revision}), session_id, command_id, effect_kind),
            )
        mark_provider_effects_applied(conn, session_id=session_id, command_id=command_id, revision=new_revision)
        conn.commit()
        return enriched
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _fail_command(
    *,
    session_id: str,
    command_id: str,
    expected_revision: int,
    effect_kind: str,
    error: BaseException,
) -> None:
    conn = get_db()
    try:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute(
            '''SELECT s.revision, s.active_command_id, c.before_workspace_state
               FROM sessions s LEFT JOIN session_commands c
                 ON c.session_id = s.id AND c.command_id = ?
               WHERE s.id = ?''',
            (command_id, session_id),
        ).fetchone()
        if row is not None and str(row['active_command_id'] or '') == command_id and int(row['revision'] or 0) == int(expected_revision):
            if row['before_workspace_state'] is not None:
                conn.execute('UPDATE sessions SET workspace_state = ? WHERE id = ?', (row['before_workspace_state'], session_id))
            conn.execute(
                "UPDATE sessions SET active_command_id = NULL, active_command_started_at = NULL, active_command_owner = '' WHERE id = ?",
                (session_id,),
            )
        conn.execute(
            '''UPDATE session_commands SET status = 'failed', error_text = ?, lease_owner = '', updated_at = datetime('now')
               WHERE session_id = ? AND command_id = ?''',
            (str(error)[:4000], session_id, command_id),
        )
        if effect_kind:
            conn.execute(
                '''UPDATE provider_effects SET status = 'failed', error_text = ?, updated_at = datetime('now')
                   WHERE session_id = ? AND command_id = ? AND effect_kind = ? AND effect_index = 0''',
                (str(error)[:4000], session_id, command_id, effect_kind),
            )
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        conn.close()


def execute_authoritative_command(
    session_id: str,
    *,
    command_id: str,
    expected_revision: int,
    capability_token: str,
    command_type: str,
    required_scope: str,
    handler: Callable[[], dict[str, Any]],
    actor_id: str = '',
    seat_id: str = '',
    effect_kind: str = '',
) -> dict[str, Any]:
    capability = validate_capability(
        session_id,
        capability_token,
        required_scope=required_scope,
        actor_id=actor_id,
        seat_id=seat_id,
    )
    mode, cached = _begin_command(
        session_id=session_id,
        command_id=command_id,
        command_type=command_type,
        expected_revision=int(expected_revision),
        capability=capability,
        effect_kind=effect_kind,
    )
    if mode == 'duplicate':
        payload = dict(cached or {})
        authority = payload.get('authority') if isinstance(payload.get('authority'), dict) else {}
        authority['duplicate'] = True
        payload['authority'] = authority
        return payload
    try:
        with provider_effect_command_scope(
            session_id=session_id,
            command_id=command_id,
            command_type=command_type,
            effect_group=effect_kind or command_type,
        ):
            result = handler()
        if not isinstance(result, dict):
            result = {'result': result}
        return _finish_command(
            session_id=session_id,
            command_id=command_id,
            command_type=command_type,
            expected_revision=int(expected_revision),
            capability=capability,
            result=result,
            actor_id=actor_id,
            seat_id=seat_id,
            effect_kind=effect_kind,
        )
    except Exception as exc:
        _fail_command(
            session_id=session_id,
            command_id=command_id,
            expected_revision=int(expected_revision),
            effect_kind=effect_kind,
            error=exc,
        )
        raise



def recover_stale_session_work(
    session_id: str,
    *,
    capability_token: str,
    lease_seconds: int = DEFAULT_COMMAND_LEASE_SECONDS,
) -> dict[str, Any]:
    validate_capability(session_id, capability_token, required_scope='authority:recover')
    conn = get_db()
    try:
        conn.execute('BEGIN IMMEDIATE')
        before = conn.execute(
            'SELECT active_command_id, active_command_owner, active_command_started_at FROM sessions WHERE id = ?',
            (session_id,),
        ).fetchone()
        if before is None:
            raise AuthorityNotFound('play session not found')
        recovered = _recover_stale_active_command(conn, session_id, lease_seconds=max(1, int(lease_seconds)))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return {
        'sessionId': session_id,
        'recovered': bool(recovered),
        'previousActiveCommandId': str(before['active_command_id'] or ''),
        'previousActiveCommandOwner': str(before['active_command_owner'] or ''),
        'previousActiveCommandStartedAt': str(before['active_command_started_at'] or ''),
        'authority': authority_snapshot(session_id),
        'providerEffects': provider_effect_summary(session_id, limit=100).get('counts', {}),
    }

def command_diagnostics(session_id: str, *, limit: int = 50) -> dict[str, Any]:
    conn = get_db()
    try:
        commands = conn.execute(
            '''SELECT command_id, command_type, expected_revision, resulting_revision, status, error_text,
                      attempt_count, created_at, updated_at
               FROM session_commands WHERE session_id = ? ORDER BY updated_at DESC LIMIT ?''',
            (session_id, int(limit)),
        ).fetchall()
        effects = conn.execute(
            '''SELECT id, command_id, effect_kind, effect_index, transport, status, attempt_count, replay_count,
                      provider, model, request_hash, response_hash, error_text, started_at, completed_at,
                      applied_at, applied_revision, created_at, updated_at
               FROM provider_effects WHERE session_id = ? ORDER BY updated_at DESC, effect_index ASC LIMIT ?''',
            (session_id, int(limit)),
        ).fetchall()
        events = conn.execute(
            '''SELECT id, revision, command_id, event_type, actor_id, seat_id, created_at
               FROM session_events WHERE session_id = ? ORDER BY revision DESC LIMIT ?''',
            (session_id, int(limit)),
        ).fetchall()
        return {
            'sessionId': session_id,
            'authority': authority_snapshot(session_id),
            'commands': [dict(row) for row in commands],
            'effects': [dict(row) for row in effects],
            'providerEffectSummary': provider_effect_summary(session_id, limit=limit).get('counts', {}),
            'events': [dict(row) for row in events],
        }
    finally:
        conn.close()
