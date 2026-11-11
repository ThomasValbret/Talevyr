from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v176') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 176, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v176 proof',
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


def test_v176_prompt_dossier_exposes_objective_yield_and_balance_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']
    assert kit['openScenarioObjectiveRules']
    assert kit['netScenarioYieldRules']
    assert kit['dramaClarificationBalanceRules']
    cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'clarify_or_push']
    assert cards
    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'objectif' in hidden or 'open scenario' in hidden
    assert 'yield' in hidden or 'rendement' in hidden
    assert 'clarification' in hidden and ('push' in hidden or 'pouss' in hidden)


def test_v176_helpers_objectives_and_balance_are_bounded(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    objectives = engine._build_gm_open_scenario_objectives(
        scene={'objective': 'Secure the relic before the gate closes'},
        continuation_scenarios=[
            {'title': 'Push North Gate lockdown', 'frontName': 'North Gate lockdown', 'priorityScore': 5},
            {'title': 'Test archive silence', 'frontName': 'Archive silence', 'priorityScore': 3},
        ],
        scene_window_continuity={'dominantFront': 'North Gate lockdown', 'supportFronts': ['Archive silence']},
        support_front_memory={'supportFrontNames': ['Archive silence']},
        active_front_name='North Gate lockdown',
    )
    assert objectives['dominantObjective']
    assert objectives['objectiveCount'] >= 2
    assert objectives['memoryUse'] == 'scenario_open_objectives_memory'

    balance = engine._build_gm_drama_clarification_balance(
        clarification_cost={'band': 'high', 'remainingBudget': 1},
        useful_information_delta={'band': 'medium', 'score': 1},
        scene_type='inquiry',
        tempo_band='pressured',
        table_load_band='crowded',
        table_info_status={'band': 'fogged'},
        open_scenario_objectives=objectives,
    )
    assert balance['mode'] in {'clarify_first', 'balanced', 'push_first'}
    assert balance['softness'] == 'calibrated_not_rigid'
    assert balance['memoryUse'] == 'reuse_open_objectives_and_clarification_cost'


def test_v176_runtime_surfaces_keep_scenario_objectives_and_net_yield_visible(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je demande à Lysa ce qui change vraiment la situation au lieu de répéter toute la piste.')
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je mets Ors sous pression publiquement pour garder la ligne principale du scénario.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je veux une seule clarification utile, puis que la scène avance vite.')

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']
    assert prep['scenarioOrchestrationPass'] == 'v176'
    assert prep['openScenarioObjectives']['dominantObjective']
    assert prep['scenarioNetYield']['band'] in {'high', 'medium', 'low'}
    assert prep['dramaClarificationBalance']['mode'] in {'clarify_first', 'balanced', 'push_first'}
    assert prep['pipeline']['seed']['openScenarioObjectives']['objectiveCount'] >= 1
    assert prep['pipeline']['seed']['scenarioNetYield']['band'] in {'high', 'medium', 'low'}
    assert prep['pipeline']['tableOutput']['dramaClarificationBalance']['softness'] == 'calibrated_not_rigid'
    assert regie['scenarioOrchestrationPass'] == 'v176'
    assert regie['openScenarioObjectives']['dominantObjective']
    assert regie['dramaClarificationBalance']['mode'] in {'clarify_first', 'balanced', 'push_first'}


def test_v176_gm_regie_digest_exposes_objectives_yield_and_clarify_vs_push(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='rapid_d6')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je veux forcer une suite claire puis pousser le prochain beat.')

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['openObjectives']
    assert regie['npcRegieDigest']['netYield']
    assert regie['npcRegieDigest']['clarifyVsPush']
    assert regie['rulesClarifyOrPushCue']
