"""Targeted HTTP authority transitions and delayed engine-RPC boundaries.

Only the engine transport is a synthetic/delayed boundary. The real portal
identity, membership, command, persistence and projection access paths execute.
All accounts, DBs and party locks are created by the isolated world fixture.
"""
import concurrent.futures
import json
import threading
import time

import httpx
import pytest

from test_beta_13_1 import world, base, env


def member_setup(world, gm=True):
    c, s, h, users, spaces, parties, api, rpc = world
    uid, player, ph = users['member131']
    sp, party = spaces['a'], parties['a']
    pb = base(sp, party)
    assert c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'role': 'organizer', 'transition': 'grant'}, headers=h).status_code == 200
    code = c.post(pb + '/invitations', json={}, headers=h).json()['code']
    assert player.post('/api/beta/redeem', json={'code': code}, headers=ph).status_code == 200
    if gm:
        assert c.put('/api/beta/admin/parties/' + party + '/gm', json={
            'user': uid, 'active': True}, headers=h).status_code == 200
    return uid, player, ph, sp, party, pb


def test_active_organizer_player_invitation_does_not_downgrade(world):
    c, s, h, users, spaces, parties, api, rpc = world
    uid, p, ph, sp, party, pb = member_setup(world)
    before = p.get(pb + '/audit')
    assert before.status_code == 200
    code = c.post(pb + '/invitations', json={}, headers=h).json()['code']
    assert p.post('/api/beta/redeem', json={'code': code}, headers=ph).status_code == 200
    with s.db() as db:
        row = db.execute('SELECT role,active FROM memberships WHERE space=? AND user=?', (sp, uid)).fetchone()
        assert (row['role'], row['active']) == ('organizer', 1)
    assert p.post(pb + '/invitations', json={}, headers=ph).status_code == 200
    assert p.get(pb + '/audit').status_code == 200


def test_suspension_requires_explicit_resume_and_does_not_consume_invite(world):
    c, s, h, users, spaces, parties, api, rpc = world
    uid, p, ph, sp, party, pb = member_setup(world)
    code = c.post(pb + '/invitations', json={}, headers=h).json()['code']
    assert c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'transition': 'suspend'}, headers=h).status_code == 200
    for response in [p.get('/api/beta/spaces/' + sp), p.get(pb + '/audit'),
                     p.post(pb + '/invitations', json={}, headers=ph)]:
        assert response.status_code == 403
    denied = p.post('/api/beta/redeem', json={'code': code}, headers=ph)
    assert denied.status_code == 409
    with s.db() as db:
        assert db.execute('SELECT remaining FROM codes WHERE hash=?', (s.digest(code),)).fetchone()[0] == 1
        assert db.execute('SELECT active FROM gm WHERE party=? AND user=?', (party, uid)).fetchone()[0] == 1
        assert db.execute('SELECT role FROM memberships WHERE space=? AND user=?', (sp, uid)).fetchone()[0] == 'organizer'
    assert c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'transition': 'resume'}, headers=h).status_code == 200
    assert p.post('/api/beta/redeem', json={'code': code}, headers=ph).status_code == 200
    assert p.post(pb + '/invitations', json={}, headers=ph).status_code == 200
    assert p.get(pb + '/audit').status_code == 200


def test_revoked_mj_readmitted_player_does_not_restore_other_party_grants(world):
    c, s, h, users, spaces, parties, api, rpc = world
    uid, p, ph, sp, party, pb = member_setup(world)
    with s.db() as db:
        owner = db.execute('SELECT owner FROM spaces WHERE id=?', (sp,)).fetchone()[0]
        other = s.uid()
        db.execute('INSERT INTO parties VALUES (?,?,?,?,?,?,?,?,?)',
                   (other, sp, 'second isolated party', 'native-other', 'private-op-other',
                    'private-join-other', 'playable', owner, 'other-fixture'))
    other_pb = base(sp, other)
    code_other = c.post(other_pb + '/invitations', json={}, headers=h).json()['code']
    assert p.post('/api/beta/redeem', json={'code': code_other}, headers=ph).status_code == 200
    assert c.put('/api/beta/admin/parties/' + other + '/gm', json={
        'user': uid, 'active': True}, headers=h).status_code == 200
    assert c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'role': 'organizer', 'transition': 'revoke'}, headers=h).status_code == 200
    assert c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'transition': 'resume'}, headers=h).status_code == 409
    code = c.post(pb + '/invitations', json={}, headers=h).json()['code']
    assert p.post('/api/beta/redeem', json={'code': code}, headers=ph).status_code == 200
    with s.db() as db:
        row = db.execute('SELECT role,active FROM memberships WHERE space=? AND user=?', (sp, uid)).fetchone()
        assert (row['role'], row['active']) == ('player', 1)
        assert db.execute('SELECT active FROM participants WHERE party=? AND user=?', (party, uid)).fetchone()[0] == 1
        assert db.execute('SELECT active FROM participants WHERE party=? AND user=?', (other, uid)).fetchone()[0] == 0
        assert db.execute('SELECT count(*) FROM gm WHERE user=? AND active=1', (uid,)).fetchone()[0] == 0
    assert p.post(pb + '/invitations', json={}, headers=ph).status_code == 403
    assert p.get(pb + '/audit').status_code == 403
    assert p.get(other_pb + '/audit').status_code == 403
    assert p.get(other_pb).status_code == 403


def test_delayed_audit_revocation_is_rechecked_before_return(world, monkeypatch):
    c, s, h, users, spaces, parties, api, rpc = world
    uid, p, ph, sp, party, pb = member_setup(world)
    entered, release = threading.Event(), threading.Event()
    marker = 'SYNTHETIC-CANON-ONLY-AUTHORIZED-MJ'

    def delayed(space, path, *args, **kwargs):
        if path.startswith('/__beta/audit/'):
            entered.set()
            assert release.wait(5)
            return httpx.Response(200, json={'canon': marker})
        return rpc(space, path, *args, **kwargs)

    monkeypatch.setattr(api, 'backend', delayed)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        pending = pool.submit(p.get, pb + '/audit')
        assert entered.wait(2)
        try:
            r = c.put('/api/beta/admin/parties/' + party + '/gm', json={
                'user': uid, 'active': False}, headers=h)
            assert r.status_code == 200
        finally:
            release.set()
        response = pending.result(timeout=3)
    assert response.status_code == 403
    assert marker not in response.text


@pytest.mark.parametrize('revocation', ['session', 'account'])
def test_actor_revocation_before_command_transport_is_rechecked(world, monkeypatch, revocation):
    c, s, h, users, spaces, parties, api, rpc = world
    uid, p, ph = users['ownerb131']
    entered, release = threading.Event(), threading.Event()
    actions = []
    throttle = s.throttle

    def delayed_throttle(key, *args, **kwargs):
        if key == 'game-write:' + uid:
            entered.set()
            assert release.wait(5)
        return throttle(key, *args, **kwargs)

    def spy(space, path, *args, **kwargs):
        if path.endswith('/action'):
            actions.append(path)
        return rpc(space, path, *args, **kwargs)

    monkeypatch.setattr(s, 'throttle', delayed_throttle)
    monkeypatch.setattr(api, 'backend', spy)
    path = base(spaces['b'], parties['b']) + '/engine/api/play/sessions/native-b/action'
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        pending = pool.submit(p.post, path, json={'actorId': 'actor-b', 'text': 'Je patiente.'},
                              headers={**ph, 'X-Command-Id': 'revoke-before-transport', 'X-Expected-Revision': '1'})
        assert entered.wait(2)
        try:
            if revocation == 'session':
                changed = p.post('/api/beta/logout', json={}, headers=ph)
            else:
                changed = c.patch('/api/beta/admin/users/' + uid, json={'status': 'suspended'}, headers=h)
            assert changed.status_code == 200
        finally:
            release.set()
        response = pending.result(timeout=3)
    assert response.status_code in [401, 403]
    assert actions == []


def test_delayed_player_attach_a_does_not_block_b_navigation_or_preferences(world, monkeypatch, record_property):
    c, s, h, users, spaces, parties, api, rpc = world
    entered, release = threading.Event(), threading.Event()
    with s.db() as db:
        owner = db.execute('SELECT owner FROM spaces WHERE id=?', (spaces['a'],)).fetchone()[0]
        db.execute("UPDATE participants SET cap='' WHERE party=? AND user=?", (parties['a'], owner))

    def delayed(space, path, *args, **kwargs):
        if space == spaces['a'] and path == '/__beta/capability':
            entered.set()
            assert release.wait(5)
        return rpc(space, path, *args, **kwargs)

    monkeypatch.setattr(api, 'backend', delayed)
    uid, p, ph = users['ownerb131']
    aview = base(spaces['a'], parties['a']) + '/engine/api/play/sessions/native-a/view'
    baction = base(spaces['b'], parties['b']) + '/engine/api/play/sessions/native-b/action'
    def measured(call):
        started = time.perf_counter()
        response = call()
        return response, time.perf_counter() - started
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        slow = pool.submit(c.get, aview)
        assert entered.wait(2)
        futures = {
            'b_action': pool.submit(measured, lambda: p.post(baction, json={
                'actorId': 'actor-b', 'text': 'Je patiente.'}, headers={**ph,
                'X-Command-Id': 'independent-b-action', 'X-Expected-Revision': '1'})),
            'navigation': pool.submit(measured, lambda: p.get('/api/beta/spaces/' + spaces['b'])),
            'preferences': pool.submit(measured, lambda: p.patch('/api/beta/preferences', json={'language': 'fr'}, headers=ph)),
        }
        measurements = {}
        try:
            for name, future in futures.items():
                response, elapsed = future.result(timeout=.8)
                assert response.status_code == 200, response.text
                assert elapsed < .8
                measurements[name] = round(elapsed, 5)
        finally:
            release.set()
        assert slow.result(timeout=3).status_code == 200
    record_property('isolated_http_response_seconds', json.dumps(measurements))
    print('Independent responses during delayed A attachment:', json.dumps(measurements))


def test_action_paused_before_send_cannot_commit_after_restore(world, monkeypatch):
    c, s, h, users, spaces, parties, api, rpc = world
    pb = base(spaces['a'], parties['a'])
    saved = c.post(pb + '/save', json={'commandId': 'before-paused-action-save'}, headers=h)
    assert saved.status_code == 200, saved.text
    with s.db() as db:
        owner = db.execute('SELECT owner FROM spaces WHERE id=?', (spaces['a'],)).fetchone()[0]
    entered, release = threading.Event(), threading.Event()
    actions = []
    throttle = s.throttle
    def delayed_throttle(key, *args, **kwargs):
        if key == 'game-write:' + owner:
            entered.set()
            assert release.wait(5)
        return throttle(key, *args, **kwargs)
    def spy(space, path, *args, **kwargs):
        if path.endswith('/action'):
            actions.append(path)
        return rpc(space, path, *args, **kwargs)
    monkeypatch.setattr(s, 'throttle', delayed_throttle)
    monkeypatch.setattr(api, 'backend', spy)
    path = pb + '/engine/api/play/sessions/native-a/action'
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        action = pool.submit(c.post, path, json={'actorId': 'actor-a', 'text': 'Je patiente.'},
                             headers={**h, 'X-Command-Id': 'action-before-restore', 'X-Expected-Revision': '1'})
        assert entered.wait(2)
        try:
            restored = c.post(pb + '/restore', json={
                'saveId': saved.json()['id'], 'commandId': 'restore-while-action-waits'}, headers=h)
            assert restored.status_code == 200, restored.text
            with s.db() as db:
                assert db.execute('SELECT native FROM parties WHERE id=?', (parties['a'],)).fetchone()[0] != 'native-a'
        finally:
            release.set()
        response = action.result(timeout=3)
    assert response.status_code == 409, response.text
    assert actions == []


def test_new_player_grant_does_not_implicitly_resume_old_mj(world):
    c, s, h, users, spaces, parties, api, rpc = world
    uid, p, ph, sp, party, pb = member_setup(world)
    assert c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'transition': 'suspend'}, headers=h).status_code == 200
    # Suspension can be resumed only by the distinct operation; a fresh
    # player-role grant does not silently resume dormant MJ/participation.
    result = c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'role': 'player', 'transition': 'grant'}, headers=h)
    assert result.status_code == 409
    assert p.get(pb + '/audit').status_code == 403
    assert c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'transition': 'revoke'}, headers=h).status_code == 200
    assert c.put('/api/beta/spaces/' + sp + '/members', json={
        'user': uid, 'role': 'player', 'transition': 'grant'}, headers=h).status_code == 200
    with s.db() as db:
        assert db.execute('SELECT role FROM memberships WHERE space=? AND user=?', (sp, uid)).fetchone()[0] == 'player'
        assert db.execute('SELECT active FROM participants WHERE party=? AND user=?', (party, uid)).fetchone()[0] == 0
        assert db.execute('SELECT active FROM gm WHERE party=? AND user=?', (party, uid)).fetchone()[0] == 0
    assert p.get(pb + '/audit').status_code == 403
    assert p.get(pb).status_code == 403
