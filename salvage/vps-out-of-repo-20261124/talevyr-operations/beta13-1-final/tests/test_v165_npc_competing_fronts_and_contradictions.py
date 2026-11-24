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


def _fresh_client(tmp_path: Path, *, suffix: str = 'v165') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 165, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v165 proof',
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
            'id': 'npc_fixer_1',
            'name': 'Mira Voss',
            'role': 'fixer',
            'actorCategory': 'npc_major_threat',
            'actorAlignment': 'Dock Union',
            'locationAnchors': ['North Gate'],
            'tags': ['front', 'cleanup'],
            'voice': 'controlled',
            'temperament': 'measured',
            'look': 'Carnet huilé, manteau de pluie, voix basse qui calcule.',
        },
        {
            'id': 'npc_broker_1',
            'name': 'Ravel Dune',
            'role': 'broker',
            'actorCategory': 'npc_major_support',
            'actorAlignment': 'North Gate traders',
            'locationAnchors': ['North Gate'],
            'tags': ['route', 'market'],
            'voice': 'controlled',
            'temperament': 'measured',
            'look': 'Manteau sec, bagues de cuivre, demi-sourire de marchand prudent.',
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


def test_normalized_templates_keep_v165_competing_front_and_relation_bias_seeds() -> None:
    template = normalize_npc_template({
        'name': 'Conflict face',
        'role': 'pressure agent',
        'frontProfileSeed': {
            'factionName': 'Iron Lanterns',
            'frontName': 'Gate purge',
            'competingFactionName': 'Dock Union',
            'competingFrontName': 'Evidence burn',
            'competitionMode': 'open contest',
        },
        'relationWebSeed': {'propagationMode': 'alarm', 'visibility': 'public', 'publicitySensitivity': 'high', 'statusSpreadBias': 'officer_first'},
    }, index=0)
    assert template['frontProfileSeed']['competingFactionName'] == 'Dock Union'
    assert template['relationWebSeed']['publicitySensitivity'] == 'high'


def test_competing_fronts_are_embodied_and_projected_to_table_and_regie(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='d20_light')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    pressure_id = 'npc_pressure_1'

    state = _utterance(client, session_id, actor_id, pressure_id, 'Je menace le capitaine pour forcer l’accès avant que sa faction ne verrouille tout.')
    frame = state.get('lastNpcFrontConflictFrame') or {}
    assert frame
    assert frame['actorId'] == pressure_id
    assert frame['rivalActorName'] == 'Mira Voss'
    assert any(str(row.get('source') or '') == 'npc_front_conflict' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcFrontConflictText']
    assert 'Mira Voss' in exposition['npcFrontConflictText']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['rulesNpcFrontConflictCue']
    assert payload['lastNpcFrontConflictFrame']['rivalActorName'] == 'Mira Voss'


def test_relation_propagation_becomes_asymmetric_between_public_and_private_interactions(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    roster = _npc_roster()
    public_bundle = _bootstrap(client, seed=165, npc_roster=roster, ruleset_id='investigator_d100')
    public_session = public_bundle['sessionId']
    actor_id = public_bundle['state']['actors']['humans'][0]['id']

    public_state = _utterance(client, public_session, actor_id, 'npc_pressure_1', 'Je questionne le capitaine devant tout le monde sur ce que sa faction prépare à la porte nord.')
    public_frame = public_state.get('lastNpcRelationPropagationFrame') or {}
    assert public_frame
    assert public_frame['publicity'] == 'public'
    assert len(public_frame['affectedNpcNames']) >= 2

    private_bundle = _bootstrap(client, seed=166, npc_roster=roster, ruleset_id='investigator_d100')
    private_session = private_bundle['sessionId']
    private_actor_id = private_bundle['state']['actors']['humans'][0]['id']
    private_state = _utterance(client, private_session, private_actor_id, 'npc_pressure_1', 'Je lui parle à voix basse du verrouillage de la porte nord et de ce qu’il cache.')
    private_frame = private_state.get('lastNpcRelationPropagationFrame') or {}
    assert private_frame
    assert private_frame['publicity'] == 'private'
    assert len(private_frame['affectedNpcNames']) <= 1
    assert private_frame['suppressedNpcNames']


def test_investigation_contradictions_are_graded_and_surface_to_table_and_regie(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je demande à la première témoin ce qu’elle a vu autour de la tour et qui courait dans l’escalier.')
    state = _utterance(client, session_id, actor_id, 'npc_fixer_1', 'Je questionne la fixeuse sur les dossiers manquants et la piste qui pourrait être manipulée.')
    frame = state.get('lastNpcWitnessContradictionFrame') or {}
    assert frame
    assert frame['carrierCount'] >= 2
    assert frame['contradictionLevel'] in {'medium', 'high'}
    assert frame['contradictionCount'] >= 2
    assert any(str(row.get('source') or '') == 'npc_witness_contradiction' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcWitnessContradictionText']
    assert exposition['npcWitnessContradictionLevel'] in {'medium', 'high'}

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['rulesNpcContradictionCue']
    assert payload['lastNpcWitnessContradictionFrame']['contradictionCount'] >= 2


def test_rules_cue_cards_include_v165_front_conflict_contradiction_and_scene_exit_variants(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': ('npc_front_conflict', 'competing fronts'),
        'investigator_d100': ('npc_witness_contradiction', 'certainty'),
        'gothic_hunger_d10': ('scene_exit', 'stain'),
    }
    for idx, (ruleset_id, expected) in enumerate(cases.items(), start=1):
        cue_type, needle = expected
        bundle = _bootstrap(client, seed=165 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == cue_type]
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
