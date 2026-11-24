from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v168') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 168, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v168 proof',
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


def test_v168_prompt_dossier_exposes_stricter_mj_contract(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    dossier = bundle['state']['promptDossier']
    kit = dossier['gmSystemPromptKit']
    assert kit['absolutelyUse']
    assert kit['neverUse']
    assert kit['tableOutputContract']
    assert any('mémoire' in str(item).lower() or 'memory' in str(item).lower() for item in (kit['hiddenPrepPhases'] or []))
    assert 'Pipeline' in dossier['gmHiddenPrepSystemPrompt'] or 'pipeline' in dossier['gmHiddenPrepSystemPrompt'].lower()


def test_v168_regie_memory_and_continuations_are_built_after_actions(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    active_front = str(((bundle['state'].get('preparedScenario') or {}).get('activeFront') or {}).get('name') or '')

    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Devant tout le monde, je mets en doute l ordre du capitaine et je force les gardes à se repositionner.')
    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je demande à Lysa ce qu elle a vu, en la poussant malgré la peur et l exposition publique.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je confronte calmement les registres avec la version de l autre témoin pour savoir qui tient encore.')

    prep = state['gmPrepRuntime']
    regie_memory = state['gmRegieMemory']
    assert regie_memory['memoryBand'] == 'medium_term_regie'
    assert regie_memory['rememberedDetails']
    assert regie_memory['frontPriorityLadder']
    if active_front:
        assert str(regie_memory['frontPriorityLadder'][0]['frontName'] or '') == active_front

    assert prep['continuationScenarios']
    assert prep['pipeline']['collect']['historyLines']
    assert prep['pipeline']['compact']['mediumTermSummary']
    assert prep['pipeline']['seed']['primaryAmorce'] or prep['pipeline']['seed']['reserveAmorces']
    assert prep['pipeline']['tableOutput']['goal']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['gmRegieMemory']['summaryText']
    assert payload['gmPrepRuntime']['continuationScenarios']
    assert payload['gmPrepRuntime']['pipeline']['tableOutput']['goal']
    assert payload['npcRegieDigest']['continuation']


def test_v168_human_gm_assist_bundle_carries_regie_memory_and_pipeline(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='d20_light')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je fais pression publiquement sur le capitaine pour voir si la chaîne se fissure.')

    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    payload = assist.json()['assist']
    assert payload['gmRegieMemory']['rememberedDetails']
    assert payload['gmPrepRuntime']['pipeline']['collect']['historyLines']
    assert payload['gmPrepRuntime']['continuationScenarios']


def test_rules_cue_cards_include_v168_scene_pivot(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': 'position',
        'investigator_d100': 'procedure',
        'gothic_hunger_d10': 'fear',
        'rapid_d6': 'clear next handle',
    }
    for idx, (ruleset_id, needle) in enumerate(cases.items(), start=1):
        bundle = _bootstrap(client, seed=180 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'scene_pivot']
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
