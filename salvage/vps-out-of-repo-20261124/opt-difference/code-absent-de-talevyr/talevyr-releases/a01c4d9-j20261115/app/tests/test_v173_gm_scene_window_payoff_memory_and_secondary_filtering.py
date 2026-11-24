from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v173') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 173, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v173 proof',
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


def _reframe(client: TestClient, session_id: str, *, location: str, objective: str, danger: str, reason: str) -> dict:
    response = client.post(f'/api/play/sessions/{session_id}/scene/reframe', json={
        'location': location,
        'objective': objective,
        'danger': danger,
        'reason': reason,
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


def test_v173_prompt_dossier_exposes_payoff_perception_scene_windows_and_overload_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']
    assert kit['payoffPerceptionRules']
    assert kit['secondarySeedOverloadRules']
    assert kit['sceneWindowContinuityRules']
    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'perceived' in hidden
    assert 'scene window' in hidden or 'fenêtre de scène' in hidden
    assert 'secondary' in hidden or 'surcharge' in hidden


def test_v173_scene_windows_and_perceived_payoffs_are_structured_and_memory_first(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je pousse Lysa à préciser ce qu’elle a vu malgré le poids du regard public.')
    _reframe(client, session_id, location='Archives noyées', objective='Comparer les récits et les registres.', danger='Les gardes ferment le lieu et la pression monte.', reason='follow inquiry lane')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je confronte Pell aux contradictions de Lysa et aux registres pour voir ce que la table a vraiment compris.')

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']
    assert prep['sceneWindowPass'] == 'v173'
    assert prep['amorceBudget']['secondaryFilterMode'] == 'aggressive'
    assert prep['secondaryAmorceFilter']['mode'] == 'aggressive'
    assert prep['pipeline']['seed']['secondaryFilter']['mode'] == 'aggressive'
    assert len(prep['sceneWindows']) >= 2
    assert prep['activeSceneWindow']['sceneNo'] == int(state['worldMemory']['currentSceneNo'])
    assert prep['pipeline']['tableOutput']['windowContract']['sceneWindowKey']
    assert regie['sceneWindowPass'] == 'v173'
    assert regie['sceneWindowSummary']
    assert regie['playerPerceivedPayoffMemory']
    assert isinstance(regie['playerPerceivedPayoffMemory'][0], dict)
    assert regie['playerPerceivedPayoffMemory'][0]['text']
    assert regie['amorceBudgetSummary']['secondaryFilterMode'] == 'aggressive'


def test_v173_gm_assist_and_regie_surface_scene_window_and_perceived_payoff_summaries(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='rapid_d6')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je force le capitaine à réagir à haute voix devant tout le monde pour marquer ce qui a déjà été perçu.')
    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    payload = assist.json()['assist']
    assert payload['gmPrepRuntime']['sceneWindows']
    assert payload['gmPrepRuntime']['pipeline']['tableOutput']['windowContract']['sceneWindowKey']
    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['sceneWindows']
    assert regie['npcRegieDigest']['perceivedPayoffs']
    assert regie['rulesSceneWindowCue']


def test_rules_cue_cards_include_v173_scene_window(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': 'scene window',
        'investigator_d100': 'scene window',
        'gothic_hunger_d10': 'scene window',
        'rapid_d6': 'scene window',
    }
    for idx, (ruleset_id, needle) in enumerate(cases.items(), start=1):
        bundle = _bootstrap(client, seed=560 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'scene_window']
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
