#!/usr/bin/env python3
"""Small stdlib multiplayer smoke client for the JDR branch.

It exercises the real HTTP path a player table uses:
bootstrap -> two player joins -> public MJ/AI roll request -> first responding
player resolves the roll -> both player views see the request disappear.

Usage once the backend is running, for example:
  python qa/jdr_multiplayer_smoke_client.py --base http://127.0.0.1:8000

The script is intentionally not a production client. It is a bounded QA probe.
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


def _request(base: str, method: str, path: str, payload: dict[str, Any] | None = None, timeout: float = 20.0) -> dict[str, Any]:
    url = base.rstrip('/') + path
    data = None if payload is None else json.dumps(payload).encode('utf-8')
    headers = {'Accept': 'application/json'}
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode('utf-8')
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode('utf-8', errors='replace')
        raise RuntimeError(f'{method} {path} -> HTTP {exc.code}: {body}') from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f'{method} {path} failed: {exc.reason}') from exc


def _get(base: str, path: str) -> dict[str, Any]:
    return _request(base, 'GET', path)


def _post(base: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _request(base, 'POST', path, payload)


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def run_smoke(base: str, session_id: str = '', join_code: str = 'tabletest') -> dict[str, Any]:
    if not session_id:
        created = _post(base, '/api/play/bootstrap', {
            'campaignName': 'Multiplayer smoke table',
            'humanPlayers': 2,
            'aiPlayers': 0,
            'npcEnabled': True,
            'npcDensity': 'low',
            'stagedLaunch': False,
            'joinCode': join_code,
            'managerCode': 'hosttest',
            'provider': 'local_smoke',
            'model': '',
            'language': 'fr',
        })
        session_id = str(created.get('sessionId') or '')
    _expect(bool(session_id), 'no session id produced or supplied')

    lobby = _get(base, f'/api/play/sessions/{session_id}/lobby')
    access = lobby.get('tablePortalAccess') or {}
    print('session:', session_id)
    print('player url:', access.get('playerUrlWithCode') or access.get('tableUrlWithCode') or f'/player?session={session_id}')

    player_a = _post(base, f'/api/play/sessions/{session_id}/lobby/join', {
        'seatName': 'Smoke A',
        'password': join_code,
        'actorId': '',
        'bio': '',
    })
    player_b = _post(base, f'/api/play/sessions/{session_id}/lobby/join', {
        'seatName': 'Smoke B',
        'password': join_code,
        'actorId': '',
        'bio': '',
    })
    seat_a = str(player_a.get('joinedSeatId') or '')
    seat_b = str(player_b.get('joinedSeatId') or '')
    _expect(seat_a and seat_b and seat_a != seat_b, f'bad seat ids: {seat_a!r} / {seat_b!r}')

    lobby = _get(base, f'/api/play/sessions/{session_id}/lobby')
    claims = ((lobby.get('lobby') or {}).get('seatClaims') or [])
    _expect(any(str(row.get('seatId') or '') == seat_a for row in claims if isinstance(row, dict)), 'player A did not remain joined')
    _expect(any(str(row.get('seatId') or '') == seat_b for row in claims if isinstance(row, dict)), 'player B did not remain joined')

    request = _post(base, f'/api/play/sessions/{session_id}/roll-request', {
        'actorId': '',
        'formula': '1d20',
        'label': 'Smoke open roll',
        'visibility': 'public',
        'requestedBy': 'ai_mj',
        'reason': 'smoke test open table request',
    }).get('request') or {}
    request_id = str(request.get('id') or '')
    _expect(request_id, 'roll request id missing')

    view_a = _get(base, f'/api/play/sessions/{session_id}/view?seatId={urllib.parse.quote(seat_a)}')
    view_b = _get(base, f'/api/play/sessions/{session_id}/view?seatId={urllib.parse.quote(seat_b)}')
    pending_a = ((view_a.get('view') or {}).get('pendingRollRequests') or [])
    pending_b = ((view_b.get('view') or {}).get('pendingRollRequests') or [])
    policy_a = (view_a.get('view') or {}).get('tableDicePolicy') or {}
    _expect(any(str(row.get('id') or '') == request_id for row in pending_a if isinstance(row, dict)), 'player A cannot see the open roll request')
    _expect(any(str(row.get('id') or '') == request_id for row in pending_b if isinstance(row, dict)), 'player B cannot see the open roll request')
    _expect(policy_a.get('consequencePending') is True and policy_a.get('firstResponderWins') is True, 'dice policy does not expose first-responder consequence state')

    _post(base, f'/api/play/sessions/{session_id}/roll', {
        'requestId': request_id,
        'formula': '1d20',
        'actorId': '',
        'label': 'Smoke open roll',
        'shareToHistory': True,
        'visibility': 'public',
        'forcedRolls': [17],
    })

    # Give the local backend a tiny breath if persistence is slow on dev machines.
    time.sleep(0.1)
    after_a = _get(base, f'/api/play/sessions/{session_id}/view?seatId={urllib.parse.quote(seat_a)}')
    after_b = _get(base, f'/api/play/sessions/{session_id}/view?seatId={urllib.parse.quote(seat_b)}')
    pending_after_a = ((after_a.get('view') or {}).get('pendingRollRequests') or [])
    pending_after_b = ((after_b.get('view') or {}).get('pendingRollRequests') or [])
    policy_after = (after_a.get('view') or {}).get('tableDicePolicy') or {}
    truth_after = (after_a.get('view') or {}).get('tableResolutionTruth') or {}
    sync_after = _get(base, f'/api/play/sessions/{session_id}/sync')
    sync_truth = sync_after.get('tableResolutionTruth') or {}
    mutation = sync_after.get('lastMutation') or {}
    history_after = after_a.get('state', {}).get('history') or []
    tray_after = after_a.get('state', {}).get('diceTray') or {}
    _expect(not any(str(row.get('id') or '') == request_id for row in pending_after_a if isinstance(row, dict)), 'request still pending for player A after first response')
    _expect(not any(str(row.get('id') or '') == request_id for row in pending_after_b if isinstance(row, dict)), 'request still pending for player B after first response')
    _expect(policy_after.get('freeRollsAllowed') is True, 'free dice did not unlock after requested roll resolution')
    _expect(truth_after.get('consequenceBearing') is True and truth_after.get('requestId') == request_id, 'player view does not expose consequence-bearing resolution truth')
    _expect(sync_truth.get('consequenceBearing') is True and sync_truth.get('requestId') == request_id, 'table sync does not expose consequence-bearing resolution truth')
    _expect(str(mutation.get('kind') or '') == 'roll_resolution', f'table sync mutation is not roll_resolution: {mutation}')
    _expect((tray_after.get('lastRoll') or {}).get('requestId') == request_id, 'dice tray last roll is not linked to the resolved request')
    _expect(any(str((row.get('details') or {}).get('requestId') or '') == request_id for row in history_after if isinstance(row, dict)), 'visible history does not carry the resolved requested roll')

    return {
        'sessionId': session_id,
        'seatA': seat_a,
        'seatB': seat_b,
        'requestId': request_id,
        'playerUrlWithCode': access.get('playerUrlWithCode') or '',
        'resolutionTruth': truth_after,
        'lastMutation': mutation,
        'status': 'ok',
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description='Run a real HTTP multiplayer smoke probe for the JDR player table.')
    parser.add_argument('--base', default='http://127.0.0.1:8000', help='Backend base URL.')
    parser.add_argument('--session', default='', help='Existing session id. If omitted, the client bootstraps one.')
    parser.add_argument('--join-code', default='tabletest', help='Join code for created/existing session.')
    args = parser.parse_args(argv)
    result = run_smoke(args.base, session_id=args.session, join_code=args.join_code)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main(sys.argv[1:]))
    except Exception as exc:
        print(f'MULTIPLAYER SMOKE FAILED: {exc}', file=sys.stderr)
        raise SystemExit(1)
