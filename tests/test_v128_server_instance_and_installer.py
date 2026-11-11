from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v128.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _admin_token(client: TestClient) -> str:
    client.post('/api/play/admin/configure', json={'password': 'serverpass'})
    login = client.post('/api/play/admin/login', json={'password': 'serverpass'})
    assert login.status_code == 200, login.text
    return login.json()['token']


def test_server_instance_supports_registration_groups_invites_and_session_linking(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)

    status = client.get('/api/play/server/status')
    assert status.status_code == 200, status.text
    payload = status.json()
    assert payload['mode'] == 'local_file_backed_server_stub'
    assert payload['capabilities']['playerSessionLaunch'] is False

    reg_owner = client.post('/api/play/server/register', json={
        'username': 'keeper_one',
        'password': 'vaultpass',
        'displayName': 'Keeper One',
        'email': 'keeper@example.test',
    })
    assert reg_owner.status_code == 200, reg_owner.text

    reg_peer = client.post('/api/play/server/register', json={
        'username': 'field_two',
        'password': 'fieldpass',
        'displayName': 'Field Two',
        'email': 'field@example.test',
    })
    assert reg_peer.status_code == 200, reg_peer.text

    owner_login = client.post('/api/play/server/login', json={'login': 'keeper_one', 'password': 'vaultpass'})
    assert owner_login.status_code == 200, owner_login.text
    owner_token = owner_login.json()['token']

    peer_login = client.post('/api/play/server/login', json={'login': 'field@example.test', 'password': 'fieldpass'})
    assert peer_login.status_code == 200, peer_login.text
    peer_token = peer_login.json()['token']

    group_create = client.post('/api/play/server/groups', json={'token': owner_token, 'name': 'Night Watch', 'slug': 'night-watch'})
    assert group_create.status_code == 200, group_create.text
    group = group_create.json()['group']
    group_id = group['id']
    assert group['viewerRole'] == 'owner'
    assert group['memberCount'] == 1

    invite = client.post(f'/api/play/server/groups/{group_id}/invites', json={'token': owner_token, 'label': 'Seat B', 'role': 'member'})
    assert invite.status_code == 200, invite.text
    code = invite.json()['invite']['code']
    assert code

    redeemed = client.post('/api/play/server/group-invites/redeem', json={'token': peer_token, 'code': code})
    assert redeemed.status_code == 200, redeemed.text
    assert redeemed.json()['group']['memberCount'] == 2

    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Server Group Link Test',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'ai_gm',
        'language': 'en',
        'provider': 'ollama',
        'model': '',
        'stagedLaunch': True,
        'managerCode': 'MGR128',
        'joinCode': 'JOIN128',
    })
    assert boot.status_code == 200, boot.text
    session_id = boot.json()['sessionId']

    link = client.post(f'/api/play/server/groups/{group_id}/sessions', json={'token': owner_token, 'sessionId': session_id, 'label': 'Friday Mythos Table'})
    assert link.status_code == 200, link.text
    linked_group = link.json()['group']
    assert linked_group['sessionLinks'][0]['sessionId'] == session_id
    assert linked_group['sessionLinks'][0]['playerLaunchEnabled'] is False
    assert linked_group['sessionLinks'][0]['launchAuthority'] == 'manager_only'

    detail = client.post(f'/api/play/server/groups/{group_id}', json={'token': peer_token})
    assert detail.status_code == 200, detail.text
    assert detail.json()['group']['memberCount'] == 2
    assert detail.json()['group']['sessionLinks'][0]['label'] == 'Friday Mythos Table'



def test_server_admin_settings_can_disable_self_registration(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)

    patch = client.post('/api/play/server/admin/settings', json={
        'adminToken': token,
        'allowSelfRegistration': False,
        'allowGroupCreation': True,
        'allowPlayerSessionLaunch': False,
    })
    assert patch.status_code == 200, patch.text
    assert patch.json()['settings']['allowSelfRegistration'] is False

    blocked = client.post('/api/play/server/register', json={
        'username': 'blocked_one',
        'password': 'blockedpass',
        'displayName': 'Blocked One',
    })
    assert blocked.status_code == 403, blocked.text



def test_linux_launch_dry_run_works_even_without_completed_install(tmp_path: Path) -> None:
    log_path = tmp_path / 'launch-dryrun.txt'
    result = subprocess.run(
        ['bash', str(ROOT / 'qa' / 'linux' / 'Launch-LangSuite.sh'), '--dry-run', '--no-browser', '--log-path', str(log_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    combined = result.stdout + result.stderr
    assert 'Would run in' in combined
    assert 'Missing Virtual environment python' in combined or 'Missing virtual environment python' in combined.lower()
    assert log_path.exists()
    log_text = log_path.read_text(encoding='utf-8')
    assert 'Dry-run mode only validated launch prerequisites and command composition.' in log_text



def test_windows_launch_script_uses_soft_prereq_checks_for_dry_run() -> None:
    text = (ROOT / 'qa' / 'windows' / 'Launch-LangSuite.ps1').read_text(encoding='utf-8')
    assert 'function Require-PathSoft' in text
    assert 'function Require-CommandSoft' in text
    assert "Require-PathSoft $PythonExe 'Virtual environment python.exe'" in text
    assert "$npmLauncher = if ($DryRun) { @{ FilePath = 'npm.cmd'" in text
