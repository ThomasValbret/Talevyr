from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v270_table_buffer_events.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app
from branch_demo.table_buffer_events import build_table_buffer_event_manifest, resolve_table_buffer_event


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_v270_table_buffer_manifest_and_resolver_contract() -> None:
    manifest = build_table_buffer_event_manifest()
    assert manifest['version'] == 'table_buffer_events_v1'
    assert 'table_talk_buffer' in manifest['eventKinds']
    assert 'low_load_scene_event' in manifest['eventKinds']
    assert manifest['contract']['buysGenerationTime'] is True
    assert manifest['contract']['doesNotAdvanceTurnByItself'] is True
    assert manifest['contract']['noFakeProgressTelemetry'] is True

    state = {'turn': 3, 'config': {'language': 'fr'}, 'scene': {'location': 'le quai', 'objective': 'faire parler le témoin'}}
    event = resolve_table_buffer_event(state=state, job={'kind': 'table_talk_buffer', 'sourceText': 'Je regarde les autres.'})
    assert event['status'] == 'ready'
    assert event['kind'] == 'table_talk_buffer'
    assert event['playerVisible'] is True
    assert event['buysGenerationTime'] is True
    assert event['doesNotResolveAction'] is True
    assert event['doesNotAdvanceTurnByItself'] is True
    assert event['doesNotExposeTechnicalCause'] is True
    assert 'modèle' not in event['text'].lower()

    withheld = resolve_table_buffer_event(state=state, job={'kind': 'table_talk_buffer'}, pending_roll_count=1)
    assert withheld['status'] == 'withheld_blocking_resolution'
    assert withheld['playerVisible'] is False


def test_v270_turn_compute_can_emit_player_talk_buffer_without_polluting_hidden_regie() -> None:
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v270 table buffer events',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': False,
        'joinCode': 'turn270',
        'managerCode': 'host270',
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 270,
        'turnComputationPolicy': {
            'preGameAcceptedMinutes': 180,
            'turnSliceSeconds': 2,
            'targetVisibleWaitSeconds': 30,
            'pulseEverySlices': 1,
            'tableBufferEvents': {
                'enabled': True,
                'preferPlayerTalkFirst': True,
                'allowLowLoadSceneEvents': True,
                'tableTalkBufferEverySlices': 1,
            },
        },
    }))
    sid = created['sessionId']
    actor_id = created['state']['actors']['humans'][0]['id']
    npc_id = created['state']['actors']['npcs'][0]['id']

    spoken = _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': actor_id,
        'text': 'Je dis aux autres : « On ne répond pas tout de suite, il faut comparer ce que chacun a vu. »',
        'expressionClass': 'roleplay_utterance',
        'addressedToActorId': npc_id,
    }))
    tc = spoken['state']['turnComputation']
    assert tc['version'] == 'turn_compute_amortization_v1'
    assert tc['completed'][0]['kind'] == 'table_talk_buffer'
    assert tc['visiblePulses']
    assert tc['visiblePulses'][-1]['source'] == 'turn_buffer_event'

    history = spoken['state']['history']
    buffer_rows = [row for row in history if row.get('source') == 'turn_buffer_event']
    assert buffer_rows, 'MJ buffer event should be visible as a real table beat.'
    details = buffer_rows[-1]['details']
    assert details['messageClass'] == 'turn_buffer_event'
    assert details['buysGenerationTime'] is True
    assert details['lowLoadForGm'] is True
    assert details['doesNotAdvanceTurnByItself'] is True
    assert details['noFakeProgressTelemetry'] is True

    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    narrative = sync['tableNarrative']['feed']
    assert any(row.get('kind') == 'table_buffer_event' and row.get('label') == 'Relance MJ' for row in narrative)
    assert sync['turnLoop']['turnComputation']['tableBufferEvents']['manifest']['version'] == 'table_buffer_events_v1'
    assert sync['turnLoop']['turnComputation']['hiddenRegie']['tableNarrativeHiddenByDefault'] is True


def test_v270_static_surfaces_and_docs_expose_buffer_events() -> None:
    engine_text = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    module_text = (ROOT / 'branch_demo' / 'table_buffer_events.py').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    content_text = (ROOT / 'branch_demo' / 'content.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_table_buffer_events_and_low_load_regie_guide.md').read_text(encoding='utf-8')
    notebook = (ROOT / 'docs' / 'jdr_lab_notebook.md').read_text(encoding='utf-8')
    assert 'table_buffer_events_v1' in module_text
    assert 'turn_buffer_event' in engine_text
    assert 'Relance MJ' in engine_text
    assert 'Relances tampon MJ' in table_js
    assert 'tableBufferEventConfig' in content_text
    assert 'micro-événement simple' in guide
    assert 'v270' in notebook
