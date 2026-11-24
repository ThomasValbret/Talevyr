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


def _fresh_client(tmp_path: Path, *, suffix: str = 'v163') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 163, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v163 proof',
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


def _witness_and_guard_roster() -> list[dict]:
    return [
        {
            'id': 'npc_witness_1',
            'name': 'Lysa Fen',
            'role': 'witness',
            'actorCategory': 'npc_major_support',
            'voice': 'shaken',
            'temperament': 'frayed',
            'look': 'Mains sales de suie, yeux trop éveillés, une cape déchirée.',
            'tags': ['clue_bearer', 'survivor'],
        },
        {
            'id': 'npc_guard_1',
            'name': 'Caporal Brenn',
            'role': 'guard',
            'actorCategory': 'npc_figure_support',
            'voice': 'brief',
            'temperament': 'guarded',
            'look': 'Mâchoire serrée, manteau humide, regard d’habitude militaire.',
            'tags': ['gate_watch', 'squad'],
        },
    ]


def test_normalized_templates_keep_v163_investigation_and_group_seeds() -> None:
    template = normalize_npc_template({
        'name': 'Street witness',
        'role': 'witness',
        'investigationSeed': {'clueVector': 'street rumor', 'disclosureMode': 'partial', 'revealCost': 'attention'},
        'groupProfileSeed': {'formation': 'cluster', 'countEstimate': 3, 'pressureMode': 'panic'},
    }, index=0)
    assert template['investigationSeed']['clueVector'] == 'street rumor'
    assert template['groupProfileSeed']['formation'] == 'cluster'


def test_inquiry_to_witness_emits_investigation_frame_and_table_projection(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_witness_and_guard_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    witness_id = bundle['state']['actors']['npcs'][0]['id']

    state = _utterance(client, session_id, actor_id, witness_id, 'Je demande à la témoin ce qu’elle a vu exactement et qui a fui vers la tour.')
    frame = state.get('lastNpcInvestigationFrame') or {}
    assert frame
    assert frame['actorId'] == witness_id
    assert frame['clueVector']
    assert any(str(row.get('source') or '') == 'npc_investigation_beat' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    assert sync.status_code == 200, sync.text
    exposition = sync.json()['tableExposition']
    assert exposition['npcInvestigationText']
    assert exposition['npcInvestigationCarrierName'] == frame['actorName']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    row = next(item for item in payload['npcRegie'] if item['id'] == witness_id)
    assert row['investigationSummary']
    assert payload['rulesNpcInvestigationCue']
    assert 'certainty' in payload['rulesNpcInvestigationCue'] or 'certitude' in payload['rulesNpcInvestigationCue'] or 'risk' in payload['rulesNpcInvestigationCue']


def test_table_attachment_can_promote_figure_npc_to_secondary(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_witness_and_guard_roster())
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    actor_name = bundle['state']['actors']['humans'][0]['name']
    guard_id = bundle['state']['actors']['npcs'][1]['id']

    state = _utterance(client, session_id, actor_id, guard_id, 'Merci caporal, je reviens vous parler dès que possible.')
    state = _utterance(client, session_id, actor_id, guard_id, 'Merci encore caporal, j’ai besoin de votre avis avant d’entrer.')
    log = state.get('npcPromotionLog') or []
    assert log
    assert any(str(row.get('actorId') or '') == guard_id and str(row.get('reason') or '') == 'player_attachment' for row in log if isinstance(row, dict))

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    row = next(item for item in payload['npcRegie'] if item['id'] == guard_id)
    assert row['simulationTier'] in {'secondary', 'major'}
    assert actor_name.split()[0].lower() in str(row['dominantAudience'] or '').lower()


def test_hostile_guard_interaction_emits_group_pressure_and_projects_to_table(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_witness_and_guard_roster(), ruleset_id='gothic_hunger_d10')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    guard_id = bundle['state']['actors']['npcs'][1]['id']

    state = _utterance(client, session_id, actor_id, guard_id, 'J’attaque le garde et je force le passage avant que l’escouade se referme.')
    frame = state.get('lastNpcGroupFrame') or {}
    assert frame
    assert frame['actorId'] == guard_id
    assert frame['sizeBand']
    assert any(str(row.get('source') or '') == 'npc_group_frame' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcGroupText']
    assert exposition['npcGroupCarrierName'] == frame['actorName']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    row = next(item for item in payload['npcRegie'] if item['id'] == guard_id)
    assert row['groupSummary']
    assert payload['rulesNpcGroupCue']
    assert 'corner' in payload['rulesNpcGroupCue'] or 'space' in payload['rulesNpcGroupCue'] or 'pressure' in payload['rulesNpcGroupCue']


def test_rules_cue_cards_include_npc_investigation_and_group_pressure_variants(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': ('npc_investigation', 'open a route'),
        'investigator_d100': ('npc_investigation', 'certainty'),
        'gothic_hunger_d10': ('npc_group_pressure', 'corner'),
    }
    for idx, (ruleset_id, expected) in enumerate(cases.items(), start=1):
        cue_type, needle = expected
        bundle = _bootstrap(client, seed=163 + idx, ruleset_id=ruleset_id, npc_roster=_witness_and_guard_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == cue_type]
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()


def test_manifest_docs_and_frontend_expose_v163_npc_layer() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_npc_promotion_investigation_and_groups_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    engine = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')

    assert 'npc_dramatic_promotion_and_groups' in manifest
    assert 'npcDramaticPromotionGuide' in manifest
    assert 'embodied investigation beats' in guide or 'group pressure' in guide
    assert 'npcInvestigationText' in table_js and 'npcGroupText' in table_js
    assert 'lastNpcInvestigationFrame' in engine and 'lastNpcGroupFrame' in engine
