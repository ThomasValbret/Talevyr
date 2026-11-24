from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v174') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 174, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v174 proof',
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


def test_v174_prompt_dossier_exposes_multifront_damping_and_soft_calibration_rules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster())
    kit = bundle['state']['promptDossier']['gmSystemPromptKit']
    assert kit['multiFrontWindowRules']
    assert kit['payoffEchoDampingRules']
    assert kit['outputCalibrationRules']
    hidden = bundle['state']['promptDossier']['gmHiddenPrepSystemPrompt'].lower()
    assert 'multi-front' in hidden or 'multi front' in hidden or 'multi-fronts' in hidden
    assert 'payoff' in hidden and ('damp' in hidden or 'amort' in hidden)
    assert 'information status' in hidden or 'statut informationnel' in hidden


def test_v174_multifront_scene_window_helper_stays_memory_first(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    import branch_demo.engine as engine

    continuity = engine._build_gm_scene_window_continuity(
        scene_windows=[
            {'windowKey': 'w1', 'frontName': 'North Gate lockdown', 'sceneNo': 1},
            {'windowKey': 'w2', 'frontName': 'Archive silence', 'sceneNo': 2},
        ],
        fronts=[
            {'frontName': 'North Gate lockdown'},
            {'frontName': 'Archive silence'},
        ],
        active_front_name='North Gate lockdown',
    )
    assert continuity['mode'] == 'multi_front_soft'
    assert continuity['dominantFront'] == 'North Gate lockdown'
    assert 'Archive silence' in continuity['supportFronts']
    assert continuity['memoryUse'] == 'reuse_scene_windows_before_new_front_logic'


def test_v174_runtime_surfaces_damp_payoff_echo_and_keep_output_flexible(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je pousse Lysa à préciser encore ce que la table a déjà commencé à comprendre.')
    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je reviens sur la même piste pour voir si quelque chose change réellement ou si on répète un payoff.')
    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je provoque le capitaine en public pour faire bouger le front sans tout réexpliquer.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je compare Pell et Lysa pour savoir ce qui a changé et ce qui a déjà été perçu.')

    prep = state['gmPrepRuntime']
    regie = state['gmRegieMemory']
    assert prep['continuityCalibrationPass'] == 'v174'
    assert prep['sceneWindowContinuity']['dominantFront']
    assert prep['sceneWindowContinuity']['memoryUse'] == 'reuse_scene_windows_before_new_front_logic'
    assert prep['payoffEchoDamping']['mode'] == 'memory_guarded'
    assert prep['pipeline']['seed']['payoffEchoDamping']['mode'] == 'memory_guarded'
    assert prep['tableInfoStatus']['band'] in {'thin', 'partial', 'tracked', 'fogged'}
    assert prep['pipeline']['tableOutput']['outputCalibration']['softness'] == 'not_too_rigid'
    assert prep['pipeline']['tableOutput']['contract']['maxSentences'] >= 2
    assert regie['continuityCalibrationPass'] == 'v174'
    assert regie['sceneWindowContinuity']['dominantFront']
    assert regie['payoffEchoDampingSummary']
    assert regie['tableInfoStatus']['band'] in {'thin', 'partial', 'tracked', 'fogged'}


def test_v174_gm_regie_digest_and_rules_expose_soft_calibration(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='rapid_d6')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']
    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je force une clarification brève pour voir ce qui reste vraiment flou.')

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie').json()['regie']
    assert regie['npcRegieDigest']['sceneWindowContinuity']
    assert regie['npcRegieDigest']['infoCalibration']
    assert regie['rulesClarityPulseCue']

    cards = [
        row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or [])
        if isinstance(row, dict) and str(row.get('when') or '') == 'clarity_pulse'
    ]
    assert cards
    assert 'clarity' in str(cards[-1].get('cue') or '').lower() or 'dominant' in str(cards[-1].get('cue') or '').lower()
