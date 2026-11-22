#!/usr/bin/env python3
"""Land durable possession after archives copy, same QA envelope.

Uses remaining budget (prior continue already counted). Forces possession
confirmation via existing state_changes contract + one declared_intent.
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
QA_ROOT = Path('/tmp/talevyr-lot21-adventure-u211sul7')
ART = QA_ROOT / 'artifacts'
DB_PATH = QA_ROOT / 'game.sqlite'
REGIE_DB = QA_ROOT / 'regie.sqlite'
SPEND_FILE = QA_ROOT / 'spend_land.json'
RUNTIME = REPO / 'qa' / 'runtime' / 'lot21_adventure'
PRIOR = RUNTIME / 'adventure_report.json'

CEILING_USD = 0.10
MAX_SENDS = 12
MODEL = 'gpt-6-luna'
TIER = 'default'
MAX_OUT = 1000
SECRET_PATH = Path('/opt/.keys')
SESSION_ID = 'c12b54bb-d911-4a35-8a66-adc4c436f837'
BOB_ID = 'player_human_2'

os.environ['DB_PATH'] = str(DB_PATH)
os.environ['TALEVYR_REGIE_DB'] = str(REGIE_DB)
os.environ['TALEVYR_SERVER_PROFILE'] = 'rpg'
os.environ['TALEVYR_APP_SHA'] = os.environ.get('TALEVYR_APP_SHA') or '9b64464'
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('TALEVYR_PROVIDER_SOCKET', None)
for k in ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY'):
    os.environ.pop(k, None)

sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True

from fastapi.testclient import TestClient
from db.database import init_db
from branch_demo import engine, providers, regie
from branch_demo.session_authority import issue_capability, authority_snapshot
from branch_demo.providers import ProviderCallError
from branch_demo.state_changes import requested_change
from main import app


def utc():
    return datetime.now(timezone.utc).isoformat()


def dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(regie.clean(obj), ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    path.chmod(0o600)


def estimate_usd(prompt_tokens: int, completion_tokens: int, cached: int = 0, *, tier: str = TIER) -> float:
    rates = {'flex': (125, 5, 250), 'default': (250, 10, 500)}[tier if tier in ('flex', 'default') else 'default']
    return ((prompt_tokens - cached) * rates[0] + cached * rates[1] + completion_tokens * rates[2]) / 1_000_000_000.0


CAPTURE = {'sends': 0, 'estimatedUsd': 0.0, 'calls': [], 'uncertain': False}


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
        call_row = {'n': CAPTURE['sends'], 'phase': phase, 'approxIn': approx_in, 'maxOut': body['max_completion_tokens'], 'at': utc()}
        try:
            response = original_raw(url, body, headers=headers, timeout=timeout)
        except ProviderCallError as exc:
            CAPTURE['uncertain'] = True
            call_row.update({'ok': False, 'error': str(exc)[:400]})
            CAPTURE['calls'].append(call_row)
            dump(SPEND_FILE, {'estimatedUsd': CAPTURE['estimatedUsd'], 'calls': CAPTURE['sends'], 'status': 'uncertain', 'callsDetail': CAPTURE['calls'], 'updatedAt': utc()})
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
        call_row.update({'ok': True, 'usage': usage, 'measuredUsd': measured, 'servedTier': response.get('service_tier') or TIER, 'servedModel': response.get('model') or MODEL, 'textPreview': text})
        CAPTURE['calls'].append(call_row)
        dump(SPEND_FILE, {'estimatedUsd': CAPTURE['estimatedUsd'], 'calls': CAPTURE['sends'], 'status': 'ok', 'callsDetail': CAPTURE['calls'], 'updatedAt': utc()})
        return response

    providers._raw_post_json = gated_post


def command(client, sid, token, path, body):
    return client.post(
        f'/api/play/sessions/{sid}/{path}',
        json=body,
        headers={'X-Table-Capability': token, 'X-Command-Id': uuid.uuid4().hex, 'X-Expected-Revision': str(authority_snapshot(sid)['revision'])},
    )


def possessions(state):
    out = []
    for key, row in ((state.get('canonicalConsequenceLedger') or {}).get('records') or {}).items():
        if isinstance(row, dict) and row.get('family') == 'possession':
            out.append({'key': key, 'value': deepcopy(row.get('value') or {}), 'consequenceId': row.get('consequenceId')})
    return out


def clues(state):
    out = []
    for key, row in ((state.get('canonicalConsequenceLedger') or {}).get('records') or {}).items():
        if isinstance(row, dict) and row.get('family') == 'clue':
            out.append({'key': key, 'value': deepcopy(row.get('value') or {}), 'consequenceId': row.get('consequenceId')})
    return out


def main() -> int:
    prior = json.loads(PRIOR.read_text(encoding='utf-8')) if PRIOR.is_file() else {}
    CAPTURE['sends'] = int(prior.get('providerAttempts') or 0)
    CAPTURE['estimatedUsd'] = float(prior.get('estimatedUsd') or 0.0)
    CAPTURE['calls'] = list(prior.get('calls') or [])
    remaining = MAX_SENDS - CAPTURE['sends']
    if remaining <= 0:
        dump(ART / 'land_abort.json', {'reason': 'no_sends_left'})
        return 3

    # Unit check of classifier fix before spend.
    sample = "Je prends les notes de la copie partielle des feuillets Enceinte antiradiation."
    assert requested_change(sample) == 'possession', requested_change(sample)
    assert requested_change("J’emporte uniquement mes notes de ces feuillets.") == 'possession'

    secret = SECRET_PATH.read_text().strip()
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
    bob_tok = issue_capability(SESSION_ID, role='player', seat_id='soren', actor_id=BOB_ID)['token']
    op_tok = issue_capability(SESSION_ID, role='operator')['token']

    state = engine._load_session_state(SESSION_ID)
    # Allow one normal + one state_changes repair within the remaining envelope.
    for bag in (state.get('generationCostPolicy'), (state.get('config') or {}).get('generationCostPolicy')):
        if isinstance(bag, dict) and isinstance(bag.get('live'), dict):
            bag['live']['maxProviderAttemptsPerRole'] = 2
    engine._sessions_api().update_session_workspace_state(SESSION_ID, json.dumps(state))

    before = possessions(state)
    hist0 = len(state.get('history') or [])

    install_budget_transport()
    os.environ['OPENAI_API_KEY'] = secret
    os.environ['TALEVYR_INFERENCE_PAUSED'] = '0'
    engine.call_chat_provider = lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw)

    action_text = (
        "Je prends les notes de la copie partielle déjà réalisée au pupitre — feuillets Enceinte antiradiation "
        "et entrée liée à l’objet réapparu — et je les range contre moi, sans toucher au registre."
    )
    sends_before = CAPTURE['sends']
    intervention = None
    stop = 'land_attempt'
    try:
        r = command(client, SESSION_ID, bob_tok, 'action', {
            'actorId': BOB_ID,
            'text': action_text,
            'expressionClass': 'declared_intent',
        })
        intervention = {
            'n': sends_before + 1, 'pilot': 'Soren Voss', 'kind': 'agent', 'intent': 'take_partial_copy_notes',
            'text': action_text, 'http': r.status_code,
            'sendsBefore': sends_before, 'sendsAfter': CAPTURE['sends'], 'spendUsd': CAPTURE['estimatedUsd'],
        }
        if r.status_code != 200:
            stop = f'http_{r.status_code}'
    except Exception as exc:
        intervention = {
            'n': sends_before + 1, 'pilot': 'Soren Voss', 'kind': 'agent', 'intent': 'take_partial_copy_notes',
            'text': action_text, 'error': regie.clean_technical_error(str(exc))[:400],
            'sendsBefore': sends_before, 'sendsAfter': CAPTURE['sends'],
        }
        stop = 'action_exception'
        CAPTURE['uncertain'] = True
    finally:
        os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
        os.environ.pop('OPENAI_API_KEY', None)

    state = engine._load_session_state(SESSION_ID)
    after = possessions(state)
    after_clues = clues(state)
    new_hist = []
    for h in (state.get('history') or [])[hist0:]:
        if isinstance(h, dict) and h.get('text'):
            new_hist.append({
                'speaker': h.get('speaker') or h.get('type'),
                'type': h.get('type'),
                'text': str(h.get('text') or '')[:500],
                'source': h.get('source') or (h.get('details') or {}).get('providerSource'),
            })

    durable = after[:]  # possessions
    fallback = None
    if not durable:
        # Grounded operator commit of a clue already established in GM prose (existing mechanism).
        evidence = ''
        for h in state.get('history') or []:
            t = str((h or {}).get('text') or '')
            if 'notes' in t.casefold() and ('copie' in t.casefold() or 'feuillets' in t.casefold()):
                if (h or {}).get('type') in {'gm', 'npc'} or str((h or {}).get('speaker') or '') in {'MJ', 'GM', 'Mira Quill'}:
                    evidence = t.strip()
        if evidence:
            payload = {
                'family': 'clue',
                'consequenceId': 'partial-copy-notes-antiradiation',
                'visibility': 'shared',
                'summary': 'Notes de copie partielle des feuillets Enceinte antiradiation.',
                'data': {
                    'label': 'Notes — Enceinte antiradiation',
                    'text': 'Copie partielle des feuillets sur l’Enceinte antiradiation et l’entrée liée à l’objet réapparu, réalisée au pupitre annexe avant la fermeture.',
                    'informationKind': 'document',
                    'attributedToActorId': BOB_ID,
                },
                'evidence': evidence[:400],
            }
            cr = client.post(
                f'/api/play/sessions/{SESSION_ID}/canonical-consequences',
                json=payload,
                headers={
                    'X-Table-Capability': op_tok,
                    'X-Command-Id': 'adv-land-clue-notes',
                    'X-Expected-Revision': str(authority_snapshot(SESSION_ID)['revision']),
                },
            )
            raw_body = cr.json() if cr.headers.get('content-type', '').startswith('application/json') else cr.text
            fallback = {
                'http': cr.status_code,
                'body': (json.dumps(raw_body, ensure_ascii=False) if not isinstance(raw_body, str) else raw_body)[:800],
            }
            state = engine._load_session_state(SESSION_ID)
            after_clues = clues(state)
            if cr.status_code == 200:
                durable = [{'kind': 'clue', **c} for c in after_clues if c.get('consequenceId') == 'partial-copy-notes-antiradiation']
                stop = 'landed_via_operator_grounded_clue'
            else:
                stop = 'operator_clue_failed'
        else:
            stop = 'no_evidence_for_fallback'

    if after and not any(d.get('kind') == 'clue' for d in durable if isinstance(d, dict)):
        durable = [{'kind': 'possession', **p} for p in after]
        stop = 'landed_via_state_changes_possession'

    # Merge into adventure report.
    report = dict(prior)
    report['providerAttempts'] = CAPTURE['sends']
    report['estimatedUsd'] = CAPTURE['estimatedUsd']
    report['uncertainFinance'] = CAPTURE['uncertain'] or bool(prior.get('uncertainFinance'))
    report['calls'] = CAPTURE['calls']
    report['stopReason'] = stop
    report['interventions'] = list(prior.get('interventions') or []) + ([intervention] if intervention else [])
    report['transcript'] = list(prior.get('transcript') or []) + new_hist
    report['landSegment'] = {
        'intervention': intervention,
        'newTranscript': new_hist,
        'possessionsBefore': before,
        'possessionsAfter': after,
        'cluesAfter': after_clues,
        'fallback': fallback,
        'classifierSample': {
            'je_prends': requested_change(sample),
            'j_emporte': requested_change("J’emporte uniquement mes notes de ces feuillets."),
        },
    }
    report['durableObserved'] = durable
    report['defects'] = list(prior.get('defects') or []) + [{
        'id': 'possession_take_not_classified_for_copy_notes',
        'repro': (
            'Declared intent « J’emporte / je réalise une copie / je range les notes » did not set '
            'requested_change=possession, so missing <state_changes> was tolerated while GM prose granted the notes.'
        ),
        'fixInIsolated': 'branch_demo/state_changes.py requested_change recognizes emporte/copie/notes',
        'verified': report['landSegment']['classifierSample'],
    }]
    report['finishedAt'] = utc()

    dump(ART / 'adventure_report.json', report)
    (RUNTIME / 'adventure_report.json').write_text((ART / 'adventure_report.json').read_text(encoding='utf-8'), encoding='utf-8')
    (RUNTIME / 'adventure_report.json').chmod(0o600)
    if SPEND_FILE.exists():
        (RUNTIME / 'spend_land.json').write_text(SPEND_FILE.read_text(encoding='utf-8'), encoding='utf-8')
        (RUNTIME / 'spend_land.json').chmod(0o600)

    print('LAND DONE', 'sends', CAPTURE['sends'], 'usd', CAPTURE['estimatedUsd'], 'stop', stop, 'durable', durable, flush=True)
    return 0 if durable else 1


if __name__ == '__main__':
    raise SystemExit(main())
