from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v175') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 175, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v175 proof',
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
            'coalitionSeed': {'preferredPartnerIds': ['npc_guard_2'], 'coalitionStyle': 'institutional', 'coalitionBasis': 'shared chain of command', 'ruptureTriggers': ['public exposure']},
            'rumorProfileSeed': {'defaultScope': 'institutional', 'institutionName': 'Iron Lanterns', 'institutionalChannels': ['guard chain'], 'crossScopeContamination': 'porous'},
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
            'credibilitySeed': {'baseCredibility': 'high', 'reasons': ['direct access', 'scene proximity'], 'fearSensitivity': 'high', 'exposureSensitivity': 'high', 'pressureSensitivity': 'medium'},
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
            'credibilitySeed': {'baseCredibility': 'medium', 'reasons': ['institutional standing', 'records'], 'publicWeight': 'institutional standing', 'fearSensitivity': 'low', 'exposureSensitivity': 'low', 'pressureSensitivity': 'low'},
        },
    ]


def test_v175_prompt_dossier_exposes_delta_support_and_clarification_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']
    assert kit['deltaInformationRules']
    assert kit['supportFrontMemoryRules']
    assert kit['clarificationCostRules']
    cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'scenario_guard']
    assert cards
    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'delta' in hidden or 'informationnel' in hidden
    assert 'support' in hidden
    assert 'clarification' in hidden


def test_v175_helper_support_front_memory_and_clarification_cost_are_bounded(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    support = engine._build_gm_support_front_memory(
        scene_window_continuity={'dominantFront': 'North Gate lockdown', 'supportFronts': ['Archive silence']},
        fronts=[
            {'frontName': 'North Gate lockdown', 'priorityScore': 5, 'pressure': 'checkpoint control'},
            {'frontName': 'Archive silence', 'priorityScore': 3, 'pressure': 'record suppression'},
        ],
        continuation_scenarios=[{'frontName': 'Archive silence'}],
        active_front_name='North Gate lockdown',
    )
    assert support['dominantFront'] == 'North Gate lockdown'
    assert 'Archive silence' in support['supportFrontNames']
    assert support['memoryUse'] == 'scenario_first_support_front_memory'

    cost = engine._build_gm_clarification_cost(
        table_info_status={'band': 'fogged'},
        table_load_band='crowded',
        scene_type='inquiry',
        support_front_memory=support,
        player_perceived_memory=[{'text': 'North Gate lockdown'}],
    )
    assert cost['band'] in {'medium', 'high'}
    assert cost['remainingBudget'] <= 2
    assert cost['memoryUse'] == 'reuse_information_status_and_support_front_memory'


def test_v175_runtime_surfaces_prioritize_useful_delta_and_support_fronts(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je pousse Lysa à préciser la même piste sans tout réexpliquer.')
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je provoque le capitaine en public pour faire bouger le scénario principal.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je compare Pell et Lysa pour ne garder que ce qui change vraiment la situation.')

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']
    assert prep['scenarioPriorityPass'] == 'v175'
    assert prep['usefulInformationDelta']['band'] in {'high', 'medium', 'low'}
    assert prep['usefulInformationDelta']['selectionMode'] == 'scenario_first'
    assert prep['supportFrontMemory']['memoryUse'] == 'scenario_first_support_front_memory'
    assert prep['clarificationCost']['band'] in {'low', 'medium', 'high'}
    assert prep['pipeline']['seed']['usefulInformationDelta']['band'] in {'high', 'medium', 'low'}
    assert prep['pipeline']['tableOutput']['clarificationCost']['band'] in {'low', 'medium', 'high'}
    assert regie['scenarioPriorityPass'] == 'v175'
    assert regie['supportFrontMemory']['memoryUse'] == 'scenario_first_support_front_memory'
    assert regie['clarificationCost']['band'] in {'low', 'medium', 'high'}


def test_v175_gm_regie_digest_exposes_scenario_guarding_surfaces(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='rapid_d6')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je force une pression simple pour garder la ligne scénaristique nette.')

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['supportFronts']
    assert regie['npcRegieDigest']['usefulDelta']
    assert regie['npcRegieDigest']['clarificationCost']
    assert regie['rulesScenarioGuardCue']
