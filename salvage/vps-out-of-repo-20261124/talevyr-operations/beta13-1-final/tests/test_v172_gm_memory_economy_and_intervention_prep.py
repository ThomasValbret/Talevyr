from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v172') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 172, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v172 proof',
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


def test_v172_prompt_dossier_exposes_budget_dynamic_and_memory_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    dossier = bundle['state']['promptDossier']
    kit = dossier['gmSystemPromptKit']
    assert kit['seedBudgetDiscipline']
    assert kit['dynamicSeedPolicy']
    assert kit['memoryEconomyRules']
    assert kit['interventionPrepWindows']
    assert any('budget' in str(item).lower() or 'amor' in str(item).lower() for item in (kit['hiddenPrepPhases'] or []))
    hidden = dossier['gmHiddenPrepSystemPrompt'].lower()
    assert 'memory' in hidden and ('dynamic' in hidden or 'dynamiques' in hidden)
    assert 'budget' in hidden and ('forecast' in hidden or 'prévision' in hidden)


def test_v172_prep_runtime_uses_seed_budget_and_dynamic_memory_pool(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je pousse encore Lysa à parler malgré la peur et le regard des autres.')
    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je reviens sur Lysa pour la faire préciser sa version sans la laisser souffler.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je confronte les registres à la parole de Lysa pour voir ce qui tient vraiment.')
    prep = state['gmPrepRuntime']
    regie_memory = state['gmRegieMemory']
    assert prep['extensionPass'] == 'v171'
    assert prep['memoryEconomyPass'] == 'v172'
    assert prep['amorceBudget']['maxPrimary'] == 1
    assert len(prep['amorceSelection']['reserveAmorces']) <= int(prep['amorceBudget']['maxReserve'])
    assert len(prep['dynamicAmorces']) <= int(prep['amorceBudget']['maxDynamic'])
    assert prep['pipeline']['forecast']['generationMode'] == 'memory_first_dynamic_second'
    assert prep['pipeline']['seed']['selectionBudget']['budgetBand']
    assert prep['preparationWindows']
    assert any(str(row.get('seedSource') or '') == 'dynamic_memory' for row in (prep['dynamicAmorces'] or []))
    assert regie_memory['amorceBudgetSummary']['budgetBand']
    assert regie_memory['dynamicAmorceLedger']
    assert regie_memory['prepWindowSummary']


def test_v172_gm_assist_and_regie_surface_budget_windows_and_memory_economy(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='rapid_d6')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je provoque le capitaine en public pour fissurer sa prise immédiatement.')
    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    assist_payload = assist.json()['assist']
    assert assist_payload['gmPrepRuntime']['amorceBudget']['budgetBand']
    assert assist_payload['gmPrepRuntime']['pipeline']['forecast']['generationMode'] == 'memory_first_dynamic_second'
    assert assist_payload['gmPrepRuntime']['preparationWindows']
    assert assist_payload['gmSystemPromptKit']['memoryEconomyRules']
    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['npcRegieDigest']['seedBudget']
    assert payload['npcRegieDigest']['prepWindows']
    assert payload['rulesPrepWindowCue']


def test_rules_cue_cards_include_v172_prep_window(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': 'tactical continuation',
        'investigator_d100': 'evidential lane',
        'gothic_hunger_d10': 'dangerous pressure',
        'rapid_d6': 'next handle lean',
    }
    for idx, (ruleset_id, needle) in enumerate(cases.items(), start=1):
        bundle = _bootstrap(client, seed=410 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'prep_window']
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
