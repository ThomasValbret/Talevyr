from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v169') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 169, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v169 proof',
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
            'coalitionSeed': {
                'preferredPartnerIds': ['npc_guard_2'],
                'coalitionStyle': 'institutional',
                'coalitionBasis': 'shared chain of command',
                'ruptureTriggers': ['public exposure'],
            },
            'rumorProfileSeed': {
                'defaultScope': 'institutional',
                'institutionName': 'Iron Lanterns',
                'institutionalChannels': ['guard chain'],
                'crossScopeContamination': 'porous',
            },
            'frontProfileSeed': {'factionName': 'Iron Lanterns', 'frontName': 'North Gate lockdown', 'pressureVector': 'checkpoint control'},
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
            'frontProfileSeed': {'factionName': 'Iron Lanterns', 'frontName': 'North Gate lockdown', 'pressureVector': 'checkpoint control'},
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
            'investigationSeed': {'clueVector': 'eyewitness testimony', 'disclosureMode': 'partial', 'falseLeadRisk': 'low'},
            'credibilitySeed': {
                'baseCredibility': 'high',
                'reasons': ['direct access', 'scene proximity'],
                'fearSensitivity': 'high',
                'exposureSensitivity': 'high',
                'pressureSensitivity': 'medium',
            },
        },
        {
            'id': 'npc_witness_2',
            'name': 'Archiviste Pell',
            'role': 'witness',
            'actorCategory': 'npc_major_support',
            'actorAlignment': 'Civic Archive',
            'locationAnchors': ['Watchtower'],
            'tags': ['clue_bearer'],
            'voice': 'guarded',
            'temperament': 'tense',
            'investigationSeed': {'clueVector': 'recorded access logs', 'disclosureMode': 'priced', 'falseLeadRisk': 'low'},
            'credibilitySeed': {
                'baseCredibility': 'medium',
                'reasons': ['institutional standing', 'records'],
                'publicWeight': 'institutional standing',
                'fearSensitivity': 'low',
                'exposureSensitivity': 'low',
                'pressureSensitivity': 'low',
            },
        },
    ]


def test_v169_prompt_dossier_exposes_scene_reservoir_and_output_compression(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    dossier = bundle['state']['promptDossier']
    kit = dossier['gmSystemPromptKit']
    assert kit['outputCompression']
    assert kit['seedSelectionFilters']
    assert any('réservoir' in str(item).lower() or 'reservoir' in str(item).lower() for item in (kit['hiddenPrepPhases'] or []))
    assert 'scene type' in dossier['gmHiddenPrepSystemPrompt'].lower() or 'type de scène' in dossier['gmHiddenPrepSystemPrompt'].lower()


def test_v169_regie_builds_scene_reservoir_and_conditioned_seed_selection(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Devant tout le monde, je mets en doute l ordre du capitaine et je fissure la chaîne de commandement.')
    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je pousse Lysa à parler malgré sa peur et l exposition publique.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je confronte les registres et les deux versions pour voir laquelle tient sous la pression.')

    prep = state['gmPrepRuntime']
    regie_memory = state['gmRegieMemory']
    assert prep['version'] == 'v169'
    assert prep['sceneType'] == 'inquiry'
    assert prep['tempoBand'] in {'pressured', 'urgent', 'steady', 'recovery'}
    assert prep['continuationReservoir']['inquiry']
    assert prep['selectedSceneReservoir']
    assert prep['amorceSelection']['primaryAmorce']
    assert prep['amorceSelection']['selectionReasons']
    assert prep['pipeline']['seed']['selection']['frontName'] == str(((regie_memory['frontPriorityLadder'][0]) or {}).get('frontName') or '')
    assert prep['pipeline']['tableOutput']['contract']['maxParagraphs'] == 1
    assert prep['pipeline']['tableOutput']['contract']['mustEndWithPlayableHandle'] is True
    assert prep['pipeline']['tableOutput']['renderShape']
    assert regie_memory['sceneType'] == 'inquiry'
    assert regie_memory['continuationReservoirSummary']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['npcRegieDigest']['reservoir']
    assert payload['rulesSpotlightPassCue']


def test_v169_human_gm_assist_carries_contracted_output_and_scene_type(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='d20_light')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je force publiquement le capitaine à reculer d un pas pour ouvrir la ligne suivante.')

    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    payload = assist.json()['assist']
    assert payload['gmPrepRuntime']['pipeline']['tableOutput']['contract']['maxParagraphs'] == 1
    assert payload['gmPrepRuntime']['pipeline']['tableOutput']['renderShape']
    assert payload['gmPrepRuntime']['sceneType']
    assert payload['gmSystemPromptKit']['outputCompression']


def test_rules_cue_cards_include_v169_spotlight_pass(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': 'spotlight',
        'investigator_d100': 'witness',
        'gothic_hunger_d10': 'hungry',
        'rapid_d6': 'player-facing handle',
    }
    for idx, (ruleset_id, needle) in enumerate(cases.items(), start=1):
        bundle = _bootstrap(client, seed=190 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'spotlight_pass']
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
