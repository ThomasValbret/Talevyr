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

from branch_demo.slot_model_truth import build_slot_model_truth_snapshot


class _QuietHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # pragma: no cover - transport only
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'ok')

    def log_message(self, format: str, *args) -> None:  # pragma: no cover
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
    db_path = tmp_path / 'jdr_demo_v217.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_slot_model_truth_snapshot_marks_role_bearing_confidence_without_fake_load_claim() -> None:
    rows = build_slot_model_truth_snapshot(
        provider_pool=[{'id': 'slot_story', 'label': 'Story', 'provider': 'ollama', 'model': 'qwen2.5:7b'}],
        per_role_slot={'gm_presenter': 'slot_story'},
        director_runtime={'activeRole': 'gm_presenter', 'loadedRoles': ['gm_presenter'], 'warmRoles': ['gm_presenter'], 'roleAssignments': {}},
        slot_readiness_rows=[{'slotId': 'slot_story', 'readinessState': 'hot_active', 'recentFaultCount': 0}],
        slot_reachability_rows=[{'slotId': 'slot_story', 'reachabilityState': 'bounded_probe_reachable'}],
    )
    row = rows[0]
    assert row['modelTruthState'] == 'role_bearing_confident'
    assert row['roleBearingConfidence'] == 'high'
    assert row['noFakeLoadTelemetry'] is True
    assert 'strongest current bounded path' in row['boundedModelTruthGuidance']


def test_slot_model_truth_snapshot_marks_reachable_endpoint_model_unconfirmed() -> None:
    rows = build_slot_model_truth_snapshot(
        provider_pool=[{'id': 'slot_rules', 'label': 'Rules', 'provider': 'lm_studio', 'model': 'qwen2.5:7b'}],
        per_role_slot={'rules_arbiter': 'slot_rules'},
        director_runtime={'activeRole': '', 'loadedRoles': [], 'warmRoles': [], 'roleAssignments': {}},
        slot_readiness_rows=[{'slotId': 'slot_rules', 'readinessState': 'configured_cold', 'recentFaultCount': 0}],
        slot_reachability_rows=[{'slotId': 'slot_rules', 'reachabilityState': 'bounded_probe_reachable'}],
    )
    row = rows[0]
    assert row['modelTruthState'] == 'reachable_endpoint_model_unconfirmed'
    assert row['roleBearingConfidence'] == 'low'
    assert 'does not prove the named model is actually loaded' in row['boundedModelTruthGuidance']


def test_catalog_play_and_table_surfaces_expose_model_truth_and_generic_waiting_language(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'role_bearing_confident' for row in payload['slotModelTruthStates'])
    assert any(row['value'] == 'high' for row in payload['roleBearingConfidenceStates'])

    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-slot-model-truth-summary"' in html
    assert 'id="regie-slot-model-truth-summary"' in html
    assert 'id="play-runtime-activity"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'id="table-runtime-activity"' in table.text

    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text()
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text()
    assert 'Le MJ prépare la suite…' in play_js
    assert 'Le monde répond…' in table_js
    assert 'no model telemetry is exposed on this surface' in play_js
    assert 'ni nom de modèle ni présence technique cachée' in table_js


def test_gm_regie_bundle_surfaces_slot_model_truth_and_role_confidence(tmp_path: Path) -> None:
    os.environ.pop('OPENAI_API_KEY', None)
    closed_port = _closed_local_port()
    with _reachable_server() as (host, port):
        client = _fresh_client(tmp_path)
        response = client.post('/api/play/bootstrap', json={
            'campaignName': 'Slot model truth proof',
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
            'seed': 51,
        })
        assert response.status_code == 200, response.text
        session_id = response.json()['sessionId']

        regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={'activateRole': 'gm_presenter'})
        assert regie.status_code == 200, regie.text
        data = regie.json()['regie']
        by_slot = {row['slotId']: row for row in data['slotModelTruth']}
        assert by_slot['slot_story']['modelTruthState'] == 'role_bearing_confident'
        assert by_slot['slot_story']['roleBearingConfidence'] == 'high'
        assert by_slot['slot_rules']['modelTruthState'] == 'unreachable_role_path'
        assert by_slot['slot_cloud']['modelTruthState'] == 'blocked_missing_api_key'
        presenter_row = next(row for row in data['directorRoles'] if row['role'] == 'gm_presenter')
        assert presenter_row['slotModelTruthState'] == 'role_bearing_confident'
        assert presenter_row['roleBearingConfidence'] == 'high'
