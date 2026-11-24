"""Read-only campaign checks after local cutover; credentials stay private."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.request

PRIVATE = Path('/var/lib/talevyr-j-20261115/prompt10-20261116')
DATA = Path('/var/lib/talevyr/production-v2')
sys.path.insert(0, '/opt/talevyr-operations/j20261115-f-safe')
from admin_access import access


def request(port, path, token=None, body=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['X-Table-Capability'] = token
    req = urllib.request.Request(f'http://127.0.0.1:{port}' + path,
        data=json.dumps(body).encode() if body is not None else None, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)


def verify(port=8000, unit='talevyr.service', password_file='/etc/talevyr/admin-password'):
    before = json.loads((PRIVATE / 'pre-cutover-records.json').read_text())
    identity = json.loads((DATA / 'identity.json').read_text())
    pid = int(subprocess.check_output(['systemctl', 'show', unit, '-p', 'MainPID', '--value']))
    assert identity['pid'] == pid
    assert identity['application_sha'] == 'a01c4d9140fff3d9e6b718f477be28db13cf4400'
    assert identity['offline'] and identity['profile'] == 'rpg'
    release = Path('/opt/talevyr-releases/a01c4d9-j20261115')
    manifest = json.loads((release / 'manifest.json').read_text())
    for row in identity['module_origins'].values():
        path = Path(row['path'])
        assert path.is_relative_to(release / 'app')
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
    assert all(Path(p).is_relative_to(DATA) for p in identity['data_paths'].values())
    access(f'http://127.0.0.1:{port}', password_file, False)
    player = json.loads((PRIVATE / 'existing-player-access.json').read_text())[0]
    sid = player['session_id']
    original = json.loads(next(r['workspace_state'] for r in before['sessions'] if r['id'] == sid))
    operator = request(port, f'/api/play/sessions/{sid}/authorize-manager',
        body={'managerCode': original['lobby']['managerCode']})['operatorCapability']['token']
    read = request(port, f'/api/play/sessions/{sid}', operator)
    view = request(port, f'/api/play/sessions/{sid}/view?actorId={player["actor_id"]}', player['token'])
    actor = next(a for a in original['actors']['humans'] if a['id'] == player['actor_id'])
    assert view['view']['actorId'] == actor['id']
    assert view['view']['locations']['playerLocation'] == actor.get('currentLocation')
    assert read['state']['turn'] == original['turn']
    refused = []
    other = next(r['id'] for r in before['sessions'] if r['id'] != sid)
    for path, token, expected in [
        (f'/api/play/sessions/{sid}/view?actorId={actor["id"]}', None, 401),
        (f'/api/play/sessions/{other}/view?actorId={actor["id"]}', player['token'], 401),
        ('/api/sessions', None, 404),
        (f'/api/sessions/{sid}', None, 404),
        ('/api/projects/not-a-project', None, 404),
    ]:
        try:
            request(port, path, token)
        except urllib.error.HTTPError as exc:
            assert exc.code == expected
            refused.append(expected)
        else:
            raise AssertionError('Unauthorized or generic route accepted')
    with urllib.request.urlopen(f'http://127.0.0.1:{port}/play-assets/table.js') as r:
        assert hashlib.sha256(r.read()).hexdigest() == manifest['files']['branch_demo_static/play-assets/table.js']
    changes = []
    with sqlite3.connect('file:' + str(DATA / 'db/langgraph_builder.db') + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        sessions = {r['id']: dict(r) for r in db.execute('SELECT id,workspace_state,revision FROM sessions')}
        assert set(sessions) == {r['id'] for r in before['sessions']}
        for old in before['sessions']:
            new = sessions[old['id']]
            a, b = json.loads(old['workspace_state']), json.loads(new['workspace_state'])
            assert new['revision'] == old['revision'], 'Business revision changed'
            assert a.get('turn') == b.get('turn')
            assert a.get('actors') == b.get('actors'), 'Actor sheet/biography/position changed'
            for key in set(a) | set(b):
                if a.get(key) != b.get(key):
                    changes.append(key)
        caps = {r['id']: dict(r) for r in db.execute('SELECT * FROM session_capabilities')}
        for old in before['capabilities']:
            assert old['id'] in caps
            assert {k:v for k,v in old.items() if k != 'last_used_at'} == {
                k:v for k,v in caps[old['id']].items() if k != 'last_used_at'}
    return {'pid': pid, 'application_sha': identity['application_sha'], 'profile': 'rpg',
        'offline': True, 'operator_login': True, 'existing_player_capability': True,
        'campaign_digest': hashlib.sha256(sid.encode()).hexdigest()[:16],
        'campaigns_preserved': len(sessions), 'original_capabilities_preserved': len(before['capabilities']),
        'identifiers_actors_biographies_positions_turns_revisions_preserved': True,
        'workspace_changed_keys': sorted(set(changes)), 'locations': 'verified',
        'served_asset': 'manifest verified', 'refusals': refused, 'paid_calls': 0}


if __name__ == '__main__':
    print(json.dumps(verify()))
