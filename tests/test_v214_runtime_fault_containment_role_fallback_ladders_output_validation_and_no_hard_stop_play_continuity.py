from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo import engine
from branch_demo.providers import ProviderCallError
from branch_demo.runtime_fault_containment import normalize_role_output, validate_role_output


@pytest.fixture()
def base_state() -> dict:
    roles = ['rules_arbiter', 'narrator', 'gm_presenter', 'npc_director', 'companion_director']
    role_rows = [{
        'role': role,
        'provider': 'ollama',
        'model': 'qwen:7b',
        'slotId': 'slot_primary',
    } for role in roles]
    return {
        'config': {'gmMode': 'ai_gm'},
        'provider': {'provider': 'ollama', 'model': 'qwen:7b', 'temperature': 0.2},
        'promptDossier': {
            'gmMasterPrompt': 'You are the GM.',
            'rulesPrompt': 'Return rules only.',
            'narratorPrompt': 'Return narration only.',
            'npcDirectorPrompt': 'Return one short NPC action.',
            'companionDirectorPrompt': 'Return one short companion action.',
            'gmSystemPromptKit': {'mustDo': [], 'mustNotDo': []},
        },
        'directorStack': {
            'facadeRole': 'gm_presenter',
            'controllerSummary': {},
            'roles': role_rows,
            'providerRouting': {
                'mode': 'manual_per_role',
                'providerPool': [
                    {'id': 'slot_primary', 'provider': 'ollama', 'model': 'qwen:7b', 'baseUrl': '', 'apiKeyEnv': ''},
                    {'id': 'slot_backup', 'provider': 'openai', 'model': 'gpt-4o-mini', 'baseUrl': '', 'apiKeyEnv': 'OPENAI_API_KEY'},
                ],
                'perRoleSlot': {role: 'slot_primary' for role in roles},
            },
        },
        'directorRuntime': {
            'allocationMode': 'auto_single_active',
            'allowAutoUnload': True,
            'warmRoles': ['gm_presenter'],
            'activeRole': '',
            'loadedRoles': [],
            'roleAssignments': {
                role: {
                    'provider': 'ollama',
                    'model': 'qwen:7b',
                    'slotId': 'slot_primary',
                    'baseUrl': '',
                    'apiKeyEnv': '',
                    'active': False,
                    'pinned': False,
                    'lastActivatedAt': '',
                }
                for role in roles
            },
            'switchLog': [],
        },
        'content': {'world': {'title': 'Sunfall'}, 'scenario': {'title': 'Vault Under Sapphire Way'}},
        'scene': {
            'location': 'Gatehouse',
            'objective': 'get inside',
            'danger': 'armed sentries',
            'progress': 1,
            'threat': 2,
            'clockTarget': 4,
            'status': 'active',
            'round': 1,
            'turnCursor': 1,
        },
        'history': [{'speaker': 'Seat Alpha', 'text': 'We approach the gate quietly.'}],
        'gmPrepRuntime': {},
        'gmRegieMemory': {},
        'actors': {'npcs': [], 'humans': [], 'ais': []},
    }


@pytest.fixture()
def resolution() -> engine.TurnResolution:
    return engine.TurnResolution(
        action_kind='search',
        roll={'formula': '1d20+2', 'band': 'mixed success', 'label': 'Search'},
        progress_delta=1,
        threat_delta=1,
        outcome='mixed success',
        guidance='Give progress, but attach strain.',
        details={},
    )


def test_helper_repairs_json_wrapped_gm_output() -> None:
    normalized = normalize_role_output('gm_presenter', '```json\n{"text":"A torch wavers in the gatehouse. Who takes the risk?"}\n```')
    assert normalized['text'] == 'A torch wavers in the gatehouse. Who takes the risk?'
    assert validate_role_output('gm_presenter', normalized['text'])['ok'] is True


def test_gm_presenter_recovers_on_alternate_slot_after_primary_failure(monkeypatch: pytest.MonkeyPatch, base_state: dict, resolution: engine.TurnResolution) -> None:
    def fake_collect_memory_context(*args, **kwargs):
        return {'summaryText': 'Gate routines and suspicious shadows.'}

    calls: list[tuple[str, str]] = []

    def fake_call_chat_provider(*, provider: str, model: str, system_prompt: str, user_prompt: str, **kwargs):
        calls.append((provider, model))
        if 'mechanical interpretation' in user_prompt:
            raise ProviderCallError('timeout')
        if 'public scene framing' in user_prompt or 'public-facing lines' in user_prompt:
            return {'text': '{"text":"Hidden prep: leaked"}', 'provider': provider, 'model': model}
        if provider == 'ollama':
            return {'text': '```json\n{"text":"World: leaked"}\n```', 'provider': provider, 'model': model}
        return {'text': 'The guards hesitate just long enough for a narrow opening. Who moves first through the gate?', 'provider': provider, 'model': model}

    monkeypatch.setattr(engine, '_collect_memory_context', fake_collect_memory_context)
    monkeypatch.setattr(engine, 'call_chat_provider', fake_call_chat_provider)

    text, source = engine._produce_gm_response(base_state, actor=None, actor_name='Seat Alpha', action_text='checks the gate', resolution=resolution)

    assert 'Who moves first through the gate?' in text
    assert source == 'director_stack:openai'
    assert ('openai', 'gpt-4o-mini') in calls
    fault = base_state['runtimeFaultContainment']
    assert fault['lastPlayableContinuityAnchor']['objective'] == 'get inside'
    assert any(event['role'] == 'gm_presenter' and event['status'] == 'ok' for event in fault['recentEvents'])



def test_gm_presenter_falls_back_to_minimum_continuity_when_all_slots_fail(monkeypatch: pytest.MonkeyPatch, base_state: dict, resolution: engine.TurnResolution) -> None:
    monkeypatch.setattr(engine, '_collect_memory_context', lambda *args, **kwargs: {'summaryText': ''})
    monkeypatch.setattr(engine, 'call_chat_provider', lambda **kwargs: (_ for _ in ()).throw(ProviderCallError('timeout')))

    text, source = engine._produce_gm_response(base_state, actor=None, actor_name='Seat Alpha', action_text='forces the lock', resolution=resolution)

    assert source == 'fault_containment_minimum_continuity'
    # Provider unavailability is a service notice, not a fresh fictional beat.
    assert 'contribution' in text
    assert 'get inside' not in text and 'armed sentries' not in text
    assert 'timeout' not in text and '?' not in text
    assert 'recorded' in text or 'enregistré' in text
    fault = base_state['runtimeFaultContainment']
    assert fault['lastPlayableTableOutput'] == text
    assert any(event['status'] == 'degraded_minimum_continuity' for event in fault['recentEvents'])


@pytest.mark.parametrize(
    ('actor_type', 'role_name_fragment'),
    [
        ('npc', 'studies the scene'),
        ('ai', 'studies the scene'),
    ],
)
def test_actor_role_fallback_rejects_unusable_output_and_keeps_play_moving(monkeypatch: pytest.MonkeyPatch, base_state: dict, actor_type: str, role_name_fragment: str) -> None:
    actor = {
        'id': 'actor_1',
        'type': actor_type,
        'name': 'Shade',
        'role': 'investigator',
        'policy': 'search',
        'biography': 'Always looking for the hidden seam.',
        'privateObjective': 'Find the weak point.',
        'secret': 'Knows a partial route.',
    }
    monkeypatch.setattr(engine, 'call_chat_provider', lambda **kwargs: {'text': '{"text":"What do you do next?"}', 'provider': kwargs['provider'], 'model': kwargs['model']})

    text = engine._auto_text_for_actor(base_state, actor)

    assert role_name_fragment in text
    fault = base_state['runtimeFaultContainment']
    assert any(event['status'] == 'degraded_deterministic_actor_line' for event in fault['recentEvents'])



def test_regie_bundle_surfaces_fault_containment_signal(monkeypatch: pytest.MonkeyPatch, base_state: dict, resolution: engine.TurnResolution) -> None:
    monkeypatch.setattr(engine, '_collect_memory_context', lambda *args, **kwargs: {'summaryText': ''})
    monkeypatch.setattr(engine, 'call_chat_provider', lambda **kwargs: (_ for _ in ()).throw(ProviderCallError('endpoint down')))
    engine._produce_gm_response(base_state, actor=None, actor_name='Seat Alpha', action_text='keeps the line', resolution=resolution)

    regie = engine._build_gm_regie_bundle(base_state)

    assert regie['runtimeFaultContainment']['lastPlayableContinuityAnchor']['actorName'] == 'Seat Alpha'
    assert regie['runtimeFaultContainment']['recentEvents']
