"""Bounded synthetic service failures; no real systemctl/Docker/provider is invoked."""
import ast
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from types import SimpleNamespace
import uuid
import time
import pytest

from deploy.beta.backup import perform_backup
from deploy.beta.install import install_release
from deploy.beta.ops_runtime import SERVICES


@pytest.fixture(autouse=True)
def controlled_install_readiness_time(monkeypatch):
    # Only the install module's clock is replaced. No real sleep, service or Docker
    # call is used by these fixture tests, including persistent startup failures.
    from deploy.beta import install
    class Clock:
        elapsed = 0.0
        strftime = staticmethod(time.strftime)
        gmtime = staticmethod(time.gmtime)
        def monotonic(self):return self.elapsed
        def sleep(self, seconds):self.elapsed += seconds
    clock = Clock()
    monkeypatch.setattr(install, 'time', clock)
    return clock


class FakeRuntime:
    def __init__(self, ids=(), missing=(), failure=None, effect_before_failure=False):
        self.services = {SERVICES[0]: True, SERVICES[1]: False, SERVICES[2]: True}
        self.containers = {'talevyr-beta-'+ident: True for ident in ids if ident not in missing}
        self.calls = []
        self.failure = failure or (lambda args: False)
        self.effect_before_failure = effect_before_failure
        self.sha = 'a'*40
        self.root = None
        self.preflight_barriers = []

    def __call__(self, args, **kwargs):
        self.calls.append(tuple(args))
        fail = self.failure(args)
        result = SimpleNamespace(returncode=1 if fail else 0, stdout='', stderr='simulated failure' if fail else '')
        if fail and not self.effect_before_failure:
            return result
        if args[:2] == ['systemctl', 'is-active']:
            result.returncode = 0 if self.services.get(args[-1], False) else 3
        elif args[:2] == ['systemctl', 'stop']:
            self.services[args[-1]] = False
        elif args[:2] == ['systemctl', 'start']:
            self.services[args[-1]] = True
        elif args[:2] == ['docker', 'inspect']:
            name = args[-1]
            if name not in self.containers:
                result.returncode = 1
                result.stderr = 'No such object: fixture'
            else:
                result.stdout = json.dumps([{'State': {'Running': self.containers[name]},
                    'Config': {'Labels': {'talevyr.beta.space': name.removeprefix('talevyr-beta-')}}}])
        elif args[:2] == ['docker', 'stop']:
            self.containers[args[-1]] = False
        elif args[:2] == ['docker', 'start']:
            self.containers[args[-1]] = True
        elif args[:2] == ['docker', 'run']:
            result.stdout = self.sha+'\n'
        elif '-m' in args and 'beta.controller' in args:
            ident = args[-2]
            self.containers['talevyr-beta-'+ident] = True
        elif '-m' in args and 'beta.preflight' in args:
            self.preflight_barriers.append((self.root/'maintenance').exists())
            assert self.services[SERVICES[2]]
            assert all(self.containers.values())
        return result


def fixture(tmp_path, *, queued=False):
    root=tmp_path/'control';root.mkdir();spaces=tmp_path/'spaces';spaces.mkdir()
    ids=[str(uuid.uuid4()) for _ in range(3 if queued else 2)]
    with sqlite3.connect(root/'control.sqlite') as c:
        c.execute('CREATE TABLE spaces(id TEXT,status TEXT,error TEXT)')
        c.executemany('INSERT INTO spaces VALUES (?,?,?)',[(ident,'queued' if queued and n==2 else 'ready','') for n,ident in enumerate(ids)])
    for ident in ids[:2]:
        folder=spaces/ident/'data';folder.mkdir(parents=True);(folder.parent/'bridge').write_text('synthetic-private-bridge')
        with sqlite3.connect(folder/'game.sqlite') as c:
            c.execute('CREATE TABLE events(body TEXT)');c.execute('INSERT INTO events VALUES (?)',('fiction-preserved',))
    (root/'owner-id').write_text(str(uuid.uuid4()));(root/'release.env').write_text('TALEVYR_APP_SHA='+'b'*40+'\n')
    policy=tmp_path/'approved-image.json';policy.write_text(json.dumps({'sha':'b'*40,'image':'sha256:'+'b'*64}))
    return root,spaces,ids,policy


def backup_case(tmp_path, rt, parts):
    root,spaces,ids,policy=parts
    return perform_backup(root=root,spaces=spaces,backups=tmp_path/'backups',restore_root=tmp_path/'restore',policy=policy,run_command=rt)


def test_baseline_finally_skips_other_recoveries_after_first_start_failure():
    # Execute the exact audited finally AST, with no real subprocess/system service.
    source=subprocess.check_output(['git','show','a0c553d:deploy/beta/backup.py'],text=True)
    node=next(n for n in ast.parse(source).body if isinstance(n,ast.Try))
    calls=[]
    def fake(args,**kwargs):
        calls.append(args)
        if args[:2]==['docker','start']:raise subprocess.CalledProcessError(1,args)
    env={'subprocess':SimpleNamespace(run=fake),'stopped':['engine-A','engine-B'],'services_stopped':True,
         'lock':object(),'fcntl':SimpleNamespace(flock=lambda *a:None,LOCK_UN=0)}
    import pytest
    with pytest.raises(subprocess.CalledProcessError):exec(compile(ast.Module(body=node.finalbody,type_ignores=[]),'audited-finally','exec'),env)
    assert calls==[['docker','start','engine-A']]


def test_backup_failed_engine_does_not_skip_other_engine_portal_or_timer(tmp_path):
    parts=fixture(tmp_path);root,spaces,ids,_=parts
    bad='talevyr-beta-'+ids[0]
    rt=FakeRuntime(ids,failure=lambda a:a==['docker','start',bad])
    proof=backup_case(tmp_path,rt,parts)
    assert proof['backupComplete'] and proof['status']=='degraded'
    assert ['docker','start','talevyr-beta-'+ids[1]] in [list(a) for a in rt.calls]
    assert rt.services[SERVICES[0]] and rt.services[SERVICES[2]]
    assert rt.containers['talevyr-beta-'+ids[1]] and proof['recoveryRequired']==[bad]
    with sqlite3.connect(root/'control.sqlite') as c:assert c.execute('SELECT status FROM spaces WHERE id=?',(ids[0],)).fetchone()[0]=='failed'
    assert any(e['phase']=='resume' and e['component']==bad for e in proof['errors'])


def test_backup_queued_space_without_container_keeps_intention_and_data(tmp_path):
    parts=fixture(tmp_path,queued=True);rt=FakeRuntime(parts[2],missing=[parts[2][-1]])
    proof=backup_case(tmp_path,rt,parts)
    assert proof['backupComplete'] and proof['status']=='ok'
    assert proof['warnings'][0]['state']=='queued'
    with sqlite3.connect(Path(proof['backup'])/'control/control.sqlite') as c:assert c.execute("SELECT count(*) FROM spaces WHERE status='queued'").fetchone()[0]==1
    assert not any(args[:2]==('docker','start') and args[-1].endswith(parts[2][-1]) for args in rt.calls)


def test_backup_stop_returning_error_after_effect_is_reported_and_resumed(tmp_path):
    parts=fixture(tmp_path);rt=FakeRuntime(parts[2],failure=lambda a:a==['systemctl','stop',SERVICES[2]],effect_before_failure=True)
    proof=backup_case(tmp_path,rt,parts)
    assert proof['backupComplete'] and proof['status']=='degraded'
    assert proof['errors'][0]['phase']=='stop'
    assert rt.services[SERVICES[0]] and rt.services[SERVICES[2]]
    assert not proof['recoveryRequired']


def test_backup_unstopped_writer_prevents_snapshot_but_still_recovers(tmp_path):
    parts=fixture(tmp_path);rt=FakeRuntime(parts[2],failure=lambda a:a==['systemctl','stop',SERVICES[2]])
    proof=backup_case(tmp_path,rt,parts)
    assert not proof['backupComplete'] and proof['status']=='degraded'
    assert rt.services[SERVICES[0]] and rt.services[SERVICES[2]]
    assert all(rt.containers.values())
    assert not (Path(proof['backup'])/'control/control.sqlite').exists()


def test_backup_failed_start_after_effect_retains_error_without_false_outage(tmp_path):
    parts=fixture(tmp_path);bad='talevyr-beta-'+parts[2][0]
    rt=FakeRuntime(parts[2],failure=lambda a:a==['docker','start',bad],effect_before_failure=True)
    proof=backup_case(tmp_path,rt,parts)
    assert proof['backupComplete'] and proof['errors'] and not proof['recoveryRequired']
    assert all(rt.containers.values()) and rt.services[SERVICES[2]]


def install_case(tmp_path, failure=None, queued=False):
    parts=fixture(tmp_path,queued=queued);root,spaces,ids,policy=parts
    rt=FakeRuntime(ids,missing=[ids[-1]] if queued else [],failure=failure);rt.root=root
    release_root=tmp_path/'releases';release=release_root/rt.sha;release.mkdir(parents=True)
    (release/'.release-sha').write_text(rt.sha);(release/'beta').mkdir();(release/'beta/app.py').write_text('# maintenance gate fixture')
    templates=release/'deploy/beta';templates.mkdir(parents=True)
    for name in SERVICES:(templates/name).write_text('WorkingDirectory=@RELEASE@\n')
    (templates/'Caddyfile.fragment').write_text('\ntalevyr.intelmusic.tech {\n}\n')
    units=tmp_path/'units';units.mkdir()
    for name in SERVICES:(units/name).write_text('old-launch')
    caddy=tmp_path/'Caddyfile';caddy.write_text('unrelated.example {}\n')
    proof=install_release(rt.sha,'sha256:'+'a'*64,root=root,release_root=release_root,backups=tmp_path/'backups',policy=policy,units=units,caddy=caddy,run_command=rt)
    return proof,rt,parts


def test_install_owner_failure_is_before_launch_mutation(tmp_path):
    proof,rt,parts=install_case(tmp_path,lambda a:'-c' in a)
    assert proof['status']=='not-engaged' and not proof['writesReopened']
    assert not (parts[0]/'maintenance').exists()
    assert not any(a[:2]==('systemctl','stop') for a in rt.calls)
    assert json.loads(parts[3].read_text())['sha']=='b'*40


def test_install_keeps_publication_gate_until_real_serving_preflight(tmp_path):
    proof,rt,parts=install_case(tmp_path,queued=True)
    assert proof['status']=='ok' and proof['writesReopened']
    assert rt.preflight_barriers==[True] and not (parts[0]/'maintenance').exists()
    assert rt.services[SERVICES[0]] and rt.services[SERVICES[2]]
    replacements=[a for a in rt.calls if 'beta.controller' in a]
    assert len(replacements)==2 # Queued intention remains for timer, not a missing-container failure.


def test_install_partial_replacement_keeps_failure_maintenance_and_current_data(tmp_path):
    counter={'n':0}
    def failure(a):
        if 'beta.controller' in a:
            counter['n']+=1
            return counter['n']==2
        return False
    proof,rt,parts=install_case(tmp_path,failure)
    assert proof['status']=='maintenance' and not proof['writesReopened'] and not proof['dataRestored']
    assert (parts[0]/'maintenance').exists()
    assert not rt.services[SERVICES[0]] and not rt.services[SERVICES[2]]
    assert (Path(proof['launchBackup'])/'approved-image.json').exists()
    for ident in parts[2]:
        with sqlite3.connect(parts[1]/ident/'data/game.sqlite') as c:assert c.execute('SELECT body FROM events').fetchone()[0]=='fiction-preserved'


def test_install_failed_serving_preflight_does_not_reopen_or_start_old_code(tmp_path):
    proof,rt,parts=install_case(tmp_path,lambda a:'beta.preflight' in a)
    assert proof['status']=='maintenance' and rt.preflight_barriers==[]
    assert not proof['writesReopened'] and (parts[0]/'maintenance').exists()
    assert not rt.services[SERVICES[2]] and not rt.services[SERVICES[0]]
    assert any(e['phase']=='preflight' for e in proof['errors'])


def test_backup_records_multiple_restart_failures_but_attempts_all(tmp_path):
    parts=fixture(tmp_path);bad='talevyr-beta-'+parts[2][0]
    rt=FakeRuntime(parts[2],failure=lambda a:a in [['docker','start',bad],['systemctl','start',SERVICES[2]],['systemctl','start',SERVICES[0]]])
    proof=backup_case(tmp_path,rt,parts)
    assert len([e for e in proof['errors'] if e['phase']=='resume'])==3
    assert proof['recoveryRequired']==[bad,SERVICES[2],SERVICES[0]]
    assert rt.containers['talevyr-beta-'+parts[2][1]]


def test_initial_controller_attempt_is_independent_of_portal_and_timer(tmp_path):
    parts=fixture(tmp_path);rt=FakeRuntime(parts[2],failure=lambda a:a==['systemctl','start',SERVICES[1]])
    rt.services[SERVICES[1]]=True
    proof=backup_case(tmp_path,rt,parts)
    assert proof['backupComplete'] and SERVICES[1] in proof['recoveryRequired']
    assert rt.services[SERVICES[0]] and rt.services[SERVICES[2]]


def test_install_unsuccessful_initial_stop_does_not_claim_public_writes_closed(tmp_path):
    proof,rt,parts=install_case(tmp_path,lambda a:a==['systemctl','stop',SERVICES[2]])
    assert proof['status']=='not-engaged-existing-service-running'
    assert proof['observedServices'][SERVICES[2]] is True
    assert not proof['writesSuspended'] and not proof['launchFilesChanged']
    assert json.loads(parts[3].read_text())['sha']=='b'*40


def test_install_waits_for_two_transient_identity_failures_before_opening(tmp_path):
    seen={'count':0,'barriers':[]}
    def failure(args):
        if 'beta.preflight' in args:
            seen['count']+=1
            seen['barriers'].append((tmp_path/'control/maintenance').exists())
            return seen['count']<=2
        return False
    proof,rt,parts=install_case(tmp_path,failure)
    assert proof['status']=='ok' and proof['writesReopened']
    assert seen['count']==3 and seen['barriers']==[True,True,True]
    assert [a['ready'] for a in proof['readinessAttempts']]==[False,False,True]
    assert proof['readinessElapsedSeconds']==.5
    assert proof['errors']==[] # Transient observations are not final failures.
    assert not (parts[0]/'maintenance').exists()
    checks=[i for i,a in enumerate(rt.calls) if 'beta.preflight' in a]
    timer=next(i for i,a in enumerate(rt.calls) if a==('systemctl','start',SERVICES[0]))
    assert timer>checks[-1]


def test_install_persistent_identity_failure_is_bounded_and_never_reopens(tmp_path):
    proof,rt,parts=install_case(tmp_path,lambda a:'beta.preflight' in a)
    assert proof['status']=='maintenance' and not proof['writesReopened']
    assert (parts[0]/'maintenance').exists()
    assert len(proof['readinessAttempts'])==120
    assert proof['readinessElapsedSeconds']==proof['readinessTimeoutSeconds']==30
    assert all(not a['ready'] for a in proof['readinessAttempts'])
    assert len([e for e in proof['errors'] if e['phase']=='preflight'])==1
    assert not rt.services[SERVICES[0]] and not rt.services[SERVICES[2]]
