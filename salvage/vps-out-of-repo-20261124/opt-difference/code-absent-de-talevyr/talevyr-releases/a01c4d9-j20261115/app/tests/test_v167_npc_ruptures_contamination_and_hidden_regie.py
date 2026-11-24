from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path, *, suffix: str = 'v167') -> TestClient:
    db_path = tmp_path / f'jdr_demo_{suffix}.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, seed: int = 167, ruleset_id: str = 'd20_light', npc_roster: list[dict] | None = None) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v167 proof',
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
            'frontProfileSeed': {'factionName': 'Iron Lanterns', 'frontName': 'North Gate lockdown'},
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


def test_v167_coalition_rupture_and_rumor_contamination_surface_to_table_and_regie(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='d20_light')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    state = _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Devant tout le monde, j accuse publiquement le capitaine de mentir et je force sa garde à choisir un camp immédiatement.')
    rupture = state.get('lastNpcCoalitionRuptureFrame') or {}
    contamination = state.get('lastNpcRumorContaminationFrame') or {}
    assert rupture
    assert rupture['ruptureMode'] in {'public_exposure', 'stress_fracture', 'procedural_split'}
    assert contamination
    assert contamination['fromScope'] == 'institutional'
    assert contamination['toScope'] == 'local'
    assert any(str(row.get('source') or '') == 'npc_coalition_rupture' for row in state['history'] if isinstance(row, dict))
    assert any(str(row.get('source') or '') == 'npc_rumor_contamination' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcCoalitionRuptureText']
    assert exposition['npcRumorContaminationText']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['rulesNpcCoalitionRuptureCue']
    assert payload['rulesNpcRumorContaminationCue']
    assert payload['npcRegieDigest']['coalitionRupture']
    assert payload['npcRegieDigest']['rumorContamination']


def test_v167_dynamic_credibility_tracks_exposure_fear_and_pressure(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='investigator_d100')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Devant tout le monde, je demande à Lysa ce qu elle a vu et j insiste sur sa peur pour qu elle parle malgré la panique.')
    state = _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je demande calmement à l archiviste de me montrer les registres et de confirmer les heures d accès.')
    dynamic = state.get('lastNpcDynamicCredibilityFrame') or {}
    assert dynamic
    assert dynamic['topWitnessName'] in {'Lysa Fen', 'Archiviste Pell'}
    assert dynamic['pressureBand'] in {'steady', 'rising', 'high'}
    assert any(item in {'exposure', 'fear', 'scene_pressure', 'stability'} for item in (dynamic.get('drivers') or []))
    assert any(str(row.get('source') or '') == 'npc_dynamic_credibility' for row in state['history'] if isinstance(row, dict))

    sync = client.get(f'/api/play/sessions/{session_id}/sync')
    exposition = sync.json()['tableExposition']
    assert exposition['npcDynamicCredibilityText']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    assert payload['rulesNpcDynamicCredibilityCue']
    assert payload['npcRegieDigest']['dynamicCredibility']


def test_v167_prompt_dossier_and_regie_expose_hidden_gm_prep_runtime(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client, npc_roster=_npc_roster(), ruleset_id='d20_light')
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    dossier = bundle['state']['promptDossier']
    assert dossier['gmSystemPromptKit']['mustDo']
    assert dossier['gmSystemPromptKit']['mustNotDo']
    assert 'collect' in ' '.join(dossier['gmHiddenPrepSystemPrompt'].lower().split()) or 'collecte' in dossier['gmHiddenPrepSystemPrompt'].lower()

    _utterance(client, session_id, actor_id, 'npc_pressure_1', 'Je force publiquement le capitaine à répondre maintenant.')
    _utterance(client, session_id, actor_id, 'npc_witness_1', 'Je relance la témoin malgré la peur et je cherche ce qu elle n ose pas dire.')
    _utterance(client, session_id, actor_id, 'npc_witness_2', 'Je confronte les registres avec ce que l autre témoin vient d affirmer.')

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    payload = regie.json()['regie']
    prep = payload['gmPrepRuntime']
    assert prep['hiddenPhase'] == 'post_action_compact_prepare'
    assert prep['compactNow'] is True
    assert prep['priorityDetails']
    assert prep['seedFamilies']
    assert prep['promptAmorces']
    assert payload['gmSystemPromptKit']['neverSay']
    assert payload['gmHiddenPrepSystemPrompt']


def test_rules_cue_cards_include_v167_surfaces_and_turn_recap(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    cases = {
        'd20_light': ('npc_coalition_rupture', 'break ranks'),
        'investigator_d100': ('npc_rumor_contamination', 'procedure'),
        'gothic_hunger_d10': ('npc_dynamic_credibility', 'pressure'),
        'rapid_d6': ('turn_recap', 'what changed'),
    }
    for idx, (ruleset_id, expected) in enumerate(cases.items(), start=1):
        cue_type, needle = expected
        bundle = _bootstrap(client, seed=170 + idx, ruleset_id=ruleset_id, npc_roster=_npc_roster())
        cards = [row for row in (bundle['state']['promptDossier'].get('rulesCueCards') or []) if isinstance(row, dict) and str(row.get('when') or '') == cue_type]
        assert cards
        assert needle in str(cards[-1].get('cue') or '').lower()
