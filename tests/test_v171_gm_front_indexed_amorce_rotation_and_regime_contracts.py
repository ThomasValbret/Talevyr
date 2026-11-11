from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v171') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 171, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v171 proof',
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
        {'id': 'npc_pressure_1', 'name': 'Capitaine Ors', 'role': 'pressure agent', 'actorCategory': 'npc_major_threat', 'actorAlignment': 'Iron Lanterns', 'locationAnchors': ['North Gate'], 'tags': ['front', 'faction'], 'voice': 'brief', 'temperament': 'wary', 'coalitionSeed': {'preferredPartnerIds': ['npc_guard_2'], 'coalitionStyle': 'institutional', 'coalitionBasis': 'shared chain of command', 'ruptureTriggers': ['public exposure']}, 'rumorProfileSeed': {'defaultScope': 'institutional', 'institutionName': 'Iron Lanterns', 'institutionalChannels': ['guard chain'], 'crossScopeContamination': 'porous'}, 'frontProfileSeed': {'factionName': 'Iron Lanterns', 'frontName': 'North Gate lockdown', 'pressureVector': 'checkpoint control'}},
        {'id': 'npc_guard_2', 'name': 'Sera Coil', 'role': 'pressure agent', 'actorCategory': 'npc_major_threat', 'actorAlignment': 'Iron Lanterns', 'locationAnchors': ['North Gate'], 'tags': ['front', 'faction'], 'voice': 'brief', 'temperament': 'wary', 'frontProfileSeed': {'factionName': 'Iron Lanterns', 'frontName': 'North Gate lockdown', 'pressureVector': 'checkpoint control'}},
        {'id': 'npc_witness_1', 'name': 'Lysa Fen', 'role': 'witness', 'actorCategory': 'npc_major_support', 'actorAlignment': 'Dock Ward', 'locationAnchors': ['Watchtower'], 'tags': ['clue_bearer'], 'voice': 'shaken', 'temperament': 'frayed', 'investigationSeed': {'clueVector': 'eyewitness testimony', 'disclosureMode': 'partial', 'falseLeadRisk': 'low'}, 'credibilitySeed': {'baseCredibility': 'high', 'reasons': ['direct access', 'scene proximity'], 'fearSensitivity': 'high', 'exposureSensitivity': 'high', 'pressureSensitivity': 'medium'}},
        {'id': 'npc_witness_2', 'name': 'Archiviste Pell', 'role': 'witness', 'actorCategory': 'npc_major_support', 'actorAlignment': 'Civic Archive', 'locationAnchors': ['Watchtower'], 'tags': ['clue_bearer'], 'voice': 'guarded', 'temperament': 'tense', 'investigationSeed': {'clueVector': 'recorded access logs', 'disclosureMode': 'priced', 'falseLeadRisk': 'low'}, 'credibilitySeed': {'baseCredibility': 'medium', 'reasons': ['institutional standing', 'records'], 'publicWeight': 'institutional standing', 'fearSensitivity': 'low', 'exposureSensitivity': 'low', 'pressureSensitivity': 'low'}},
    ]


def test_v171_prompt_dossier_exposes_scene_type_contracts_and_payoff_rotation(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    dossier = bundle['state']['promptDossier']
    kit = dossier['gmSystemPromptKit']
    assert kit['sceneTypeContracts']['inquiry']['directive']
    assert kit['sceneTypeContracts']['conflict']['questionShape']
    assert kit['sceneTypeContracts']['social_pressure']['forbid']
    assert kit['sceneTypeContracts']['survival']['mustPreserve']
    assert kit['payoffRotationPolicy']
    assert any('front' in str(item).lower() or 'scene' in str(item).lower() or 'scène' in str(item).lower() for item in (kit['hiddenPrepPhases'] or []))
    hidden = dossier['gmHiddenPrepSystemPrompt'].lower()
    assert 'front' in hidden and ('latent' in hidden or 'payoff' in hidden)
    assert 'inquiry' in hidden and 'conflict' in hidden


def test_v171_regie_builds_front_scene_index_and_payoff_rotation(tmp_path: Path) -> None:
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
    assert prep['frontScenePortfolioIndex']
    assert any(key.startswith('inquiry::') for key in prep['frontScenePortfolioIndex'])
    assert prep['payoffRotation']['primaryPayoffState'] in {'shown', 'latent'}
    assert prep['pipeline']['portfolio']['frontSceneIndex']
    assert prep['pipeline']['portfolio']['payoffRotation']['primaryPayoffState'] in {'shown', 'latent'}
    assert prep['currentSceneTypeContract']['directive']
    assert prep['pipeline']['tableOutput']['sceneTypeContract']['questionShape']
    assert prep['pipeline']['tableOutput']['contract']['questionShape']
    assert regie_memory['extensionPass'] == 'v171'
    assert regie_memory['frontScenePortfolioSummary']
    assert regie_memory['payoffRotationState']['latentNow'] or regie_memory['payoffRotationState']['shownNow']


def test_v171_gm_assist_and_regie_surface_question_lock_and_contract_digest(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='rapid_d6')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je provoque le capitaine en public pour fissurer sa prise immédiatement.')
    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    assist_payload = assist.json()['assist']
    assert assist_payload['gmPrepRuntime']['frontScenePortfolioIndex']
    assert assist_payload['gmPrepRuntime']['payoffRotation']['primaryPayoffState'] in {'shown', 'latent'}
    assert assist_payload['gmPrepRuntime']['currentSceneTypeContract']['directive']
    assert assist_payload['gmSystemPromptKit']['sceneTypeContracts']['conflict']
    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['npcRegieDigest']['portfolioIndex']
    assert payload['npcRegieDigest']['payoffRotation']
    assert payload['npcRegieDigest']['sceneContract']
    assert payload['rulesQuestionLockCue']


def test_rules_cue_cards_include_v171_question_lock(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {'d20_light': 'tactical grip', 'investigator_d100': 'procedural or evidential', 'gothic_hunger_d10': 'dangerous question', 'rapid_d6': 'one short question'}
    for idx, (ruleset_id, needle) in enumerate(cases.items(), start=1):
        bundle = _bootstrap(client, seed=310 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == 'question_lock']
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
