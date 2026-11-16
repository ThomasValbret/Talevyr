"""Root-only deliberate acknowledge-unknown, pure native probe, no live services."""
import concurrent.futures
import fcntl
import json
from pathlib import Path
import sqlite3
import threading
import uuid

import pytest
from beta import store as s
from beta.reconcile import acknowledge_uncertain, ReconciliationError
def command_status_snapshot(*args, **kwargs):
    # The isolated fixture binds db.database.DB_PATH before importing its probe.
    from beta.native_status import command_status_snapshot as probe
    return probe(*args, **kwargs)


@pytest.fixture
def isolated(tmp_path,monkeypatch):
    monkeypatch.setattr(s,'ROOT',tmp_path/'control');s.init()
    ids={name:str(uuid.uuid4()) for name in ['party','space','owner','actor','native','new_native']}
    command='after-ack-revoked-13-1'
    with s.db() as c:
        for name in ['owner','actor']:
            c.execute("INSERT INTO users(id,name,status,level) VALUES (?,?,?,?)",(ids[name],name,'active','manager' if name=='owner' else 'player'))
        c.execute("INSERT INTO spaces(id,owner,name,status) VALUES (?,?,?,'ready')",(ids['space'],ids['owner'],'synthetic'))
        c.execute("INSERT INTO memberships VALUES (?,?,'player',0)",(ids['space'],ids['actor']))
        c.execute('INSERT INTO parties VALUES (?,?,?,?,?,?,?,?,?)',(ids['party'],ids['space'],'synthetic',ids['native'],'PRIVATE_OPERATOR_CAP','PRIVATE_JOIN','playable',ids['owner'],'fixture-request'))
        c.execute("INSERT INTO participants(party,user,active,seat,actor,cap) VALUES (?,?,0,'seat','actor','PRIVATE_PLAYER_CAP')",(ids['party'],ids['actor']))
        c.execute("INSERT INTO party_operations(party,command,kind,native,user,payload,status,result,error,plan) VALUES (?,?,?,?,?,?,'uncertain',NULL,'Issue moteur incertaine','{}')",(ids['party'],command,'engine:/action',ids['native'],ids['actor'],json.dumps({'text':'contribution synthétique'},sort_keys=True,ensure_ascii=False)))
    native=tmp_path/'native.sqlite'
    with sqlite3.connect(native) as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('CREATE TABLE sessions(id TEXT PRIMARY KEY,active_command_id TEXT,workspace_state TEXT,revision INTEGER)')
        c.execute('CREATE TABLE session_commands(session_id TEXT,command_id TEXT,status TEXT,result_json TEXT)')
        c.execute('CREATE TABLE attempts(id TEXT,cost REAL,bound REAL)')
        for name in ['native','new_native']:
            c.execute('INSERT INTO sessions VALUES (?,?,?,?)',(ids[name],None,'{"history":["conséquence persistée"],"biography":"confirmée"}',9))
        c.execute('INSERT INTO session_commands VALUES (?,?,?,?)',(ids['native'],command,'completed','{"private":"PRIVATE_NATIVE_RESULT"}'))
        c.execute('INSERT INTO attempts VALUES (?,?,?)',('prior-cost',.01,.02))
    from db import database
    monkeypatch.setattr(database,'DB_PATH',native)
    return ids,command,native


def acknowledge(ids,command,probe=None,**kwargs):
    return acknowledge_uncertain(ids['party'],ids['native'],command,evidence='reviewed-private-evidence-reference',
                                 acknowledge_unknown=True,probe=probe or (lambda sp,sid,key:command_status_snapshot(sid,key)),**kwargs)


def intent(ids,command):
    with s.db() as c:return dict(c.execute('SELECT * FROM party_operations WHERE party=? AND command=?',(ids['party'],command)).fetchone())


def test_after_ack_revoke_can_be_root_reviewed_without_replaying_or_restoring_rights(isolated):
    ids,command,native=isolated
    with sqlite3.connect(native) as c:
        before=c.execute('SELECT * FROM sessions').fetchall();commands=c.execute('SELECT * FROM session_commands').fetchall();costs=c.execute('SELECT * FROM attempts').fetchall()
    result=acknowledge(ids,command)
    assert result['status']=='reviewed_uncertain' and result['outcome'].startswith('inconnue')
    assert result['engineReplayed'] is False and result['permissionsChanged'] is False and result['costsChanged'] is False
    assert intent(ids,command)['status']=='reviewed_uncertain' and intent(ids,command)['result'] is None
    with s.db() as c:
        assert c.execute('SELECT active FROM memberships WHERE space=? AND user=?',(ids['space'],ids['actor'])).fetchone()[0]==0
        assert c.execute('SELECT active FROM participants WHERE party=? AND user=?',(ids['party'],ids['actor'])).fetchone()[0]==0
        assert c.execute('SELECT native FROM parties WHERE id=?',(ids['party'],)).fetchone()[0]==ids['native']
        events=c.execute('SELECT user,kind,payload FROM events').fetchall();assert len(events)==1
        assert events[0]['user']=='host-root' and events[0]['kind']=='uncertain_intent_reviewed'
        output=json.dumps(result)+events[0]['payload']
    assert 'PRIVATE_' not in output and command not in output
    with sqlite3.connect(native) as c:
        assert c.execute('SELECT * FROM sessions').fetchall()==before
        assert c.execute('SELECT * FROM session_commands').fetchall()==commands
        assert c.execute('SELECT * FROM attempts').fetchall()==costs
    with pytest.raises(ReconciliationError,match='intention_non_incertaine'):acknowledge(ids,command)
    with s.db() as c:assert c.execute('SELECT count(*) FROM events').fetchone()[0]==1


def test_root_gate_and_explicit_ack_are_required(isolated,monkeypatch):
    ids,command,native=isolated
    monkeypatch.setattr('beta.reconcile.os.geteuid',lambda:10001)
    with pytest.raises(PermissionError):acknowledge(ids,command)
    monkeypatch.setattr('beta.reconcile.os.geteuid',lambda:0)
    with pytest.raises(ReconciliationError,match='confirmation_explicite'):
        acknowledge_uncertain(ids['party'],ids['native'],command,evidence='reviewed')
    assert intent(ids,command)['status']=='uncertain'


def test_live_party_flock_is_refused(isolated):
    ids,command,native=isolated
    folder=s.ROOT/'party-locks';folder.mkdir();lock=(folder/(ids['party']+'.lock')).open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    try:
        with pytest.raises(ReconciliationError,match='operation_partie_encore_active'):acknowledge(ids,command)
    finally:lock.close()
    assert intent(ids,command)['status']=='uncertain'


@pytest.mark.parametrize('mode',['active-id','running-row'])
def test_no_native_running_command_is_ever_ignored(isolated,mode):
    ids,command,native=isolated
    with sqlite3.connect(native) as c:
        if mode=='active-id':c.execute('UPDATE sessions SET active_command_id=? WHERE id=?',('other-command',ids['native']))
        else:c.execute('INSERT INTO session_commands VALUES (?,?,?,?)',(ids['native'],'other-command','running','PRIVATE_RESULT'))
    with pytest.raises(ReconciliationError,match='commande_moteur_encore_active'):acknowledge(ids,command)
    assert intent(ids,command)['status']=='uncertain'


@pytest.mark.parametrize('mode',['wrong-source','missing-key','done'])
def test_source_command_and_uncertain_status_must_match_exactly(isolated,mode):
    ids,command,native=isolated
    if mode=='wrong-source':
        with pytest.raises(ReconciliationError,match='source_differente'):
            acknowledge_uncertain(ids['party'],ids['new_native'],command,evidence='reviewed',acknowledge_unknown=True,probe=lambda *a:pytest.fail('probe must not run'))
    elif mode=='missing-key':
        with pytest.raises(ReconciliationError,match='intention_introuvable'):acknowledge(ids,command+'-missing')
    else:
        with s.db() as c:c.execute("UPDATE party_operations SET status='done' WHERE party=?",(ids['party'],))
        with pytest.raises(ReconciliationError,match='intention_non_incertaine'):acknowledge(ids,command)


def test_no_control_db_transaction_spans_native_probe(isolated):
    ids,command,native=isolated;entered=threading.Event();release=threading.Event()
    def delayed(space,sid,key):
        entered.set();assert release.wait(3);return command_status_snapshot(sid,key)
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        future=pool.submit(acknowledge,ids,command,delayed);assert entered.wait(1)
        try:
            with sqlite3.connect(s.ROOT/'control.sqlite',timeout=.1) as c:
                c.execute('BEGIN IMMEDIATE');c.execute("UPDATE users SET status='suspended' WHERE id=?",(ids['actor'],));c.commit()
        finally:release.set()
        assert future.result(timeout=2)['status']=='reviewed_uncertain'
    with s.db() as c:assert c.execute('SELECT status FROM users WHERE id=?',(ids['actor'],)).fetchone()[0]=='suspended'


def test_current_branch_is_also_probed_and_never_changed(isolated):
    ids,command,native=isolated;seen=[]
    with s.db() as c:c.execute('UPDATE parties SET native=? WHERE id=?',(ids['new_native'],ids['party']))
    def observe(space,sid,key):seen.append(sid);return command_status_snapshot(sid,key)
    result=acknowledge(ids,command,observe)
    assert seen==[ids['native'],ids['new_native']] and result['obsoleteBranch'] is True
    with s.db() as c:assert c.execute('SELECT native FROM parties WHERE id=?',(ids['party'],)).fetchone()[0]==ids['new_native']


def test_changed_intent_during_probe_is_not_overwritten(isolated):
    ids,command,native=isolated
    def changed(space,sid,key):
        with s.db() as c:c.execute("UPDATE party_operations SET status='rejected' WHERE party=?",(ids['party'],))
        return command_status_snapshot(sid,key)
    with pytest.raises(ReconciliationError,match='intention_ou_branche_modifiee'):acknowledge(ids,command,changed)
    assert intent(ids,command)['status']=='rejected'
    with s.db() as c:assert c.execute('SELECT count(*) FROM events').fetchone()[0]==0


@pytest.mark.parametrize('reply',[{}, {'session':'wrong','hasActiveCommand':False,'commandStatus':'completed'},None])
def test_bad_probe_cannot_clear_fence(isolated,reply):
    ids,command,native=isolated
    with pytest.raises(ReconciliationError,match='statut_moteur_invalide'):acknowledge(ids,command,lambda *a:reply)
    assert intent(ids,command)['status']=='uncertain'


def test_probe_returns_only_status_without_result_or_canonical_state(isolated):
    ids,command,native=isolated
    status=command_status_snapshot(ids['native'],command)
    assert status=={'session':ids['native'],'hasActiveCommand':False,'commandStatus':'completed'}
    assert 'PRIVATE_' not in json.dumps(status)


def test_new_root_reconciliation_locks_remain_writable_by_portal_owner(isolated):
    import os,stat
    ids,command,native=isolated
    os.chown(s.ROOT,10001,10001)
    acknowledge(ids,command)
    folder=s.ROOT/'party-locks';lock=folder/(ids['party']+'.lock')
    assert folder.stat().st_uid==10001 and folder.stat().st_gid==10001
    assert lock.stat().st_uid==10001 and lock.stat().st_gid==10001
    assert stat.S_IMODE(folder.stat().st_mode)==0o700 and stat.S_IMODE(lock.stat().st_mode)==0o600


def test_reviewed_key_stays_closed_even_after_separate_administrative_readmission(isolated):
    from fastapi import HTTPException
    from beta.operations import operation
    ids,command,native=isolated
    acknowledge(ids,command)
    # A later, separate administrative readmission is not performed by the CLI.
    with s.db() as c:
        c.execute('UPDATE memberships SET active=1 WHERE space=? AND user=?',(ids['space'],ids['actor']))
        c.execute('UPDATE participants SET active=1 WHERE party=? AND user=?',(ids['party'],ids['actor']))
        actor=dict(c.execute('SELECT * FROM users WHERE id=?',(ids['actor'],)).fetchone())
        party=dict(c.execute('SELECT * FROM parties WHERE id=?',(ids['party'],)).fetchone())
    with pytest.raises(HTTPException,match='Issue examinée sans rejeu'):
        with operation(actor,party,command,'engine:/action',{'text':'contribution synthétique'},play=True):
            pytest.fail('A consumed reviewed key must never reach an engine handler')
    assert intent(ids,command)['status']=='reviewed_uncertain'
