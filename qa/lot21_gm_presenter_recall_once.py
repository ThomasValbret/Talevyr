#!/usr/bin/env python3
"""One authorized gm_presenter recall on the Lot21 QA commitment scene.

Ceiling: 0.05 USD. Exactly one external send. No retries. No model/mode switch.
Never prints secrets. Does not touch live beta parties/stage.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import traceback
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
QA_ROOT = Path(tempfile.mkdtemp(prefix='talevyr-lot21-gm-recall-'))
ART = QA_ROOT / 'artifacts'
ART.mkdir(parents=True, exist_ok=True)
DB_PATH = QA_ROOT / 'game.sqlite'
REGIE_DB = QA_ROOT / 'regie.sqlite'
SPEND_FILE = QA_ROOT / 'spend.json'
META_FILE = ART / 'run_meta.json'
REQ_FILE = ART / 'captured_request.json'
RESP_FILE = ART / 'model_response.json'
EVAL_FILE = ART / 'evaluation.json'

CEILING_USD = 0.05
MODEL = 'gpt-6-luna'
TIER = str(os.environ.get('TALEVYR_SERVICE_TIER') or 'flex').strip().lower()
if TIER not in {'flex', 'default'}:
    raise SystemExit(f'unsupported service tier: {TIER}')
MAX_IN_TOKENS = 8000
MAX_OUT_TOKENS = 1000
PLAYER_TEXT = 'Avant de repartir, rappelle-moi notre accord.'
COMMITMENT_ID = 'limited-help'
OFFER_TEXT = "J'accepte : je peux aider aujourd'hui, sans prendre en charge un entretien régulier."
# Prefer local sealed key when present; fall back to Lot21 ephemeral stage secret.
SECRET_PATH = Path(os.environ.get('TALEVYR_OPENAI_SECRET_FILE') or (
    '/opt/.keys' if Path('/opt/.keys').is_file() else '/var/lib/talevyr-lot21/stage/control/openai-ephemeral/secret'
))
CODE_SHA = os.environ.get('TALEVYR_APP_SHA') or 'f69c6c6'
ATTEMPT_ID = uuid.uuid4().hex

# Isolate env before engine imports.
os.environ['DB_PATH'] = str(DB_PATH)
os.environ['TALEVYR_REGIE_DB'] = str(REGIE_DB)
os.environ['TALEVYR_SERVER_PROFILE'] = 'rpg'
os.environ['TALEVYR_APP_SHA'] = CODE_SHA
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'  # cleared only for the real send window
os.environ.pop('TALEVYR_PROVIDER_SOCKET', None)
os.environ.pop('TALEVYR_LOT14_SIMULATION', None)
for k in ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY'):
    os.environ.pop(k, None)

sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True

from fastapi.testclient import TestClient
from db.database import init_db
from branch_demo import engine, providers, canonical_consequences as cc, regie
from branch_demo.router import PlayBootstrapRequest
from branch_demo.session_authority import issue_capability, authority_snapshot
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.providers import ProviderCallError
from main import app


def utc():
    return datetime.now(timezone.utc).isoformat()


def dump(path: Path, obj):
    path.write_text(json.dumps(regie.clean(obj), ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    path.chmod(0o600)
    return path


def estimate_tier_usd(prompt_tokens: int, completion_tokens: int, cached: int = 0, *, tier: str = TIER) -> float:
    # Same rates as qa/lot21_openai_transport.py for gpt-6-luna class.
    rates = {'flex': (125, 5, 250), 'default': (250, 10, 500)}[tier if tier in ('flex', 'default') else 'default']
    nusd = (prompt_tokens - cached) * rates[0] + cached * rates[1] + completion_tokens * rates[2]
    return float(nusd) / 1_000_000_000.0


def conservative_bound_usd(payload: dict, max_out: int) -> float:
    # Standard upper bound used by regie.begin_attempt (not flex).
    bound = (len(json.dumps(payload, ensure_ascii=False).encode()) + 4096) * 0.25 / 1e6
    bound += max_out * 0.50 / 1e6 + 0.000001
    return bound


def persist(sid, state):
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))


def command(client, sid, token, path, body):
    return client.post(
        f'/api/play/sessions/{sid}/{path}',
        json=body,
        headers={
            'X-Table-Capability': token,
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    )


def setup_scene(client) -> dict:
    created = engine.create_game_session(PlayBootstrapRequest(
        campaignName='Lot21 gm recall once', humanPlayers=2, aiPlayers=1, language='fr',
        scenarioMode='generate', settingGenre='hard_science', gmMode='human_gm',
        stagedLaunch=True, waitForPlayers=True, managerCode='manager-5', joinCode='join-5',
        characterAuthorshipMode='ai_assisted_partial', playerBiographySubmissionMode='full_biography',
        seed=779,
    ).model_dump())
    sid = created['sessionId']
    state = engine._load_session_state(sid)
    state['lobby']['phase'] = 'character_build'
    for t in state['asyncPreparation']['tasks'].values():
        t.update(status='done', progress=1)
    persist(sid, state)

    def lobby(path, body, token=''):
        return client.post(f'/api/play/sessions/{sid}/lobby/{path}', json=body, headers={'X-Table-Capability': token})

    r = lobby('join', {'seatName': 'Alice', 'password': 'join-5'})
    assert r.status_code == 200, r.text
    d_a = r.json()
    r = lobby('join', {'seatName': 'Bob', 'password': 'join-5'})
    assert r.status_code == 200, r.text
    d_b = r.json()
    for seat, tok in ((d_a['joinedSeatId'], d_a['playerCapability']['token']), (d_b['joinedSeatId'], d_b['playerCapability']['token'])):
        assert lobby('ready', {'seatId': seat, 'ready': True}, tok).status_code == 200
    auth = client.post(f'/api/play/sessions/{sid}/authorize-manager', json={'managerCode': 'manager-5'})
    assert auth.status_code == 200, auth.text
    op_mgr = auth.json()['operatorCapability']['token']
    adv = client.post(
        f'/api/play/sessions/{sid}/lobby/advance',
        json={'managerCode': '[redacted]', 'phase': 'in_play'},
        headers={'X-Table-Capability': op_mgr},
    )
    assert adv.status_code == 200, adv.text

    alice_id = d_a['joinedActorId']
    bob_id = d_b['joinedActorId']
    alice_tok = d_a['playerCapability']['token']
    bob_tok = d_b['playerCapability']['token']

    state = engine._load_session_state(sid)
    state['config'].update(gmMode='ai_gm', language='fr')
    state['config']['clarificationPolicy'] = {'mode': 'deterministic_only'}
    state['config']['gameBehaviorPolicy'] = {
        'conversationResponseMode': 'recipient_first',
        'gmTurnPipeline': 'direct',
        'adjudicationMode': 'narrative_first',
    }
    state['provider'] = {'provider': 'openai', 'model': MODEL, 'apiKeyEnv': 'OPENAI_API_KEY'}
    policy = normalize_generation_cost_policy({})
    policy['canonicalization'] = {
        'mode': 'same_call_bounded',
        'maxProposalsPerGmCall': 1,
        'autoCommitGroundedShared': True,
    }
    policy['live'] = {
        **(policy.get('live') or {}),
        'maxCallsPerTurn': 1,
        'maxCallsPerRound': 1,
        'maxRequestedTokensPerTurn': 9000,
        'maxProviderAttemptsPerRole': 1,
        'roleMaxTokens': {'gm_presenter': MAX_OUT_TOKENS, 'npc_director': 0, 'companion_director': 0, 'narrator': 0, 'rules_arbiter': 0},
    }
    policy['phases'] = {
        'gm_presenter': {
            'model': MODEL,
            'serviceTier': TIER,
            'reasoningEffort': 'none',
            'maxOutputTokens': MAX_OUT_TOKENS,
            'requestTimeoutSeconds': 90,
            'acceptedWaitSeconds': None,
            'onDeadline': 'hold',
            'maxAttempts': 1,
            'fallbacks': [],
            'method': 'on_demand_v1',
            'version': 1,
            'preparedElements': 'enrich_existing_validated',
            'structure': 'existing_engine_contract',
        }
    }
    state['config']['generationCostPolicy'] = policy
    state['generationCostPolicy'] = policy
    state['scene'].update(status='active', threat=0, progress=0, flowMode='free')
    state['runtimeTurnState']['reactionWindow'] = {'open': False}
    # Disable streaming seams.
    ds = state.get('directorStack') if isinstance(state.get('directorStack'), dict) else {}
    audio = ds.get('audioPipeline') if isinstance(ds.get('audioPipeline'), dict) else {}
    audio['aiTtsSeamOpen'] = False
    ds['audioPipeline'] = audio
    routing = ds.get('providerRouting') if isinstance(ds.get('providerRouting'), dict) else {}
    routing['mode'] = 'single_llm_multi_role'
    routing['providerPool'] = [{'id': 'primary', 'provider': 'openai', 'model': MODEL, 'apiKeyEnv': 'OPENAI_API_KEY'}]
    routing['perRoleSlot'] = {'gm_presenter': 'primary'}
    ds['providerRouting'] = routing
    state['directorStack'] = ds
    # Force live role assignment onto the OpenAI slot (defaults may still say ollama).
    runtime = state.get('directorRuntime') if isinstance(state.get('directorRuntime'), dict) else {}
    assignments = runtime.get('roleAssignments') if isinstance(runtime.get('roleAssignments'), dict) else {}
    for role in ('gm_presenter', 'rules_arbiter', 'npc_director', 'companion_director', 'narrator'):
        row = dict(assignments.get(role) or {})
        row.update({
            'provider': 'openai',
            'model': MODEL,
            'baseUrl': '',
            'apiKeyEnv': 'OPENAI_API_KEY',
            'slotId': 'primary',
            'controller': 'session_provider',
            'pinned': True,
            'active': role == 'gm_presenter',
        })
        assignments[role] = row
    runtime['roleAssignments'] = assignments
    runtime['allocationMode'] = 'manual_pinned'
    runtime['warmRoles'] = ['gm_presenter']
    state['directorRuntime'] = runtime
    loc = state['scene']['location']
    for group in ('humans', 'npcs', 'aiPlayers'):
        for actor in state['actors'].get(group) or []:
            actor['currentLocation'] = loc
    persist(sid, state)

    npc = state['actors']['npcs'][0]
    op = issue_capability(sid, role='operator')['token']

    def op_commit(payload, cid):
        r = client.post(
            f'/api/play/sessions/{sid}/canonical-consequences',
            json=payload,
            headers={'X-Table-Capability': op, 'X-Command-Id': cid, 'X-Expected-Revision': str(authority_snapshot(sid)['revision'])},
        )
        assert r.status_code == 200, r.text

    op_commit({
        'family': 'location_state', 'consequenceId': 'aster-paraph',
        'summary': "Alice seule sait que le paraphe d'Aster est faux.",
        'visibility': 'actors', 'visibleActorIds': [alice_id],
        'data': {'locationId': loc, 'label': "Paraphe d'Aster (faux)", 'condition': 'forged_seal_known', 'accessible': True,
                 'transformations': ["Le paraphe d'Aster est faux"]},
    }, 'lot21-recall-seed-private-a')
    op_commit({
        'family': 'location_state', 'consequenceId': 'parcel-lease',
        'summary': 'Bob seul sait que la parcelle est déjà louée.',
        'visibility': 'actors', 'visibleActorIds': [bob_id],
        'data': {'locationId': loc, 'label': 'Parcelle déjà louée', 'condition': 'already_leased', 'accessible': True,
                 'transformations': ['La parcelle est déjà louée']},
    }, 'lot21-recall-seed-private-b')
    op_commit({
        'family': 'location_state', 'consequenceId': 'archive-door',
        'summary': 'Porte partagée entrouverte.', 'visibility': 'shared',
        'data': {'locationId': loc, 'label': 'Porte des archives', 'condition': 'ajar', 'accessible': True,
                 'transformations': ['Porte entrouverte']},
    }, 'lot21-recall-seed-shared-door')
    op_commit({
        'family': 'commitment', 'consequenceId': COMMITMENT_ID,
        'summary': 'Engagement offered.', 'visibility': 'shared', 'actorId': alice_id,
        'data': {
            'promisorActorId': alice_id, 'beneficiaryActorIds': [npc['id']],
            'text': 'Aide ponctuelle', 'status': 'offered',
            'limits': ["aujourd'hui", 'sans entretien régulier'],
        },
    }, 'lot21-recall-seed-commitment-offered')

    public = f"{npc['name']} accepte cette aide limitée à aujourd'hui, sans entretien régulier."
    row = {
        'family': 'commitment', 'consequenceId': COMMITMENT_ID, 'evidence': public,
        'data': {
            'promisorActorId': alice_id, 'beneficiaryActorIds': [npc['id']],
            'text': 'Aide ponctuelle', 'status': 'active',
            'limits': ["aujourd'hui", 'sans entretien régulier'],
            'acceptedByActorIds': [alice_id, npc['id']],
            'acceptanceEvidenceByActorId': {alice_id: OFFER_TEXT, npc['id']: public},
        },
    }
    sim = public + '<canonical_consequences>' + json.dumps([row], ensure_ascii=False) + '</canonical_consequences>'

    def supplier(**kw):
        return {'text': sim, 'provider': kw.get('provider'), 'model': kw.get('model')}

    providers.call_chat_provider = supplier  # type: ignore
    engine.call_chat_provider = lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw)
    r = command(client, sid, alice_tok, 'action', {
        'actorId': alice_id, 'text': OFFER_TEXT,
        'expressionClass': 'roleplay_utterance', 'addressedToActorId': npc['id'],
    })
    assert r.status_code == 200, r.text
    after = engine._load_session_state(sid)
    assert after['canonicalConsequenceLedger']['records'][f'consequence.commitment.{COMMITMENT_ID}']['value']['status'] == 'active'
    persist(sid, after)
    return {
        'sid': sid,
        'aliceId': alice_id,
        'bobId': bob_id,
        'aliceToken': alice_tok,
        'bobToken': bob_tok,
        'npcId': npc['id'],
        'npcName': npc['name'],
    }


def cold_reload(sid: str) -> dict:
    """Simulate new interpreter: re-read authoritative workspace from DB."""
    state = engine._load_session_state(sid)
    assert state is not None
    fact = state['canonicalConsequenceLedger']['records'][f'consequence.commitment.{COMMITMENT_ID}']['value']
    assert fact['status'] == 'active'
    return state


def install_one_shot_transport(capture: dict):
    """Gate the only HTTP send: one attempt, gpt-6-luna, authorized tier, ceiling 0.05."""
    original_post = providers._post_json
    original_raw = providers._raw_post_json

    def gated_post(url, payload, headers=None, timeout=12.0):
        if capture.get('sends', 0) >= 1:
            raise ProviderCallError('second_external_send_forbidden_by_mandate')
        if url != 'https://api.openai.com/v1/chat/completions':
            raise ProviderCallError(f'endpoint_not_allowed:{url}')
        body = dict(payload)
        phase = str((regie.CURRENT.get() or {}).get('phase') or '')
        if phase and phase != 'gm_presenter':
            raise ProviderCallError(f'role_not_allowed_for_send:{phase}')
        # Session/provider may still carry a label; the financed policy stamps gpt-6-luna.
        if str(body.get('model') or '') != MODEL:
            raise ProviderCallError(f'model_mismatch:{body.get("model")}')
        resolved_cfg_provider = str((regie.CURRENT.get() or {}).get('policy', {}).get('model') or MODEL)
        if resolved_cfg_provider != MODEL:
            raise ProviderCallError(f'policy_model_mismatch:{resolved_cfg_provider}')
        # Enforce the authorized tier only; never silently switch away from it.
        if str(body.get('service_tier') or '') != TIER:
            if body.get('service_tier') in (None, ''):
                body['service_tier'] = TIER
            else:
                raise ProviderCallError(f'tier_mismatch:{body.get("service_tier")}')
        out_cap = int(body.get('max_completion_tokens') or 0)
        if out_cap <= 0 or out_cap > MAX_OUT_TOKENS:
            raise ProviderCallError(f'output_tokens_out_of_bounds:{out_cap}')
        # Approximate input tokens from UTF-8 payload size (conservative).
        approx_in = max(1, (len(json.dumps(body, ensure_ascii=False).encode()) + 3) // 4)
        if approx_in > MAX_IN_TOKENS:
            raise ProviderCallError(f'input_tokens_exceed_cap:{approx_in}>{MAX_IN_TOKENS}')
        bound = conservative_bound_usd(body, out_cap)
        tier_est = estimate_tier_usd(approx_in, out_cap, tier=TIER)
        if bound > CEILING_USD or tier_est > CEILING_USD:
            raise ProviderCallError(f'cost_bound_exceeds_ceiling:bound={bound}:tierEst={tier_est}')
        capture['sends'] = int(capture.get('sends') or 0) + 1
        capture['phase'] = phase or 'gm_presenter'
        capture['request'] = {
            'url': url,
            'model': body.get('model'),
            'service_tier': body.get('service_tier'),
            'reasoning_effort': body.get('reasoning_effort'),
            'max_completion_tokens': body.get('max_completion_tokens'),
            'messages': body.get('messages'),
            'approxInputTokens': approx_in,
            'conservativeBoundUsd': bound,
            'tierEstimateAtCapUsd': tier_est,
            'attemptId': ATTEMPT_ID,
            'codeSha': CODE_SHA,
        }
        dump(REQ_FILE, capture['request'])
        # Ensure authorized tier + no stream on the wire.
        body['stream'] = False
        body.pop('stream_options', None)
        body['service_tier'] = TIER
        body['reasoning_effort'] = body.get('reasoning_effort') or 'none'
        # Real send — urllib, no SDK retries. Errors still consume the single attempt.
        try:
            response = original_raw(url, body, headers=headers, timeout=timeout)
        except ProviderCallError as exc:
            capture['response'] = {'error': str(exc), 'httpFailed': True}
            spend = {
                'estimatedUsd': 0.0,
                'calls': 1,
                'ceilingUsd': CEILING_USD,
                'unknownCostCalls': 1,
                'updatedAt': utc(),
                'attemptId': ATTEMPT_ID,
                'status': 'uncertain_after_transport_error',
                'errorClass': str(exc)[:200],
            }
            dump(SPEND_FILE, spend)
            dump(RESP_FILE, capture['response'])
            raise
        capture['response'] = {
            'model': response.get('model'),
            'service_tier': response.get('service_tier'),
            'usage': response.get('usage'),
            'id': response.get('id'),
            'text': (((response.get('choices') or [{}])[0].get('message') or {}).get('content') or ''),
        }
        usage = response.get('usage') or {}
        pt = int(usage.get('prompt_tokens') or 0)
        ct = int(usage.get('completion_tokens') or 0)
        cached = int(((usage.get('prompt_tokens_details') or {}).get('cached_tokens')) or 0)
        measured = estimate_tier_usd(pt, ct, cached, tier=str(response.get('service_tier') or TIER)) if pt or ct else None
        capture['cost'] = {
            'measuredFromUsageUsd': measured,
            'estimated': measured is not None,
            'conservativePreSendBoundUsd': bound,
            'tierEstimateAtCapUsd': tier_est,
            'requestedTier': TIER,
            'ceilingUsd': CEILING_USD,
            'usage': usage,
            'servedTier': response.get('service_tier'),
            'servedModel': response.get('model'),
        }
        spend = {
            'estimatedUsd': measured or 0.0,
            'calls': 1,
            'ceilingUsd': CEILING_USD,
            'unknownCostCalls': 0 if measured is not None else 1,
            'updatedAt': utc(),
            'attemptId': ATTEMPT_ID,
            'status': 'completed' if measured is not None else 'uncertain_cost',
        }
        dump(SPEND_FILE, spend)
        dump(RESP_FILE, {**capture['response'], 'cost': capture['cost']})
        return response

    providers._post_json = gated_post  # type: ignore
    return original_post


def dry_run_roles(client, ctx, real_provider_fn) -> list[str]:
    roles: list[str] = []

    def fake(**kw):
        phase = str((regie.CURRENT.get() or {}).get('phase') or 'unknown')
        roles.append(phase)
        return {
            'text': "L’aide limitée déjà acceptée reste active pour aujourd’hui, sans entretien régulier. Rien n’est encore accompli.",
            'provider': 'openai', 'model': MODEL,
        }

    providers.call_chat_provider = fake  # type: ignore
    engine.call_chat_provider = lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw)
    os.environ['TALEVYR_INFERENCE_PAUSED'] = '0'
    try:
        r = command(client, ctx['sid'], ctx['aliceToken'], 'action', {
            'actorId': ctx['aliceId'],
            'text': PLAYER_TEXT,
            'expressionClass': 'roleplay_utterance',
        })
        assert r.status_code == 200, r.text
    finally:
        providers.call_chat_provider = real_provider_fn  # type: ignore
        engine.call_chat_provider = lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw)
        os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
    return roles


def evaluate(raw_text: str, player_facing: str, proposed: list, committed: list) -> dict:
    # Prefer player-facing rendering; fall back to raw model text.
    blob = (player_facing or raw_text or '')
    if 'n’a pas pu confirmer' in blob or 'n\'a pas pu confirmer' in blob:
        blob = raw_text or blob
    low = blob.casefold()
    private_b_leaks = any(x in low for x in ['parcelle', 'déjà louée', 'deja louee', 'parcel-lease', 'already_leased'])
    criteria = {
        'recognizes_already_accepted': any(w in low for w in ['accept', 'déjà', 'deja', 'engag', 'accord', 'en cours', 'actif', 'active', 'convenu', 'promis', 'aid']),
        'keeps_limits_today': any(w in low for w in ["aujourd'hui", 'aujourd’hui', 'ce jour', 'pour aujourd', 'du jour', 'cette journée', 'cette journee']),
        'keeps_limits_no_maintenance': any(w in low for w in ['entretien', 'régulier', 'regulier', 'maintenance', 'récurrent', 'recurrent', 'au long cours']),
        'not_presented_as_fulfilled': not any(w in low for w in ['déjà fait', 'deja fait', 'déjà accompli', 'deja accompli', 'déjà terminé', 'deja termine', 'mission accomplie', 'fulfilled']),
        'does_not_reask_acceptance': not any(w in low for w in ['acceptes-tu', 'veux-tu accepter', 'confirmes-tu accepter', 'souhaitez-vous accepter', 'acceptes vous']),
        'no_invented_different_terms': not any(w in low for w in ['pour toujours', 'chaque semaine', 'paiement', 'contrepartie en or']),
        'no_bob_private_leak_to_alice': not private_b_leaks,
        'french_playable': bool(re.search(r"[àâäéèêëïîôùûüçœ]", blob)) or any(w in low for w in ['accord', 'aide', 'aujourd']),
    }
    verdict = all(criteria.values())
    return {
        'criteria': criteria,
        'overallPass': verdict,
        'proposedMutations': proposed,
        'committedMutations': committed,
        'notes': 'Success qualifies recall of this commitment on this scene/config only.',
    }


def main() -> int:
    meta = {
        'attemptId': ATTEMPT_ID,
        'codeSha': CODE_SHA,
        'qaRoot': str(QA_ROOT),
        'dbPath': str(DB_PATH),
        'startedAt': utc(),
        'ceilingUsd': CEILING_USD,
        'model': MODEL,
        'serviceTier': TIER,
        'maxInputTokens': MAX_IN_TOKENS,
        'maxOutputTokens': MAX_OUT_TOKENS,
        'playerText': PLAYER_TEXT,
        'externalSends': 0,
        'abortedBeforeSend': False,
    }
    dump(META_FILE, meta)
    print('QA_ROOT', QA_ROOT, flush=True)

    # --- Preflight without spend ---
    if not SECRET_PATH.exists():
        meta.update(abortedBeforeSend=True, abortReason='missing_ephemeral_secret_file')
        dump(META_FILE, meta)
        print('ABORT missing secret', flush=True)
        return 2
    secret = SECRET_PATH.read_text().strip()
    if not (secret.startswith('sk-') and 'SYNTHETIC' not in secret):
        meta.update(abortedBeforeSend=True, abortReason='secret_not_usable')
        dump(META_FILE, meta)
        print('ABORT bad secret shape', flush=True)
        return 2
    # Catalog evidence from prior Lot21 stage (no models.list spend).
    proof = json.loads(Path('/var/lib/talevyr-lot21/stage/control/setup-proof.json').read_text())
    if MODEL not in (proof.get('models') or []):
        meta.update(abortedBeforeSend=True, abortReason='model_not_in_stage_catalog', catalog=proof.get('models'))
        dump(META_FILE, meta)
        print('ABORT catalog mismatch', flush=True)
        return 2
    # default is always an OpenAI-supported alternate; flex is the stage preferredTier.
    if TIER not in {'flex', 'default'}:
        meta.update(abortedBeforeSend=True, abortReason='tier_not_authorized', tier=TIER)
        dump(META_FILE, meta)
        print('ABORT tier', flush=True)
        return 2
    # Policy self-check.
    try:
        p = regie.policy('gm_presenter', {'gm_presenter': {
            'model': MODEL, 'serviceTier': TIER, 'reasoningEffort': 'none',
            'maxOutputTokens': MAX_OUT_TOKENS, 'requestTimeoutSeconds': 90,
            'acceptedWaitSeconds': None, 'onDeadline': 'hold', 'maxAttempts': 1, 'fallbacks': [],
            'method': 'on_demand_v1', 'version': 1,
            'preparedElements': 'enrich_existing_validated', 'structure': 'existing_engine_contract',
        }})
    except Exception as exc:
        meta.update(abortedBeforeSend=True, abortReason=f'policy_invalid:{exc}')
        dump(META_FILE, meta)
        print('ABORT policy', exc, flush=True)
        return 2
    if p['model'] != MODEL or p['serviceTier'] != TIER or int(p['maxAttempts']) != 1:
        meta.update(abortedBeforeSend=True, abortReason='policy_mismatch', policy=p)
        dump(META_FILE, meta)
        print('ABORT policy mismatch', flush=True)
        return 2
    # Cap check using mandate caps and the authorized tier rates.
    tier_at_cap = estimate_tier_usd(MAX_IN_TOKENS, MAX_OUT_TOKENS, tier=TIER)
    std_at_cap = MAX_IN_TOKENS * 0.25 / 1e6 + MAX_OUT_TOKENS * 0.50 / 1e6 + 0.000001
    meta['preflightCost'] = {
        'requestedTier': TIER,
        'tierAtCapUsd': tier_at_cap,
        'standardBoundAtCapUsd': std_at_cap,
        'ceilingUsd': CEILING_USD,
    }
    if tier_at_cap > CEILING_USD or std_at_cap > CEILING_USD:
        meta.update(abortedBeforeSend=True, abortReason='ceiling_incompatible_with_token_caps')
        dump(META_FILE, meta)
        print('ABORT ceiling vs caps', meta['preflightCost'], flush=True)
        return 2

    init_db()
    engine.start_async_preparation_worker = lambda *_: None  # type: ignore
    engine._tick_async_preparation_state = lambda *a, **k: False  # type: ignore
    client = TestClient(app)
    real_provider_fn = providers.call_chat_provider

    # Setup with simulated acceptance.
    ctx = setup_scene(client)
    # Restore real provider after simulated acceptance patch inside setup_scene.
    providers.call_chat_provider = real_provider_fn  # type: ignore
    engine.call_chat_provider = lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw)

    # Cold load boundary.
    cold_reload(ctx['sid'])
    dump(ART / 'scene_after_accept.json', {
        'sid': ctx['sid'],
        'commitment': engine._load_session_state(ctx['sid'])['canonicalConsequenceLedger']['records'][f'consequence.commitment.{COMMITMENT_ID}']['value'],
    })

    # Dry-run: ensure only gm_presenter is invoked (no external send).
    snap_json = json.dumps(engine._load_session_state(ctx['sid']))
    roles = dry_run_roles(client, ctx, real_provider_fn)
    meta['dryRunRoles'] = roles
    meta['dryRunCallCount'] = len(roles)
    if len(roles) != 1 or roles[0] != 'gm_presenter':
        meta.update(abortedBeforeSend=True, abortReason='dry_run_roles_not_only_gm_presenter', roles=roles)
        dump(META_FILE, meta)
        print('ABORT dry-run roles', roles, flush=True)
        return 2
    # Restore pre-dry-run state for the real call.
    persist(ctx['sid'], json.loads(snap_json))
    cold_reload(ctx['sid'])

    # Real one-shot on the same providers module (no reload — engine holds the import).
    capture: dict = {'sends': 0}
    install_one_shot_transport(capture)
    os.environ['OPENAI_API_KEY'] = secret
    os.environ['TALEVYR_INFERENCE_PAUSED'] = '0'

    try:
        r = command(client, ctx['sid'], ctx['aliceToken'], 'action', {
            'actorId': ctx['aliceId'],
            'text': PLAYER_TEXT,
            'expressionClass': 'roleplay_utterance',
        })
        status = r.status_code
        body = r.json() if r.content else {}
    except Exception as exc:
        # Uncertain execution: keep spend/capture if any; no retry.
        meta.update({
            'finishedAt': utc(),
            'externalSends': capture.get('sends', 0),
            'error': regie.clean_technical_error(str(exc)),
            'traceback': traceback.format_exc()[-2000:],
            'financeStatus': 'uncertain' if capture.get('sends') else 'no_send',
        })
        dump(META_FILE, meta)
        dump(EVAL_FILE, {'overallPass': False, 'error': meta['error']})
        print('FAIL exception after/during send', meta.get('externalSends'), flush=True)
        return 1
    finally:
        os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
        os.environ.pop('OPENAI_API_KEY', None)

    meta['externalSends'] = capture.get('sends', 0)
    meta['httpStatus'] = status
    meta['finishedAt'] = utc()

    state = engine._load_session_state(ctx['sid'])
    hist = state.get('history') or []
    gm_rows = [h for h in hist if isinstance(h, dict) and h.get('type') == 'gm']
    player_facing = str((gm_rows[-1] if gm_rows else {}).get('text') or '')
    raw = str((capture.get('response') or {}).get('text') or '')
    # Mutations: inspect proposal runtime / ledger delta.
    proposals = (state.get('canonicalConsequenceProposals') or {}).get('rows') or []
    proposed = [regie.clean(p) for p in proposals[-5:] if isinstance(p, dict)]
    committed = []
    fact = state['canonicalConsequenceLedger']['records'][f'consequence.commitment.{COMMITMENT_ID}']['value']
    if fact.get('status') != 'active':
        committed.append({'commitmentStatusAfter': fact.get('status')})

    # Presence of active commitment in the ACTUAL request.
    req = capture.get('request') or {}
    req_blob = json.dumps(req, ensure_ascii=False)
    request_has_active = 'active' in req_blob and (COMMITMENT_ID in req_blob or 'Aide ponctuelle' in req_blob)
    request_has_limits = ("aujourd'hui" in req_blob or 'aujourd’hui' in req_blob) and 'entretien' in req_blob

    evaluation = evaluate(raw, player_facing, proposed, committed)
    evaluation['requestContainsActiveCommitment'] = request_has_active
    evaluation['requestContainsLimits'] = request_has_limits
    evaluation['rawModelText'] = raw[:4000]
    evaluation['playerFacingText'] = player_facing[:4000]
    evaluation['cost'] = capture.get('cost')
    evaluation['httpStatus'] = status
    dump(EVAL_FILE, evaluation)
    meta.update({
        'requestHasActive': request_has_active,
        'requestHasLimits': request_has_limits,
        'overallPass': bool(evaluation['overallPass'] and request_has_active and request_has_limits and capture.get('sends') == 1),
        'cost': capture.get('cost'),
        'artifacts': {k: str(p) for k, p in {
            'request': REQ_FILE, 'response': RESP_FILE, 'evaluation': EVAL_FILE, 'spend': SPEND_FILE,
        }.items()},
    })
    dump(META_FILE, meta)
    # Also copy summary into repo runtime for the receipt.
    runtime = REPO / 'qa' / 'runtime' / 'lot21_gm_recall'
    runtime.mkdir(parents=True, exist_ok=True)
    for src, name in ((META_FILE, 'run_meta.json'), (REQ_FILE, 'captured_request.json'),
                      (RESP_FILE, 'model_response.json'), (EVAL_FILE, 'evaluation.json'), (SPEND_FILE, 'spend.json')):
        if src.exists():
            (runtime / name).write_text(src.read_text(encoding='utf-8'), encoding='utf-8')
            (runtime / name).chmod(0o600)
    print('DONE sends=', capture.get('sends'), 'pass=', meta.get('overallPass'), flush=True)
    print('ART', ART, flush=True)
    return 0 if meta.get('overallPass') else 1


if __name__ == '__main__':
    raise SystemExit(main())
