"""Run the frozen switch with a private stage network and an exclusive lock.

The application and the frozen switch stay unchanged. Only the controller
enters the stage network for its HTTP probes; publication uses the host network.
"""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

BUNDLE = Path('/opt/talevyr-operations/j20261115-f-safe')


def assert_no_open_sources(config):
    cfg = json.loads(Path(config).read_text())
    roots = [Path(cfg['database']).parent.resolve()] + [
        Path(cfg[k]).resolve() for k in ('host_config', 'user_library', 'registry')]
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        try:
            descriptors = list((proc / 'fd').iterdir())
        except FileNotFoundError:
            continue
        for fd in descriptors:
            try:
                target = Path(os.readlink(fd))
            except FileNotFoundError:
                continue
            assert not any(target.is_relative_to(root) for root in roots), (
                'Persistent source still open by PID ' + proc.name)


def main():
    plan = json.loads(Path(sys.argv[1]).read_text())
    work = Path(plan['work'])
    work.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = os.open(work / 'cutover.lock', os.O_CREAT | os.O_RDWR, 0o600)
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    manifest = json.loads((BUNDLE / 'manifest.json').read_text())
    for name, expected in manifest['files'].items():
        assert hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest() == expected, name
    sys.path.insert(0, str(BUNDLE))
    spec = importlib.util.spec_from_file_location('frozen_switch', BUNDLE / 'switch.py')
    switch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(switch)
    original_backup = switch.backup

    def guarded_backup(config, target, quiescent=False):
        if quiescent:
            assert_no_open_sources(config)
        return original_backup(config, target, quiescent)

    switch.backup = guarded_backup
    original_probe = switch.probe
    host_net = os.open('/proc/self/ns/net', os.O_RDONLY)
    stage_unit = plan['unit'].removesuffix('.service') + '-stage.service'

    def isolated_probe(plan, release, data, port, unit):
        if port != plan['stage_port']:
            return original_probe(plan, release, data, port, unit)
        # systemd can report the executor PID before it enters PrivateNetwork.
        stage_net = None
        for _ in range(100):
            pid = int(subprocess.check_output(
                ['systemctl', 'show', stage_unit, '-p', 'MainPID', '--value'], text=True))
            try:
                candidate = os.open(f'/proc/{pid}/ns/net', os.O_RDONLY) if pid > 0 else None
            except FileNotFoundError:
                candidate = None
            if candidate is not None:
                if os.fstat(candidate).st_ino != os.fstat(host_net).st_ino:
                    stage_net = candidate
                    break
                os.close(candidate)
            time.sleep(.1)
        assert stage_net is not None, 'Private stage namespace did not become ready'
        try:
            assert os.fstat(stage_net).st_ino != os.fstat(host_net).st_ino
            os.setns(stage_net, os.CLONE_NEWNET)
            return original_probe(plan, release, data, port, unit)
        finally:
            os.setns(host_net, os.CLONE_NEWNET)
            os.close(stage_net)

    switch.probe = isolated_probe
    if sys.argv[2] != 'preflight':
        override = Path('/run/systemd/system') / (stage_unit + '.d') / '90-bootstrap-network.conf'
        override.parent.mkdir(parents=True, exist_ok=True)
        content = '[Service]\nPrivateNetwork=yes\n'
        if override.exists():
            assert override.read_text() == content, 'Unexpected stage network configuration'
        else:
            override.write_text(content)
        subprocess.run(['systemctl', 'daemon-reload'], check=True)
    try:
        switch.main()
    finally:
        os.close(host_net)
        os.close(lock)


if __name__ == '__main__':
    os.umask(0o077)
    main()
