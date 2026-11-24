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


def _fresh_client(tmp_path: Path, *, suffix: str = 'v162') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 162, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v162 proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': ruleset_id,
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


def test_normalize_npc_template_adds_default_hooks_and_playable_seeds() -> None:
    template = normalize_npc_template({'name': 'Field witness', 'role': 'witness', 'need': 'survival', 'fear': 'public scandal'}, index=0)
    assert template['initiativeHooks']
    assert template['initiativeHooks'][0]['kind'] in {'revelation', 'request_help', 'summons', 'offer'}
    assert template['voiceSeed']['register']
    assert template['postureSeed']['attitude']


def test_direct_interaction_can_emit_npc_incarnated_beat_and_surface_it_to_table(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_figure_guard_roster())
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    npc_id = bundle['state']['actors']['npcs'][0]['id']

    state = _utterance(client, session_id, actor_id, npc_id, 'Je demande au garde qui tient la porte et ce qu’il veut de nous.')
    beat = state.get('lastNpcBeatFrame') or {}
    assert beat
    assert beat['actorId'] == npc_id
    assert beat['kind'] in {'warning', 'revelation', 'offer', 'summons', 'threat', 'request_help', 'trade'}
    assert beat['text']
    assert any(str(row.get('source') or '') == 'npc_incarnated_beat' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    assert sync.status_code == 200, sync.text
    exposition = sync.json()['tableExposition']
    assert exposition['npcBeatText']
    assert exposition['npcBeatKind'] == beat['kind']
    assert exposition['npcBeatCarrierName'] == beat['actorName']


def test_gm_regie_projects_npc_hooks_voice_posture_and_rules_cue(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_figure_guard_roster())
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    npc_id = bundle['state']['actors']['npcs'][0]['id']

    _utterance(client, session_id, actor_id, npc_id, 'Je parle au garde pour savoir qui a pris la relève cette nuit.')
    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    payload = regie.json()['regie']
    row = next(item for item in payload['npcRegie'] if item['id'] == npc_id)
    assert payload['rulesFamilyCue']
    assert row['voiceSummary']
    assert row['postureSummary']
    assert row['initiativeHooks']
    assert row['rulesCue'] == payload['rulesFamilyCue']
    assert row['lastBeatText']


def test_rules_family_cues_are_specific_to_major_supported_families(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': 'seize position quickly',
        'investigator_d100': 'do not hide the whole clue behind one roll',
        'gothic_hunger_d10': 'victories should often keep a stain',
    }
    for idx, (ruleset_id, needle) in enumerate(cases.items(), start=1):
        bundle = _bootstrap(client, seed=162 + idx, ruleset_id=ruleset_id, npc_roster=_figure_guard_roster())
        prompt = bundle['state']['promptDossier']
        cue = str(prompt.get('rulesFamilyCue') or '').lower()
        assert needle in cue
        family_cards = [row for row in (prompt.get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'rules_family']
        assert family_cards
        assert needle in str(family_cards[-1].get('cue') or '').lower()


def test_manifest_docs_and_table_ui_expose_npc_incarnated_beats_layer() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_npc_incarnated_beats_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    engine = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')

    assert 'npc_incarnated_beats' in manifest
    assert 'npcIncarnatedBeatsGuide' in manifest
    assert 'NPC incarnated beats' in guide or 'NPC-incarnated beat' in guide
    assert 'npcBeatText' in table_js and 'initiative PNJ' in table_js
    assert 'lastNpcBeatFrame' in engine and 'npc_incarnated_beat' in engine
