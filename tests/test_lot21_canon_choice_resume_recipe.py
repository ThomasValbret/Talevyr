"""Lot21 free recipe: canon → player choice → consequences → process resume → GM context.

Uses an isolated disposable DB (lot5 game fixture). Simulated LLM only; no paid provider.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest

from test_talevyr_lot5_integration import game, join, post
from test_talevyr_lot7 import persist, command
from branch_demo import engine, providers, canonical_consequences as cc
from branch_demo.session_authority import issue_capability, authority_snapshot
from branch_demo.generation_cost import normalize_generation_cost_policy

COMMITMENT_ID = 'limited-help'
PRIVATE_A_ID = 'aster-paraph'
PRIVATE_B_ID = 'parcel-lease'
SHARED_ID = 'archive-door'
OFFER_TEXT = "J'accepte : je peux aider aujourd'hui, sans prendre en charge un entretien régulier."
RECEIPT_DIR = Path(__file__).resolve().parents[1] / 'docs' / 'qa'
RUNTIME_DIR = Path(__file__).resolve().parents[1] / 'qa' / 'runtime' / 'lot21_recipe'


def open_both(game):
    c, sid = game
    seat_a, token_a, d_a = join(game, 'Alice')
    seat_b, token_b, d_b = join(game, 'Bob')
    for s, t in ((seat_a, token_a), (seat_b, token_b)):
        assert post(c, sid, 'ready', {'seatId': s, 'ready': True}, t).status_code == 200
    authorized = c.post(f'/api/play/sessions/{sid}/authorize-manager', json={'managerCode': 'manager-5'})
    assert authorized.status_code == 200, authorized.text
    manager_headers = {'X-Table-Capability': authorized.json()['operatorCapability']['token']}
    response = c.post(
        f'/api/play/sessions/{sid}/lobby/advance',
        json={'managerCode': '[redacted]', 'phase': 'in_play'},
        headers=manager_headers,
    )
    assert response.status_code == 200, response.text
    return {
        'client': c,
        'sid': sid,
        'alice': {'token': token_a, 'actorId': d_a['joinedActorId'], 'seatId': seat_a},
        'bob': {'token': token_b, 'actorId': d_b['joinedActorId'], 'seatId': seat_b},
    }


def configure_ai_gm(sid, actor_id):
    state = engine._load_session_state(sid)
    state['config'].update(gmMode='ai_gm', language='fr')
    state['provider'] = {'provider': 'openai', 'model': 'gpt-6-luna-sim'}
    policy = normalize_generation_cost_policy(state.get('config', {}).get('generationCostPolicy'))
    policy['canonicalization'] = {
        'mode': 'same_call_bounded',
        'maxProposalsPerGmCall': 1,
        'autoCommitGroundedShared': True,
    }
    state['config']['generationCostPolicy'] = policy
    state['generationCostPolicy'] = policy
    state['scene'].update(status='active', threat=0, progress=0, flowMode='free')
    state['runtimeTurnState']['reactionWindow'] = {'open': False}
    loc = state['scene']['location']
    for human in state['actors']['humans']:
        human['currentLocation'] = loc
    for npc in state['actors']['npcs']:
        npc['currentLocation'] = loc
    engine._get_actor_by_id(state, actor_id)['currentLocation'] = loc
    persist(sid, state)
    return state


def op_commit(client, sid, op_token, payload, command_id):
    r = client.post(
        f'/api/play/sessions/{sid}/canonical-consequences',
        json=payload,
        headers={
            'X-Table-Capability': op_token,
            'X-Command-Id': command_id,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    )
    assert r.status_code == 200, r.text
    return r.json()


def player_cc(client, sid, token, actor_id):
    return client.get(
        f'/api/play/sessions/{sid}/canonical-consequences',
        params={'actorId': actor_id},
        headers={'X-Table-Capability': token},
    )


def ids_in_bundle(body):
    records = _bundle_records(body)
    out = set()
    for row in records:
        if isinstance(row, dict):
            out.add(str(row.get('consequenceId') or ''))
            key = str(row.get('key') or '')
            if key.startswith('consequence.'):
                out.add(key.split('.', 2)[-1])
    return out


def seed_scene(client, sid, alice_id, bob_id, npc):
    op = issue_capability(sid, role='operator')['token']
    loc = engine._load_session_state(sid)['scene']['location']
    op_commit(client, sid, op, {
        'family': 'location_state',
        'consequenceId': PRIVATE_A_ID,
        'summary': "Alice seule sait que le paraphe d'Aster est faux.",
        'visibility': 'actors',
        'visibleActorIds': [alice_id],
        'data': {
            'locationId': loc,
            'label': "Paraphe d'Aster (faux)",
            'condition': 'forged_seal_known',
            'accessible': True,
            'transformations': ["Le paraphe d'Aster est faux"],
        },
    }, 'lot21-seed-private-a')
    op_commit(client, sid, op, {
        'family': 'location_state',
        'consequenceId': PRIVATE_B_ID,
        'summary': 'Bob seul sait que la parcelle est déjà louée.',
        'visibility': 'actors',
        'visibleActorIds': [bob_id],
        'data': {
            'locationId': loc,
            'label': 'Parcelle déjà louée',
            'condition': 'already_leased',
            'accessible': True,
            'transformations': ['La parcelle est déjà louée'],
        },
    }, 'lot21-seed-private-b')
    op_commit(client, sid, op, {
        'family': 'location_state',
        'consequenceId': SHARED_ID,
        'summary': "La porte des archives est entrouverte — fait partagé.",
        'visibility': 'shared',
        'data': {
            'locationId': loc,
            'label': 'Porte des archives',
            'condition': 'ajar',
            'accessible': True,
            'transformations': ['Porte entrouverte'],
        },
    }, 'lot21-seed-shared')
    op_commit(client, sid, op, {
        'family': 'commitment',
        'consequenceId': COMMITMENT_ID,
        'summary': 'Engagement proposé (offered), pas encore accepté.',
        'visibility': 'shared',
        'actorId': alice_id,
        'data': {
            'promisorActorId': alice_id,
            'beneficiaryActorIds': [npc['id']],
            'text': 'Aide ponctuelle',
            'status': 'offered',
            'limits': ["aujourd'hui", 'sans entretien régulier'],
        },
    }, 'lot21-seed-commitment-offered')
    return op


def acceptance_response(npc_name, alice_id, npc_id):
    public = (
        f"{npc_name} accepte cette aide limitée à aujourd'hui, sans entretien régulier."
    )
    row = {
        'family': 'commitment',
        'consequenceId': COMMITMENT_ID,
        'evidence': public,
        'data': {
            'promisorActorId': alice_id,
            'beneficiaryActorIds': [npc_id],
            'text': 'Aide ponctuelle',
            'status': 'active',
            'limits': ["aujourd'hui", 'sans entretien régulier'],
            'acceptedByActorIds': [alice_id, npc_id],
            'acceptanceEvidenceByActorId': {
                alice_id: OFFER_TEXT,
                npc_id: public,
            },
        },
    }
    return public + '<canonical_consequences>' + json.dumps([row], ensure_ascii=False) + '</canonical_consequences>'


def _bundle_records(body: dict) -> list:
    for key in ('canonicalConsequences', 'consequenceSummary', 'summary'):
        block = body.get(key)
        if isinstance(block, dict) and isinstance(block.get('records'), list):
            return block['records']
    if isinstance(body.get('records'), list):
        return body['records']
    return []


def _commitment_status(body: dict) -> str | None:
    for row in _bundle_records(body):
        if str(row.get('consequenceId') or '') == COMMITMENT_ID or str(row.get('key') or '').endswith(COMMITMENT_ID):
            value = row.get('value') if isinstance(row.get('value'), dict) else {}
            return str(value.get('status') or '')
    return None


def _write_receipt(payload: dict) -> Path:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    RECEIPT_DIR.mkdir(parents=True, exist_ok=True)
    raw = RUNTIME_DIR / 'lot21_canon_choice_resume_last.json'
    raw.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    return raw


def test_lot21_canon_choice_consequences_resume_and_gm_context(game, monkeypatch):
    """End-to-end free recipe on disposable QA instance."""
    table = open_both(game)
    c, sid = table['client'], table['sid']
    alice, bob = table['alice'], table['bob']
    state = configure_ai_gm(sid, alice['actorId'])
    npc = state['actors']['npcs'][0]
    npc_name = str(npc.get('name') or 'PNJ')

    # --- Expected visibility contract (defined before execution) ---
    # A sees: private A, shared door, offered→active commitment
    # B sees: private B, shared door, shared commitment (not private A)
    # Private A never in B projection; private B never in A projection
    # Accepting must yield status=active, never fulfilled

    seed_scene(c, sid, alice['actorId'], bob['actorId'], npc)

    before_a = player_cc(c, sid, alice['token'], alice['actorId'])
    before_b = player_cc(c, sid, bob['token'], bob['actorId'])
    assert before_a.status_code == 200, before_a.text
    assert before_b.status_code == 200, before_b.text
    ids_a0, ids_b0 = ids_in_bundle(before_a.json()), ids_in_bundle(before_b.json())
    assert PRIVATE_A_ID in ids_a0 and PRIVATE_B_ID not in ids_a0
    assert PRIVATE_B_ID in ids_b0 and PRIVATE_A_ID not in ids_b0
    assert SHARED_ID in ids_a0 and SHARED_ID in ids_b0
    assert _commitment_status(before_a.json()) == 'offered'
    assert _commitment_status(before_b.json()) == 'offered'

    cross = player_cc(c, sid, alice['token'], bob['actorId'])
    assert cross.status_code in (401, 403), cross.text

    prompts: list[str] = []
    response_text = acceptance_response(npc_name, alice['actorId'], npc['id'])

    def supplier(**kw):
        prompts.append(str(kw.get('user_prompt') or ''))
        return {'text': response_text, 'provider': kw.get('provider'), 'model': kw.get('model')}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine,
        'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )

    action = command(
        c,
        sid,
        alice['token'],
        'action',
        {
            'actorId': alice['actorId'],
            'text': OFFER_TEXT,
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': npc['id'],
        },
    )
    assert action.status_code == 200, action.text
    action_body = action.json()
    command_id = str((action_body.get('authority') or {}).get('commandId') or '')
    assert command_id

    after = engine._load_session_state(sid)
    fact = after['canonicalConsequenceLedger']['records'][f'consequence.commitment.{COMMITMENT_ID}']['value']
    assert fact['status'] == 'active', fact
    assert fact['status'] != 'fulfilled'
    assert fact.get('limits') == ["aujourd'hui", 'sans entretien régulier']
    # Count ledger transitions: offered seed + active accept
    event_ids_before_restart = [
        e['id'] for e in (after.get('canonicalTimeline') or {}).get('events') or []
        if isinstance(e, dict) and e.get('kind') == 'consequence_commitment'
    ]
    assert len(event_ids_before_restart) >= 2

    after_a = player_cc(c, sid, alice['token'], alice['actorId'])
    after_b = player_cc(c, sid, bob['token'], bob['actorId'])
    assert after_a.status_code == 200 and after_b.status_code == 200
    ids_a1, ids_b1 = ids_in_bundle(after_a.json()), ids_in_bundle(after_b.json())
    assert PRIVATE_A_ID in ids_a1 and PRIVATE_B_ID not in ids_a1
    assert PRIVATE_B_ID in ids_b1 and PRIVATE_A_ID not in ids_b1
    assert SHARED_ID in ids_a1 and SHARED_ID in ids_b1
    assert _commitment_status(after_a.json()) == 'active'
    assert _commitment_status(after_b.json()) == 'active'
    # Non-empty filtered sets prove filtering is not "empty list for everyone"
    assert ids_a1 and ids_b1 and ids_a1 != ids_b1

    # Idempotent replay of the same player command — no second provider call / no double active event
    prompt_count = len(prompts)
    events_before_replay = len(event_ids_before_restart)
    replay = c.post(
        f'/api/play/sessions/{sid}/action',
        json={
            'actorId': alice['actorId'],
            'text': OFFER_TEXT,
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': npc['id'],
        },
        headers={
            'X-Table-Capability': alice['token'],
            'X-Command-Id': command_id,
            'X-Expected-Revision': str(action_body['authority']['revision'] - 1),
        },
    )
    assert replay.status_code == 200, replay.text
    assert replay.json()['authority']['duplicate'] is True
    assert len(prompts) == prompt_count
    after_replay = engine._load_session_state(sid)
    event_ids_after_replay = [
        e['id'] for e in (after_replay.get('canonicalTimeline') or {}).get('events') or []
        if isinstance(e, dict) and e.get('kind') == 'consequence_commitment'
    ]
    assert len(event_ids_after_replay) == events_before_replay
    assert after_replay['canonicalConsequenceLedger']['records'][f'consequence.commitment.{COMMITMENT_ID}']['value']['status'] == 'active'

    # --- Real process boundary: stop in-process view, spawn fresh interpreter on same DB ---
    db_path = os.environ['DB_PATH']
    resume_script = r'''
import json, os, sys
os.environ["DB_PATH"] = sys.argv[1]
os.environ.setdefault("TALEVYR_INFERENCE_PAUSED", "1")
os.environ.setdefault("TALEVYR_SERVER_PROFILE", "rpg")
sid = sys.argv[2]
alice_id = sys.argv[3]
bob_id = sys.argv[4]
from branch_demo import engine
from branch_demo.role_context import build_role_context, format_role_context_for_prompt
state = engine._load_session_state(sid)
assert state is not None
key = "consequence.commitment.limited-help"
fact = state["canonicalConsequenceLedger"]["records"][key]["value"]
assert fact["status"] == "active", fact
events = [e for e in state.get("canonicalTimeline", {}).get("events", []) if e.get("kind") == "consequence_commitment"]
# Actor-scoped summaries after cold load
sa = __import__("branch_demo.canonical_consequences", fromlist=["cc"]).consequence_summary(state, actor_id=alice_id)
sb = __import__("branch_demo.canonical_consequences", fromlist=["cc"]).consequence_summary(state, actor_id=bob_id)
ids_a = {r.get("consequenceId") for r in sa["records"]}
ids_b = {r.get("consequenceId") for r in sb["records"]}
assert "aster-paraph" in ids_a and "parcel-lease" not in ids_a
assert "parcel-lease" in ids_b and "aster-paraph" not in ids_b
assert "archive-door" in ids_a and "archive-door" in ids_b
assert "limited-help" in ids_a and "limited-help" in ids_b
actor = engine._get_actor_by_id(state, alice_id)
frame = engine._durable_world_prompt_frame(state, alice_id, "Je rappelle mon engagement accepté.")
user_prompt = engine._llm_user_prompt(
    state,
    actor=actor,
    actor_name=str(actor.get("name") or "Alice"),
    action_text="Je rappelle mon engagement accepté à la table.",
    resolution=engine.TurnResolution("freeform", None, 0, 0, "freeform", "Pas de jet."),
)
gm_ctx = build_role_context(state, role="gm_presenter", actor=actor, query="engagement accepté")
gm_fmt = format_role_context_for_prompt(gm_ctx)
payload = {
    "status": fact["status"],
    "limits": fact.get("limits"),
    "commitmentEventCount": len(events),
    "durableFrame": frame,
    "userPromptHasActive": "active" in user_prompt and "limited-help" in (frame + user_prompt),
    "userPromptHasOfferedOnly": ("offered" in user_prompt and "active" not in frame),
    "gmContextSnippet": gm_fmt[:4000],
    "userPromptSnippet": user_prompt[:6000],
    "idsA": sorted(ids_a),
    "idsB": sorted(ids_b),
}
print(json.dumps(payload, ensure_ascii=False))
'''
    proc = subprocess.run(
        [sys.executable, '-c', resume_script, db_path, sid, alice['actorId'], bob['actorId']],
        cwd=str(Path(__file__).resolve().parents[1]),
        capture_output=True,
        text=True,
        env={**os.environ, 'DB_PATH': db_path, 'TALEVYR_INFERENCE_PAUSED': '1'},
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    resume = json.loads(proc.stdout.strip().splitlines()[-1])
    assert resume['status'] == 'active'
    assert resume['commitmentEventCount'] == len(event_ids_after_replay)
    assert resume['userPromptHasActive'] is True
    assert 'limited-help' in resume['durableFrame'] or 'Aide ponctuelle' in resume['durableFrame']
    assert 'active' in resume['durableFrame']
    # Assembled GM/context must carry canonical status (persisted + present in context)
    combined = resume['durableFrame'] + resume['userPromptSnippet'] + resume['gmContextSnippet']
    assert 'active' in combined
    assert COMMITMENT_ID in combined or 'Aide ponctuelle' in combined
    assert "aujourd'hui" in combined or 'sans entretien' in combined

    transcript = [
        {'who': 'operator', 'did': 'seed private A/B, shared door, commitment offered'},
        {'who': 'Alice', 'did': OFFER_TEXT, 'got': 'commitment limited-help → active'},
        {'who': 'Bob', 'did': 'read canonical-consequences', 'got': 'shared + private B; no private A'},
        {'who': 'process', 'did': 'cold subprocess reload same DB_PATH', 'got': 'active preserved, no extra commitment events'},
    ]

    receipt = {
        'recipe': 'lot21_canon_choice_resume',
        'testedSha': '5fa62066bce2c0c580972322f5c66dbe31604e4f',
        'servedBetaShaUnchanged': '778d6d431f412b1c7b293e63694c1c644a022864',
        'dbPath': db_path,
        'sessionId': sid,
        'simulation': {
            'provider': 'monkeypatched call_chat_provider',
            'modelLabel': 'gpt-6-luna-sim',
            'paidExternalCalls': 0,
            'proofLimit': 'Persisted + present in assembled GM context; not proof of live model use',
        },
        'initial': {
            'privateA': PRIVATE_A_ID,
            'privateB': PRIVATE_B_ID,
            'shared': SHARED_ID,
            'commitment': {'id': COMMITMENT_ID, 'status': 'offered'},
        },
        'playerAction': {
            'actorId': alice['actorId'],
            'text': OFFER_TEXT,
            'commandId': command_id,
            'path': f'POST /api/play/sessions/{sid}/action',
        },
        'observedConsequence': {
            'status': 'active',
            'notFulfilled': True,
            'aliceIds': sorted(ids_a1),
            'bobIds': sorted(ids_b1),
            'crossActorReadStatus': cross.status_code,
        },
        'idempotence': {'duplicateReplay': True, 'extraProviderCalls': 0},
        'resume': {
            'operation': 'subprocess cold load of same DB_PATH (process restart, not page reload)',
            'status': resume['status'],
            'commitmentEventCount': resume['commitmentEventCount'],
            'noDoubleApply': resume['commitmentEventCount'] == len(event_ids_after_replay),
        },
        'gmAssembledContext': {
            'durableFramePresent': bool(resume['durableFrame']),
            'hasActiveStatus': 'active' in combined,
            'hasCommitmentIdOrTerms': COMMITMENT_ID in combined or 'Aide ponctuelle' in combined,
            'snippet': resume['durableFrame'][:1500],
        },
        'transcript': transcript,
        'defectsFixed': [],
    }
    _write_receipt(receipt)

    # Still offered≠fulfilled: a fulfilled proposal without material evidence must not commit
    trial = deepcopy(after_replay)
    bad = cc.process_gm_consequence_proposals(
        trial,
        [{
            'family': 'commitment',
            'consequenceId': COMMITMENT_ID,
            'evidence': 'accompli sans preuve',
            'data': {
                'promisorActorId': alice['actorId'],
                'beneficiaryActorIds': [npc['id']],
                'text': 'Aide ponctuelle',
                'status': 'fulfilled',
                'limits': ["aujourd'hui", 'sans entretien régulier'],
                'fulfillmentCondition': {
                    'family': 'location_state',
                    'consequenceId': SHARED_ID,
                    'field': 'condition',
                    'equals': 'sealed',
                },
                'evidenceEventIds': [],
            },
        }],
        public_text='accompli sans preuve',
        action_text='Je déclare que c est fait',
        acting_actor_id=alice['actorId'],
        auto_commit_grounded_shared=True,
    )
    assert not bad.get('committed')
    assert trial['canonicalConsequenceLedger']['records'][f'consequence.commitment.{COMMITMENT_ID}']['value']['status'] == 'active'
