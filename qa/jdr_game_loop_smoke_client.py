#!/usr/bin/env python3
"""End-to-end game-loop smoke client for the JDR branch.

It exercises the real HTTP path used by the launch/play surfaces:
bootstrap -> staged lobby -> join/chat/vote/ready -> phase handoff -> /play redirect
-> player/table surfaces -> several action turns -> scene end -> save slot.

Usage once the backend is running, for example:
  python qa/jdr_game_loop_smoke_client.py --base http://127.0.0.1:8000

This is a bounded QA probe, not a production client. It deliberately uses a local
stub provider with an empty model so no external LLM/API call is required.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


def _request(base: str, method: str, path: str, payload: dict[str, Any] | None = None, timeout: float = 25.0, *, follow_redirects: bool = True, headers_extra: dict[str, str] | None = None) -> dict[str, Any]:
    url = base.rstrip('/') + path
    data = None if payload is None else json.dumps(payload).encode('utf-8')
    headers = {'Accept': 'application/json'}
    headers.update(headers_extra or {})
    if data is not None:
        headers['Content-Type'] = 'application/json'

    opener = urllib.request.build_opener() if follow_redirects else urllib.request.build_opener(_NoRedirectHandler)
    req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode('utf-8', errors='replace')
            content_type = resp.headers.get('Content-Type', '')
            if 'application/json' not in content_type:
                return {'statusCode': resp.status, 'contentType': content_type, 'bodyPrefix': raw[:120]}
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        if not follow_redirects and exc.code in {301, 302, 303, 307, 308}:
            return {'statusCode': exc.code, 'location': exc.headers.get('Location', '')}
        body = exc.read().decode('utf-8', errors='replace')
        raise RuntimeError(f'{method} {path} -> HTTP {exc.code}: {body}') from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f'{method} {path} failed: {exc.reason}') from exc


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        return None


def _get(base: str, path: str, *, follow_redirects: bool = True, token: str = '') -> dict[str, Any]:
    headers = {'X-Table-Capability': token} if token else {}
    return _request(base, 'GET', path, follow_redirects=follow_redirects, headers_extra=headers)


def _post(base: str, path: str, payload: dict[str, Any], *, token: str = '') -> dict[str, Any]:
    headers = {'X-Table-Capability': token} if token else {}
    return _request(base, 'POST', path, payload, headers_extra=headers)


def _command_post(base: str, path: str, payload: dict[str, Any], *, token: str, revision: int, command_id: str) -> dict[str, Any]:
    return _request(base, 'POST', path, payload, headers_extra={
        'X-Table-Capability': token,
        'X-Expected-Revision': str(int(revision)),
        'X-Command-Id': command_id,
    })


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _first_option(options: dict[str, Any], category: str, fallback: str) -> str:
    rows = ((options.get(category) or []) if category in {'worlds', 'rulesets'} else ((options.get('parameters') or {}).get(category) or []))
    for row in rows:
        if isinstance(row, dict) and str(row.get('id') or '').strip():
            return str(row.get('id'))
    return fallback


def _advance_lobby_phase(base: str, session_id: str, manager_code: str, phase: str) -> dict[str, Any]:
    """Advance a smoke-test lobby phase without racing the async prep worker.

    Production correctly refuses ``in_play`` while blocking preparation tasks are
    still visible.  The smoke must therefore observe that contract rather than
    assume a fixed CPU/tick timing.  ``forceComplete`` is a QA-only shortcut; a
    background worker may briefly persist an older snapshot immediately after it,
    so the test retries the authoritative transition for a small bounded window.
    """
    deadline = time.monotonic() + 8.0
    while True:
        try:
            return _post(base, f'/api/play/sessions/{session_id}/lobby/advance', {'managerCode': manager_code, 'phase': phase})
        except RuntimeError as exc:
            message = str(exc)
            if phase != 'in_play' or 'Préparation asynchrone encore en cours' not in message or time.monotonic() >= deadline:
                raise
            preparation = _post(base, f'/api/play/sessions/{session_id}/preparation/tick', {'forceComplete': True})
            _expect(((preparation.get('asyncPreparation') or {}).get('status')) == 'done', 'launch preparation did not complete during bounded retry')
            time.sleep(0.05)


def _resolve_pending_roll(base: str, session_id: str, state: dict[str, Any], *, token: str, revision: int, command_seq: list[int]) -> tuple[dict[str, Any], int]:
    pending = (((state.get('rollArbitration') or {}).get('pendingRequests')) or [])
    open_pending = [row for row in pending if isinstance(row, dict) and str(row.get('status') or 'pending') == 'pending']
    if not open_pending:
        return state, revision
    request = open_pending[-1]
    command_seq[0] += 1
    resolved = _command_post(base, f'/api/play/sessions/{session_id}/roll', {
        'requestId': str(request.get('id') or ''),
        'formula': str(request.get('formula') or '1d20'),
        'actorId': str(request.get('actorId') or ''),
        'label': str(request.get('label') or 'requested loop roll'),
        'shareToHistory': True,
        'visibility': str(request.get('visibility') or 'public'),
        'forcedRolls': [20],
    }, token=token, revision=revision, command_id=f'qa-roll-{command_seq[0]:04d}')
    return resolved['state'], int((resolved.get('authority') or {}).get('revision') or revision)


def _skip_reaction(base: str, session_id: str, state: dict[str, Any], *, token: str, revision: int, command_seq: list[int]) -> tuple[dict[str, Any], int]:
    reaction = (((state.get('lastResolution') or {}).get('reactionWindow')) or {})
    if not reaction.get('open'):
        return state, revision
    command_seq[0] += 1
    skipped = _command_post(base, f'/api/play/sessions/{session_id}/reaction', {'skip': True}, token=token, revision=revision, command_id=f'qa-reaction-{command_seq[0]:04d}')
    return skipped['state'], int((skipped.get('authority') or {}).get('revision') or revision)


def run_smoke(base: str) -> dict[str, Any]:
    created = _post(base, '/api/play/bootstrap', {
        'campaignName': 'Game loop smoke',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': False,
        'npcDensity': 'low',
        'stagedLaunch': True,
        'joinCode': 'loop247',
        'managerCode': 'host247',
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': 2,
        'embeddingPlan': {'enabled': True, 'provider': 'local_smoke', 'model': 'stub-embed', 'retrievalMode': 'hybrid', 'topK': 4, 'chunkSize': 800},
    })
    session_id = str(created.get('sessionId') or '')
    manager_code = str(created.get('managerCode') or '')
    operator_token = str(((created.get('operatorCapability') or {}).get('token')) or '')
    authority_revision = int(((created.get('authority') or {}).get('revision')) or 0)
    command_seq = [0]
    state = created.get('state') or {}
    actor_ids = [str(row.get('id') or '') for row in (((state.get('actors') or {}).get('humans')) or [])[:2] if isinstance(row, dict)]
    _expect(session_id and manager_code and operator_token and len(actor_ids) == 2, 'bootstrap did not create a usable staged table')
    _expect(((created.get('lobby') or {}).get('phase')) == 'world_vote', 'created table did not enter world_vote')
    _expect(((state.get('scene') or {}).get('status')) == 'staged', 'prelaunch scene is not staged')

    preplay = _get(base, f'/play?session={urllib.parse.quote(session_id)}')
    _expect(preplay.get('statusCode') == 200, 'preplay route did not serve the launch room')

    joined_a = _post(base, f'/api/play/sessions/{session_id}/lobby/join', {'seatName': 'Alice', 'password': 'loop247', 'actorId': actor_ids[0], 'bio': 'Alice cherche la faille décisive.'})
    joined_b = _post(base, f'/api/play/sessions/{session_id}/lobby/join', {'seatName': 'Boris', 'password': 'loop247', 'actorId': actor_ids[1], 'bio': 'Boris garde le groupe ensemble.'})
    seat_a = str(joined_a.get('joinedSeatId') or '')
    seat_b = str(joined_b.get('joinedSeatId') or '')
    token_a = str(((joined_a.get('playerCapability') or {}).get('token')) or '')
    token_b = str(((joined_b.get('playerCapability') or {}).get('token')) or '')
    _expect(seat_a and seat_b and token_a and token_b and seat_a != seat_b, 'players did not join two distinct seats')

    lobby = _get(base, f'/api/play/sessions/{session_id}/lobby')
    world_vote = _first_option(lobby.get('options') or {}, 'worlds', (((state.get('content') or {}).get('world') or {}).get('id') or ''))
    rules_vote = _first_option(lobby.get('options') or {}, 'rulesets', (((state.get('content') or {}).get('ruleset') or {}).get('id') or ''))
    _post(base, f'/api/play/sessions/{session_id}/lobby/chat', {'seatId': seat_a, 'displayName': 'Alice', 'text': 'Prête pour le test de boucle.'})
    _post(base, f'/api/play/sessions/{session_id}/lobby/vote', {'seatId': seat_a, 'category': 'world', 'optionId': world_vote})
    _post(base, f'/api/play/sessions/{session_id}/lobby/vote', {'seatId': seat_b, 'category': 'ruleset', 'optionId': rules_vote})
    _post(base, f'/api/play/sessions/{session_id}/lobby/ready', {'seatId': seat_a, 'ready': True})
    _post(base, f'/api/play/sessions/{session_id}/lobby/ready', {'seatId': seat_b, 'ready': True})

    preparation = _post(base, f'/api/play/sessions/{session_id}/preparation/tick', {'forceComplete': True})
    _expect(((preparation.get('asyncPreparation') or {}).get('status')) == 'done', 'launch preparation did not complete')

    command_seq[0] += 1
    blocked = _command_post(base, f'/api/play/sessions/{session_id}/action', {'actorId': actor_ids[0], 'text': 'I search before the scene is open'}, token=token_a, revision=authority_revision, command_id=f'qa-action-{command_seq[0]:04d}')
    authority_revision = int((blocked.get('authority') or {}).get('revision') or authority_revision)
    _expect((blocked.get('state') or {}).get('turn') == 0, 'pre-in_play action mutated the turn counter')

    for phase in ['rules_vote', 'character_build', 'ready_check', 'in_play']:
        advanced = _advance_lobby_phase(base, session_id, manager_code, phase)
        _expect(((advanced.get('lobby') or {}).get('phase')) == phase, f'phase did not advance to {phase}')

    handoff = _get(base, f'/play?session={urllib.parse.quote(session_id)}', follow_redirects=False)
    _expect(handoff.get('statusCode') == 307 and str(handoff.get('location') or '').startswith(f'/table?session={session_id}'), 'play route did not redirect to the live table after in_play')
    _expect(_get(base, f'/player?session={session_id}&joinCode=loop247').get('statusCode') == 200, 'player route unavailable')
    _expect(_get(base, f'/table?session={session_id}&joinCode=loop247').get('statusCode') == 200, 'table route unavailable')

    state = _get(base, f'/api/play/sessions/{session_id}', token=operator_token)['state']
    for idx in range(8):
        sync = _get(base, f'/api/play/sessions/{session_id}/sync')
        active_actor_id = str(sync.get('activeActorId') or '')
        actor_id = active_actor_id if active_actor_id in actor_ids else actor_ids[idx % len(actor_ids)]
        token = token_a if actor_id == actor_ids[0] else token_b
        command_seq[0] += 1
        action = _command_post(base, f'/api/play/sessions/{session_id}/action', {
            'actorId': actor_id,
            'text': 'I search the place carefully for the decisive clue',
            'roll': {'formula': '1d20+20', 'label': 'search'},
        }, token=token, revision=authority_revision, command_id=f'qa-action-{command_seq[0]:04d}')
        authority_revision = int((action.get('authority') or {}).get('revision') or authority_revision)
        state = action['state']
        state, authority_revision = _resolve_pending_roll(base, session_id, state, token=token, revision=authority_revision, command_seq=command_seq)
        state, authority_revision = _skip_reaction(base, session_id, state, token=token, revision=authority_revision, command_seq=command_seq)
        _get(base, f'/api/play/sessions/{session_id}/sync')
        _get(base, f'/api/play/sessions/{session_id}/view?seatId={urllib.parse.quote(seat_a)}&actorId={urllib.parse.quote(actor_ids[0])}', token=token_a)
        if ((state.get('scene') or {}).get('status')) != 'active':
            break

    scene = state.get('scene') or {}
    _expect(int(state.get('turn') or 0) >= 3, 'not enough turns executed')
    _expect(scene.get('status') == 'resolved', f'scene did not resolve: {scene}')
    command_seq[0] += 1
    saved = _command_post(base, f'/api/play/sessions/{session_id}/save', {'slotName': 'game loop smoke end', 'note': 'End of simulated game loop'}, token=operator_token, revision=authority_revision, command_id=f'qa-save-{command_seq[0]:04d}')
    _expect(str(saved.get('sessionId') or '') != session_id, 'save did not create a new session snapshot')

    return {
        'status': 'ok',
        'sessionId': session_id,
        'savedSessionId': saved.get('sessionId'),
        'turns': state.get('turn'),
        'sceneStatus': scene.get('status'),
        'progress': scene.get('progress'),
        'clockTarget': scene.get('clockTarget'),
        'seatA': seat_a,
        'seatB': seat_b,
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description='Run an end-to-end JDR game-loop smoke probe.')
    parser.add_argument('--base', default='http://127.0.0.1:8000', help='Backend base URL.')
    args = parser.parse_args(argv)
    result = run_smoke(args.base)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main(sys.argv[1:]))
    except Exception as exc:
        print(f'GAME LOOP SMOKE FAILED: {exc}', file=sys.stderr)
        raise SystemExit(1)
