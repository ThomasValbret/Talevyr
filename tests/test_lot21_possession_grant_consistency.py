"""Lot21: narrated possession must not publish without validated state_changes.

Free tests only (simulated provider). Reuses Lot12 mutation contract fixtures.
No operator commit after the player action counts as success proof.
"""
from __future__ import annotations

import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest

# Isolated DB before fixture imports (Lot5 binds DB_PATH via setdefault).
_TMP = tempfile.mkdtemp(prefix='talevyr-lot21-possession-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo import engine
from branch_demo.session_authority import authority_snapshot
from branch_demo.state_changes import (
    apply_changes,
    requested_change,
    split_changes,
    _gm_prose_asserts_possession_grant,
)
from test_talevyr_lot5_integration import game  # noqa: F401 — fixture
from test_talevyr_lot7 import persist, target_scene
from test_talevyr_lot12 import mutation, small_state


# Exact provider text captured in provider_effects for command d475fb517744… (adventure land).
# This is a real capture from /tmp/talevyr-lot21-adventure-u211sul7/game.sqlite — not a reconstruction.
CAPTURED_LAND_GM = (
    "Les feuillets de la copie partielle sont rangés contre vous ; vous n’avez pas touché au registre. "
    "Mira le garde avec elle, prête à l’emporter, et l’accord de l’accompagner calmement jusqu’à la sortie reste en vigueur.\n\n"
    '<gm_ruling>{"mode":"accept","outcome":"final","progressDelta":0,"threatDelta":0,'
    '"reason":"Les notes déjà copiées sont rangées sans modifier le registre."}</gm_ruling>\n'
    '<state_changes>[]</state_changes>'
)
CAPTURED_LAND_ACTION = (
    "Je prends les notes de la copie partielle déjà réalisée au pupitre — feuillets Enceinte antiradiation "
    "et entrée liée à l’objet réapparu — et je les range contre moi, sans toucher au registre."
)


def test_captured_land_response_is_inconsistent_empty_grant():
    assert requested_change(CAPTURED_LAND_ACTION) == 'possession'
    public, rows = split_changes(CAPTURED_LAND_GM)
    assert rows == []
    assert _gm_prose_asserts_possession_grant(public)
    state = small_state()
    state['actors']['humans'][0]['inventory'] = []
    state['actors']['humans'][0]['equipment'] = {'bag': [], 'equipped': []}
    with pytest.raises(ValueError, match='acquisition sans ligne state_changes'):
        apply_changes(
            state, rows, actor_id='h', action_text=CAPTURED_LAND_ACTION,
            public_text=public, outcome='freeform',
        )
    assert state['actors']['humans'][0]['inventory'] == []


def test_real_refusal_empty_list_still_allowed():
    state = small_state()
    before = deepcopy(state)
    mutation(
        state, [],
        'Je prends le coffre fixé au sol.',
        'Le coffre est fixé : vous ne pouvez pas le porter.',
    )
    assert state == before


def test_empty_list_with_success_prose_rejected_even_for_je_prends():
    state = small_state()
    before = deepcopy(state)
    with pytest.raises(ValueError, match='acquisition sans ligne state_changes'):
        mutation(state, [], 'Je prends le Ruban bleu.', 'Vous prenez le Ruban bleu sur la table.')
    assert state == before


def test_held_container_does_not_excuse_missing_acquire_confirmation():
    """Inventory already holding a bag/tool must not satisfy a take of another object."""
    state = small_state()
    state['actors']['humans'][0]['inventory'] = ['sac']
    state['actors']['humans'][0]['equipment'] = {'bag': ['sac'], 'equipped': []}
    before = deepcopy(state)
    with pytest.raises(ValueError, match='acquisition sans ligne state_changes'):
        mutation(
            state, [],
            'Je prends les notes et je les range dans mon sac.',
            'Vous prenez les notes et les rangez dans votre sac.',
        )
    assert state == before


def test_same_object_already_held_allows_empty_reminder_or_stow():
    state = small_state()
    state['actors']['humans'][0]['inventory'] = ['notes de copie partielle']
    state['actors']['humans'][0]['equipment'] = {'bag': ['notes de copie partielle'], 'equipped': []}
    before = deepcopy(state)
    # Stow / remind without a new acquire row.
    mutation(
        state, [],
        'Je range les notes de copie partielle dans mon sac.',
        'Vous rangez les notes de copie partielle dans votre sac ; rien de plus ne change.',
    )
    assert state['actors']['humans'][0]['inventory'] == before['actors']['humans'][0]['inventory']
    # Grant-shaped prose is still fine when the same object is already held.
    mutation(
        state, [],
        'Je prends les notes de copie partielle.',
        'Vous prenez les notes de copie partielle ; elles étaient déjà à vous.',
    )
    assert state['actors']['humans'][0]['inventory'] == before['actors']['humans'][0]['inventory']


def test_partial_refusal_does_not_mask_affirmed_take_of_another_object():
    state = small_state()
    state['actors']['humans'][0]['inventory'] = []
    state['actors']['humans'][0]['equipment'] = {'bag': [], 'equipped': []}
    before = deepcopy(state)
    with pytest.raises(ValueError, match='acquisition sans ligne state_changes'):
        mutation(
            state, [],
            'Je prends les notes de copie partielle.',
            'Vous ne pouvez pas emporter le registre, mais vous prenez les notes de copie partielle.',
        )
    assert state == before


def test_valid_acquire_commits_once_via_gm_repair(game, monkeypatch):
    _, sid = game
    state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    state['provider'] = {'provider': 'test', 'model': 'test'}
    state['config']['gmMode'] = 'ai_gm'
    # Ensure repair retry is available (Lot12 contract).
    policy = state.get('generationCostPolicy') if isinstance(state.get('generationCostPolicy'), dict) else {}
    live = policy.setdefault('live', {})
    live['maxProviderAttemptsPerRole'] = 2
    state['generationCostPolicy'] = policy
    persist(sid, state)

    prose = 'Vous prenez le Ruban bleu sur la table. Il est maintenant rangé dans votre sac.'
    rows = [{'op': 'acquire', 'actorId': actor['id'], 'item': 'Ruban bleu', 'evidence': 'Vous prenez le Ruban bleu sur la table.'}]
    outputs = iter([
        # First: narrated take + empty confirmation (the adventure defect).
        prose + '\n<state_changes>[]</state_changes>',
        # Repair: same prose + valid acquire row.
        prose + '\n<state_changes>' + json.dumps(rows) + '</state_changes>',
    ])
    calls = []

    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider': 'test', 'model': 'test'}])

    def provider(*args, **kwargs):
        calls.append(kwargs)
        return {'text': next(outputs)}

    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', provider)
    resolution = engine.TurnResolution('freeform', None, 0, 0, 'freeform', '')
    text, source, _ = engine._produce_gm_response_with_ruling(
        state, actor=actor, actor_name=actor['name'],
        action_text='Je prends le Ruban bleu.', resolution=resolution,
    )
    assert len(calls) == 2
    assert 'acquisition sans ligne state_changes' in calls[1]['user_prompt']
    assert '<state_changes>' not in text
    assert source == 'director_stack:test'
    assert actor['inventory'].count('Ruban bleu') == 1
    assert actor['equipment']['bag'].count('Ruban bleu') == 1
    ledger = (state.get('canonicalConsequenceLedger') or {}).get('records') or {}
    possessions = [
        r for r in ledger.values()
        if isinstance(r, dict) and r.get('family') == 'possession'
        and (r.get('value') or {}).get('status') != 'inventory_snapshot'
        and (r.get('value') or {}).get('itemLabel') == 'Ruban bleu'
    ]
    assert len(possessions) == 1
    assert possessions[0]['value']['holderActorId'] == actor['id']


def test_unconfirmed_narration_is_not_published_as_acquired(game, monkeypatch):
    _, sid = game
    state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    state['provider'] = {'provider': 'test', 'model': 'test'}
    state['config']['gmMode'] = 'ai_gm'
    policy = state.get('generationCostPolicy') if isinstance(state.get('generationCostPolicy'), dict) else {}
    live = policy.setdefault('live', {})
    live['maxProviderAttemptsPerRole'] = 2
    state['generationCostPolicy'] = policy
    persist(sid, state)

    bad = (
        'Vous prenez le Ruban bleu sur la table.\n'
        '<state_changes>[]</state_changes>'
    )
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider': 'test', 'model': 'test'}])
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', lambda *a, **k: {'text': bad})
    resolution = engine.TurnResolution('freeform', None, 0, 0, 'freeform', '')
    text, source, _ = engine._produce_gm_response_with_ruling(
        state, actor=actor, actor_name=actor['name'],
        action_text='Je prends le Ruban bleu.', resolution=resolution,
    )
    assert 'Ruban bleu' not in actor.get('inventory', [])
    assert 'Vous prenez le Ruban bleu' not in text
    assert source != 'director_stack:test' or 'Ruban bleu' not in text
    # Fallback continuity / unconfirmed path — never a silent grant.
    ledger = (state.get('canonicalConsequenceLedger') or {}).get('records') or {}
    assert not any(r.get('family') == 'possession' for r in ledger.values() if isinstance(r, dict))


def test_player_action_acquire_without_operator(game, monkeypatch):
    client, sid, token, aid, _ = target_scene(game)
    state = engine._load_session_state(sid)
    actor = engine._get_actor_by_id(state, aid)
    state['provider'] = {'provider': 'test', 'model': 'test'}
    state['config']['gmMode'] = 'ai_gm'
    policy = state.get('generationCostPolicy') if isinstance(state.get('generationCostPolicy'), dict) else {}
    live = policy.setdefault('live', {})
    live['maxProviderAttemptsPerRole'] = 2
    state['generationCostPolicy'] = policy
    # Co-locate; no operator consequence writes after the action.
    for group in ('humans', 'npcs', 'aiPlayers'):
        for row in state['actors'].get(group) or []:
            row['currentLocation'] = state['scene']['location']
    persist(sid, state)

    prose = 'Vous prenez les notes de copie partielle. Elles sont rangées contre vous ; Mira garde le registre.'
    rows = [{
        'op': 'acquire', 'actorId': aid,
        'item': 'notes de copie partielle',
        'evidence': 'Vous prenez les notes de copie partielle.',
    }]
    payload = prose + '\n<state_changes>' + json.dumps(rows, ensure_ascii=False) + '</state_changes>'
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider': 'test', 'model': 'test'}])
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', lambda *a, **k: {'text': payload})

    command_id = 'lot21-possession-acquire-once'
    result = client.post(
        f'/api/play/sessions/{sid}/action',
        json={
            'actorId': aid,
            'text': 'Je prends les notes de copie partielle, sans toucher au registre.',
            'expressionClass': 'declared_intent',
        },
        headers={
            'X-Table-Capability': token,
            'X-Command-Id': command_id,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    )
    assert result.status_code == 200, result.text
    final = engine._load_session_state(sid)
    holder = engine._get_actor_by_id(final, aid)
    assert holder['inventory'].count('notes de copie partielle') == 1
    ledger = (final.get('canonicalConsequenceLedger') or {}).get('records') or {}
    possessions = [
        r for r in ledger.values()
        if isinstance(r, dict) and r.get('family') == 'possession'
        and (r.get('value') or {}).get('status') != 'inventory_snapshot'
        and (r.get('value') or {}).get('itemLabel') == 'notes de copie partielle'
    ]
    assert len(possessions) == 1
    assert possessions[0]['value']['holderActorId'] == aid
    # Register must not become the player's possession via this path.
    assert 'registre' not in ' '.join(holder.get('inventory') or []).casefold()

    # Idempotent replay: same commandId → no double acquire.
    rev_before = authority_snapshot(sid)['revision']
    replay = client.post(
        f'/api/play/sessions/{sid}/action',
        json={
            'actorId': aid,
            'text': 'Je prends les notes de copie partielle, sans toucher au registre.',
            'expressionClass': 'declared_intent',
        },
        headers={
            'X-Table-Capability': token,
            'X-Command-Id': command_id,
            'X-Expected-Revision': str(rev_before - 1),
        },
    )
    assert replay.status_code == 200
    assert replay.json()['authority']['duplicate'] is True
    after = engine._load_session_state(sid)
    holder2 = engine._get_actor_by_id(after, aid)
    assert holder2['inventory'].count('notes de copie partielle') == 1

    # Cold re-load from session authority (same DB the fixture uses): same holder.
    cold = engine._load_session_state(sid)
    cold_holder = engine._get_actor_by_id(cold, aid)
    assert cold_holder['inventory'].count('notes de copie partielle') == 1
    cold_ledger = (cold.get('canonicalConsequenceLedger') or {}).get('records') or {}
    cold_poss = [
        r for r in cold_ledger.values()
        if isinstance(r, dict) and r.get('family') == 'possession'
        and (r.get('value') or {}).get('status') != 'inventory_snapshot'
        and (r.get('value') or {}).get('itemLabel') == 'notes de copie partielle'
    ]
    assert len(cold_poss) == 1
    assert cold_poss[0]['value']['holderActorId'] == aid
    assert cold_poss[0]['visibility'] in {'actors', 'shared'}


def test_lot12_missing_confirmation_regression(game, monkeypatch):
    """Keep Lot12 retry-on-missing-block behaviour intact."""
    _, sid = game
    state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    state['provider'] = {'provider': 'test', 'model': 'test'}
    state['config']['gmMode'] = 'ai_gm'
    persist(sid, state)
    prose = 'Vous prenez le Ruban bleu sur la table. Il est maintenant rangé dans votre sac ; le passage reste libre pour vos compagnons.'
    rows = [{'op': 'acquire', 'actorId': actor['id'], 'item': 'Ruban bleu', 'evidence': 'Vous prenez le Ruban bleu sur la table.'}]
    outputs = iter([prose, prose + '\n<state_changes>' + json.dumps(rows) + '</state_changes>'])
    calls = []
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider': 'test', 'model': 'test'}])

    def provider(*args, **kwargs):
        calls.append(kwargs)
        return {'text': next(outputs)}

    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', provider)
    resolution = engine.TurnResolution('freeform', None, 0, 0, 'freeform', '')
    text, source, _ = engine._produce_gm_response_with_ruling(
        state, actor=actor, actor_name=actor['name'],
        action_text='Je prends le Ruban bleu.', resolution=resolution,
    )
    assert len(calls) == 2 and '<state_changes>' not in text and source == 'director_stack:test'
    assert 'Le MJ doit confirmer les changements' in calls[1]['user_prompt']
    assert actor['inventory'].count('Ruban bleu') == 1
