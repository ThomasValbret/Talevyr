from __future__ import annotations

import importlib
import os
import socket
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.slot_reachability import build_slot_reachability_snapshot


class _QuietHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # pragma: no cover - transport only
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'ok')

    def log_message(self, format: str, *args) -> None:  # pragma: no cover - silence
        return


@contextmanager
def _reachable_server() -> tuple[str, int]:
    server = ThreadingHTTPServer(('127.0.0.1', 0), _QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        yield host, int(port)
    finally:
        server.shutdown()
        thread.join(timeout=2)
        server.server_close()



def _closed_local_port() -> int:
    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    port = int(sock.getsockname()[1])
    sock.close()
    return port



def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v216.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)



def test_slot_reachability_snapshot_distinguishes_launch_and_runtime() -> None:
    rows_launch = build_slot_reachability_snapshot(
        provider_pool=[{'id': 'slot_story', 'label': 'Story', 'provider': 'ollama', 'model': 'qwen2.5:7b', 'baseUrl': 'http://127.0.0.1:11434'}],
        per_role_slot={'gm_presenter': 'slot_story'},
        director_runtime={'activeRole': '', 'loadedRoles': [], 'warmRoles': [], 'roleAssignments': {}},
        phase='launch',
        env={},
    )
    assert rows_launch[0]['reachabilityState'] == 'probe_deferred_to_runtime'
    assert 'runtime may probe once later' in rows_launch[0]['boundedProbeGuidance']

    rows_runtime = build_slot_reachability_snapshot(
        provider_pool=[{'id': 'slot_story', 'label': 'Story', 'provider': 'ollama', 'model': 'qwen2.5:7b', 'baseUrl': 'http://127.0.0.1:11434'}],
        per_role_slot={'gm_presenter': 'slot_story'},
        director_runtime={'activeRole': 'gm_presenter', 'loadedRoles': ['gm_presenter'], 'warmRoles': ['gm_presenter'], 'roleAssignments': {}},
        phase='runtime',
        env={},
        probe_transport=lambda **_: True,
    )
    assert rows_runtime[0]['reachabilityState'] == 'bounded_probe_reachable'
    assert rows_runtime[0]['probeAttempted'] is True
    assert 'single bounded runtime probe reached' in rows_runtime[0]['boundedProbeGuidance']



def test_slot_reachability_snapshot_marks_runtime_unreachable() -> None:
    rows_runtime = build_slot_reachability_snapshot(
        provider_pool=[{'id': 'slot_rules', 'label': 'Rules', 'provider': 'lm_studio', 'model': 'qwen2.5:7b', 'baseUrl': 'http://127.0.0.1:1234'}],
        per_role_slot={'rules_arbiter': 'slot_rules'},
        director_runtime={'activeRole': '', 'loadedRoles': [], 'warmRoles': [], 'roleAssignments': {}},
        phase='runtime',
        env={},
        probe_transport=lambda **_: False,
    )
    assert rows_runtime[0]['reachabilityState'] == 'bounded_probe_unreachable'
    assert 'do not leave continuity-critical roles' in rows_runtime[0]['boundedProbeGuidance']



def test_catalog_and_play_shell_expose_slot_reachability_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'bounded_probe_reachable' for row in payload['slotReachabilityStates'])

    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-slot-launch-reachability-summary"' in html
    assert 'id="regie-slot-launch-reachability-summary"' in html
    assert 'id="regie-slot-runtime-reachability-summary"' in html



def test_gm_regie_bundle_surfaces_launch_runtime_distinction_without_monitoring_console(tmp_path: Path) -> None:
    os.environ.pop('OPENAI_API_KEY', None)
    closed_port = _closed_local_port()
    with _reachable_server() as (host, port):
        client = _fresh_client(tmp_path)
        response = client.post('/api/play/bootstrap', json={
            'campaignName': 'Slot reachability proof',
            'saveSlotName': 'autosave',
            'humanPlayers': 1,
            'aiPlayers': 1,
            'npcEnabled': True,
            'npcDensity': 'normal',
            'worldId': 'black_lodge_mythos',
            'rulesetId': 'investigator_d100',
            'castId': 'noir_crew',
            'scenarioId': 'debt_ledger',
            'gmMode': 'ai_gm',
            'interactionMode': 'shared_text',
            'directorStack': {
                'runtimePolicy': {
                    'allocationMode': 'manual_pinned',
                    'allowAutoUnload': True,
                    'warmRoles': ['gm_presenter'],
                },
                'providerPool': [
                    {
                        'id': 'slot_story',
                        'label': 'Story slot',
                        'provider': 'ollama',
                        'model': 'qwen2.5:7b',
                        'baseUrl': f'http://{host}:{port}',
                        'ownerScope': 'server',
                        'supportsHotSwap': True,
                    },
                    {
                        'id': 'slot_rules',
                        'label': 'Rules slot',
                        'provider': 'lm_studio',
                        'model': 'qwen2.5:7b',
                        'baseUrl': f'http://127.0.0.1:{closed_port}',
                        'ownerScope': 'server',
                        'supportsHotSwap': True,
                    },
                    {
                        'id': 'slot_cloud',
                        'label': 'Cloud slot',
                        'provider': 'openai',
                        'model': 'gpt-4o-mini',
                        'ownerScope': 'server',
                        'supportsHotSwap': False,
                        'apiKeyEnv': 'OPENAI_API_KEY',
                    },
                ],
                'routing': {
                    'mode': 'manual_per_role',
                    'perRoleSlot': {
                        'gm_presenter': 'slot_story',
                        'narrator': 'slot_story',
                        'rules_arbiter': 'slot_rules',
                        'campaign_architect': 'slot_cloud',
                    },
                },
            },
            'provider': 'ollama',
            'model': 'qwen2.5:7b',
            'seed': 41,
        })
        assert response.status_code == 200, response.text
        session_id = response.json()['sessionId']

        regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={'activateRole': 'gm_presenter'})
        assert regie.status_code == 200, regie.text
        data = regie.json()['regie']
        launch_by_slot = {row['slotId']: row for row in data['slotLaunchReachability']}
        runtime_by_slot = {row['slotId']: row for row in data['slotRuntimeReachability']}

        assert launch_by_slot['slot_story']['reachabilityState'] == 'probe_deferred_to_runtime'
        assert runtime_by_slot['slot_story']['reachabilityState'] == 'bounded_probe_reachable'
        assert runtime_by_slot['slot_story']['probeWindow'] == 'single_snapshot_only'
        assert runtime_by_slot['slot_story']['noMonitoringConsoleTruth'] is True

        assert runtime_by_slot['slot_rules']['reachabilityState'] == 'bounded_probe_unreachable'
        assert 'single bounded runtime probe failed' in runtime_by_slot['slot_rules']['boundedProbeGuidance']

        assert launch_by_slot['slot_cloud']['reachabilityState'] == 'blocked_missing_api_key'
        assert runtime_by_slot['slot_cloud']['reachabilityState'] == 'blocked_missing_api_key'
