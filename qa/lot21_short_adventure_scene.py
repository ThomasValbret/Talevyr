#!/usr/bin/env python3
"""Short two-player QA adventure: archives register before closing.

Authorization: gpt-6-luna / default, ceiling 0.10 USD, max 12 provider attempts.
Pilots are agents (not humans). No beta touch. Never prints secrets.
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
QA_ROOT = Path(tempfile.mkdtemp(prefix='talevyr-lot21-adventure-'))
ART = QA_ROOT / 'artifacts'
ART.mkdir(parents=True, exist_ok=True)
DB_PATH = QA_ROOT / 'game.sqlite'
REGIE_DB = QA_ROOT / 'regie.sqlite'
SPEND_FILE = QA_ROOT / 'spend.json'
RUNTIME = REPO / 'qa' / 'runtime' / 'lot21_adventure'

CEILING_USD = 0.10
MAX_SENDS = 12
MODEL = 'gpt-6-luna'
TIER = 'default'
MAX_OUT = 1000
SECRET_PATH = Path(os.environ.get('TALEVYR_OPENAI_SECRET_FILE') or '/opt/.keys')
CODE_SHA = os.environ.get('TALEVYR_APP_SHA') or '9b64464'
RUN_ID = uuid.uuid4().hex

os.environ['DB_PATH'] = str(DB_PATH)
os.environ['TALEVYR_REGIE_DB'] = str(REGIE_DB)
os.environ['TALEVYR_SERVER_PROFILE'] = 'rpg'
os.environ['TALEVYR_APP_SHA'] = CODE_SHA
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
from branch_demo.router import PlayBootstrapRequest
from branch_demo.session_authority import issue_capability, authority_snapshot
from branch_demo.generation_cost import normalize_generation_cost_policy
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


def player_view(client, sid, token, actor_id):
    r = client.get(
        f'/api/play/sessions/{sid}/view',
        params={'actorId': actor_id},
        headers={'X-Table-Capability': token},
    )
    assert r.status_code == 200, r.text
    return r.json()


def player_cc(client, sid, token, actor_id):
    r = client.get(
        f'/api/play/sessions/{sid}/canonical-consequences',
        params={'actorId': actor_id},
        headers={'X-Table-Capability': token},
    )
    assert r.status_code == 200, r.text
    return r.json()


def visible_texts(view_body: dict, limit: int = 8) -> list[str]:
    state = view_body.get('state') or {}
    hist = state.get('history') or []
    out = []
    for row in hist[-limit:]:
        if isinstance(row, dict) and row.get('text'):
            out.append(f"{row.get('speaker') or row.get('type')}: {row.get('text')}")
    return out


def known_ids(cc_body: dict) -> set[str]:
    records = ((cc_body.get('canonicalConsequences') or {}).get('records') or [])
    return {str(r.get('consequenceId') or '') for r in records if isinstance(r, dict)}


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
        if str(body.get('model') or '') != MODEL:
            # Policy may stamp model; force authorized model only.
            if body.get('model') in (None, ''):
                body['model'] = MODEL
            else:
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
        # Pre-send conservative estimate at out cap for this call.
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
        choices = response.get('choices') if isinstance(response.get('choices'), list) else []
        if choices:
            text = str(((choices[0] or {}).get('message') or {}).get('content') or '')
        call_row.update({
            'ok': True,
            'usage': usage,
            'measuredUsd': measured,
            'servedTier': response.get('service_tier'),
            'servedModel': response.get('model'),
            'textPreview': text[:240],
        })
        CAPTURE['calls'].append(call_row)
        dump(SPEND_FILE, {
            'estimatedUsd': CAPTURE['estimatedUsd'],
            'calls': CAPTURE['sends'],
            'ceilingUsd': CEILING_USD,
            'maxSends': MAX_SENDS,
            'status': 'completed' if not CAPTURE['uncertain'] else 'partial_uncertain',
            'callsDetail': CAPTURE['calls'],
            'updatedAt': utc(),
        })
        return response

    providers._post_json = gated_post  # type: ignore


def setup_scene(client) -> dict:
    created = engine.create_game_session(PlayBootstrapRequest(
        campaignName='Lot21 short adventure archives',
        humanPlayers=2, aiPlayers=0, language='fr',
        scenarioMode='generate', settingGenre='hard_science', gmMode='human_gm',
        stagedLaunch=True, waitForPlayers=True, managerCode='manager-5', joinCode='join-5',
        characterAuthorshipMode='ai_assisted_partial', playerBiographySubmissionMode='full_biography',
        seed=4211,
    ).model_dump())
    sid = created['sessionId']
    state = engine._load_session_state(sid)
    state['lobby']['phase'] = 'character_build'
    for t in (state.get('asyncPreparation') or {}).get('tasks', {}).values():
        if isinstance(t, dict):
            t.update(status='done', progress=1)
    persist(sid, state)

    def lobby(path, body, token=''):
        return client.post(f'/api/play/sessions/{sid}/lobby/{path}', json=body, headers={'X-Table-Capability': token})

    a = lobby('join', {'seatName': 'Kite', 'password': 'join-5'}); assert a.status_code == 200, a.text
    b = lobby('join', {'seatName': 'Soren', 'password': 'join-5'}); assert b.status_code == 200, b.text
    da, db = a.json(), b.json()
    for seat, tok in ((da['joinedSeatId'], da['playerCapability']['token']), (db['joinedSeatId'], db['playerCapability']['token'])):
        assert lobby('ready', {'seatId': seat, 'ready': True}, tok).status_code == 200
    auth = client.post(f'/api/play/sessions/{sid}/authorize-manager', json={'managerCode': 'manager-5'})
    assert auth.status_code == 200, auth.text
    adv = client.post(
        f'/api/play/sessions/{sid}/lobby/advance',
        json={'managerCode': '[redacted]', 'phase': 'in_play'},
        headers={'X-Table-Capability': auth.json()['operatorCapability']['token']},
    )
    assert adv.status_code == 200, adv.text

    alice_id, bob_id = da['joinedActorId'], db['joinedActorId']
    alice_tok, bob_tok = da['playerCapability']['token'], db['playerCapability']['token']

    state = engine._load_session_state(sid)
    # Rename humans for readable transcript.
    for human, name, role in (
        (engine._get_actor_by_id(state, alice_id), 'Kite Vale', 'négociatrice'),
        (engine._get_actor_by_id(state, bob_id), 'Soren Voss', 'archiviste de terrain'),
    ):
        human['name'] = name
        human['role'] = role
    npcs = state['actors'].get('npcs') or []
    if not npcs:
        raise RuntimeError('no_npc_in_bootstrap')
    npc = npcs[0]
    npc['name'] = 'Mira Quill'
    npc['role'] = 'greffière des archives'
    npc['temperament'] = 'pressée, correcte, protectrice du registre'
    loc = 'Archives du Relais'
    state['scene'].update({
        'location': loc,
        'objective': 'Obtenir un accès utile au registre avant la fermeture, sans forcer une seule solution.',
        'danger': 'La fermeture approche ; Mira doit emporter le registre.',
        'status': 'active', 'threat': 1, 'progress': 0, 'flowMode': 'free', 'clockTarget': 8,
    })
    state['config'].update(gmMode='ai_gm', language='fr')
    state['config']['clarificationPolicy'] = {'mode': 'deterministic_only'}
    state['config']['gameBehaviorPolicy'] = {
        'conversationResponseMode': 'recipient_first',
        'gmTurnPipeline': 'direct',
        'adjudicationMode': 'narrative_first',
    }
    state['provider'] = {'provider': 'openai', 'model': MODEL, 'apiKeyEnv': 'OPENAI_API_KEY'}
    policy = normalize_generation_cost_policy({})
    policy['canonicalization'] = {'mode': 'same_call_bounded', 'maxProposalsPerGmCall': 1, 'autoCommitGroundedShared': True}
    policy['live'] = {
        **(policy.get('live') or {}),
        'maxCallsPerTurn': 3,
        'maxCallsPerRound': 24,
        'maxRequestedTokensPerTurn': 9000,
        'maxProviderAttemptsPerRole': 1,
        'roleMaxTokens': {
            'gm_presenter': MAX_OUT,
            'npc_director': 700,
            'companion_director': 0,
            'narrator': 0,
            'rules_arbiter': 0,
        },
    }
    policy['phases'] = {
        role: {
            'model': MODEL, 'serviceTier': TIER, 'reasoningEffort': 'none',
            'maxOutputTokens': MAX_OUT if role == 'gm_presenter' else 700,
            'requestTimeoutSeconds': 90, 'acceptedWaitSeconds': None, 'onDeadline': 'hold',
            'maxAttempts': 1, 'fallbacks': [], 'method': 'on_demand_v1', 'version': 1,
            'preparedElements': 'enrich_existing_validated', 'structure': 'existing_engine_contract',
        }
        for role in ('gm_presenter', 'npc_director', 'companion_director', 'rules_arbiter')
    }
    state['config']['generationCostPolicy'] = policy
    state['generationCostPolicy'] = policy
    state['runtimeTurnState']['reactionWindow'] = {'open': False}
    runtime = state.get('directorRuntime') if isinstance(state.get('directorRuntime'), dict) else {}
    assignments = runtime.get('roleAssignments') if isinstance(runtime.get('roleAssignments'), dict) else {}
    for role in ('gm_presenter', 'npc_director', 'rules_arbiter', 'companion_director', 'narrator'):
        row = dict(assignments.get(role) or {})
        row.update({
            'provider': 'openai', 'model': MODEL, 'baseUrl': '', 'apiKeyEnv': 'OPENAI_API_KEY',
            'slotId': 'primary', 'controller': 'session_provider', 'pinned': True,
            'active': role in {'gm_presenter', 'npc_director'},
        })
        assignments[role] = row
    runtime['roleAssignments'] = assignments
    runtime['allocationMode'] = 'manual_pinned'
    runtime['warmRoles'] = ['gm_presenter', 'npc_director']
    state['directorRuntime'] = runtime
    ds = state.get('directorStack') if isinstance(state.get('directorStack'), dict) else {}
    routing = ds.get('providerRouting') if isinstance(ds.get('providerRouting'), dict) else {}
    routing.update({
        'mode': 'single_llm_multi_role',
        'providerPool': [{'id': 'primary', 'provider': 'openai', 'model': MODEL, 'apiKeyEnv': 'OPENAI_API_KEY'}],
        'perRoleSlot': {'gm_presenter': 'primary', 'npc_director': 'primary'},
    })
    ds['providerRouting'] = routing
    state['directorStack'] = ds
    for group in ('humans', 'npcs', 'aiPlayers'):
        for actor in state['actors'].get(group) or []:
            actor['currentLocation'] = loc
    # Opening without provider spend.
    state.setdefault('history', []).append({
        'type': 'gm', 'speaker': 'MJ',
        'text': (
            "Les Archives du Relais baissent déjà leurs volets. Mira Quill serre le registre officiel sous le bras : "
            "elle doit l’emporter avant la fermeture. Vous êtes encore dans la salle. Elle n’a pas le temps d’une longue audience, "
            "mais elle n’est pas hostile — seulement pressée et attachée à la procédure."
        ),
        'visibility': 'shared', 'actorIds': [], 'seatIds': [],
        'details': {'messageClass': 'opening_seed'}, 'source': 'operator_opening_seed',
    })
    persist(sid, state)

    op = issue_capability(sid, role='operator')['token']

    def op_commit(payload, cid):
        r = client.post(
            f'/api/play/sessions/{sid}/canonical-consequences',
            json=payload,
            headers={'X-Table-Capability': op, 'X-Command-Id': cid, 'X-Expected-Revision': str(authority_snapshot(sid)['revision'])},
        )
        assert r.status_code == 200, r.text

    op_commit({
        'family': 'location_state', 'consequenceId': 'archives-closing', 'visibility': 'shared',
        'summary': 'Les archives ferment bientôt ; le registre doit partir avec Mira.',
        'data': {
            'locationId': loc, 'label': 'Fermeture des archives', 'condition': 'closing_soon',
            'accessible': True, 'transformations': ['Volets en cours de descente'],
        },
    }, 'adv-seed-shared-closing')
    op_commit({
        'family': 'location_state', 'consequenceId': 'kite-quiet-exit', 'visibility': 'actors',
        'visibleActorIds': [alice_id],
        'summary': 'Kite sait que Mira préfère une sortie sans scandale.',
        'data': {
            'locationId': loc, 'label': 'Préférence de Mira (sortie calme)', 'condition': 'wants_quiet_exit',
            'accessible': True, 'transformations': ['Mira veut éviter le tumulte'],
        },
    }, 'adv-seed-private-kite')
    op_commit({
        'family': 'location_state', 'consequenceId': 'soren-copy-desk', 'visibility': 'actors',
        'visibleActorIds': [bob_id],
        'summary': 'Soren sait qu’un pupitre annexe peut produire une copie partielle.',
        'data': {
            'locationId': loc, 'label': 'Pupitre de copie annexe', 'condition': 'partial_copy_available',
            'accessible': True, 'transformations': ['Copie partielle possible au pupitre'],
        },
    }, 'adv-seed-private-soren')
    # Do not pre-seed an offered commitment with fixed terms: a later player offer
    # with different wording is rejected as commitment_terms_changed.

    return {
        'sid': sid,
        'aliceId': alice_id,
        'bobId': bob_id,
        'aliceToken': alice_tok,
        'bobToken': bob_tok,
        'npcId': npc['id'],
        'npcName': npc['name'],
    }


class AgentPilot:
    """Agent pilot: sees only its actor view + public/known facts. No MJ secrets."""

    def __init__(self, name: str, actor_id: str, token: str, style: str):
        self.name = name
        self.actor_id = actor_id
        self.token = token
        self.style = style  # kite | soren
        self.done_steps: set[str] = set()

    def decide(self, client, sid, npc_id: str, npc_name: str) -> dict | None:
        view = player_view(client, sid, self.token, self.actor_id)
        cc = player_cc(client, sid, self.token, self.actor_id)
        texts = '\n'.join(visible_texts(view)).casefold()
        ids = known_ids(cc)
        # Stop if budget nearly spent: caller checks; pilot just chooses.
        if self.style == 'kite':
            return self._kite(texts, ids, npc_id, npc_name)
        return self._soren(texts, ids, npc_id, npc_name)

    def _kite(self, texts, ids, npc_id, npc_name):
        # Diplomatic: open talk, then negotiate quiet exit if private knowledge available.
        if 'open' not in self.done_steps:
            self.done_steps.add('open')
            return {
                'text': f"Bonsoir {npc_name}. Nous voyons que vous devez partir avec le registre. Avant la fermeture, pouvons-nous parler une minute sans vous retarder ?",
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': npc_id,
                'intent': 'open_dialogue',
            }
        if 'kite-quiet-exit' in ids and 'offer' not in self.done_steps:
            self.done_steps.add('offer')
            return {
                'text': (
                    "Je m’engage à vous aider à sortir calmement, sans tumulte, aujourd’hui seulement, "
                    "si vous nous accordez une consultation limitée du registre avant la fermeture, sans l’emporter."
                ),
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': npc_id,
                'intent': 'personal_offer_quiet_handoff',
            }
        if 'ask_terms' not in self.done_steps and ('copie' in texts or 'consult' in texts or 'accord' in texts or 'regarde' in texts):
            self.done_steps.add('ask_terms')
            return {
                'text': "Quelles pages exactes pouvez-vous nous laisser consulter, et sous quel délai avant que vous partiez ?",
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': npc_id,
                'intent': 'clarify_terms',
            }
        if 'close' not in self.done_steps:
            self.done_steps.add('close')
            return {
                'text': "Nous respectons votre départ. Confirmez seulement ce qui reste acquis pour nous avant que les volets tombent.",
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': npc_id,
                'intent': 'confirm_outcome',
            }
        return None

    def _soren(self, texts, ids, npc_id, npc_name):
        # Practical: listen, then pursue partial copy if known, else support negotiation.
        if 'observe' not in self.done_steps:
            self.done_steps.add('observe')
            return {
                'text': "Je reste en retrait et j’observe le registre et les issues, sans toucher quoi que ce soit pour l’instant.",
                'expressionClass': 'roleplay_utterance',
                'intent': 'observe',
            }
        if 'soren-copy-desk' in ids and 'copy' not in self.done_steps:
            self.done_steps.add('copy')
            return {
                'text': (
                    f"{npc_name}, s’il est impossible d’emporter le registre, autorisez-vous une copie partielle au pupitre annexe "
                    "avant votre départ — seulement les feuillets utiles à notre vérification ?"
                ),
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': npc_id,
                'intent': 'request_partial_copy',
            }
        if 'support' not in self.done_steps:
            self.done_steps.add('support')
            return {
                'text': "Si une consultation limitée est accordée, je peux noter exactement ce qui est montré, sans élargir la demande.",
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': npc_id,
                'intent': 'support_limited_consult',
            }
        if 'copy_act' not in self.done_steps and ('pupitre' in texts or 'feuillets' in texts or 'copie' in texts):
            self.done_steps.add('copy_act')
            return {
                'text': (
                    "Je réalise maintenant, au pupitre annexe et sous votre désignation, la copie partielle des seuls feuillets "
                    "autorisés — Enceinte antiradiation et entrée liée à l’objet réapparu — sans emporter le registre."
                ),
                'expressionClass': 'declared_intent',
                'intent': 'perform_partial_copy',
            }
        if 'wrap' not in self.done_steps:
            self.done_steps.add('wrap')
            return {
                'text': "Avant que vous partiez, confirmez que la copie partielle désignée est bien ce que nous emportons comme trace.",
                'expressionClass': 'roleplay_utterance',
                'addressedToActorId': npc_id,
                'intent': 'last_ask',
            }
        return None


def extract_transcript(state: dict) -> list[dict]:
    rows = []
    for h in state.get('history') or []:
        if not isinstance(h, dict) or not h.get('text'):
            continue
        rows.append({
            'speaker': h.get('speaker') or h.get('type'),
            'type': h.get('type'),
            'text': str(h.get('text') or '')[:600],
            'source': h.get('source') or (h.get('details') or {}).get('providerSource'),
        })
    return rows


def summarize_consequences(state: dict) -> dict:
    ledger = (state.get('canonicalConsequenceLedger') or {}).get('records') or {}
    interesting = {}
    for key, row in ledger.items():
        if not isinstance(row, dict):
            continue
        fam = str(row.get('family') or '')
        cid = str(row.get('consequenceId') or '')
        if fam in {'commitment', 'possession', 'relationship', 'location_state'} or cid in {
            'quiet-handoff', 'archives-closing', 'kite-quiet-exit', 'soren-copy-desk'
        }:
            interesting[key] = {
                'family': fam,
                'consequenceId': cid,
                'value': deepcopy(row.get('value') or {}),
                'visibility': row.get('visibility'),
            }
    return interesting


def main() -> int:
    meta = {
        'runId': RUN_ID,
        'codeSha': CODE_SHA,
        'qaRoot': str(QA_ROOT),
        'ceilingUsd': CEILING_USD,
        'maxSends': MAX_SENDS,
        'model': MODEL,
        'serviceTier': TIER,
        'pilots': 'agents',
        'startedAt': utc(),
    }
    dump(ART / 'meta_start.json', meta)
    print('QA_ROOT', QA_ROOT, flush=True)

    if not SECRET_PATH.is_file():
        dump(ART / 'abort.json', {'reason': 'missing_secret'})
        return 2
    secret = SECRET_PATH.read_text().strip()
    if not secret.startswith('sk-') or 'SYNTHETIC' in secret:
        dump(ART / 'abort.json', {'reason': 'bad_secret_shape'})
        return 2

    init_db()
    engine.start_async_preparation_worker = lambda *_: None  # type: ignore
    engine._tick_async_preparation_state = lambda *a, **k: False  # type: ignore
    # Dampen automatic NPC meta-beats that flood the table without player choice.
    for name in (
        '_append_npc_revisit_history', '_append_npc_beat_history', '_append_npc_investigation_history',
        '_append_npc_group_history', '_append_npc_front_history', '_append_npc_relation_propagation_history',
        '_append_npc_investigation_scene_history', '_append_npc_front_conflict_history',
        '_append_npc_witness_contradiction_history', '_append_npc_coalition_history', '_append_npc_rumor_history',
    ):
        if hasattr(engine, name):
            setattr(engine, name, lambda *a, **k: None)
    client = TestClient(app)
    ctx = setup_scene(client)
    dump(ART / 'scene_setup.json', {
        'sid': ctx['sid'],
        'npc': ctx['npcName'],
        'pilots': [
            {'name': 'Kite Vale', 'kind': 'agent', 'actorId': ctx['aliceId']},
            {'name': 'Soren Voss', 'kind': 'agent', 'actorId': ctx['bobId']},
        ],
        'opening': 'Archives closing; Mira must leave with register; multiple approaches open.',
    })

    install_budget_transport()
    os.environ['OPENAI_API_KEY'] = secret
    os.environ['TALEVYR_INFERENCE_PAUSED'] = '0'
    providers.call_chat_provider = providers.call_chat_provider  # ensure real
    engine.call_chat_provider = lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw)

    kite = AgentPilot('Kite Vale', ctx['aliceId'], ctx['aliceToken'], 'kite')
    soren = AgentPilot('Soren Voss', ctx['bobId'], ctx['bobToken'], 'soren')
    order = [kite, soren, kite, soren, kite, soren, kite]
    interventions = []
    stop_reason = 'completed_plan'

    try:
        for i, pilot in enumerate(order, 1):
            if CAPTURE['sends'] >= MAX_SENDS or CAPTURE['estimatedUsd'] >= CEILING_USD:
                stop_reason = 'ceiling_reached_before_action'
                break
            decision = pilot.decide(client, ctx['sid'], ctx['npcId'], ctx['npcName'])
            if not decision:
                continue
            body = {
                'actorId': pilot.actor_id,
                'text': decision['text'],
                'expressionClass': decision.get('expressionClass') or 'roleplay_utterance',
            }
            if decision.get('addressedToActorId'):
                body['addressedToActorId'] = decision['addressedToActorId']
            sends_before = CAPTURE['sends']
            try:
                r = command(client, ctx['sid'], pilot.token, 'action', body)
            except Exception as exc:
                interventions.append({
                    'n': i, 'pilot': pilot.name, 'kind': 'agent', 'intent': decision.get('intent'),
                    'text': decision['text'], 'error': regie.clean_technical_error(str(exc))[:400],
                    'sendsBefore': sends_before, 'sendsAfter': CAPTURE['sends'],
                })
                stop_reason = 'action_exception'
                CAPTURE['uncertain'] = True
                break
            interventions.append({
                'n': i, 'pilot': pilot.name, 'kind': 'agent', 'intent': decision.get('intent'),
                'text': decision['text'], 'http': r.status_code,
                'sendsBefore': sends_before, 'sendsAfter': CAPTURE['sends'],
                'spendUsd': CAPTURE['estimatedUsd'],
            })
            if r.status_code != 200:
                stop_reason = f'http_{r.status_code}'
                break
            if CAPTURE['uncertain']:
                stop_reason = 'uncertain_provider_result'
                break
            if CAPTURE['sends'] >= MAX_SENDS or CAPTURE['estimatedUsd'] >= CEILING_USD * 0.95:
                stop_reason = 'ceiling_near_or_reached'
                break
    finally:
        os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
        os.environ.pop('OPENAI_API_KEY', None)

    state = engine._load_session_state(ctx['sid'])
    transcript = extract_transcript(state)
    consequences = summarize_consequences(state)
    # Durable consequence check: commitment activated, possession, or material location change.
    durable = []
    for key, row in consequences.items():
        val = row.get('value') or {}
        fam = row.get('family')
        cid = row.get('consequenceId')
        if fam == 'commitment' and str(val.get('status') or '') in {'active', 'fulfilled'}:
            durable.append({'kind': 'commitment', 'id': cid, 'status': val.get('status'), 'text': val.get('text'), 'limits': val.get('limits')})
        if fam == 'possession':
            durable.append({'kind': 'possession', 'id': cid, 'value': val})
        if fam == 'location_state' and cid not in {'kite-quiet-exit', 'soren-copy-desk'} and str(val.get('condition') or '') not in {'closing_soon', 'wants_quiet_exit', 'partial_copy_available', ''}:
            durable.append({'kind': 'location_state', 'id': cid, 'condition': val.get('condition'), 'label': val.get('label')})
        if fam == 'location_state' and any(tok in str(val).casefold() for tok in ('copie', 'copy', 'consult', 'feuillet')):
            durable.append({'kind': 'location_state', 'id': cid, 'condition': val.get('condition'), 'label': val.get('label')})
    quiet_status = next((d.get('status') for d in durable if d.get('kind') == 'commitment'), None)

    # If commitment stayed offered but players negotiated copy language into history, still report state.
    report = {
        'runId': RUN_ID,
        'codeSha': CODE_SHA,
        'qaRoot': str(QA_ROOT),
        'sessionId': ctx['sid'],
        'pilots': 'agents',
        'model': MODEL,
        'serviceTier': TIER,
        'stopReason': stop_reason,
        'providerAttempts': CAPTURE['sends'],
        'estimatedUsd': CAPTURE['estimatedUsd'],
        'costBasis': 'Lot21 default barème on reported usage (estimate, not invoice)',
        'uncertainFinance': CAPTURE['uncertain'],
        'calls': CAPTURE['calls'],
        'interventions': interventions,
        'transcript': transcript,
        'npc': ctx['npcName'],
        'consequences': consequences,
        'durableObserved': durable,
        'quietHandoffStatus': quiet_status,
        'finishedAt': utc(),
    }
    dump(ART / 'adventure_report.json', report)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    for name in ('adventure_report.json',):
        (RUNTIME / name).write_text((ART / name).read_text(encoding='utf-8'), encoding='utf-8')
        (RUNTIME / name).chmod(0o600)
    if SPEND_FILE.exists():
        (RUNTIME / 'spend.json').write_text(SPEND_FILE.read_text(encoding='utf-8'), encoding='utf-8')
        (RUNTIME / 'spend.json').chmod(0o600)

    print('DONE sends', CAPTURE['sends'], 'usd', CAPTURE['estimatedUsd'], 'stop', stop_reason, 'durable', durable, flush=True)
    return 0 if interventions else 1


if __name__ == '__main__':
    raise SystemExit(main())
