"""Console transport, real HTTP game flow, and offline backup integrity."""
import io
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tarfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import error, request

import pytest

from talevyr_console import ApiError, ConsoleError, TableClient, clean_terminal, display, display_update, execute, redact, safe_server
from deploy.server.backup import create_backup, restore_backup, verify_backup

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('url', ['http://remote.example', 'https://u:p@example.com', 'https://example.com/path', 'https://example.com?a=b', 'file:///tmp/test'])
def test_remote_credentials_require_https_origin(url):
    with pytest.raises(ConsoleError):
        safe_server(url)


@pytest.mark.parametrize('url', ['http://127.0.0.1:8000', 'http://[::1]:8000', 'https://talevyr.example/'])
def test_supported_origins(url):
    assert safe_server(url) == url.rstrip('/')


class Response(io.BytesIO):
    pass


def test_conflict_refresh_retains_command_id(monkeypatch):
    client = TableClient('http://localhost:8000', 's', 'a', token='private-token')
    client.revision = 1
    calls = []
    def open_(req, timeout):
        calls.append(req)
        if len(calls) == 1:
            raise error.HTTPError(req.full_url, 409, 'conflict', {}, Response(b'{"detail":"stale session revision: expected 1, current 2"}'))
        return Response(b'{"authority":{"revision":2}}')
    monkeypatch.setattr(client.opener, 'open', open_)
    monkeypatch.setattr(time, 'sleep', lambda _: None)
    client.command('/action', {'actorId': 'a', 'text': 'Bonjour'})
    assert [r.get_method() for r in calls] == ['POST', 'GET', 'POST']
    assert calls[0].get_header('X-command-id') == calls[2].get_header('X-command-id')
    assert calls[2].get_header('X-expected-revision') == '2'


def test_ambiguous_failure_never_repeats_write(monkeypatch):
    client = TableClient('http://localhost', 's', 'a'); client.revision = 1
    calls = []
    def broken(req, timeout):
        calls.append(req)
        raise error.URLError('closed')
    monkeypatch.setattr(client.opener, 'open', broken)
    with pytest.raises(ConsoleError, match='incertain'):
        client.command('/action', {'actorId': 'a', 'text': 'Je donne la clef.'})
    assert len(calls) == 1


def test_json_and_terminal_output_do_not_expose_tokens(capsys):
    display({'operatorCapability': {'token': 'SECRET_TOKEN'}, 'managerCode': 'SECRET_CODE'}, json_mode=True)
    output = capsys.readouterr().out
    assert 'SECRET' not in output
    assert json.loads(output)['operatorCapability']['token'] == '[masqué]'
    assert '\x1b' not in clean_terminal('\x1b]52;clipboard\x07')


def test_watch_does_not_repeat_trimmed_history(capsys):
    old = [{'text': 'ancien'}, {'text': 'conservé'}]
    new = [{'text': 'conservé'}, {'text': 'nouveau'}]
    assert display_update({'state': {'history': new}}, old) == new
    printed = capsys.readouterr().out
    assert 'nouveau' in printed and 'conservé' not in printed and 'ancien' not in printed


def test_redirect_cannot_forward_credentials():
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            self.send_response(302)
            self.send_header('Location', '/stolen')
            self.end_headers()
        def log_message(self, *args): pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        client = TableClient(f'http://127.0.0.1:{server.server_port}', 's', 'a', token='private-token')
        with pytest.raises(ApiError) as exc:
            client.view()
        assert exc.value.status == 302 and len(seen) == 1
    finally:
        server.shutdown(); server.server_close(); thread.join()


def roots_under(path):
    roots = {name: path / name for name in ('data', 'content', 'registry')}
    for root in roots.values(): root.mkdir(parents=True)
    return roots


def test_backup_restore_roundtrip_preserves_all_volumes(tmp_path):
    roots = roots_under(tmp_path / 'source')
    (roots['data'] / 'credentials.json').write_text('{"secret":"synthetic"}')
    connection = sqlite3.connect(roots['data'] / 'talevyr.db')
    connection.execute('CREATE TABLE campaign(name TEXT)')
    connection.execute('INSERT INTO campaign VALUES (?)', ('saved campaign',))
    connection.commit(); connection.close()
    (roots['content'] / 'nested').mkdir()
    (roots['content'] / 'nested/world.json').write_text('{"world":"custom"}')
    (roots['registry'] / 'manifest.json').write_text('{}')
    path = tmp_path / 'archive.tar.gz'
    with path.open('wb') as output: create_backup(output, roots)
    assert len(verify_backup(path)['files']) == 4
    destination = roots_under(tmp_path / 'destination')
    restore_backup(path, destination)
    for label, root in roots.items():
        for file in root.rglob('*'):
            if file.is_file(): assert (destination[label] / file.relative_to(root)).read_bytes() == file.read_bytes()
    assert (destination['data'] / 'credentials.json').stat().st_mode & 0o777 == 0o600
    connection = sqlite3.connect(destination['data'] / 'talevyr.db')
    assert connection.execute('SELECT name FROM campaign').fetchone()[0] == 'saved campaign'
    connection.close()
    with pytest.raises(ValueError, match='non vide'): restore_backup(path, destination)


@pytest.mark.parametrize('member_name,symlink', [('../escaped', False), ('/etc/escaped', False), ('data/link', True)])
def test_restore_rejects_archive_escape_before_changing_destination(tmp_path, member_name, symlink):
    path = tmp_path / 'bad.tar.gz'
    with tarfile.open(path, 'w:gz') as archive:
        info = tarfile.TarInfo(member_name)
        if symlink:
            info.type = tarfile.SYMTYPE; info.linkname = '/etc/passwd'
        archive.addfile(info, io.BytesIO())
    roots = roots_under(tmp_path / 'destination')
    sentinel = roots['data'] / 'keep'; sentinel.write_text('original')
    with pytest.raises(ValueError): restore_backup(path, roots, replace=True)
    assert sentinel.read_text() == 'original'


def test_corrupt_backup_never_overwrites_data(tmp_path):
    roots = roots_under(tmp_path / 'source'); (roots['data'] / 'x').write_text('before')
    good = tmp_path / 'good.tar.gz'
    with good.open('wb') as output: create_backup(output, roots)
    bad = tmp_path / 'bad.tar.gz'
    with tarfile.open(good) as source, tarfile.open(bad, 'w:gz') as target:
        for member in source.getmembers():
            data = source.extractfile(member).read()
            if member.name == 'data/x': data = b'after!'
            member.size = len(data); target.addfile(member, io.BytesIO(data))
    with pytest.raises(ValueError, match='Intégrité'): restore_backup(bad, roots, replace=True)
    assert (roots['data'] / 'x').read_text() == 'before'


@pytest.fixture(scope='module')
def http_server(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('lot13-http')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
    log = (tmp / 'server.log').open('w+')
    env = {**os.environ, 'DB_PATH': str(tmp / 'fresh.db'), 'TALEVYR_CREDENTIALS_FILE': str(tmp / 'credentials.json'),
           'GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY': '0'}
    server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'main:app', '--host', '127.0.0.1', '--port', str(port), '--no-access-log'],
                              cwd=ROOT, env=env, stdout=log, stderr=log)
    base = f'http://127.0.0.1:{port}'
    try:
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            try:
                with request.urlopen(base + '/healthz', timeout=1) as response:
                    assert json.load(response) == {'status': 'ok', 'release': 'lot13'}
                break
            except error.URLError:
                time.sleep(0.1)
        else:
            log.seek(0); pytest.fail(log.read())
        yield base
    finally:
        server.terminate()
        try: server.wait(timeout=15)
        except subprocess.TimeoutExpired: server.kill(); server.wait()
        log.close()


def bootstrap(base, humans=1):
    body = {'humanPlayers': humans, 'aiPlayers': 0, 'gmMode': 'human_gm', 'stagedLaunch': False,
            'managerCode': 'lot13-test-manager', 'joinCode': 'lot13-test-join', 'seed': 1313,
            'language': 'fr', 'waitForPlayers': False}
    req = request.Request(base + '/api/play/bootstrap', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with request.urlopen(req) as response: return json.load(response)


def test_console_real_http_join_action_manual_roll_save_and_acl(http_server):
    created = bootstrap(http_server, 2)
    sid = created['sessionId']; actors = created['state']['actors']['humans']
    player = TableClient(http_server, sid, actors[0]['id'])
    player.join('Alice console', 'lot13-test-join')
    assert execute(player, '/fiche')['character']['id'] == actors[0]['id']
    assert 'knowledge' in execute(player, '/savoirs')
    host = TableClient(http_server, sid, actors[0]['id']); host.authorize_manager('lot13-test-manager')
    request_body = {'actorId': actors[0]['id'], 'formula': '1d20', 'reason': 'Observation pour la recette'}
    host.command('/roll-request', request_body)
    pending = player.view()['view']['pendingRollRequests']
    assert pending and not player.view()['view']['lastOwnRoll']
    execute(player, '/des')
    own = player.view()['view']['lastOwnRoll']
    assert own['requestId'] == pending[0]['id']
    with pytest.raises(ConsoleError): execute(player, '/des')
    with pytest.raises(ApiError) as exc: execute(player, '/sauver interdit')
    assert exc.value.status == 403
    saved = execute(host, '/sauver recette-console')
    assert saved['sessionId'] != sid
    original_actor = player.actor; player.actor = actors[1]['id']
    with pytest.raises(ApiError) as exc: player.view()
    assert exc.value.status == 403
    player.actor = original_actor
    execute(player, 'Je me repose, assis un moment.')
    snapshot = player.view()
    assert not snapshot['view']['pendingRollRequests']
    execute(player, '/question Quel est mon métier ?')
    assert execute(player, '/savoirs')['knowledge']['answers']


def test_console_command_line_json_and_sse(http_server):
    created = bootstrap(http_server)
    sid = created['sessionId']; actor = created['state']['actors']['humans'][0]['id']
    client = TableClient(http_server, sid, actor)
    client.join('Bob console', 'lot13-test-join')
    run = subprocess.run([sys.executable, 'talevyr_console.py', '--server', http_server, '--session', sid,
                          '--actor', actor, '--command', '/fiche', '--json'], cwd=ROOT,
                         env={**os.environ, 'TALEVYR_TABLE_TOKEN': client.token}, capture_output=True, text=True, timeout=15)
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout)['character']['id'] == actor
    assert client.token not in run.stdout + run.stderr
    events = client.events(limit=10)
    try:
        first = next(events)
        assert 'seq' in first and 'text' not in first
    finally: events.close()


def test_missing_noninteractive_auth_is_failure():
    env = {key: value for key, value in os.environ.items() if not key.startswith('TALEVYR_')}
    run = subprocess.run([sys.executable, 'talevyr_console.py', '--session', 's', '--command', '/voir'],
                         cwd=ROOT, env=env, stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=5)
    assert run.returncode == 1 and 'Authentification manquante' in run.stderr
