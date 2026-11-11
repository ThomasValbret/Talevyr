from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v130.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient):
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Scene router proof',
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
            'routing': {'mode': 'single_llm_multi_role'},
            'sceneSpeakerPolicy': {
                'mode': 'scene_router',
                'maxVisibleSpeakers': 1,
                'allowSecondarySpeaker': False,
                'npcDirectSpeech': 'gm_mediated',
                'companionDirectSpeech': 'router_if_room',
                'aiPlayerInitiative': 'their_turn_only',
                'audioPipeline': {
                    'aiTtsSeamOpen': True,
                    'playerVoiceBridgeOpen': False,
                    'preloadVoices': 1,
                },
            },
            'actorRagPolicy': {
                'aiPlayers': {'enabled': True, 'mode': 'light', 'topK': 2},
                'npcs': {'enabled': False, 'mode': 'disabled', 'topK': 0},
            },
        },
        'provider': 'ollama',
        'model': '',
        'seed': 130,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_play_shell_exposes_scene_router_and_audio_seam_controls(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200
    html = play.text
    assert 'id="director-scene-routing-mode"' in html
    assert 'id="director-max-visible-speakers"' in html
    assert 'id="director-npc-direct-speech"' in html
    assert 'id="director-audio-tts-seam"' in html
    assert 'id="regie-scene-routing-mode"' in html
    assert 'id="regie-max-visible-speakers"' in html
    assert 'id="regie-companion-direct-speech"' in html
    assert 'id="regie-audio-preload-voices"' in html


def test_catalog_and_regie_expose_scene_router_options_and_audio_seam(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    payload = catalog.json()
    assert any(row['value'] == 'scene_router' for row in payload['sceneSpeakerRoutingModes'])
    assert any(row['value'] == 'gm_facade_only' for row in payload['sceneSpeakerRoutingModes'])
    assert any(row['value'] == 'router_if_room' for row in payload['directSpeechPolicies'])
    assert any(row['value'] == 'their_turn_only' for row in payload['aiInitiativePolicies'])

    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    data = regie.json()['regie']
    assert data['sceneSpeakerPolicy']['mode'] == 'scene_router'
    assert data['sceneSpeakerPolicy']['maxVisibleSpeakers'] == 1
    assert data['sceneSpeakerPolicy']['audioPipeline']['aiTtsSeamOpen'] is True
    assert data['sceneSpeakerRuntime']['audioPlan']['preloadVoices'] == 1
    assert data['sceneSpeakerRuntime']['activeSpeaker']['role'] == 'gm_presenter'


def test_runtime_patch_updates_scene_router_policy_and_audio_targets(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    runtime = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={
        'routingMode': 'single_llm_multi_role',
        'sceneSpeakerPolicy': {
            'mode': 'scene_router',
            'maxVisibleSpeakers': 2,
            'allowSecondarySpeaker': True,
            'npcDirectSpeech': 'router_if_room',
            'companionDirectSpeech': 'router_if_room',
            'aiPlayerInitiative': 'router_when_active',
            'audioPipeline': {
                'aiTtsSeamOpen': True,
                'playerVoiceBridgeOpen': True,
                'preloadVoices': 2,
            },
        },
    })
    assert runtime.status_code == 200, runtime.text
    regie = runtime.json()['regie']
    assert regie['sceneSpeakerPolicy']['maxVisibleSpeakers'] == 2
    assert regie['sceneSpeakerPolicy']['allowSecondarySpeaker'] is True
    assert regie['sceneSpeakerPolicy']['npcDirectSpeech'] == 'router_if_room'
    assert regie['sceneSpeakerPolicy']['aiPlayerInitiative'] == 'router_when_active'
    assert regie['sceneSpeakerRuntime']['audioPlan']['aiTtsSeamOpen'] is True
    assert regie['sceneSpeakerRuntime']['audioPlan']['playerVoiceBridgeOpen'] is True
    assert regie['sceneSpeakerRuntime']['audioPlan']['preloadVoices'] == 2


def test_submit_action_updates_scene_speaker_runtime_with_input_speaker(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    actor_name = bundle['state']['actors']['humans'][0]['name']

    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'I inspect the ledger and keep my voice low.',
    })
    assert response.status_code == 200, response.text
    data = response.json()['state']
    runtime = data['sceneSpeakerRuntime']
    assert runtime['lastDecision']['phase'] == 'turn_resolution'
    assert runtime['activeSpeaker']['role'] == 'gm_presenter'
    assert runtime['activeSpeaker']['name'] == 'GM'
    assert runtime['inputSpeaker']['actorId'] == actor_id
    assert runtime['inputSpeaker']['name'] == actor_name
    assert runtime['maxVisibleSpeakers'] == 1
    assert runtime['audioPlan']['aiTtsSeamOpen'] is True
