"""Exercise deployment orchestration with a controlled Docker executable.

These tests do not claim to build or run a Docker container.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest
from deploy.server.backup import create_backup, verify_backup

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('version,expected', [('working', 0), ('broken', 1)])
def test_deploy_backs_up_before_restart_and_reverts_failed_image(tmp_path, version, expected):
    work = tmp_path / 'server'; work.mkdir()
    for name in ('manage.sh', 'backup.py'):
        shutil.copy(ROOT / 'deploy/server' / name, work)
    (work / '.env').write_text('TALEVYR_INSTANCE=test\n')
    (work / '.current-image').write_text('talevyr-runtime:old\n')
    roots = {}
    for name in ('data', 'content', 'registry'):
        roots[name] = tmp_path / name; roots[name].mkdir()
    (roots['data'] / 'test.txt').write_text('saved state')
    archive = tmp_path / 'fixture.tar.gz'
    with archive.open('wb') as output: create_backup(output, roots)
    commands = tmp_path / 'commands.jsonl'
    binary = tmp_path / 'docker'
    binary.write_text('''#!/usr/bin/env python3
import json,os,sys
from pathlib import Path
a=sys.argv[1:]; image=os.environ.get('TALEVYR_IMAGE','')
with open(os.environ['DOCKER_TEST_LOG'],'a') as f:f.write(json.dumps({'args':a,'image':image})+'\\n')
if a[:2]==['image','inspect']:sys.exit(1)
if a and a[0]=='inspect':print('sha256:'+'a'*64);sys.exit(0)
if 'ps' in a:print('old-container');sys.exit(0)
if 'run' in a:sys.stdout.buffer.write(Path(os.environ['DOCKER_TEST_BACKUP']).read_bytes());sys.exit(0)
if 'up' in a and image=='talevyr-runtime:broken':sys.exit(1)
sys.exit(0)
''')
    binary.chmod(0o700)
    run = subprocess.run(['bash', 'manage.sh', 'deploy', version], cwd=work,
                         env={**os.environ, 'PATH': str(tmp_path) + os.pathsep + os.environ['PATH'],
                              'DOCKER_TEST_LOG': str(commands), 'DOCKER_TEST_BACKUP': str(archive)},
                         text=True, capture_output=True, timeout=15)
    assert run.returncode == expected, run.stderr
    backups = list((work / 'backups').glob('*.tar.gz'))
    assert len(backups) == 1 and len(verify_backup(backups[0])['files']) == 1
    assert backups[0].stat().st_mode & 0o777 == 0o600
    events = [json.loads(line) for line in commands.read_text().splitlines()]
    build = next(i for i,e in enumerate(events) if 'build' in e['args'])
    backup = next(i for i,e in enumerate(events) if 'run' in e['args'])
    restart = next(i for i,e in enumerate(events) if 'up' in e['args'])
    assert build < backup < restart
    current = (work / '.current-image').read_text().strip()
    if expected:
        assert current == 'sha256:' + 'a'*64
        assert [e for e in events if 'up' in e['args']][-1]['image'] == current
    else:
        assert current == 'talevyr-runtime:working'
        assert (work / '.last-good-image').read_text().strip() == 'sha256:'+'a'*64
