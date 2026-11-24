from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v170') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 170, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v170 proof',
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


def test_v170_prompt_dossier_exposes_portfolio_and_load_contracts(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    dossier = bundle['state']['promptDossier']
    kit = dossier['gmSystemPromptKit']
    assert kit['portfolioDiscipline']
    assert kit['sceneModeContracts']['round_strict']
    assert kit['tableLoadContracts']['crowded']
    assert any('rotation' in str(item).lower() or 'portefeuille' in str(item).lower() for item in (kit['hiddenPrepPhases'] or []))
    hidden = dossier['gmHiddenPrepSystemPrompt'].lower()
    assert 'table load' in hidden or 'charge' in hidden
    assert 'portfolio' in hidden or 'portefeuille' in hidden


def test_v170_regie_builds_seed_portfolio_and_load_shaped_contract(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je pousse encore Lysa à parler malgré la peur et le regard des autres.')
    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je reviens sur Lysa immédiatement pour la faire préciser sa version sous pression.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je confronte les registres à la parole de Lysa pour voir ce qui tient vraiment.')

    prep = state['gmPrepRuntime']
    regie_memory = state['gmRegieMemory']
    portfolio = prep['amorcePortfolio']
    assert prep['featurePass'] == 'v170'
    assert prep['sceneMode'] in {'round_strict', 'hybrid', 'freeform'}
    assert prep['tableLoadBand'] in {'light', 'busy', 'crowded'}
    assert portfolio['entries']
    assert portfolio['rotationPlan']['rotationPressure'] in {'low', 'medium', 'high'}
    assert prep['pipeline']['portfolio']['rotationPlan']
    assert prep['pipeline']['seed']['selection']['sceneMode'] == prep['sceneMode']
    assert prep['pipeline']['seed']['selection']['tableLoadBand'] == prep['tableLoadBand']
    assert prep['pipeline']['tableOutput']['contract']['forbid']
    assert regie_memory['amorcePortfolioSummary']
    assert regie_memory['sceneMode'] == prep['sceneMode']
    assert regie_memory['tableLoadBand'] == prep['tableLoadBand']
    assert regie_memory['rotationPressure'] == portfolio['rotationPlan']['rotationPressure']



def test_v170_gm_assist_and_regie_surface_portfolio_and_pressure_trim(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='rapid_d6')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je défie le capitaine en public et j ouvre immédiatement une brèche pour la suite.')

    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    assist_payload = assist.json()['assist']
    assert assist_payload['gmPrepRuntime']['amorcePortfolio']['rotationPlan']
    assert assist_payload['gmPrepRuntime']['pipeline']['tableOutput']['contract']['forbid']
    assert assist_payload['gmPrepRuntime']['sceneMode']
    assert assist_payload['gmPrepRuntime']['tableLoadBand']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['npcRegieDigest']['portfolio']
    assert payload['rulesPressureTrimCue']



def test_rules_cue_cards_include_v170_pressure_trim(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': 'tactical grip',
        'investigator_d100': 'evidence lane',
        'gothic_hunger_d10': 'stain',
        'rapid_d6': 'next handle',
    }
    for idx, (ruleset_id, needle) in enumerate(cases.items(), start=1):
        bundle = _bootstrap(client, seed=210 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'pressure_trim']
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
