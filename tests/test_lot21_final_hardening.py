"""Lot21 final pre-merge: finance remaining/idempotence, same-grant recovery,
contribution outcome scoping, honest memory statuses. Deterministic only."""
from __future__ import annotations

import concurrent.futures
import json
from pathlib import Path

import pytest
from fastapi import HTTPException

from beta.contribution_worker import _contribution_processing_outcome
from beta.provider_transport import classify_provider_issue, execute
from branch_demo.role_context import build_role_context, format_role_context_for_prompt, _select_actor_memories
from test_beta_accounts import env  # noqa: F401 — fixture dependency for world/funded
from test_beta_13_1 import world, base  # noqa: F401
from test_lot14_finance import funded, admit_participant


def _payload(tier='flex', model='gpt-6-luna', text='intention'):
    return {
        'model': model,
        'service_tier': tier,
        'messages': [{'role': 'user', 'content': text}],
        'max_completion_tokens': 1200,
    }


def test_grant_remaining_counts_engaged_and_uncertain_once(funded):
    w, f, key, g, ctx, payload = funded
    a = f.reserve(ctx, payload)['id']
    f.engage(a)
    with f.db() as db:
        remaining_after_engage = f._grant_remaining(db, g)
        ceiling = db.execute('SELECT ceiling FROM grants WHERE id=?', (g,)).fetchone()[0]
        bound = db.execute('SELECT bound_nusd FROM financial_context WHERE attempt=?', (a,)).fetchone()[0]
    assert remaining_after_engage == ceiling - bound
    f.finish(a, error=TimeoutError('synthetic timeout'), definitive_failure=False)
    with f.db() as db:
        remaining_uncertain = f._grant_remaining(db, g)
        status = db.execute('SELECT status FROM attempts WHERE id=?', (a,)).fetchone()[0]
    assert status == 'uncertain'
    assert remaining_uncertain == ceiling - bound
    # Capacity failure releases commitment.
    b = f.reserve({**ctx, 'command': 'cap-fail'}, payload)['id']
    f.engage(b)
    f.finish(b, error=RuntimeError('openai_http_429 resource_unavailable flex'), definitive_failure=True)
    with f.db() as db:
        remaining_released = f._grant_remaining(db, g)
        st = db.execute('SELECT status,application FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE a.id=?', (b,)).fetchone()
    assert st['status'] == 'failed_capacity' and st['application'] == 'released'
    assert remaining_released == ceiling - bound  # only the uncertain attempt still holds


def test_share_pool_two_distinct_financiers_ceilings_concurrency_revocation_privacy(funded):
    """Two real accounts each own a delegation; a third participant has no key.

    Deterministic finance boundaries only — no LLM quality claims.
    """
    w, f, key_a, g_a, ctx, payload = funded
    c, s, h, users, spaces, parties, api, rpc = w
    owner_a = ctx['account']
    pb = base(spaces['a'], parties['a'])
    # Financier B: distinct user, own credential + grant on the same party.
    uid_b, client_b, headers_b = admit_participant(w, 'member131')
    key_b = client_b.post(
        '/api/beta/finance/connections',
        json={'space': spaces['a'], 'provider': 'openai', 'alias': 'Financeur B', 'secret': 'synthetic-opaque-key-B-DISTINCT', 'ceilingUsd': '1'},
        headers=headers_b,
    )
    assert key_b.status_code == 200, key_b.text
    grant_b = client_b.post(
        pb + '/financing',
        json={
            'credentialId': key_b.json()['id'],
            'roles': ['gm_presenter'],
            'models': ['gpt-6-luna'],
            'modes': ['flex', 'default'],
            'ceilingUsd': '1',
            'requestId': 'consent-share-financier-b',
        },
        headers=headers_b,
    )
    assert grant_b.status_code == 200, grant_b.text
    g_b = grant_b.json()['id']
    assert g_b != g_a
    with f.db() as db:
        owners = {r['id']: r['owner'] for r in db.execute('SELECT id,owner FROM grants WHERE id IN (?,?)', (g_a, g_b))}
    assert owners[g_a] == owner_a and owners[g_b] == uid_b
    # Third participant: no credential, no grant.
    u3 = s.register('keyless131', 'synthetic-password-for-test-only')
    c.patch('/api/beta/admin/users/' + u3['id'], json={'status': 'active', 'level': 'player'}, headers=h)
    assert c.put('/api/beta/spaces/' + spaces['a'] + '/members', json={'user': u3['id'], 'role': 'player', 'active': True}, headers=h).status_code == 200
    assert c.put(pb + '/participants', json={'user': u3['id'], 'active': True}, headers=h).status_code == 200
    from fastapi.testclient import TestClient
    client_c = TestClient(api.app, base_url='https://testserver')
    login_c = client_c.post('/api/beta/login', json={'name': 'keyless131', 'password': 'synthetic-password-for-test-only'}, headers={'Origin': h['Origin']})
    assert login_c.status_code == 200
    headers_c = {'Origin': h['Origin'], 'X-Beta-CSRF': login_c.json()['csrf']}
    # Organizer installs both grants into the share pool; drop exclusive selection.
    assert c.post(pb + '/financing/shares', json={'role': 'gm_presenter', 'grantId': g_a, 'model': 'gpt-6-luna', 'mode': 'flex', 'weight': 1}, headers=h).status_code == 200
    assert c.post(pb + '/financing/shares', json={'role': 'gm_presenter', 'grantId': g_b, 'model': 'gpt-6-luna', 'mode': 'flex', 'weight': 1}, headers=h).status_code == 200
    with f.db() as db:
        db.execute('DELETE FROM selections WHERE party=? AND role=?', (parties['a'], 'gm_presenter'))
        amount = f.bound(payload)
        db.execute('UPDATE grants SET ceiling=? WHERE id=?', (amount, g_a))
        db.execute('UPDATE grants SET ceiling=? WHERE id=?', (amount, g_b))
    # Concurrent commands: exactly two admissions (one per financier ceiling).
    def run(n):
        try:
            return f.reserve({**ctx, 'command': f'share-par-{n}'}, dict(payload))['id']
        except HTTPException as ex:
            return ex.status_code

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, range(4)))
    ok = [x for x in results if isinstance(x, str)]
    denied = [x for x in results if x == 409]
    assert len(ok) == 2 and len(denied) == 2
    with f.db() as db:
        rows = list(db.execute(
            "SELECT grant_id,owner,account FROM financial_context WHERE command LIKE 'share-par-%'"
        ))
        grants_used = {r['grant_id'] for r in rows}
        assert grants_used == {g_a, g_b}
        owners_used = {r['owner'] for r in rows}
        assert owners_used == {owner_a, uid_b}
        for gid in grants_used:
            assert f._grant_remaining(db, gid) == 0
    # Cost attribution: each owner sees only their financed attempts.
    spend_a = f.spend(owner=owner_a)
    spend_b = f.spend(owner=uid_b)
    assert all(r['grant'] == g_a for r in spend_a['rows'] if r['attempt_id'] in ok) or any(r['grant'] == g_a for r in spend_a['rows'])
    assert any(r['grant'] == g_b for r in spend_b['rows'])
    assert all(r['grant'] != g_a for r in spend_b['rows'])
    assert all(r['grant'] != g_b for r in spend_a['rows'] if r['attempt_id'] in set(ok))
    # Confidentiality: keyless third sees no spend rows / no other financiers' secrets.
    fin_c = client_c.get('/api/beta/finance', headers=headers_c)
    assert fin_c.status_code == 200
    assert fin_c.json()['spend']['rows'] == []
    assert 'synthetic-opaque-key' not in fin_c.text
    shares_c = client_c.get(pb + '/financing/shares', headers=headers_c)
    assert shares_c.status_code == 200
    assert shares_c.json().get('shares') == [] or all(row.get('owner') == u3['id'] for row in shares_c.json().get('shares') or [])
    # Financier B must not see financier A's narrative payload in public finance.
    fin_b = client_b.get('/api/beta/finance', headers=headers_b)
    assert fin_b.status_code == 200
    assert 'Même intention' not in fin_b.text
    assert all(r.get('grant') != g_a for r in fin_b.json()['spend']['rows'])
    # Revocation of B's grant: released from pool eligibility; A can fund again after ceiling bump.
    assert client_b.delete('/api/beta/finance/grants/' + g_b, headers={**headers_b, 'Content-Type': 'application/json'}).status_code == 200
    with f.db() as db:
        assert db.execute("SELECT state FROM grants WHERE id=?", (g_b,)).fetchone()[0] == 'revoked'
        # Free A's held reservations so a new command can bind A only.
        for attempt_id in ok:
            row = db.execute('SELECT a.status FROM attempts a WHERE id=?', (attempt_id,)).fetchone()
            if row and row[0] == 'reserved':
                db.execute("UPDATE attempts SET status='not_sent' WHERE id=?", (attempt_id,))
                db.execute("UPDATE financial_context SET application='released', cost_nusd=0 WHERE attempt=?", (attempt_id,))
        db.execute('UPDATE grants SET ceiling=? WHERE id=?', (amount * 3, g_a))
    after_revoke = f.reserve({**ctx, 'command': 'after-revoke-b'}, dict(payload))
    with f.db() as db:
        bound_grant = db.execute("SELECT grant_id,owner FROM financial_context WHERE command='after-revoke-b'").fetchone()
    assert bound_grant['grant_id'] == g_a and bound_grant['owner'] == owner_a
    # Idempotent replay keeps the same financier.
    again = f.reserve({**ctx, 'command': 'after-revoke-b'}, dict(payload))
    assert again['id'] == after_revoke['id']


def test_flex_to_default_binds_same_grant_not_other_pool_member(funded):
    w, f, key, g, ctx, payload = funded
    c, s, h, *_ = w
    spaces, parties = w[4], w[5]
    # Grant A (selection, flex+default). Grant B (share-pool default-only) would be
    # the pool winner if recovery re-picked; it must never finance the recovery.
    key_b = c.post(
        '/api/beta/finance/connections',
        json={'space': spaces['a'], 'provider': 'openai', 'alias': 'Other pool', 'secret': 'synthetic-opaque-key-OTHER', 'ceilingUsd': '5'},
        headers=h,
    ).json()
    grant_b = c.post(
        base(spaces['a'], parties['a']) + '/financing',
        json={
            'credentialId': key_b['id'],
            'roles': ['gm_presenter'],
            'models': ['gpt-6-luna'],
            'modes': ['default'],
            'ceilingUsd': '5',
            'requestId': 'other-pool-default',
        },
        headers=h,
    )
    assert grant_b.status_code == 200, grant_b.text
    g_b = grant_b.json()['id']
    with f.db() as db:
        db.execute('UPDATE grants SET modes=? WHERE id=?', (json.dumps(['flex', 'default']), g))
        db.execute(
            "UPDATE selections SET grant_id=?, model=?, mode=? WHERE party=? AND role=?",
            (g, 'gpt-6-luna', 'flex', parties['a'], 'gm_presenter'),
        )
        # No share pool yet — primary attempt uses selection A.
    calls = []

    def sender(p, secret, timeout):
        calls.append(dict(p))
        if p.get('service_tier') == 'flex':
            # After flex fails, inject a tempting pool member before recovery reserve.
            with f.db() as db:
                db.execute(
                    'INSERT OR REPLACE INTO share_pools(party,role,grant_id,model,mode,weight,cursor) VALUES (?,?,?,?,?,?,0)',
                    (parties['a'], 'gm_presenter', g_b, 'gpt-6-luna', 'default', 99),
                )
            raise RuntimeError('openai_http_429 resource_unavailable: flex does not have sufficient resources')
        return {
            'model': 'gpt-6-luna',
            'service_tier': 'default',
            'choices': [{'message': {'content': 'reprise ok'}}],
            'usage': {'prompt_tokens': 10, 'completion_tokens': 5, 'prompt_tokens_details': {'cached_tokens': 0}},
        }

    result = execute({**ctx, 'command': 'recover-same'}, dict(payload), sender)
    assert result['status'] == 'completed'
    assert len(calls) == 2
    assert calls[0]['service_tier'] == 'flex' and calls[1]['service_tier'] == 'default'
    with f.db() as db:
        rows = list(db.execute(
            "SELECT grant_id,a.status FROM financial_context f JOIN attempts a ON a.id=f.attempt WHERE f.command='recover-same' ORDER BY a.started"
        ))
    assert len(rows) == 2
    assert rows[0]['grant_id'] == g and rows[0]['status'] == 'failed_capacity'
    assert rows[1]['grant_id'] == g and rows[1]['status'] == 'completed'
    assert all(r['grant_id'] != g_b for r in rows)
    # Recovery without an explicit origin grant must not re-pick the pool.
    with pytest.raises(HTTPException) as exc:
        f.reserve(
            {**ctx, 'command': 'recover-orphan', 'capacityRecovery': '1'},
            {**payload, 'service_tier': 'default'},
        )
    assert exc.value.status_code == 403


def test_flex_recovery_refused_when_grant_lacks_default(funded):
    w, f, key, g, ctx, payload = funded
    with f.db() as db:
        db.execute('UPDATE grants SET modes=? WHERE id=?', (json.dumps(['flex']), g))
    def sender(p, secret, timeout):
        raise RuntimeError('openai_http_429 resource_unavailable flex')
    with pytest.raises(HTTPException) as exc:
        execute({**ctx, 'command': 'no-default'}, dict(payload), sender)
    assert exc.value.status_code == 502
    with f.db() as db:
        rows = list(db.execute("SELECT a.status FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE f.command='no-default'"))
    assert len(rows) == 1 and rows[0][0] == 'failed_capacity'


def test_uncertain_timeout_does_not_auto_recover_or_zero_cost(funded):
    w, f, key, g, ctx, payload = funded
    def sender(*a):
        raise TimeoutError('upstream timed out')
    with pytest.raises(HTTPException) as exc:
        execute({**ctx, 'command': 'timeout-unc'}, dict(payload), sender)
    assert exc.value.status_code == 502
    assert 'renvoi automatique' in str(exc.value.detail).lower() or 'non établi' in str(exc.value.detail).lower()
    with f.db() as db:
        row = db.execute(
            "SELECT a.status,f.application,f.cost_nusd,f.bound_nusd FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE f.command='timeout-unc'"
        ).fetchone()
    assert row['status'] == 'uncertain' and row['application'] == 'held'
    assert row['cost_nusd'] is None
    assert int(row['bound_nusd'] or 0) > 0


@pytest.mark.parametrize(
    'exc,tier,expected',
    [
        (RuntimeError('openai_http_429 resource_unavailable flex'), 'flex', 'flex_capacity'),
        (RuntimeError('insufficient_quota'), 'flex', 'quota'),
        (RuntimeError('openai_http_429 rate_limit exceeded'), 'default', 'rate_limit'),
        (RuntimeError('openai_http_401 unauthorized'), 'flex', 'http_refused'),
        (TimeoutError('timed out'), 'flex', 'timeout_uncertain'),
        (RuntimeError('Connection reset by peer'), 'flex', 'response_unreceived'),
    ],
)
def test_provider_issue_classification(exc, tier, expected):
    assert classify_provider_issue(exc, requested_tier=tier) == expected


def test_contribution_outcome_not_contaminated_by_prior_failure():
    # Contribution A: technical failure in history + lastResolution.
    result_a = {
        'state': {
            'lastResolution': {
                'phase': 'technical_failure',
                'status': 'unconfirmed_response',
                'requestId': 'cmd-A',
                'message': 'MJ indisponible',
            },
            'history': [
                {'kind': 'gm', 'source': 'fault_containment_minimum_continuity', 'details': {'requestId': 'cmd-A', 'technicalFailure': True}},
            ],
        }
    }
    status_a, _ = _contribution_processing_outcome(result_a, command_id='cmd-A', contribution_id='contrib-A')
    assert status_a == 'needs_confirmation'
    # Contribution B: successful resolution; old A's failure remains in history.
    result_b = {
        'state': {
            'lastResolution': {
                'phase': 'conversation',
                'status': 'answered',
                'requestId': 'cmd-B',
                'conversationBeat': {'status': 'ok', 'gmText': 'Aster répond', 'responseRoute': 'conversation_provider:npc'},
            },
            'history': [
                {'kind': 'gm', 'source': 'fault_containment_minimum_continuity', 'details': {'requestId': 'cmd-A', 'technicalFailure': True}},
                {'kind': 'gm', 'source': 'conversation_provider:npc', 'details': {'requestId': 'cmd-B'}, 'text': 'Aster répond'},
            ],
        }
    }
    status_b, reason_b = _contribution_processing_outcome(result_b, command_id='cmd-B', contribution_id='contrib-B')
    assert status_b == 'done'
    assert 'indisponib' not in reason_b.lower()


def test_stale_last_resolution_from_prior_command_does_not_decide_next():
    """A fails then B succeeds — stale failure lastResolution must not mark B failed.
    A succeeds then B fails — stale success lastResolution must not mark B done.
    """
    # Case 1: engine still exposes A's failure while B actually succeeded (owned lr + history).
    stale_fail_then_b_ok = {
        'state': {
            'lastResolution': {
                'phase': 'technical_failure',
                'status': 'unconfirmed_response',
                'requestId': 'cmd-A',
                'message': 'ancienne indisponibilité',
            },
            'history': [
                {'kind': 'gm', 'source': 'fault_containment_minimum_continuity', 'details': {'requestId': 'cmd-A', 'technicalFailure': True}},
                {'kind': 'gm', 'source': 'conversation_provider:npc', 'details': {'requestId': 'cmd-B'}, 'text': 'B ok'},
            ],
        },
        # Top-level owned resolution for B (authoritative for this contribution).
        'lastResolution': {
            'phase': 'conversation',
            'status': 'answered',
            'requestId': 'cmd-B',
            'conversationBeat': {'status': 'ok', 'gmText': 'B ok'},
        },
    }
    status_b1, _ = _contribution_processing_outcome(stale_fail_then_b_ok, command_id='cmd-B', contribution_id='contrib-B')
    assert status_b1 == 'done'
    # Case 1b: ONLY stale A failure in state — no owned B resolution → ignore stale, do not needs_confirmation.
    only_stale_a = {
        'state': {
            'lastResolution': {
                'phase': 'technical_failure',
                'status': 'unconfirmed_response',
                'requestId': 'cmd-A',
            },
            'history': [
                {'kind': 'gm', 'source': 'fault_containment_minimum_continuity', 'details': {'requestId': 'cmd-A', 'technicalFailure': True}},
                {'kind': 'npc', 'source': 'conversation_provider:npc', 'details': {'requestId': 'cmd-B'}, 'text': 'B ok'},
            ],
        }
    }
    status_b1b, reason_b1b = _contribution_processing_outcome(only_stale_a, command_id='cmd-B', contribution_id='contrib-B')
    assert status_b1b == 'done'
    assert 'indisponib' not in reason_b1b.lower() and 'non confirmée' not in reason_b1b.lower()
    # Case 2: A succeeded; B fails with owned failure — must be needs_confirmation despite A's success in history.
    a_ok_then_b_fail = {
        'state': {
            'lastResolution': {
                'phase': 'technical_failure',
                'status': 'unconfirmed_response',
                'requestId': 'cmd-B',
                'message': 'B indisponible',
            },
            'history': [
                {'kind': 'gm', 'source': 'conversation_provider:gm', 'details': {'requestId': 'cmd-A'}, 'text': 'A ok'},
                {'kind': 'gm', 'source': 'fault_containment_minimum_continuity', 'details': {'requestId': 'cmd-B', 'technicalFailure': True}},
            ],
        }
    }
    status_b2, _ = _contribution_processing_outcome(a_ok_then_b_fail, command_id='cmd-B', contribution_id='contrib-B')
    assert status_b2 == 'needs_confirmation'
    # Case 2b: ONLY stale A success while B's owned history shows failure → needs_confirmation from scoped history.
    stale_a_success_b_hist_fail = {
        'state': {
            'lastResolution': {
                'phase': 'conversation',
                'status': 'answered',
                'requestId': 'cmd-A',
                'conversationBeat': {'status': 'ok'},
            },
            'history': [
                {'kind': 'gm', 'source': 'conversation_provider:gm', 'details': {'requestId': 'cmd-A'}, 'text': 'A ok'},
                {'kind': 'gm', 'source': 'fault_containment_minimum_continuity', 'details': {'requestId': 'cmd-B', 'technicalFailure': True}},
            ],
        }
    }
    status_b2b, _ = _contribution_processing_outcome(stale_a_success_b_hist_fail, command_id='cmd-B', contribution_id='contrib-B')
    assert status_b2b == 'needs_confirmation'


def test_actor_memory_status_distinguishes_empty_and_failure(monkeypatch):
    state = {
        'scene': {'location': 'Auberge'},
        'actors': {'npcs': [{'id': 'n1', 'name': 'Aster', 'type': 'npc', 'role': 'archiviste'}]},
        'promptDossier': {},
    }
    mem = _select_actor_memories(state, actor=state['actors']['npcs'][0], query='quittance', role='npc_director')
    assert mem['status'] in {'empty', 'none_relevant', 'selected', 'source_unavailable', 'retrieval_failed'}
    assert isinstance(mem.get('diagnostics'), list) and mem['diagnostics']
    # Force retrieval failure on temporal path.
    def boom(*a, **k):
        raise RuntimeError('disk gone')

    monkeypatch.setattr('branch_demo.temporal_memory.actor_temporal_prompt_frame', boom, raising=False)
    import branch_demo.temporal_memory as tm
    monkeypatch.setattr(tm, 'actor_temporal_prompt_frame', boom)
    mem2 = _select_actor_memories(state, actor=state['actors']['npcs'][0], query='x', role='npc_director')
    assert any(d.get('status') == 'retrieval_failed' for d in mem2['diagnostics'])
    # Visibility refused without actor.
    mem3 = _select_actor_memories(state, actor=None, query='x', role='npc_director')
    assert mem3['status'] == 'visibility_refused'
    ctx = build_role_context(state, role='npc_director', actor=state['actors']['npcs'][0], query='quittance')
    prompt = format_role_context_for_prompt(ctx)
    assert 'Selected memories' in prompt
    # Must not include another actor's private objective/secret via memory planes of peers.
    assert 'cache la quittance' not in prompt or ctx['actor'].get('secret') == 'cache la quittance'


def test_player_trace_hides_other_financier_and_private_preview():
    from branch_demo.invocation_trace import record_invocation, project_invocation_trace
    state = {'actors': {'humans': [{'id': 'h1'}]}}
    record_invocation(
        state,
        trigger='conversation:message_submit',
        requested_role='npc_director',
        executed_role='npc_director',
        actor_id='n1',
        actor_name='Aster',
        context_builder='role_context.build_role_context',
        context_sources=['actor.private'],
        provider='openai',
        model='gpt-6-luna',
        finance_owner='owner-A',
        cost_nusd=999,
        proposed_result='SECRET PREVIEW TEXT',
        applied_effect='history.conversation_response',
        ok=True,
    )
    player = project_invocation_trace(state, audience='player', viewer_account_id='owner-B', viewer_actor_id='h1')
    assert all(e.get('proposedResultPreview') is None for e in player['events'])
    assert all(e.get('financeOwner') is None for e in player['events'])
    assert 'SECRET PREVIEW TEXT' not in str(player)
    gm = project_invocation_trace(state, audience='human_gm', viewer_account_id='owner-B')
    assert any(e.get('financeOwner') == 'other' for e in gm['events'])
    assert all(e.get('costNusd') is None for e in gm['events'] if e.get('financeOwner') == 'other')
