"""Quiescent beta backup. Every recovery is attempted even after a partial failure.
Only root CLI operates services; tests pass isolated paths and a simulated runner.
"""
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from deploy.beta.ops_runtime import SERVICES, stop_order, active, attempt, command, docker_info


def perform_backup(*, root=Path('/var/lib/talevyr-beta'),
                   spaces=Path('/var/lib/talevyr-beta-spaces'),
                   backups=Path('/var/backups/talevyr/prompt13'),
                   restore_root=Path('/var/lib/talevyr-beta-restore-check'),
                   policy=Path('/etc/talevyr-beta/approved-image.json'), run_command=command):
    assert os.geteuid() == 0
    old_umask = os.umask(0o077)
    deployment_lock = (root / 'deployment.lock').open('a')
    fcntl.flock(deployment_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    lock = (root / 'controller.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    with sqlite3.connect(root / 'control.sqlite') as c:
        entries = list(c.execute('SELECT id,status FROM spaces'))
    for ident, _ in entries:
        uuid.UUID(ident)
    run_id = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8]
    backup = backups / ('sealed-' + run_id)
    backup.mkdir(parents=True, mode=0o700)
    restore = restore_root / run_id
    restore.mkdir(parents=True, mode=0o700)
    started = time.monotonic()
    proof = {'backup': str(backup), 'restoredIntegrityCheck': str(restore), 'scope': 'only beta',
             'backupComplete': False, 'errors': [], 'warnings': [], 'resumed': [],
             'secrets': 'private backup; subprocess output and secrets are not exported'}
    services = {name: active(run_command, name) for name in SERVICES}
    def resume_service(name):
        attempt(run_command, ['systemctl', 'start', name], proof['errors'], 'resume')
        try:
            running = active(run_command, name)
        except Exception as exc:
            proof['errors'].append({'phase':'resume-state','component':name,'exceptionType':type(exc).__name__})
            running = False
        proof['resumed'].append({'component':name,'running':running})
    containers = []
    try:
        # Record initial states before any stop; a failing stop may still have acted.
        for ident, status in entries:
            name = 'talevyr-beta-' + ident
            info = docker_info(run_command, name)
            if info is None:
                if status not in ('queued', 'failed'):
                    raise RuntimeError('Expected existing space container is absent')
                proof['warnings'].append({'space': ident, 'state': status, 'container': 'not yet created'})
                continue
            assert info['Config']['Labels'].get('talevyr.beta.space') == ident, 'Foreign container preserved'
            if info['State']['Running']:
                containers.append((ident, name))
        for name in stop_order():
            if services[name]:
                attempt(run_command, ['systemctl', 'stop', name], proof['errors'], 'stop')
        for ident, name in containers:
            attempt(run_command, ['docker', 'stop', '--time', '20', name], proof['errors'], 'stop')
        # Command success is not proof of quiescence, and a partial stop is not ignored.
        if any(active(run_command, name) for name in SERVICES if services[name]):
            raise RuntimeError('A beta service still writes; backup not started')
        for ident, name in containers:
            info = docker_info(run_command, name)
            if info and info['State']['Running']:
                raise RuntimeError('A beta engine still writes; backup not started')

        def snapshot(source, destination):
            destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with sqlite3.connect('file:' + str(source) + '?mode=ro', uri=True) as src, sqlite3.connect(destination) as dst:
                src.backup(dst)
                assert dst.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
            checked = restore / destination.relative_to(backup)
            checked.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            shutil.copy2(destination, checked)
            with sqlite3.connect(checked) as c:
                assert c.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'

        snapshot(root / 'control.sqlite', backup / 'control/control.sqlite')
        if (root / 'finance.sqlite').exists():
            snapshot(root / 'finance.sqlite', backup / 'control/finance.sqlite')
        # Secrets stay inside this root-only sealed backup, never in QA artifacts.
        secret_dir=root / 'finance-secrets'
        if secret_dir.exists():
            assert secret_dir.is_dir() and not secret_dir.is_symlink()
            for source in secret_dir.iterdir():
                assert source.is_file() and not source.is_symlink(), 'Secret symlink requires review'
                uuid.UUID(source.name)
                target=backup / 'control/finance-secrets' / source.name
                target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
                shutil.copy2(source,target)
                target.chmod(0o600)
        outbox=root / 'finance-cost-outbox'
        if outbox.exists():
            assert outbox.is_dir() and not outbox.is_symlink()
            for source in outbox.rglob('*'):
                assert not source.is_symlink(), 'Outbox symlink requires review'
                if source.is_file():
                    target=backup / 'control/finance-cost-outbox' / source.relative_to(outbox)
                    target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
                    shutil.copy2(source,target)
                    target.chmod(0o600)
        for name in ('owner-id', 'release.env', 'quentin-activation'):
            p = root / name
            if p.exists():
                shutil.copy2(p, backup / 'control' / name)
        for ident, _ in entries:
            folder = spaces / ident
            if not folder.exists():
                continue  # Durable queued intention is already in control.sqlite.
            assert not folder.is_symlink()
            dest = backup / 'spaces' / ident
            dest.mkdir(parents=True)
            if (folder / 'bridge').exists():
                assert not (folder / 'bridge').is_symlink()
                shutil.copy2(folder / 'bridge', dest / 'bridge')
            for p in (folder / 'data').rglob('*'):
                assert not p.is_symlink(), 'Symlink requires review, no host-following copy'
                if not p.is_file():
                    continue
                target = dest / p.relative_to(folder)
                if p.suffix in ('.sqlite', '.db'):
                    snapshot(p, target)
                elif not any(p.name.endswith(x) for x in ('-wal', '-shm', '-journal')):
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, target)
        shutil.copy2(policy, backup / 'approved-image.json')
        files = [p for p in backup.rglob('*') if p.is_file()]
        manifest = {'createdUtc': run_id, 'scope': 'beta writers verified quiescent; no historical production',
                    'files': [{'path': str(p.relative_to(backup)), 'bytes': p.stat().st_size,
                               'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
        text = json.dumps(manifest, indent=2)
        (backup / 'manifest.json').write_text(text)
        proof.update(backupComplete=True, files=len(files), bytes=sum(p.stat().st_size for p in files),
                     manifestSha256=hashlib.sha256(text.encode()).hexdigest(), allSqliteIntegrity='ok',
                     coherence='beta writers verified quiescent together')
    except Exception as exc:
        proof['errors'].append({'phase': 'backup', 'exceptionType': type(exc).__name__,
                                'reason': 'Backup interrupted; sources retained, no restoration performed'})
    finally:
        # Independent attempts: neither a failing docker start nor a partial stop
        # can skip another engine, the portal, lock release or the timer.
        if services.get('talevyr-beta-provider.service'):
            resume_service('talevyr-beta-provider.service')
        for ident, name in containers:
            attempt(run_command, ['docker', 'start', name], proof['errors'], 'resume')
            try:
                info = docker_info(run_command, name)
                restored = bool(info and info['State']['Running'])
            except Exception:
                restored = False
            proof['resumed'].append({'component': name, 'running': restored})
            if not restored:
                try:
                    with sqlite3.connect(root / 'control.sqlite') as c:
                        c.execute("UPDATE spaces SET status='failed',error=? WHERE id=?",
                                  ('Redémarrage interrompu après sauvegarde; reprise disponible, données conservées.', ident))
                except sqlite3.Error as exc:
                    proof['errors'].append({'phase': 'resume-status', 'space': ident, 'exceptionType': type(exc).__name__})
        if services['talevyr-beta.service']:
            resume_service('talevyr-beta.service')
        if services.get('talevyr-beta-contributions.service'):
            resume_service('talevyr-beta-contributions.service')
        # Release the controller lock before independently resuming any initial
        # oneshot/controller task and its timer.
        try:
            fcntl.flock(lock, fcntl.LOCK_UN)
            lock.close()
        except Exception as exc:
            proof['errors'].append({'phase':'unlock','exceptionType':type(exc).__name__})
        if services['talevyr-beta-controller.service']:
            resume_service('talevyr-beta-controller.service')
        if services['talevyr-beta-controller.timer']:
            resume_service('talevyr-beta-controller.timer')
        try:
            fcntl.flock(deployment_lock, fcntl.LOCK_UN)
            deployment_lock.close()
        except Exception as exc:
            proof['errors'].append({'phase':'deployment-unlock','exceptionType':type(exc).__name__})
        os.umask(old_umask)
    proof['recoveryRequired'] = [x['component'] for x in proof['resumed'] if not x['running']]
    proof['status'] = 'ok' if proof['backupComplete'] and not proof['errors'] and not proof['recoveryRequired'] else 'degraded'
    proof['stopStartElapsedSeconds'] = round(time.monotonic() - started, 3)
    (root / 'qa').mkdir(exist_ok=True, mode=0o700)
    (root / 'qa/backup-proof.json').write_text(json.dumps(proof, indent=2))
    return proof


if __name__ == '__main__':
    result = perform_backup()
    print(json.dumps(result))
    raise SystemExit(0 if result['status'] == 'ok' else 1)
