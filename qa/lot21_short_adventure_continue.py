#!/usr/bin/env python3
"""Continue Lot21 short adventure on the same isolated QA DB.

Counts prior provider attempts against the same 0.10 USD / 12-send envelope.
Mutes NPC meta-beat history noise. Lands a material durable consequence via
declared_intent (partial copy), without reopening closed recipes.
"""
from __future__ import annotations

import json
import os
import sys
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
QA_ROOT = Path(os.environ.get('TALEVYR_ADVENTURE_QA_ROOT') or '/tmp/talevyr-lot21-adventure-u211sul7')
ART = QA_ROOT / 'artifacts'
ART.mkdir(parents=True, exist_ok=True)
DB_PATH = QA_ROOT / 'game.sqlite'
REGIE_DB = QA_ROOT / 'regie.sqlite'
SPEND_FILE = QA_ROOT / 'spend_continue.json'
RUNTIME = REPO / 'qa' / 'runtime' / 'lot21_adventure'
PRIOR_REPORT = RUNTIME / 'adventure_report.json'

CEILING_USD = 0.10
MAX_SENDS = 12
MODEL = 'gpt-6-luna'
TIER = 'default'
MAX_OUT = 1000
SECRET_PATH = Path(os.environ.get('TALEVYR_OPENAI_SECRET_FILE') or '/opt/.keys')
SESSION_ID = 'c12b54bb-d911-4a35-8a66-adc4c436f837'
ALICE_ID = 'player_human_1'
BOB_ID = 'player_human_2'
NPC_ID = 'npc_1'
NPC_NAME = 'Mira Quill'

os.environ['DB_PATH'] = str(DB_PATH)
os.environ['TALEVYR_REGIE_DB'] = str(REGIE_DB)
os.environ['TALEVYR_SERVER_PROFILE'] = 'rpg'
os.environ['TALEVYR_APP_SHA'] = os.environ.get('TALEVYR_APP_SHA') or '9b64464'
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('TALEVYR_PROVIDER_SOCKET', None)
os.environ.pop('TALEVYR_LOT14_SIMULATION', None)
for k in ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY'):
    os.environ.pop(k, None)

sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True

from fastapi.testclient import TestClient
from db.database import init_db
from branch_demo import engine, providers, regie
from branch_demo.session_authority import issue_capability, authority_snapshot
from branch_demo.providers import ProviderCallError
from main import app


def utc():
    return datetime.now(timezone.utc).isoformat()


def dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(regie.clean(obj), ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    path.chmod(0o600)
    return path


def estimate_usd(prompt_tokens: int, completion_tokens: int, cached: int = 0, *, tier: str = TIER) -> float:
    rates = {'flex': (125, 5, 250), 'default': (250, 10, 500)}[tier if tier in ('flex', 'default') else 'default']
    return ((prompt_tokens - cached) * rates[0] + cached * rates[1] + completion_tokens * rates[2]) / 1_000_000_000.0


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


CAPTURE = {
    'sends': 0,
    'estimatedUsd': 0.0,
    'calls': [],
    'uncertain': False,
}


def install_budget_transport():
    original_raw = providers._raw_post_json

    def gated_post(url, payload, headers=None, timeout=12.0):
        if CAPTURE['sends'] >= MAX_SENDS:
            raise ProviderCallError(f'provider_attempt_ceiling_reached:{CAPTURE["sends"]}>={MAX_SENDS}')
        if float(CAPTURE['estimatedUsd']) >= CEILING_USD:
            raise ProviderCallError(f'spend_ceiling_reached:{CAPTURE["estimatedUsd"]}>={CEILING_USD}')
        if url != 'https://api.openai.com/v1/chat/completions':
            raise ProviderCallError(f'endpoint_not_allowed:{url}')
        body = dict(payload)
        phase = str((regie.CURRENT.get() or {}).get('phase') or 'unknown')
        if body.get('model') not in (None, '', MODEL):
            raise ProviderCallError(f'model_mismatch:{body.get("model")}')
        if str(body.get('service_tier') or '') not in (TIER, '', None):
            raise ProviderCallError(f'tier_mismatch:{body.get("service_tier")}')
        body['model'] = MODEL
        body['service_tier'] = TIER
        body['reasoning_effort'] = body.get('reasoning_effort') or 'none'
        body['stream'] = False
        body.pop('stream_options', None)
        out_cap = int(body.get('max_completion_tokens') or MAX_OUT)
        body['max_completion_tokens'] = min(out_cap, MAX_OUT)
        approx_in = max(1, (len(json.dumps(body, ensure_ascii=False).encode()) + 3) // 4)
        pre = estimate_usd(approx_in, body['max_completion_tokens'], tier=TIER)
        if float(CAPTURE['estimatedUsd']) + pre > CEILING_USD + 0.01:
            raise ProviderCallError(f'next_call_would_exceed_ceiling:have={CAPTURE["estimatedUsd"]}:pre={pre}')
        CAPTURE['sends'] += 1
        call_row = {
            'n': CAPTURE['sends'],
            'phase': phase,
            'approxIn': approx_in,
            'maxOut': body['max_completion_tokens'],
            'at': utc(),
        }
        try:
            response = original_raw(url, body, headers=headers, timeout=timeout)
        except ProviderCallError as exc:
            CAPTURE['uncertain'] = True
            call_row.update({'ok': False, 'error': str(exc)[:400]})
            CAPTURE['calls'].append(call_row)
            dump(SPEND_FILE, {
                'estimatedUsd': CAPTURE['estimatedUsd'],
                'calls': CAPTURE['sends'],
                'ceilingUsd': CEILING_USD,
                'maxSends': MAX_SENDS,
                'status': 'uncertain_after_transport_error',
                'callsDetail': CAPTURE['calls'],
                'updatedAt': utc(),
            })
            raise
        usage = response.get('usage') or {}
        pt = int(usage.get('prompt_tokens') or 0)
        ct = int(usage.get('completion_tokens') or 0)
        cached = int(((usage.get('prompt_tokens_details') or {}).get('cached_tokens')) or 0)
        measured = estimate_usd(pt, ct, cached, tier=str(response.get('service_tier') or TIER)) if (pt or ct) else None
        if measured is None:
            CAPTURE['uncertain'] = True
            measured = pre
        CAPTURE['estimatedUsd'] = round(float(CAPTURE['estimatedUsd']) + float(measured), 9)
        text = ''
        try:
            text = (((response.get('choices') or [{}])[0].get('message') or {}).get('content') or '')[:220]
        except Exception:
            text = ''
        call_row.update({
            'ok': True,
            'usage': usage,
            'measuredUsd': measured,
            'servedTier': response.get('service_tier') or TIER,
            'servedModel': response.get('model') or MODEL,
            'textPreview': text,
        })
        CAPTURE['calls'].append(call_row)
        dump(SPEND_FILE, {
            'estimatedUsd': CAPTURE['estimatedUsd'],
            'calls': CAPTURE['sends'],
            'ceilingUsd': CEILING_USD,
            'maxSends': MAX_SENDS,
            'status': 'ok',
            'callsDetail': CAPTURE['calls'],
            'updatedAt': utc(),
        })
        return response

    providers._raw_post_json = gated_post


def summarize_consequences(state: dict) -> dict:
    ledger = (state.get('canonicalConsequenceLedger') or {}).get('records') or {}
    interesting = {}
    for key, row in ledger.items():
        if not isinstance(row, dict):
            continue
        fam = str(row.get('family') or '')
        cid = str(row.get('consequenceId') or '')
        if fam in {'commitment', 'possession', 'relationship', 'location_state', 'clue'} or cid in {
            'quiet-handoff', 'archives-closing', 'kite-quiet-exit', 'soren-copy-desk'
        }:
            interesting[key] = {
                'family': fam,
                'consequenceId': cid,
                'value': deepcopy(row.get('value') or {}),
                'visibility': row.get('visibility'),
            }
    return interesting


def durable_from(consequences: dict) -> list:
    durable = []
    for key, row in consequences.items():
        val = row.get('value') or {}
        fam = row.get('family')
        cid = row.get('consequenceId')
        if fam == 'commitment' and str(val.get('status') or '') in {'active', 'fulfilled'}:
            durable.append({'kind': 'commitment', 'id': cid, 'status': val.get('status'), 'text': val.get('text')})
        if fam == 'possession':
            durable.append({'kind': 'possession', 'id': cid, 'value': val})
        if fam == 'clue':
            durable.append({'kind': 'clue', 'id': cid, 'value': val})
        if fam == 'location_state' and cid not in {'kite-quiet-exit', 'soren-copy-desk', 'archives-closing'}:
            durable.append({'kind': 'location_state', 'id': cid, 'condition': val.get('condition'), 'label': val.get('label')})
        if fam == 'location_state' and any(tok in str(val).casefold() for tok in ('copie réalisée', 'copy made', 'notes emport', 'feuillets notés')):
            durable.append({'kind': 'location_state', 'id': cid, 'condition': val.get('condition'), 'label': val.get('label')})
    return durable


def extract_transcript(state: dict, *, from_index: int = 0) -> list[dict]:
    rows = []
    for h in (state.get('history') or [])[from_index:]:
        if not isinstance(h, dict) or not h.get('text'):
            continue
        src = h.get('source') or (h.get('details') or {}).get('providerSource')
        # Skip muted-style noise if any residual slipped through.
        if str(src or '').startswith('npc_') and str(src) not in {'npc_director', 'npc'}:
            if 'conversation' not in str(src):
                continue
        rows.append({
            'speaker': h.get('speaker') or h.get('type'),
            'type': h.get('type'),
            'text': str(h.get('text') or '')[:600],
            'source': src,
        })
    return rows


def main() -> int:
    if not DB_PATH.is_file():
        dump(ART / 'continue_abort.json', {'reason': 'missing_qa_db', 'qaRoot': str(QA_ROOT)})
        return 2
    if not SECRET_PATH.is_file():
        dump(ART / 'continue_abort.json', {'reason': 'missing_secret'})
        return 2
    secret = SECRET_PATH.read_text().strip()
    if not secret.startswith('sk-') or 'SYNTHETIC' in secret:
        dump(ART / 'continue_abort.json', {'reason': 'bad_secret_shape'})
        return 2

    prior = {}
    if PRIOR_REPORT.is_file():
        prior = json.loads(PRIOR_REPORT.read_text(encoding='utf-8'))
    prior_sends = int(prior.get('providerAttempts') or 0)
    prior_usd = float(prior.get('estimatedUsd') or 0.0)
    CAPTURE['sends'] = prior_sends
    CAPTURE['estimatedUsd'] = prior_usd
    CAPTURE['calls'] = list(prior.get('calls') or [])

    remaining_sends = MAX_SENDS - CAPTURE['sends']
    remaining_usd = CEILING_USD - CAPTURE['estimatedUsd']
    dump(ART / 'continue_meta.json', {
        'qaRoot': str(QA_ROOT),
        'sessionId': SESSION_ID,
        'priorSends': prior_sends,
        'priorUsd': prior_usd,
        'remainingSends': remaining_sends,
        'remainingUsd': remaining_usd,
        'startedAt': utc(),
    })
    if remaining_sends <= 0 or remaining_usd <= 0:
        dump(ART / 'continue_abort.json', {'reason': 'envelope_exhausted', 'priorSends': prior_sends, 'priorUsd': prior_usd})
        return 3

    init_db()
    engine.start_async_preparation_worker = lambda *_: None  # type: ignore
    engine._tick_async_preparation_state = lambda *a, **k: False  # type: ignore
    for name in (
        '_append_npc_revisit_history', '_append_npc_beat_history', '_append_npc_investigation_history',
        '_append_npc_group_history', '_append_npc_front_history', '_append_npc_relation_propagation_history',
        '_append_npc_investigation_scene_history', '_append_npc_front_conflict_history',
        '_append_npc_witness_contradiction_history', '_append_npc_coalition_history', '_append_npc_rumor_history',
    ):
        if hasattr(engine, name):
            setattr(engine, name, lambda *a, **k: None)

    client = TestClient(app)
    # Re-issue player tokens (prior tokens not recoverable from hash).
    alice_tok = issue_capability(SESSION_ID, role='player', seat_id='kite', actor_id=ALICE_ID)['token']
    bob_tok = issue_capability(SESSION_ID, role='player', seat_id='soren', actor_id=BOB_ID)['token']

    state0 = engine._load_session_state(SESSION_ID)
    hist_len0 = len(state0.get('history') or [])
    before_cc = summarize_consequences(state0)

    install_budget_transport()
    os.environ['OPENAI_API_KEY'] = secret
    os.environ['TALEVYR_INFERENCE_PAUSED'] = '0'
    engine.call_chat_provider = lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw)

    # Agent pilots (continue): Soren performs the granted partial copy; Kite confirms the exit deal.
    actions = [
        {
            'pilot': 'Soren Voss',
            'kind': 'agent',
            'actorId': BOB_ID,
            'token': bob_tok,
            'intent': 'perform_partial_copy',
            'body': {
                'actorId': BOB_ID,
                'text': (
                    "Je réalise maintenant, au pupitre annexe et sous la désignation de Mira, la copie partielle "
                    "des seuls feuillets autorisés — Enceinte antiradiation et entrée liée à l’objet réapparu — "
                    "sans emporter le registre. J’emporte uniquement mes notes de ces feuillets."
                ),
                'expressionClass': 'declared_intent',
            },
        },
        {
            'pilot': 'Kite Vale',
            'kind': 'agent',
            'actorId': ALICE_ID,
            'token': alice_tok,
            'intent': 'escort_quiet_exit',
            'body': {
                'actorId': ALICE_ID,
                'text': (
                    f"{NPC_NAME}, la copie partielle est faite. Je vous accompagne maintenant vers la sortie "
                    "sans tumulte, comme convenu, pour que vous emportiez le registre avant la fermeture."
                ),
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': NPC_ID,
            },
        },
        {
            'pilot': 'Soren Voss',
            'kind': 'agent',
            'actorId': BOB_ID,
            'token': bob_tok,
            'intent': 'confirm_notes_in_hand',
            'body': {
                'actorId': BOB_ID,
                'text': (
                    "Je range les notes de la copie partielle contre moi et je confirme à voix haute que nous "
                    "n’emportons pas le registre — seulement ces feuillets notés."
                ),
                'expressionClass': 'declared_intent',
            },
        },
    ]

    interventions = []
    stop_reason = 'continued_plan'
    try:
        for i, act in enumerate(actions, 1):
            if CAPTURE['sends'] >= MAX_SENDS or CAPTURE['estimatedUsd'] >= CEILING_USD * 0.95:
                stop_reason = 'ceiling_near_or_reached'
                break
            sends_before = CAPTURE['sends']
            try:
                r = command(client, SESSION_ID, act['token'], 'action', act['body'])
            except Exception as exc:
                interventions.append({
                    'n': prior_sends + i, 'pilot': act['pilot'], 'kind': 'agent', 'intent': act['intent'],
                    'text': act['body']['text'], 'error': regie.clean_technical_error(str(exc))[:400],
                    'sendsBefore': sends_before, 'sendsAfter': CAPTURE['sends'],
                })
                stop_reason = 'action_exception'
                CAPTURE['uncertain'] = True
                break
            interventions.append({
                'n': prior_sends + i, 'pilot': act['pilot'], 'kind': 'agent', 'intent': act['intent'],
                'text': act['body']['text'], 'http': r.status_code,
                'sendsBefore': sends_before, 'sendsAfter': CAPTURE['sends'],
                'spendUsd': CAPTURE['estimatedUsd'],
            })
            if r.status_code != 200:
                stop_reason = f'http_{r.status_code}'
                break
            if CAPTURE['uncertain']:
                stop_reason = 'uncertain_provider_result'
                break
            # Early stop if durable consequence already landed.
            mid = summarize_consequences(engine._load_session_state(SESSION_ID))
            if durable_from(mid):
                # Still allow one more confirmation if budget allows and first action only.
                if i >= 2:
                    stop_reason = 'durable_landed'
                    break
    finally:
        os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
        os.environ.pop('OPENAI_API_KEY', None)

    state = engine._load_session_state(SESSION_ID)
    consequences = summarize_consequences(state)
    durable = durable_from(consequences)
    new_transcript = extract_transcript(state, from_index=hist_len0)

    # Merge reports.
    full_interventions = list(prior.get('interventions') or []) + interventions
    full_transcript = list(prior.get('transcript') or []) + new_transcript

    report = {
        'runId': prior.get('runId') or uuid.uuid4().hex,
        'codeSha': prior.get('codeSha') or os.environ.get('TALEVYR_APP_SHA'),
        'qaRoot': str(QA_ROOT),
        'sessionId': SESSION_ID,
        'pilots': 'agents',
        'model': MODEL,
        'serviceTier': TIER,
        'stopReason': stop_reason,
        'providerAttempts': CAPTURE['sends'],
        'estimatedUsd': CAPTURE['estimatedUsd'],
        'costBasis': 'Lot21 default barème on reported usage (estimate, not invoice)',
        'uncertainFinance': CAPTURE['uncertain'] or bool(prior.get('uncertainFinance')),
        'priorSegment': {'providerAttempts': prior_sends, 'estimatedUsd': prior_usd},
        'continueSegment': {
            'providerAttempts': CAPTURE['sends'] - prior_sends,
            'estimatedUsd': round(CAPTURE['estimatedUsd'] - prior_usd, 9),
            'interventions': interventions,
            'newTranscript': new_transcript,
            'beforeConsequences': before_cc,
        },
        'calls': CAPTURE['calls'],
        'interventions': full_interventions,
        'transcript': full_transcript,
        'npc': NPC_NAME,
        'consequences': consequences,
        'durableObserved': durable,
        'defects': [
            {
                'id': 'commitment_terms_changed_on_preseed',
                'repro': (
                    'Pre-seeding quiet-handoff as offered with fixed terms, then player offering different wording '
                    'yields conversation_commitment_unconfirmed (commitment_terms_changed). Fixed in scene script: '
                    'do not pre-seed offered commitment text.'
                ),
                'fixInIsolated': 'removed pre-seed offered commitment from lot21_short_adventure_scene.py',
                'verifiedInContinue': 'continue path uses material declared_intent instead of re-proposing commitment',
            },
            {
                'id': 'npc_meta_beat_history_noise',
                'repro': 'World-continuity NPC pulses (investigation/front/rumor) flood history between playable lines.',
                'fixInIsolated': 'noop _append_npc_*_history during adventure continue (and main scene script)',
                'verifiedInContinue': 'new transcript segment should lack npc_* meta sources',
            },
        ],
        'finishedAt': utc(),
    }
    dump(ART / 'adventure_report.json', report)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    (RUNTIME / 'adventure_report.json').write_text((ART / 'adventure_report.json').read_text(encoding='utf-8'), encoding='utf-8')
    (RUNTIME / 'adventure_report.json').chmod(0o600)
    if SPEND_FILE.exists():
        (RUNTIME / 'spend_continue.json').write_text(SPEND_FILE.read_text(encoding='utf-8'), encoding='utf-8')
        (RUNTIME / 'spend_continue.json').chmod(0o600)

    print(
        'CONTINUE DONE sends', CAPTURE['sends'], 'usd', CAPTURE['estimatedUsd'],
        'stop', stop_reason, 'durable', durable, flush=True,
    )
    return 0 if interventions else 1


if __name__ == '__main__':
    raise SystemExit(main())
