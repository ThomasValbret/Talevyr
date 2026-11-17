from __future__ import annotations

import os
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path(os.environ.get('TALEVYR_TEST_RUNTIME_DIR', str(ROOT / 'qa/runtime/v282'))) / 'consequences_cost.db'
TEST_DB.parent.mkdir(parents=True, exist_ok=True)
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from main import app
import branch_demo.engine as engine
from branch_demo.canonical_consequences import (
    SUPPORTED_CONSEQUENCE_FAMILIES,
    apply_canonical_consequence,
    consequence_summary,
    ensure_consequence_ledger,
    sync_actor_health_consequence,
    sync_actor_inventory_snapshot,
    sync_social_relationship,
)
from branch_demo.generation_cost import (
    ensure_generation_cost_runtime,
    generation_cost_policy,
    generation_cost_summary,
    normalize_generation_cost_policy,
    reserve_generation_call,
    update_generation_cost_policy,
)
from branch_demo.session_authority import issue_capability
from branch_demo.temporal_memory import actor_temporal_projection, seed_initial_timeline
from db.database import init_db


@pytest.fixture(autouse=True)
def clean_db() -> None:
    TEST_DB.unlink(missing_ok=True)
    init_db()
    yield


def _state() -> dict:
    state = {
        'sessionId': 'v282-unit',
        'turn': 0,
        'scene': {'id': 'scene_1', 'location': 'Archive', 'round': 1, 'status': 'active', 'progress': 0, 'threat': 0, 'clockTarget': 8},
        'actors': {
            'humans': [{'id': 'human_1', 'name': 'Alice', 'inventory': ['lantern'], 'equipment': {}, 'harm': 0, 'maxHarm': 4, 'conditions': []}],
            'aiPlayers': [
                {'id': 'ai_bram', 'name': 'Bram', 'inventory': ['shield'], 'equipment': {}, 'harm': 0, 'maxHarm': 4, 'conditions': []},
                {'id': 'ai_sable', 'name': 'Sable', 'inventory': ['lockpicks'], 'equipment': {}, 'harm': 0, 'maxHarm': 4, 'conditions': []},
            ],
            'npcs': [{'id': 'npc_guard', 'name': 'Guard', 'inventory': [], 'equipment': {}, 'harm': 0, 'maxHarm': 3, 'conditions': []}],
        },
        'config': {'generationCostPolicy': {'profile': 'balanced'}},
    }
    seed_initial_timeline(state)
    ensure_consequence_ledger(state)
    ensure_generation_cost_runtime(state)
    return state


def test_v282_supports_all_seven_canonical_consequence_families() -> None:
    state = _state()
    payloads = {
        'commitment': {'promisorActorId': 'ai_bram', 'beneficiaryActorIds': ['human_1'], 'text': 'Ramener Alice vivante.', 'status': 'active'},
        'possession': {'itemLabel': 'Clé noire', 'ownerActorId': 'ai_sable', 'holderActorId': 'ai_sable', 'quantity': 1},
        'injury': {'actorId': 'human_1', 'label': 'Entaille au bras', 'severity': 2, 'status': 'active'},
        'clue': {'label': 'Sceau inversé', 'discoveredByActorIds': ['ai_sable'], 'status': 'discovered'},
        'relationship': {'actorIds': ['ai_bram', 'ai_sable'], 'stance': 'tense', 'trust': -1, 'conflict': 'priorités incompatibles'},
        'npc_status': {'npcId': 'npc_guard', 'lifeStatus': 'alive', 'presence': 'present', 'attitude': 'hostile'},
        'location_state': {'locationId': 'archive', 'accessible': False, 'condition': 'sealed', 'transformations': ['porte effondrée']},
    }
    for family in SUPPORTED_CONSEQUENCE_FAMILIES:
        row = apply_canonical_consequence(state, family=family, consequence_id=f'case-{family}', data=payloads[family])
        assert row['event'] is not None
        assert row['record']['family'] == family
        assert row['record']['key'] in state['canonicalFacts']['facts']
    summary = consequence_summary(state)
    assert set(summary['counts']) == set(SUPPORTED_CONSEQUENCE_FAMILIES)
    assert all(summary['counts'][family] == 1 for family in SUPPORTED_CONSEQUENCE_FAMILIES)


def test_v282_commitment_and_location_updates_are_versioned_not_overwritten_without_history() -> None:
    state = _state()
    first = apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-return-alice',
        actor_id='ai_bram',
        data={'promisorActorId': 'ai_bram', 'beneficiaryActorIds': ['human_1'], 'text': 'Ramener Alice vivante.', 'status': 'active'},
    )
    second = apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-return-alice',
        actor_id='ai_bram',
        data={'status': 'fulfilled'},
        summary='Bram a tenu sa promesse.',
    )
    assert second['record']['value']['status'] == 'fulfilled'
    versions = [row for row in state['canonicalFacts']['versions'] if row.get('key') == 'consequence.commitment.bram-return-alice']
    assert versions
    assert versions[-1]['validFromEventId'] == first['event']['id']
    assert versions[-1]['validToEventId'] == second['event']['id']

    apply_canonical_consequence(state, family='location_state', consequence_id='archive', data={'locationId': 'archive', 'accessible': True, 'condition': 'stable'})
    apply_canonical_consequence(state, family='location_state', consequence_id='archive', data={'accessible': False, 'condition': 'collapsed', 'transformations': ['plafond effondré']})
    current = state['canonicalFacts']['facts']['consequence.location_state.archive']['value']
    assert current['accessible'] is False
    assert current['condition'] == 'collapsed'


def test_v282_private_clue_and_inventory_are_visible_only_to_authorized_actor() -> None:
    state = _state()
    clue = apply_canonical_consequence(
        state,
        family='clue',
        consequence_id='service-passage',
        actor_id='ai_sable',
        visibility='actors',
        visible_actor_ids=['ai_sable'],
        data={'label': 'Passage de service', 'status': 'discovered', 'discoveredByActorIds': ['ai_sable']},
    )
    sync_actor_inventory_snapshot(state, state['actors']['aiPlayers'][1], source='v282-test')
    sable = consequence_summary(state, actor_id='ai_sable')
    bram = consequence_summary(state, actor_id='ai_bram')
    sable_keys = {row['key'] for row in sable['records']}
    bram_keys = {row['key'] for row in bram['records']}
    assert 'consequence.clue.service-passage' in sable_keys
    assert 'consequence.clue.service-passage' not in bram_keys
    assert 'consequence.possession.ai-sable-inventory' in sable_keys
    assert 'consequence.possession.ai-sable-inventory' not in bram_keys
    assert clue['event']['id'] in {row['id'] for row in actor_temporal_projection(state, 'ai_sable')['events']}
    assert clue['event']['id'] not in {row['id'] for row in actor_temporal_projection(state, 'ai_bram')['events']}


def test_v282_deterministic_health_inventory_and_social_hooks_need_no_model() -> None:
    state = _state()
    alice = state['actors']['humans'][0]
    alice['harm'] = 2
    alice['conditions'] = ['wounded']
    alice['inventory'] = ['lantern', 'black-key']
    health = sync_actor_health_consequence(state, alice, source='resolved_action')
    inventory = sync_actor_inventory_snapshot(state, alice, source='resolved_action')
    relation = sync_social_relationship(
        state,
        actor_id='human_1',
        target_actor_id='npc_guard',
        social_resolution={
            'outcome': 'success',
            'narrativeTranslation': {'responseShape': 'concession', 'counterPressure': 'none'},
        },
    )
    assert health['record']['value']['harm'] == 2
    assert 'wounded' in health['record']['value']['conditions']
    assert 'black-key' in inventory['record']['value']['items']
    assert relation is not None
    assert relation['record']['value']['trust'] == 1
    assert relation['record']['value']['stance'] == 'softened'


def test_v282_generation_profiles_have_real_distinct_call_and_token_limits() -> None:
    economy = normalize_generation_cost_policy({'profile': 'economy'})
    balanced = normalize_generation_cost_policy({'profile': 'balanced'})
    rich = normalize_generation_cost_policy({'profile': 'rich'})
    assert economy['preGame']['maxCalls'] == 0
    assert economy['live']['maxCallsPerTurn'] == 2
    assert economy['live']['maxProviderAttemptsPerRole'] == 1
    assert economy['canonicalization']['mode'] == 'deterministic_only'
    assert economy['canonicalization']['autoCommitGroundedShared'] is False
    assert balanced['preGame']['maxCalls'] == 3
    assert balanced['live']['maxCallsPerTurn'] == 6
    assert balanced['canonicalization']['maxProposalsPerGmCall'] == 1
    assert balanced['canonicalization']['autoCommitGroundedShared'] is True
    assert rich['preGame']['maxCalls'] > balanced['preGame']['maxCalls']
    assert rich['canonicalization']['maxProposalsPerGmCall'] == 3
    assert rich['live']['roleMaxTokens']['gm_presenter'] > balanced['live']['roleMaxTokens']['gm_presenter']
    assert balanced['truth']['actualBillingKnown'] is False
    assert balanced['truth']['promptTokensMeasured'] is False


def test_v282_switching_profile_mid_game_loads_clean_preset_and_keeps_usage() -> None:
    state = _state()
    reserve_generation_call(state, phase='live', role='gm_presenter', requested_tokens=300)
    before = generation_cost_summary(state)
    assert before['usage']['live']['calls'] == 1
    updated = update_generation_cost_policy(state, {'profile': 'economy'})
    assert updated['profile'] == 'economy'
    assert updated['live']['maxCallsPerTurn'] == 2
    assert updated['live']['roleMaxTokens']['gm_presenter'] == 420
    after = generation_cost_summary(state)
    assert after['usage']['live']['calls'] == 1
    # Existing usage is not reset merely by changing policy. v286 reserves a
    # second economy call for the table-facing GM narrative beat.
    second = reserve_generation_call(state, phase='live', role='gm_presenter', requested_tokens=100)
    assert second['allowed'] is True
    denied = reserve_generation_call(state, phase='live', role='gm_presenter', requested_tokens=100)
    assert denied['allowed'] is False
    assert denied['reason'] == 'live_turn_call_budget_exhausted'


def test_v282_custom_cost_policy_can_separate_startup_and_live_budget() -> None:
    state = _state()
    custom = update_generation_cost_policy(state, {
        'profile': 'custom',
        'preGame': {'providerTasks': ['opening_frame'], 'maxCalls': 1, 'maxRequestedTokens': 700, 'maxTokensPerCall': 700},
        'live': {'maxCallsPerTurn': 2, 'maxRequestedTokensPerTurn': 900, 'maxProviderAttemptsPerRole': 1, 'roleMaxTokens': {'gm_presenter': 600}},
    })
    assert custom['profile'] == 'custom'
    assert custom['preGame']['providerTasks'] == ['opening_frame']
    assert custom['preGame']['maxCalls'] == 1
    assert custom['live']['maxCallsPerTurn'] == 2
    assert custom['live']['roleMaxTokens']['gm_presenter'] == 600
    first = reserve_generation_call(state, phase='preGame', task_id='opening_frame', requested_tokens=650)
    second = reserve_generation_call(state, phase='preGame', task_id='scenario_plan', requested_tokens=100)
    assert first['allowed'] is True
    assert second['allowed'] is False
    assert second['reason'] == 'task_disabled_by_generation_cost_policy'


def test_v282_operator_can_change_live_cost_and_commit_consequence_authoritatively() -> None:
    created = engine.create_game_session({
        'campaignName': 'v282 authority',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'human_gm',
        'seed': 28208,
        'generationCostPolicy': {'profile': 'balanced'},
    })
    sid = created['sessionId']
    operator = issue_capability(sid, role='operator')
    human_id = created['state']['actors']['humans'][0]['id']
    player = issue_capability(sid, role='player', actor_id=human_id)
    client = TestClient(app)

    cost = client.get(f'/api/play/sessions/{sid}/generation-cost', headers={'X-Table-Capability': operator['token']})
    assert cost.status_code == 200, cost.text
    assert cost.json()['generationCost']['policy']['profile'] == 'balanced'

    changed = client.patch(
        f'/api/play/sessions/{sid}/generation-cost',
        json={'profile': 'economy'},
        headers={
            'X-Table-Capability': operator['token'],
            'X-Command-Id': 'v282-cost-change-0001',
            'X-Expected-Revision': '0',
        },
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()['generationCost']['policy']['profile'] == 'economy'
    revision = changed.json()['authority']['revision']

    committed = client.post(
        f'/api/play/sessions/{sid}/canonical-consequences',
        json={
            'family': 'commitment',
            'consequenceId': 'human-owes-guard',
            'summary': 'Alice promet de revenir avant minuit.',
            'actorId': human_id,
            'visibility': 'actors',
            'visibleActorIds': [human_id],
            'data': {'promisorActorId': human_id, 'text': 'Revenir avant minuit.', 'status': 'active'},
        },
        headers={
            'X-Table-Capability': operator['token'],
            'X-Command-Id': 'v282-consequence-0001',
            'X-Expected-Revision': str(revision),
        },
    )
    assert committed.status_code == 200, committed.text
    assert committed.json()['committed']['record']['family'] == 'commitment'

    player_view = client.get(
        f'/api/play/sessions/{sid}/canonical-consequences',
        params={'actorId': human_id},
        headers={'X-Table-Capability': player['token']},
    )
    assert player_view.status_code == 200, player_view.text
    assert any(row['consequenceId'] == 'human-owes-guard' for row in player_view.json()['canonicalConsequences']['records'])

    other_actor = created['state']['actors']['aiPlayers'][0]['id']
    forbidden = client.get(
        f'/api/play/sessions/{sid}/canonical-consequences',
        params={'actorId': other_actor},
        headers={'X-Table-Capability': player['token']},
    )
    assert forbidden.status_code == 403


def test_v282_cost_controls_are_visible_at_launch_and_in_live_regie() -> None:
    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'id="generation-cost-profile"' in html
    assert 'id="regie-generation-cost-profile"' in html
    assert 'id="apply-generation-cost-profile"' in html
    assert 'generationCostPolicy' in js
    assert '/generation-cost' in js
    assert 'renderGenerationCostLive' in js


def test_v282_same_gm_call_can_queue_bounded_proposal_without_canonicalizing_it(monkeypatch: pytest.MonkeyPatch) -> None:
    created = engine.create_game_session({
        'campaignName': 'v282 same-call proposal',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'balanced'},
        'language': 'fr',
        'seed': 28209,
    })
    state = created['state']
    human = state['actors']['humans'][0]
    calls: list[str] = []

    def fake_provider(**kwargs):
        calls.append(str(kwargs.get('user_prompt') or ''))
        return {
            'text': (
                'Le garde accepte la parole donnée et vous laisse passer. '
                '<canonical_consequences>[{"family":"commitment","consequenceId":"return-before-midnight",'
                '"summary":"Alice promet de revenir avant minuit.","actorId":"' + human['id'] + '",'
                '"targetActorIds":[],"visibility":"shared","visibleActorIds":[],"data":{'
                '"promisorActorId":"' + human['id'] + '","text":"Revenir avant minuit.","status":"active"}}]'
                '</canonical_consequences>'
            ),
            'provider': 'qa',
            'model': 'qa-model',
        }

    monkeypatch.setattr(engine, 'call_chat_provider', fake_provider)
    resolution = engine.TurnResolution(action_kind='parley', roll=None, progress_delta=1, threat_delta=0, outcome='success', guidance='The guard yields.')
    text, _source = engine._produce_gm_response(state, actor=human, actor_name=human['name'], action_text='Je promets de revenir avant minuit.', resolution=resolution)
    assert '<canonical_consequences>' not in text
    assert 'Le garde accepte' not in text
    assert 'n’a pas été confirmé' in text
    proposals = ((state.get('canonicalConsequenceProposals') or {}).get('rows') or [])
    assert len(proposals) == 1
    assert proposals[0]['family'] == 'commitment'
    assert proposals[0]['truth'] == 'untrusted_model_proposal_not_canonical'
    assert 'consequence.commitment.return-before-midnight' not in state['canonicalFacts']['facts']
    assert len(calls) == 1
    assert 'grounded consequence proposal' in calls[0]


def test_v282_economy_does_not_request_gm_consequence_proposals() -> None:
    state = _state()
    policy = update_generation_cost_policy(state, {'profile': 'economy'})
    assert policy['canonicalization']['mode'] == 'deterministic_only'
    assert policy['canonicalization']['maxProposalsPerGmCall'] == 0
    balanced = normalize_generation_cost_policy({'profile': 'balanced'})
    rich = normalize_generation_cost_policy({'profile': 'rich'})
    assert balanced['canonicalization']['maxProposalsPerGmCall'] == 1
    assert rich['canonicalization']['maxProposalsPerGmCall'] == 3


def test_v282_grounded_shared_same_call_proposal_can_be_committed_by_kernel(monkeypatch: pytest.MonkeyPatch) -> None:
    created = engine.create_game_session({
        'campaignName': 'v282 grounded same-call',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'balanced'},
        'language': 'fr',
        'seed': 28210,
    })
    state = created['state']
    human = state['actors']['humans'][0]
    npc = state['actors']['npcs'][0]
    npc['currentLocation'] = state['scene']['location']
    calls: list[str] = []

    def fake_provider(**kwargs):
        calls.append(str(kwargs.get('user_prompt') or ''))
        return {
            'text': npc['name'] + ' accepte la promesse de retour avant minuit, sans engager les autres personnages. '
                + '<canonical_consequences>' + json.dumps([{
                    'family':'commitment','consequenceId':'return-before-midnight',
                    'summary':'Promesse personnelle de retour.', 'evidence':'Je promets de revenir avant minuit.',
                    'actorId':human['id'],'visibility':'shared',
                    'data':{'promisorActorId':human['id'],'beneficiaryActorIds':[npc['id']],
                        'text':'Revenir avant minuit.','status':'active','limits':['avant minuit'],
                        'acceptedByActorIds':[human['id'],npc['id']],
                        'acceptanceEvidenceByActorId':{human['id']:'Je promets de revenir avant minuit.',npc['id']:npc['name']+' accepte la promesse de retour avant minuit'}}
                }],ensure_ascii=False) + '</canonical_consequences>',
            'provider': 'qa',
            'model': 'qa-model',
        }

    monkeypatch.setattr(engine, 'call_chat_provider', fake_provider)
    resolution = engine.TurnResolution(action_kind='parley', roll=None, progress_delta=1, threat_delta=0, outcome='success', guidance='The guard yields.')
    text, _ = engine._produce_gm_response(
        state, actor=human, actor_name=human['name'],
        action_text='Je promets de revenir avant minuit.', resolution=resolution,
    )
    assert npc['name'] + ' accepte' in text
    assert '<canonical_consequences>' not in text
    fact = state['canonicalFacts']['facts']['consequence.commitment.return-before-midnight']
    assert fact['value']['status'] == 'active'
    rows = ((state.get('canonicalConsequenceProposals') or {}).get('rows') or [])
    assert len(rows) == 1
    assert rows[0]['status'] == 'committed'
    assert rows[0]['truth'] == 'grounded_shared_model_proposal_committed_by_kernel'
    assert rows[0]['reviewReason'] == 'exact_evidence_match'
    assert len(calls) == 1


def test_v282_private_or_ungrounded_same_call_proposal_stays_pending(monkeypatch: pytest.MonkeyPatch) -> None:
    created = engine.create_game_session({
        'campaignName': 'v282 pending same-call',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'rich'},
        'seed': 28211,
    })
    state = created['state']
    human = state['actors']['humans'][0]
    ai = state['actors']['aiPlayers'][0]

    def fake_provider(**_kwargs):
        return {
            'text': (
                'La galerie paraît silencieuse. '
                '<canonical_consequences>[{"family":"clue","consequenceId":"secret-door",'
                '"evidence":"une phrase absente du récit","visibility":"actors","visibleActorIds":["' + ai['id'] + '"],'
                '"data":{"label":"Porte secrète","status":"discovered","discoveredByActorIds":["' + ai['id'] + '"]}}]'
                '</canonical_consequences>'
            ),
            'provider': 'qa', 'model': 'qa-model',
        }

    monkeypatch.setattr(engine, 'call_chat_provider', fake_provider)
    resolution = engine.TurnResolution(action_kind='search', roll=None, progress_delta=0, threat_delta=0, outcome='mixed success', guidance='Something remains uncertain.')
    engine._produce_gm_response(state, actor=human, actor_name=human['name'], action_text='Je regarde autour de moi.', resolution=resolution)
    assert 'consequence.clue.secret-door' not in state['canonicalFacts']['facts']
    row = ((state.get('canonicalConsequenceProposals') or {}).get('rows') or [])[0]
    assert row['status'] == 'pending'
    assert row['reviewReason'] == 'private_or_scoped_requires_explicit_commit'


def test_v282_attempted_physical_action_text_cannot_ground_world_change_by_itself(monkeypatch: pytest.MonkeyPatch) -> None:
    created = engine.create_game_session({
        'campaignName': 'v282 failed physical grounding',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'balanced'},
        'seed': 28212,
    })
    state = created['state']
    human = state['actors']['humans'][0]

    def fake_provider(**_kwargs):
        return {
            'text': (
                'La porte résiste et reste fermée. '
                '<canonical_consequences>[{"family":"location_state","consequenceId":"north-door",'
                '"evidence":"Je détruis la porte nord.","visibility":"shared","data":{'
                '"locationId":"north-door","accessible":true,"condition":"destroyed"}}]'
                '</canonical_consequences>'
            ),
            'provider': 'qa', 'model': 'qa-model',
        }

    monkeypatch.setattr(engine, 'call_chat_provider', fake_provider)
    resolution = engine.TurnResolution(action_kind='force', roll=None, progress_delta=0, threat_delta=1, outcome='failure', guidance='The door holds.')
    engine._produce_gm_response(
        state, actor=human, actor_name=human['name'],
        action_text='Je détruis la porte nord.', resolution=resolution,
    )
    assert 'consequence.location_state.north-door' not in state['canonicalFacts']['facts']
    row = ((state.get('canonicalConsequenceProposals') or {}).get('rows') or [])[0]
    assert row['status'] == 'rejected'
    assert row['reviewReason'] == 'missing_exact_grounding_evidence'
