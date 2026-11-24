#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DB = Path('/tmp/graphwrite_rpg_v293_multi_genre_playtest.db')
DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from db.database import init_db
import branch_demo.engine as engine

init_db()

CASES = [
    {
        'id': 'investigation_horror_realistic',
        'gameTypes': ['investigation', 'horror'], 'settingGenre': 'realistic', 'era': 'industrial',
        'aiPlayers': 2,
        'humanActions': [
            'Je vérifie les horaires et les registres plutôt que de suivre la première accusation.',
            'Je quitte volontairement la piste principale et vais interroger quelqu’un qui n’était pas présenté comme contact central.',
            'Je reviens sur une conséquence de nos propres questions : qui a eu le temps de déplacer ou corriger une preuve depuis notre arrivée ?',
        ],
        'aiFreeform': [
            'examine méthodiquement les traces matérielles et compare les horaires avant de conclure.',
            'questionne un témoin sur une contradiction précise plutôt que de lui demander toute la vérité.',
            'fouille les archives secondaires pour retrouver ce qui a été corrigé après coup.',
            'suit une piste latérale sans abandonner les hypothèses concurrentes.',
        ],
    },
    {
        'id': 'fantasy_adventure',
        'gameTypes': ['adventure'], 'settingGenre': 'fantasy', 'era': 'medieval',
        'aiPlayers': 3,
        'humanActions': [
            'Je ne fonce pas vers le site : je cherche d’abord pourquoi le convoi rival a été attaqué.',
            'Je propose de négocier avec les habitants au lieu de poursuivre immédiatement la route la plus courte.',
            'Je choisis le passage que nos propres observations rendent plausible, même s’il n’était pas la voie évidente au départ.',
        ],
        'structuredPreferences': ['search', 'sneak', 'assist', 'protect', 'study', 'move', 'maneuver'],
    },
    {
        'id': 'cyberpunk',
        'gameTypes': ['adventure'], 'settingGenre': 'cyberpunk', 'era': 'near_future',
        'aiPlayers': 2,
        'humanActions': [
            'Je refuse de suivre immédiatement le compte fantôme et vérifie d’abord qui paie l’infrastructure qui efface les logs.',
            'Je prends contact avec un intermédiaire du quartier plutôt que d’attaquer le réseau de front.',
            'Je profite de la réaction de la sécurité pour suivre le changement de topologie plutôt que l’objectif apparent.',
        ],
        'structuredPreferences': ['observe', 'study', 'sneak', 'assist', 'protect', 'interact', 'move'],
    },
]

reports = []

for case_index, case in enumerate(CASES):
    actor_counts: dict[str, int] = {}
    gm_prompts: list[str] = []
    gm_public: list[str] = []
    counters = {'structured_prompts': 0}

    def provider(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        if '[CLARITY_GATE' in prompt:
            return {'text': '{"status":"clear","confidence":0.99,"canonical_intent":"","question":"","reason":"clair"}', 'provider': 'qa', 'model': 'qa'}

        if 'Actor:' in prompt and ('Return one short third-person action line only' in prompt or 'Structured turn:' in prompt):
            match = re.search(r'(?m)^Actor:\s*([^\n]+)', prompt)
            actor = match.group(1).strip() if match else 'PJ IA'
            actor_counts[actor] = actor_counts.get(actor, 0) + 1
            idx = actor_counts[actor] - 1
            if 'Structured turn:' in prompt:
                counters['structured_prompts'] += 1
                legal = re.findall(r'^- ([a-z_]+):', prompt, re.M)
                prefs = case.get('structuredPreferences') or ['search', 'sneak', 'assist', 'protect', 'study', 'move']
                rotated = list(prefs[idx % len(prefs):]) + list(prefs[:idx % len(prefs)])
                action = next((item for item in rotated if item in legal), legal[0] if legal else 'freeform')
                target = ''
                if action in {'assist', 'protect'}:
                    target_line = re.search(r'Known target ids:\s*([^\n]+)', prompt)
                    pairs = re.findall(r'([\w_-]+)=([^,]+)', target_line.group(1) if target_line else '')
                    target = next((aid for aid, _ in pairs if aid.startswith('ai_') and actor.lower() not in aid.lower()), '')
                    if not target and pairs:
                        target = pairs[0][0]
                text = f'{actor} choisit {action} parce que cela répond à la situation actuelle plutôt qu’à un plan pré-écrit.'
                return {'text': f'ACTION: {action}\nTARGET: {target}\nTEXT: {text}', 'provider': 'qa', 'model': 'qa'}

            options = case['aiFreeform']
            line = options[idx % len(options)]
            return {'text': f'{actor} {line}', 'provider': 'qa', 'model': 'qa'}

        # Live GM beat. The scripted provider is deliberately conservative: it
        # uses one surfaced handle, never the hidden truth, and follows the
        # current action even when it leaves the obvious lane.
        gm_prompts.append(prompt)
        action_match = re.search(r'(?m)^Action:\s*(.*)$', prompt)
        action = action_match.group(1).strip() if action_match else ''
        handle_match = re.search(r'handles=(.*?)(?:\. Use at most|\n)', prompt, re.S)
        handles = [item.strip() for item in (handle_match.group(1).split('|') if handle_match else []) if item.strip()]
        handle = handles[0] if handles else ''
        branch = 'Le MJ suit la bifurcation choisie par le groupe et laisse l’ancienne piste en réserve.' if any(token in action.lower() for token in ('quitte', 'refuse', 'plutôt', 'plutot', 'au lieu')) else 'Le MJ répond directement à la méthode choisie.'
        detail = f' Un élément déjà préparé devient pertinent sans imposer une route : {handle[:180]}' if handle else ''
        public = f'{branch}{detail} La conséquence modifie concrètement la situation et conserve au moins deux prises plausibles pour la suite. Que faites-vous ?'
        gm_public.append(public)
        return {'text': public, 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', provider):
        roster = []
        for idx in range(case['aiPlayers']):
            roster.append({
                'id': f"ai_{case['id']}_{idx+1}", 'name': f"PJ-{case_index+1}.{idx+1}",
                'role': ['investigator', 'scout', 'medic'][idx % 3],
                'temperament': ['prudent', 'audacieux', 'méthodique'][idx % 3],
                'privateObjective': f"Préserver son objectif personnel {idx+1} sans confondre coopération et obéissance.",
            })
        created = engine.create_game_session({
            'campaignName': f"v293 {case['id']}", 'humanPlayers': 1, 'aiPlayers': case['aiPlayers'],
            'aiCharacterRoster': roster, 'npcEnabled': False, 'gmMode': 'ai_gm', 'stagedLaunch': False,
            'provider': 'ollama', 'model': 'qa-model', 'providerValidationOk': True,
            'generationCostPolicy': {'profile': 'economy'}, 'scenarioMode': 'generate',
            'gameTypes': case['gameTypes'], 'settingGenre': case['settingGenre'], 'era': case['era'],
            'language': 'fr', 'seed': 29300 + case_index,
            'customPromptBundle': {'sceneStats': {'clockTarget': 40}},
        })
        sid = created['sessionId']
        turns = []
        human_idx = 0
        guard = 0
        while len(turns) < 11 and guard < 140:
            guard += 1
            state = engine.get_game_session(sid)['state']
            turn_state = state.get('runtimeTurnState') if isinstance(state.get('runtimeTurnState'), dict) else {}
            reaction = turn_state.get('reactionWindow') if isinstance(turn_state.get('reactionWindow'), dict) else {}
            if reaction.get('open'):
                engine.submit_reaction(sid, {'skip': True})
                continue
            actor_id = str(turn_state.get('activeActorId') or '')
            actor = engine._get_actor_by_id(state, actor_id) or {}
            if not actor_id:
                break
            before = int(state.get('turn') or 0)
            if actor.get('type') == 'human':
                text = case['humanActions'][human_idx % len(case['humanActions'])]
                human_idx += 1
                result = engine.submit_action(sid, {
                    'actorId': actor_id, 'actionId': 'freeform', 'expressionClass': 'declared_intent', 'text': text,
                })
                state_after = result['state']
                pending = list((((state_after.get('rollArbitration') or {}).get('pendingRequests')) or []))
                request = next((row for row in pending if isinstance(row, dict) and str(row.get('actorId') or '') == actor_id and str(row.get('visibility') or 'public') == 'public'), None)
                if request:
                    result = engine.roll_dice_on_table(
                        sid, formula=str(request.get('formula') or '1d20'), actor_id=actor_id,
                        label=str(request.get('label') or 'action'), share_to_history=True,
                        visibility='public', request_id=str(request.get('id') or ''),
                    )
                state_after = result['state']
            else:
                result = engine.advance_ai_table(sid, steps=1)
                state_after = result['state']
            after = int(state_after.get('turn') or 0)
            if after <= before:
                turns.append({'actor': actor.get('name'), 'stalled': True})
                break
            last = state_after.get('lastResolution') if isinstance(state_after.get('lastResolution'), dict) else {}
            turns.append({
                'actor': str(actor.get('name') or ''), 'type': str(actor.get('type') or ''),
                'action': str(last.get('actionKind') or ''),
                'round': int(((state_after.get('runtimeTurnState') or {}).get('round') or 0)),
            })

        final = engine.get_game_session(sid)['state']
        prepared = final.get('preparedScenario') if isinstance(final.get('preparedScenario'), dict) else {}
        participation: dict[str, int] = {}
        for row in turns:
            participation[row.get('actor') or '?'] = participation.get(row.get('actor') or '?', 0) + 1
        opening_rows = [row for row in (final.get('history') or []) if isinstance(row, dict) and row.get('source') == 'opening_scene_frame']
        opening = str((opening_rows[0] if opening_rows else {}).get('text') or '')
        truth = str(prepared.get('hiddenTruth') or '')
        public_blob = '\n'.join(gm_public)
        lead_views = [str(row.get('playerView') or '') for row in (prepared.get('leadWeb') or []) if isinstance(row, dict)]
        surfaced_leads = sum(1 for lead in lead_views if lead and lead[:80] in public_blob)
        # A human departure from the obvious lane should be followed, not refused.
        branch_followed = any('suit la bifurcation' in text for text in gm_public)
        report = {
            'case': case['id'], 'rules': str((((final.get('content') or {}).get('ruleset') or {}).get('id') or '')),
            'turnCount': len(turns), 'stalls': sum(1 for row in turns if row.get('stalled')),
            'participation': participation, 'turns': turns,
            'frontCount': len(prepared.get('fronts') or []), 'leadCount': len(prepared.get('leadWeb') or []),
            'routeCount': len(prepared.get('contingencyRoutes') or []), 'hasHiddenTruth': bool(truth),
            'gmCalls': len(gm_prompts), 'gmReservoirCoverage': sum('Hidden scenario reservoir' in p for p in gm_prompts),
            'gmAntiRailroadCoverage': sum('Do not force beat order' in p for p in gm_prompts),
            'distinctReservoirHandleFrames': len({re.search(r'handles=(.*?)(?:\. Use at most|\n)', p, re.S).group(1)[:240] for p in gm_prompts if re.search(r'handles=(.*?)(?:\. Use at most|\n)', p, re.S)}),
            'surfacePreparedLeads': surfaced_leads, 'branchFollowed': branch_followed,
            'hiddenTruthLeaked': bool(truth and truth in public_blob),
            'openingChars': len(opening),
            'openingGenericContamination': any(token in (opening + ' ' + truth + ' ' + ' '.join(str(x.get('name') or '') for x in (prepared.get('fronts') or []) if isinstance(x, dict))).lower() for token in ('ritual deadline', 'proof or plunder', 'faith')),
            'structuredActorPrompts': counters['structured_prompts'],
            'aiPlayers': case['aiPlayers'],
        }
        report['ok'] = bool(
            report['turnCount'] >= 10 and report['stalls'] == 0
            and report['frontCount'] >= 3 and report['leadCount'] >= 3 and report['routeCount'] >= 2 and report['hasHiddenTruth']
            and report['gmReservoirCoverage'] == report['gmCalls'] and report['gmAntiRailroadCoverage'] == report['gmCalls']
            and report['distinctReservoirHandleFrames'] >= 2 and report['surfacePreparedLeads'] >= 1
            and report['branchFollowed'] and not report['hiddenTruthLeaked'] and not report['openingGenericContamination']
            and len(participation) >= case['aiPlayers'] + 1
            and min(participation.values() or [0]) >= 2
            and (case['settingGenre'] != 'cyberpunk' or report['structuredActorPrompts'] >= 2)
        )
        reports.append(report)

output = {
    'status': 'ok' if all(row['ok'] for row in reports) else 'failed',
    'scope': 'synthetic_structural_multi_genre_ten_turn_playtest',
    'realModelQualityClaim': False,
    'cases': reports,
}
print(json.dumps(output, ensure_ascii=False, indent=2))
DB.unlink(missing_ok=True)
if output['status'] != 'ok':
    raise SystemExit(1)
