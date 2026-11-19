"""Root-only bounded beta update. No old database restoration or writable fallback.
Usage: python deploy/beta/install.py SHA sha256:IMAGE [--publish]
The candidate portal must implement ROOT/maintenance; only healthz remains readable.
"""
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from deploy.beta.ops_runtime import SERVICES, stop_order, active, attempt, command, docker_info, invoke


class InstallFailure(RuntimeError):
    pass



def wait_for_serving_identity(run_command, release, proof, *, timeout_seconds=30.0, interval_seconds=0.25):
    """Poll the unchanged strict preflight under maintenance, not systemd start state.

    A running unit can precede the application's identity/health readiness. Failed
    startup observations remain separate from final installation errors; only a
    complete successful preflight can let the publication barrier be removed.
    """
    started = time.monotonic()
    deadline = started + timeout_seconds
    proof['readinessAttempts'] = []
    proof['readinessTimeoutSeconds'] = timeout_seconds
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        result, error = invoke(run_command, [sys.executable, '-m', 'beta.preflight'],
                               cwd=release, timeout=min(5.0, remaining))
        ready = error is None and result is not None and result.returncode == 0
        observation = {'attempt': len(proof['readinessAttempts']) + 1,
                       'elapsedSeconds': round(time.monotonic() - started, 3),
                       'ready': ready,
                       'returncode': result.returncode if result is not None else None}
        if error:
            observation['exceptionType'] = error.get('exceptionType')
        # No stdout/stderr, credentials, private modules or request data are copied
        # into the transient record. The validator itself is never weakened.
        proof['readinessAttempts'].append(observation)
        if ready:
            proof['readinessElapsedSeconds'] = observation['elapsedSeconds']
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(interval_seconds, remaining))
    proof['readinessElapsedSeconds'] = round(time.monotonic() - started, 3)
    return False


def install_release(sha, image, *, publish=False, root=Path('/var/lib/talevyr-beta'),
                    release_root=Path('/opt/talevyr-beta-releases'),
                    backups=Path('/var/backups/talevyr/prompt13'),
                    policy=Path('/etc/talevyr-beta/approved-image.json'),
                    units=Path('/etc/systemd/system'), caddy=Path('/etc/caddy/Caddyfile'),
                    run_command=command):
    assert os.geteuid() == 0
    assert re.fullmatch('[a-f0-9]{40}', sha)
    assert re.fullmatch('sha256:[a-f0-9]{64}', image)
    release = release_root / sha
    assert (release / '.release-sha').read_text().strip() == sha
    # Publication barrier is a required property of this candidate, not a promise
    # about the previous release. No old portal is started as a writable rollback.
    app_source = (release / 'beta/app.py').read_text()
    assert 'maintenance' in app_source, 'Candidate lacks the publication barrier'
    lock = (root / 'deployment.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    stamp = time.strftime('update-%Y%m%dT%H%M%SZ-', time.gmtime()) + uuid.uuid4().hex[:8]
    backup = backups / stamp
    backup.mkdir(parents=True, mode=0o700)
    proof = {'candidate': sha, 'image': image, 'launchBackup': str(backup), 'stage': 'preflight',
             'errors': [], 'resumed': [], 'writesReopened': False, 'writesSuspended': False, 'launchFilesChanged': False, 'dataRestored': False}
    old_umask = os.umask(0o077)
    services = {}
    containers = []
    marker = root / 'maintenance'
    changed = False
    try:
        # Owner binding checked from the controlled candidate before stopping any
        # service or modifying launch files. No personal activation/code is read.
        check = "from beta import store as s; assert s.configured(), 'Owner configuration unavailable'"
        result, error = invoke(run_command, [sys.executable, '-c', check], cwd=release)
        if error or result.returncode:
            raise InstallFailure('owner configuration unavailable')
        result, error = invoke(run_command, ['docker', 'run', '--rm', '--network', 'none', '--read-only',
                                            '--entrypoint', 'cat', image, '/app/.release-sha'])
        if error or result.returncode or result.stdout.strip() != sha:
            raise InstallFailure('image provenance mismatch')
        with sqlite3.connect(root / 'control.sqlite') as c:
            entries = list(c.execute('SELECT id,status FROM spaces'))
        for ident, status in entries:
            uuid.UUID(ident)
            info = docker_info(run_command, 'talevyr-beta-' + ident)
            if info is not None:
                assert info['Config']['Labels'].get('talevyr.beta.space') == ident, 'Foreign container preserved'
                containers.append((ident, info['State']['Running']))
            elif status not in ('queued', 'failed'):
                raise InstallFailure('expected existing space container is absent')
        services = {name: active(run_command, name) for name in SERVICES}
        files = [policy, root / 'release.env'] + [units / name for name in SERVICES]
        for p in files:
            if p.exists():
                shutil.copy2(p, backup / p.name)
        # Durable barrier remains if any subsequent operation fails. On the first
        # update from13, stopping the old portal is the actual write suspension.
        marker.write_text(json.dumps({'operation': 'install', 'candidate': sha, 'stage': 'quiescing'}))
        proof['stage'] = 'quiescing'
        changed = True
        stop_errors = len(proof['errors'])
        for name in stop_order():
            if services[name]:
                attempt(run_command, ['systemctl', 'stop', name], proof['errors'], 'stop')
        for ident, was_running in containers:
            if was_running:
                attempt(run_command, ['docker', 'stop', '--time', '20', 'talevyr-beta-' + ident], proof['errors'], 'stop')
        if any(active(run_command, name) for name in SERVICES if services[name]):
            raise InstallFailure('a beta service is still active')
        for ident, _ in containers:
            info = docker_info(run_command, 'talevyr-beta-' + ident)
            if info and info['State']['Running']:
                raise InstallFailure('a beta engine is still active')
        proof['writesSuspended'] = True
        if len(proof['errors']) != stop_errors:
            # Even if eventually stopped, an abnormal command requires diagnosis.
            raise InstallFailure('partial stop reported; no launch files changed')
        proof['stage'] = 'staging'
        proof['launchFilesChanged'] = True
        policy.write_text(json.dumps({'sha': sha, 'image': image}))
        (root / 'release.env').write_text('TALEVYR_APP_SHA=' + sha + '\n')
        for name in SERVICES:
            (units / name).write_text((release / 'deploy/beta' / name).read_text().replace('@RELEASE@', str(release)))
        # Drop-ins survive main-unit overwrite on rollback to older immutable
        # releases that still list required historical InaccessiblePaths.
        # Only the three long-running portal units declare InaccessiblePaths.
        namespace_units = (
            'talevyr-beta.service',
            'talevyr-beta-provider.service',
            'talevyr-beta-contributions.service',
        )
        dropin_src = release / 'deploy/beta/systemd-dropins/10-optional-inaccessible.conf'
        if dropin_src.is_file():
            dropin_text = dropin_src.read_text()
            for name in namespace_units:
                drop_dir = units / (name + '.d')
                drop_dir.mkdir(mode=0o755, exist_ok=True)
                (drop_dir / '10-optional-inaccessible.conf').write_text(dropin_text)
            proof['namespaceDropinsInstalled'] = True
        else:
            proof['namespaceDropinsInstalled'] = False
        if not attempt(run_command, ['systemctl', 'daemon-reload'], proof['errors'], 'stage'):
            raise InstallFailure('daemon reload failed')
        transport=root / 'transport'
        assert not transport.is_symlink(), 'Transport directory must not be a symlink'
        transport.mkdir(exist_ok=True,mode=0o750)
        os.chown(transport,10001,10001);transport.chmod(0o750)
        if not attempt(run_command, ['systemctl', 'start', 'talevyr-beta-provider.service'], proof['errors'], 'start-transport'):
            raise InstallFailure('controlled transport start failed')
        # Controller is serial and root-only; no control DB transaction is held
        # across process creation. Missing queued spaces keep their durable intent.
        for ident, _ in containers:
            if not attempt(run_command, [sys.executable, '-m', 'beta.controller', ident, '--replace'],
                           proof['errors'], 'replace', cwd=release):
                raise InstallFailure('engine replacement failed')
        proof['stage'] = 'private-start'
        if not attempt(run_command, ['systemctl', 'start', 'talevyr-beta.service'], proof['errors'], 'start'):
            raise InstallFailure('candidate portal start failed')
        if not attempt(run_command, ['systemctl', 'start', 'talevyr-beta-contributions.service'], proof['errors'], 'start-consumer'):
            raise InstallFailure('contribution consumer start failed')
        # systemctl start acknowledges the unit, not the app's identity file.
        # The portal still serves only non-sensitive healthz under maintenance.
        proof['stage'] = 'preflight'
        if not wait_for_serving_identity(run_command, release, proof):
            raise InstallFailure('serving identity preflight did not become ready within the bounded wait')
        if publish:
            previous = caddy.read_text()
            shutil.copy2(caddy, backup / 'Caddyfile')
            if '\ntalevyr.intelmusic.tech {' not in previous:
                staged = caddy.with_name('Caddyfile.beta-staged')
                staged.write_text(previous + '\n' + (release / 'deploy/beta/Caddyfile.fragment').read_text())
                if not attempt(run_command, ['caddy', 'validate', '--config', str(staged), '--adapter', 'caddyfile'], proof['errors'], 'publish'):
                    raise InstallFailure('Caddy candidate invalid')
                caddy.write_text(staged.read_text())
                if not attempt(run_command, ['systemctl', 'reload', 'caddy'], proof['errors'], 'publish'):
                    caddy.write_text(previous)
                    attempt(run_command, ['systemctl', 'reload', 'caddy'], proof['errors'], 'restore-caddy')
                    raise InstallFailure('Caddy publication failed, prior file restored')
        proof['stage'] = 'opening'
        if not attempt(run_command, ['systemctl', 'enable', 'talevyr-beta.service', 'talevyr-beta-provider.service', 'talevyr-beta-contributions.service', 'talevyr-beta-controller.timer'], proof['errors'], 'enable'):
            raise InstallFailure('enable failed')
        if not attempt(run_command, ['systemctl', 'start', 'talevyr-beta-controller.timer'], proof['errors'], 'resume'):
            raise InstallFailure('controller timer start failed')
        if not all(active(run_command, name) for name in ('talevyr-beta.service','talevyr-beta-provider.service','talevyr-beta-contributions.service','talevyr-beta-controller.timer')):
            raise InstallFailure('a resumed component is not active')
        marker.unlink()
        proof.update(stage='published', writesReopened=True, writesSuspended=False, status='ok')
    except Exception as exc:
        from branch_demo.regie import clean_technical_error
        proof['errors'].append({'phase': proof['stage'], 'exceptionType': type(exc).__name__,
                                'reason': clean_technical_error(exc)})
        proof['status'] = 'maintenance' if changed else 'not-engaged'
        if changed:
            # Never expose mixed engines or the known writable13 checkpoint defect.
            # Keep both old/new data and launch copies for a root-controlled retry.
            marker.write_text(json.dumps({'operation': 'install', 'candidate': sha, 'stage': 'failed'}))
            for name in stop_order():
                attempt(run_command, ['systemctl', 'stop', name], proof['errors'], 'failure-containment')
            proof['recovery'] = 'Données actuelles et ancien lancement conservés. Corriger puis relancer un candidat qualifié conservant le registre financier et les droits courants; aucune restauration automatique ni repli13 writable.'
    finally:
        try:
            fcntl.flock(lock, fcntl.LOCK_UN)
            lock.close()
        except Exception as exc:
            proof['errors'].append({'phase': 'unlock', 'exceptionType': type(exc).__name__})
        os.umask(old_umask)
    proof['observedServices'] = {}
    for name in SERVICES:
        try:
            proof['observedServices'][name] = active(run_command, name)
        except Exception as exc:
            proof['observedServices'][name] = None
            proof['errors'].append({'phase': 'final-state', 'component': name, 'exceptionType': type(exc).__name__})
    if changed and proof['status'] != 'ok' and not proof['launchFilesChanged'] and proof['observedServices'].get('talevyr-beta.service'):
        # An unsuccessful initial stop did not publish candidate code. The old
        # portal may still ignore the new marker; never claim writes are closed.
        proof.update(status='not-engaged-existing-service-running', writesSuspended=False)
    (root / 'qa').mkdir(exist_ok=True, mode=0o700)
    (root / 'qa/install-proof.json').write_text(json.dumps(proof, indent=2))
    return proof


if __name__ == '__main__':
    result = install_release(*sys.argv[1:3], publish='--publish' in sys.argv)
    print(json.dumps(result))
    raise SystemExit(0 if result['status'] == 'ok' else 1)
