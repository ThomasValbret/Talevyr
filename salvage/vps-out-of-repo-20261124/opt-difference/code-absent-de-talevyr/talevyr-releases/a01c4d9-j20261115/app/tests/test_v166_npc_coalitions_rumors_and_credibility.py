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


def _fresh_client(tmp_path: Path, *, suffix: str = 'v166') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 166, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v166 proof',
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
            'coalitionSeed': {
                'preferredPartnerIds': ['npc_guard_2'],
                'coalitionStyle': 'institutional',
                'coalitionBasis': 'shared chain of command',
            },
            'rumorProfileSeed': {
                'defaultScope': 'institutional',
                'institutionName': 'Iron Lanterns',
                'institutionalChannels': ['guard chain'],
            },
        },
        {
            'id': 'npc_guard_2',
            'name': 'Sera Coil',
            'role': 'pressure agent',
            'actorCategory': 'npc_major_threat',
            'actorAlignment': 'Iron Lanterns',
            'locationAnchors': ['North Gate'],
            'tags': ['front', 'faction'],
            'voice': 'brief',
            'temperament': 'wary',
            'look': 'Casque cabossé, manteau réglementaire, poing toujours près du sifflet.',
            'frontProfileSeed': {'factionName': 'Iron Lanterns', 'frontName': 'North Gate lockdown'},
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
            'frontProfileSeed': {'factionName': 'Dock Union', 'frontName': 'Evidence burn'},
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
            'rumorProfileSeed': {
                'defaultScope': 'local',
                'localityName': 'North Gate market',
                'localChannels': ['market whispers'],
            },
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
            'investigationSeed': {'clueVector': 'eyewitness testimony', 'disclosureMode': 'partial', 'falseLeadRisk': 'low'},
            'credibilitySeed': {'baseCredibility': 'high', 'reasons': ['direct access', 'scene proximity']},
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
            'investigationSeed': {'clueVector': 'corridor hearsay', 'disclosureMode': 'partial', 'falseLeadRisk': 'high'},
            'credibilitySeed': {'baseCredibility': 'low', 'reasons': ['fear', 'second-hand account']},
        },
    ]


def test_normalized_templates_keep_v166_coalition_rumor_and_credibility_seeds() -> None:
    template = normalize_npc_template({
        'name': 'Coalition witness',
        'role': 'pressure agent',
        'coalitionSeed': {'preferredPartnerIds': ['npc_2'], 'coalitionStyle': 'institutional'},
        'rumorProfileSeed': {'defaultScope': 'institutional', 'institutionalChannels': ['watch chain']},
        'credibilitySeed': {'baseCredibility': 'high', 'reasons': ['direct access']},
    }, index=0)
    assert template['coalitionSeed']['coalitionStyle'] == 'institutional'
    assert template['rumorProfileSeed']['defaultScope'] == 'institutional'
    assert template['credibilitySeed']['baseCredibility'] == 'high'


def test_v166_coalition_and_institutional_rumor_surface_to_table_and_regie(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='d20_light')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    state = _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je confronte publiquement le capitaine devant tout le monde et j’exige que sa garde cesse le verrouillage.')
    coalition = state.get('lastNpcCoalitionFrame') or {}
    rumor = state.get('lastNpcRumorFrame') or {}
    assert coalition
    assert coalition['partnerActorName'] == 'Sera Coil'
    assert coalition['coalitionMode'] in {'institutional_lockstep', 'institutional'}
    assert rumor
    assert rumor['rumorScope'] == 'institutional'
    assert any(str(row.get('source') or '') == 'npc_coalition' for row in state['history'] if isinstance(row, dict))
    assert any(str(row.get('source') or '') == 'npc_rumor' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcCoalitionText']
    assert exposition['npcRumorText']
    assert exposition['npcRumorScope'] == 'institutional'

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['rulesNpcCoalitionCue']
    assert payload['rulesNpcRumorCue']
    assert payload['npcRegieDigest']['coalition']
    assert payload['npcRegieDigest']['rumor']


def test_v166_local_rumor_stays_local_and_not_institutional(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, seed=167, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    state = _utterance(client, session_id, actor_id, 'npc_broker_1', 'Je parle au courtier sur la place du marché et je veux savoir quelle rumeur circule déjà parmi les marchands.')
    rumor = state.get('lastNpcRumorFrame') or {}
    assert rumor
    assert rumor['rumorScope'] == 'local'
    assert 'market' in str(rumor['channel']).lower() or 'march' in str(rumor['channel']).lower()

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcRumorScope'] == 'local'


def test_v166_credibility_arbitration_ranks_witnesses_and_surfaces_to_regie(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je demande à la première témoin ce qu’elle a vu directement dans la tour et qui portait le dossier.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je demande au second témoin ce qu’il a entendu dans le couloir et qui lui a parlé des dossiers.')
    credibility = state.get('lastNpcCredibilityFrame') or {}
    assert credibility
    assert credibility['topWitnessName'] == 'Lysa Fen'
    assert credibility['topWitnessBand'] == 'high'
    assert credibility['rankedWitnesses'][0]['actorName'] == 'Lysa Fen'
    assert any(str(row.get('source') or '') == 'npc_credibility' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcCredibilityText']
    assert exposition['npcCredibilityTopWitnessName'] == 'Lysa Fen'

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['rulesNpcCredibilityCue']
    assert payload['lastNpcCredibilityFrame']['topWitnessName'] == 'Lysa Fen'
    assert payload['npcRegieDigest']['credibility']


def test_rules_cue_cards_include_v166_coalition_rumor_credibility_and_scene_entry(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': ('npc_coalition', 'coalitions'),
        'investigator_d100': ('npc_rumor', 'institutional'),
        'gothic_hunger_d10': ('npc_credibility', 'stain'),
        'rapid_d6': ('scene_entry', 'where are they'),
    }
    for idx, (ruleset_id, expected) in enumerate(cases.items(), start=1):
        cue_type, needle = expected
        bundle = _bootstrap(client, seed=166 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == cue_type]
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
