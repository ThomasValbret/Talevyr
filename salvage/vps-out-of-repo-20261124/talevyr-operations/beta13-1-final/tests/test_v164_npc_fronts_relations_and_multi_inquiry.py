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


def _fresh_client(tmp_path: Path, *, suffix: str = 'v164') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 164, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v164 proof',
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


def _npc_roster() -> list[dict]:
    return [
        {
            'id': 'npc_pressure_1',
            'name': 'Capitaine Ors',
            'role': 'pressure agent',
            'actorCategory': 'npc_major_threat',
            'actorAlignment': 'Iron Lanterns',
            'locationAnchors': ['North Gate'],
            'tags': ['front', 'faction'],
            'voice': 'brief',
            'temperament': 'wary',
            'look': 'Uniforme sombre, insigne de faction, regard fixé sur les issues.',
        },
        {
            'id': 'npc_broker_1',
            'name': 'Mira Voss',
            'role': 'broker',
            'actorCategory': 'npc_major_support',
            'actorAlignment': 'Iron Lanterns',
            'locationAnchors': ['North Gate'],
            'tags': ['faction', 'route'],
            'voice': 'controlled',
            'temperament': 'measured',
            'look': 'Carnet huilé, manteau de pluie, voix basse qui calcule.',
        },
        {
            'id': 'npc_witness_1',
            'name': 'Lysa Fen',
            'role': 'witness',
            'actorCategory': 'npc_major_support',
            'actorAlignment': 'Dock Ward',
            'locationAnchors': ['Watchtower'],
            'tags': ['clue_bearer'],
            'voice': 'shaken',
            'temperament': 'frayed',
            'look': 'Doigts tachés, yeux trop ouverts, souffle court.',
        },
        {
            'id': 'npc_witness_2',
            'name': 'Teren Hale',
            'role': 'witness',
            'actorCategory': 'npc_major_support',
            'actorAlignment': 'Dock Ward',
            'locationAnchors': ['Watchtower'],
            'tags': ['clue_bearer', 'false_lead'],
            'voice': 'guarded',
            'temperament': 'tense',
            'look': 'Cape humide, mâchoire serrée, hésite avant chaque réponse.',
        },
    ]


def test_normalized_templates_keep_v164_front_and_relation_seeds() -> None:
    template = normalize_npc_template({
        'name': 'Faction face',
        'role': 'pressure agent',
        'frontProfileSeed': {'factionName': 'Iron Lanterns', 'frontName': 'Gate purge', 'pressureVector': 'close the district'},
        'relationWebSeed': {'propagationMode': 'alarm', 'visibility': 'public'},
    }, index=0)
    assert template['frontProfileSeed']['factionName'] == 'Iron Lanterns'
    assert template['relationWebSeed']['propagationMode'] == 'alarm'


def test_front_pressure_is_embodied_and_projected_to_table_and_regie(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='d20_light')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    pressure_id = bundle['state']['actors']['npcs'][0]['id']

    state = _utterance(client, session_id, actor_id, pressure_id, 'Je menace le capitaine pour forcer l’accès avant que sa faction ne verrouille tout.')
    frame = state.get('lastNpcFactionBeatFrame') or {}
    assert frame
    assert frame['actorId'] == pressure_id
    assert frame['pressureVector']
    assert any(str(row.get('source') or '') == 'npc_front_pressure' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcFrontText']
    assert exposition['npcFrontCarrierName'] == frame['actorName']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    row = next(item for item in payload['npcRegie'] if item['id'] == pressure_id)
    assert row['frontSummary']
    assert payload['rulesNpcFrontCue']
    assert 'faction' in payload['rulesNpcFrontCue'].lower() or 'front' in payload['rulesNpcFrontCue'].lower()


def test_npc_relation_propagation_updates_linked_npcs_and_projects_to_table(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    pressure_id = bundle['state']['actors']['npcs'][0]['id']
    broker_id = bundle['state']['actors']['npcs'][1]['id']

    state = _utterance(client, session_id, actor_id, pressure_id, 'Je questionne le capitaine devant tout le monde sur ce que sa faction prépare à la porte nord.')
    frame = state.get('lastNpcRelationPropagationFrame') or {}
    assert frame
    assert pressure_id == frame['actorId']
    assert 'Mira Voss' in ' '.join(frame.get('affectedNpcNames') or [])
    assert any(str(row.get('source') or '') == 'npc_relation_propagation' for row in state['history'] if isinstance(row, dict))

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    broker_row = next(item for item in payload['npcRegie'] if item['id'] == broker_id)
    assert broker_row['relationWebSummary']
    assert payload['rulesNpcPropagationCue']
    cue = payload['rulesNpcPropagationCue'].lower()
    assert 'spread' in cue or 'social' in cue or 'witness' in cue

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcPropagationText']
    assert exposition['npcPropagationCarrierName'] == frame['actorName']


def test_multi_witness_inquiry_scene_can_emerge_from_several_npcs(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    witness_a = bundle['state']['actors']['npcs'][2]['id']
    witness_b = bundle['state']['actors']['npcs'][3]['id']

    _utterance(client, session_id, actor_id, witness_a, 'Je demande à la première témoin ce qu’elle a vu autour de la tour et qui courait dans l’escalier.')
    state = _utterance(client, session_id, actor_id, witness_b, 'Je questionne le second témoin sur les mêmes faits et sur ce qui pourrait être une fausse piste.')
    frame = state.get('lastNpcInvestigationSceneFrame') or {}
    assert frame
    assert frame['carrierCount'] >= 2
    assert frame['falseLeadCount'] >= 1
    assert any(str(row.get('source') or '') == 'npc_investigation_scene' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcInvestigationSceneText']
    assert exposition['npcInvestigationSceneCarrierCount'] >= 2

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['lastNpcInvestigationSceneFrame']['carrierCount'] >= 2
    assert payload['rulesNpcInvestigationSceneCue']
    cue = payload['rulesNpcInvestigationSceneCue'].lower()
    assert 'witness' in cue or 'voices' in cue or 'testimony' in cue or 'témoins' in cue


def test_rules_cue_cards_include_v164_front_propagation_and_multi_inquiry_variants(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': ('npc_front_pressure', 'faction pressure'),
        'investigator_d100': ('npc_relation_propagation', 'witness risk'),
        'gothic_hunger_d10': ('npc_investigation_scene', 'fragmented across dangerous voices'),
    }
    for idx, (ruleset_id, expected) in enumerate(cases.items(), start=1):
        cue_type, needle = expected
        bundle = _bootstrap(client, seed=164 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == cue_type]
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()


def test_manifest_docs_frontend_and_engine_expose_v164_layer() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_npc_fronts_relations_and_multi_inquiry_guide.md').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    engine = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')

    assert 'npc_fronts_relations_and_multi_inquiry' in manifest
    assert 'npcFrontsRelationsGuide' in manifest
    assert 'multi-witness' in guide or 'multi-false-lead' in guide
    assert 'npcFrontText' in table_js and 'npcPropagationText' in table_js and 'npcInvestigationSceneText' in table_js
    assert 'lastNpcFactionBeatFrame' in engine and 'lastNpcRelationPropagationFrame' in engine and 'lastNpcInvestigationSceneFrame' in engine
