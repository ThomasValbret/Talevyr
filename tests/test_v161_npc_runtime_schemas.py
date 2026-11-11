from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.npc_runtime import normalize_npc_template


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v161.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 161, npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v161 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'provider': 'ollama',
        'model': '',
        'seed': seed,
        'language': 'fr',
        'worldMemoryPolicy': 'harvest',
        'npcCharacterRoster': npc_roster,
    })
    assert response.status_code == 200, response.text
    return response.json()


def _utterance(client: TestClient, session_id: str, actor_id: str, npc_id: str, text: str) -> dict:
    response = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': text,
        'addressedToActorId': npc_id,
        'expressionClass': 'roleplay_utterance',
    })
    assert response.status_code == 200, response.text
    return response.json()['state']


def _figure_guard_roster() -> list[dict]:
    return [{
        'id': 'npc_guard_1',
        'name': 'Caporal Brenn',
        'role': 'guard',
        'actorCategory': 'npc_figure_support',
        'voice': 'brief',
        'temperament': 'guarded',
        'look': 'Mâchoire serrée, manteau humide, regard d’habitude militaire.',
        'tags': ['gate_watch'],
    }]


def test_normalize_npc_template_upgrades_legacy_shape() -> None:
    template = normalize_npc_template({'name': 'Field witness', 'role': 'witness', 'need': 'survival', 'fear': 'public scandal'}, index=0)
    assert template['version'] == 'v161'
    assert template['templateId'].startswith('tpl_field_witness')
    assert template['sourceKind'] == 'structural'
    assert template['relationRoleHint'] in {'neutral', 'uncertain'}
    assert template['simulationTierHint'] in {'secondary', 'major'}
    assert 'witness' in template['dramaticFunctions']
    assert template['need'] == 'survival'
    assert template['fear'] == 'public scandal'


def test_bootstrap_attaches_npc_templates_and_npc_frames(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_figure_guard_roster())
    state = bundle['state']

    assert state['npcTemplates']
    assert state['content']['scenario']['campaignFoundry']['npcTemplatesNormalized']
    npc = state['actors']['npcs'][0]
    frame = npc['npcFrame']
    assert frame['version'] == 'v161'
    assert frame['actorId'] == npc['id']
    assert frame['simulationTier'] == 'figure'
    assert frame['identity']['name'] == npc['name']
    assert frame['voiceModel']['register'] == 'brief'
    assert 'interactionCount' in frame['relationMemory']
    assert state['npcPromotionLog'] == []


def test_roleplay_utterance_updates_light_relation_memory(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_figure_guard_roster())
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    npc_id = bundle['state']['actors']['npcs'][0]['id']

    state = _utterance(client, session_id, actor_id, npc_id, 'Je demande calmement au garde où se trouve l’auberge la plus proche, s’il vous plaît.')
    frame = state['actors']['npcs'][0]['npcFrame']
    relation = frame['relationMemory']
    assert relation['interactionCount'] == 1
    assert actor_id in relation['linkedActorIds']
    assert relation['trustLabel'] in {'working', 'watchful', 'neutral', 'trusting'}
    assert relation['recentSignals']
    assert state['lastResolution']['phase'] in {'utterance', 'arbitration'}
    if state['lastResolution']['phase'] == 'arbitration':
        assert state['lastResolution']['status'] == 'deferred'
        assert state['lastResolution']['rollRequest']['id']


def test_revisit_frame_is_emitted_when_same_npc_returns_in_later_scene(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_figure_guard_roster())
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    npc_id = bundle['state']['actors']['npcs'][0]['id']
    original_location = bundle['state']['scene']['location']

    _utterance(client, session_id, actor_id, npc_id, 'Je demande au garde de nous laisser passer et de nous montrer le passage sûr.')
    jump = client.post(f'/api/play/sessions/{session_id}/scene/reframe', json={
        'location': 'Chemin du moulin',
        'objective': 'Trouver une autre entrée.',
        'danger': 'Le temps presse.',
        'reason': 'detour',
    })
    assert jump.status_code == 200, jump.text
    back = client.post(f'/api/play/sessions/{session_id}/scene/reframe', json={'location': original_location, 'reason': 'return'})
    assert back.status_code == 200, back.text

    state = _utterance(client, session_id, actor_id, npc_id, 'Je reparle au garde pour savoir qui tient vraiment la porte ce soir.')
    assert state['lastNpcRevisitFrame']
    assert state['lastNpcRevisitFrame']['actorId'] == npc_id
    assert state['lastNpcRevisitFrame']['kind'] in {'stable_return', 'changed_return'}
    history = state['history']
    assert any(str(row.get('source') or '') == 'npc_revisit_frame' for row in history if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    assert sync.status_code == 200, sync.text
    exposition = sync.json()['tableExposition']
    assert exposition['npcMemoryText']
    assert exposition['npcMemoryKind'] in {'stable_return', 'changed_return'}


def test_repeat_presence_promotes_a_figure_npc_and_logs_it(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_figure_guard_roster())
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    npc_id = bundle['state']['actors']['npcs'][0]['id']

    _utterance(client, session_id, actor_id, npc_id, 'Je demande au garde qui commande ici.')
    state = _utterance(client, session_id, actor_id, npc_id, 'Je remercie le garde et je lui demande ce qu’il a vu cette nuit.')
    frame = state['actors']['npcs'][0]['npcFrame']
    assert frame['simulationTier'] == 'secondary'
    assert state['npcPromotionLog']
    first_log = state['npcPromotionLog'][-1]
    assert first_log['actorId'] == npc_id
    assert first_log['fromTier'] == 'figure'
    assert first_log['toTier'] == 'secondary'

    state = _utterance(client, session_id, actor_id, npc_id, 'Je reviens vers le garde pour recouper les versions et obtenir un nom précis.')
    frame = state['actors']['npcs'][0]['npcFrame']
    assert frame['simulationTier'] == 'major'
    assert state['npcPromotionLog'][-1]['toTier'] == 'major'


def test_live_npc_patch_keeps_frame_in_sync_and_exposes_it_in_regie(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_figure_guard_roster())
    session_id = bundle['sessionId']
    npc_id = bundle['state']['actors']['npcs'][0]['id']

    response = client.patch(f'/api/play/sessions/{session_id}/npcs/{npc_id}', json={
        'agenda': 'Retenir qui passe sans provoquer une émeute.',
        'temperament': 'wary',
        'gmNotes': 'Le garde sait qui a pris la relève, mais ne le dira pas gratuitement.',
    })
    assert response.status_code == 200, response.text
    rows = response.json()['regie']['npcRegie']
    row = next(item for item in rows if item['id'] == npc_id)
    assert row['agenda']
    assert row['simulationTier'] == 'figure'
    assert row['relationRole']
    assert 'obstacle' in row['dramaticFunctions'] or 'relay' in row['dramaticFunctions']


def test_debug_manifest_and_docs_expose_v161_npc_runtime_layer(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_figure_guard_roster())
    session_id = bundle['sessionId']

    debug = client.get(f'/api/play/sessions/{session_id}/debug')
    assert debug.status_code == 200, debug.text
    npc_runtime = debug.json()['npcRuntime']
    assert npc_runtime['version'] == 'v161'
    assert npc_runtime['templateCount'] >= 1
    assert npc_runtime['npcCount'] == 1

    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    engine = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_npc_runtime_schemas_guide.md').read_text(encoding='utf-8')
    taxonomy = (ROOT / 'docs' / 'jdr_rules_systems_and_actor_taxonomy_guide.md').read_text(encoding='utf-8')
    scenario_guide = (ROOT / 'docs' / 'jdr_world_and_scenario_generation_guide.md').read_text(encoding='utf-8')

    assert 'npc_runtime_schemas' in manifest
    assert 'npcRuntimeSchemasGuide' in manifest
    assert 'npcTemplatesNormalized' in engine and 'lastNpcRevisitFrame' in engine and 'npcPromotionLog' in engine
    assert 'light relational memory' in guide.lower() or 'relation memory' in guide.lower()
    assert 'npcFrame' in taxonomy
    assert 'NPC runtime normalization' in scenario_guide
