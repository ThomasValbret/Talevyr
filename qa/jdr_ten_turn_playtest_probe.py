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
DB = Path('/tmp/graphwrite_rpg_v288_playtest_probe.db')
DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

import branch_demo.engine as engine
from db.database import init_db

init_db()

calls: list[dict] = []
actor_counts: dict[str, int] = {}
clarity_calls = 0


def _targets(prompt: str) -> dict[str, str]:
    if 'Known target ids:' not in prompt:
        return {}
    line = prompt.split('Known target ids:', 1)[1].splitlines()[0]
    return {name.strip(): aid.strip() for aid, name in re.findall(r'([\w_-]+)=([^,\n]+)', line)}


def _structured_actor(prompt: str) -> str:
    match = re.search(r'(?m)^Actor:\s*([^\n]+)', prompt)
    return match.group(1).strip() if match else ''


def provider(**kwargs):
    global clarity_calls
    prompt = str(kwargs.get('user_prompt') or '')
    if '[CLARITY_GATE' in prompt:
        clarity_calls += 1
        return {'text': '{"status":"clear","confidence":0.99,"canonical_intent":"","question":"","reason":"clear"}', 'provider': 'qa', 'model': 'qa'}

    if 'Structured turn: choose exactly one legal action' in prompt:
        actor = _structured_actor(prompt)
        actor_counts[actor] = actor_counts.get(actor, 0) + 1
        idx = actor_counts[actor] - 1
        targets = _targets(prompt)
        human_id = next((aid for name, aid in targets.items() if aid.startswith('player_') or 'human' in aid), '')
        bram_id = targets.get('Bram', 'ai_bram')
        sable_id = targets.get('Sable', 'ai_sable')
        npc_id = next((aid for name, aid in targets.items() if aid not in {human_id, bram_id, sable_id}), '')

        if actor == 'Bram':
            seq = [
                ('protect', sable_id, 'Bram protège Sable et ferme l’angle d’où les rivaux pourraient la prendre à revers.'),
                ('attack', npc_id, 'Bram frappe le rival qui bloque le passage puis revient immédiatement couvrir le groupe.'),
                ('assist', sable_id, 'Bram aide Sable à maintenir la dalle mobile pendant qu’elle inspecte le mécanisme.'),
            ]
        elif actor == 'Sable':
            seq = [
                ('search', '', 'Sable fouille les niches du mur pour retrouver le tracé ancien qui mène vers le caveau.'),
                ('sneak', '', 'Sable se faufile derrière les piliers afin de contourner les rivaux et atteindre le mécanisme latéral.'),
                ('study', '', 'Sable étudie les marques sur la dalle et compare les symboles aux traces du dernier passage.'),
            ]
        else:
            seq = [
                ('attack', human_id, f'{actor or "Le rival"} tente de repousser le groupe loin de l’entrée du caveau.'),
                ('maneuver', '', f'{actor or "Le rival"} cherche un meilleur angle derrière les pierres effondrées.'),
                ('attack', bram_id, f'{actor or "Le rival"} revient sur Bram pour briser la ligne de protection.'),
            ]
        action, target, text = seq[idx % len(seq)]
        calls.append({'kind': 'actor', 'actor': actor, 'action': action, 'prompt': prompt})
        return {'text': f'ACTION: {action}\nTARGET: {target}\nTEXT: {text}', 'provider': 'qa', 'model': 'qa'}

    # One narrative-first GM beat; no extra rules/narrator role is emulated.
    calls.append({'kind': 'gm', 'prompt': prompt})
    return {
        'text': 'La scène répond immédiatement au choix : la position change, les rivaux réagissent et le groupe obtient une nouvelle prise sans que le rythme se rompe.',
        'provider': 'qa',
        'model': 'qa',
    }


with patch.object(engine, 'call_chat_provider', provider):
    created = engine.create_game_session({
        'campaignName': 'v288 — douze tours instrumentés',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'rulesetId': 'graphwrite_adventure',
        'worldId': 'sunfall_realms_high_fantasy',
        # Scenario/cast deliberately omitted: v288 must choose compatible seeds.
        'aiCharacterRoster': [
            {'id': 'ai_bram', 'name': 'Bram', 'role': 'shield-bearer', 'temperament': 'prudent et protecteur', 'privateObjective': 'Protéger le groupe sans sacrifier toute progression.'},
            {'id': 'ai_sable', 'name': 'Sable', 'role': 'scout', 'temperament': 'curieuse et audacieuse', 'privateObjective': 'Trouver un accès aux archives avant les rivaux.'},
        ],
        'npcEnabled': True,
        'npcDensity': 'low',
        'gmMode': 'ai_gm',
        'stagedLaunch': False,
        'language': 'fr',
        'seed': 28812,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        # Economy deliberately tests the deterministic opening fallback while
        # preserving the v286 narrative GM beat for resolved actions.
        'generationCostPolicy': {'profile': 'economy'},
        'customPromptBundle': {'sceneStats': {'clockTarget': 30}},
    })
    sid = created['sessionId']
    human = created['state']['actors']['humans'][0]
    npc = (created['state']['actors'].get('npcs') or [{}])[0]
    npc_id = str(npc.get('id') or '')

    human_actions = [
        ('move', 'Je traverse la galerie et gagne le couvert derrière le pilier brisé.', ''),
        ('attack', 'J’attaque le rival qui tient le passage central.', npc_id),
        ('search', 'Je fouille la table de pierre pour trouver le dispositif qui commande la dalle.', ''),
    ]
    human_idx = 0
    turns: list[dict] = []
    guard = 0
    while len(turns) < 12 and guard < 100:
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
        before_turn = int(state.get('turn') or 0)
        declared_action = ''
        if actor.get('type') == 'human':
            declared_action, text, target = human_actions[human_idx % len(human_actions)]
            human_idx += 1
            result = engine.submit_action(sid, {
                'actorId': actor_id,
                'actionId': declared_action,
                'targetActorId': target,
                'expressionClass': 'declared_intent',
                'text': text,
            })
            state_after = result['state']
            pending = list((((state_after.get('rollArbitration') or {}).get('pendingRequests')) or []))
            request = next((row for row in pending if isinstance(row, dict) and str(row.get('actorId') or '') == actor_id and str(row.get('visibility') or 'public') == 'public'), None)
            if request:
                result = engine.roll_dice_on_table(
                    sid,
                    formula=str(request.get('formula') or '1d20'),
                    actor_id=actor_id,
                    label=str(request.get('label') or declared_action),
                    share_to_history=True,
                    visibility='public',
                    request_id=str(request.get('id') or ''),
                )
            state_after = result['state']
        else:
            result = engine.advance_ai_table(sid, steps=1)
            state_after = result['state']

        after_turn = int(state_after.get('turn') or 0)
        if after_turn <= before_turn:
            turns.append({'n': len(turns) + 1, 'actor': actor.get('name'), 'actorId': actor_id, 'stalled': True})
            break
        last = state_after.get('lastResolution') if isinstance(state_after.get('lastResolution'), dict) else {}
        action_id = str(last.get('actionKind') or declared_action or '')
        action_history = [
            row for row in (state_after.get('history') or [])
            if isinstance(row, dict)
            and str((row.get('details') or {}).get('actorId') or '') == actor_id
            and str((row.get('details') or {}).get('actionId') or '')
        ]
        visible_action = action_history[-1]['text'] if action_history else ''
        turns.append({
            'n': len(turns) + 1,
            'round': int(turn_state.get('round') or 0),
            'actor': str(actor.get('name') or actor_id),
            'actorId': actor_id,
            'type': str(actor.get('type') or ''),
            'action': action_id,
            'outcome': str(last.get('outcome') or ''),
            'roll': bool(last.get('roll')),
            'visibleAction': visible_action,
        })

final = engine.get_game_session(sid)['state']
opening_rows = [row for row in (final.get('history') or []) if isinstance(row, dict) and row.get('source') == 'opening_scene_frame']
opening_text = str(opening_rows[0].get('text') or '') if opening_rows else ''
participation: dict[str, int] = {}
for row in turns:
    participation[row['actor']] = participation.get(row['actor'], 0) + 1
ai_rows = [row for row in turns if row.get('type') == 'ai']
structured_actor_calls = [row for row in calls if row.get('kind') == 'actor']
report = {
    'scope': 'synthetic_structural_twelve_turn_playtest',
    'realModelQualityClaim': False,
    'content': {
        'world': (((final.get('content') or {}).get('world') or {}).get('id')),
        'scenario': (((final.get('content') or {}).get('scenario') or {}).get('id')),
        'cast': (((final.get('content') or {}).get('cast') or {}).get('id')),
        'rules': (((final.get('content') or {}).get('ruleset') or {}).get('id')),
    },
    'openingCount': len(opening_rows),
    'openingChars': len(opening_text),
    'openingBilingualLeak': any(fragment in opening_text for fragment in ('At dawn the old bridge', 'Reach the vault', 'The vault wards', 'Unshaped pressure', 'hold leverage')),
    'turnCount': len(turns),
    'finalRound': int(((final.get('runtimeTurnState') or {}).get('round') or 0)),
    'participation': participation,
    'turns': turns,
    'stalls': sum(1 for row in turns if row.get('stalled')),
    'aiFreeformMisclassifications': sum(1 for row in ai_rows if row.get('action') == 'freeform'),
    'aiDistinctActions': sorted({str(row.get('action') or '') for row in ai_rows}),
    'noRollActionsThatRolled': sum(1 for row in turns if row.get('action') in {'move', 'assist'} and row.get('roll')),
    'structuredActorCalls': len(structured_actor_calls),
    'gmCalls': sum(1 for row in calls if row.get('kind') == 'gm'),
    'clarityCalls': clarity_calls,
    'scene': {
        'progress': int((final.get('scene') or {}).get('progress') or 0),
        'threat': int((final.get('scene') or {}).get('threat') or 0),
        'status': str((final.get('scene') or {}).get('status') or ''),
    },
}
report['ok'] = bool(
    report['content']['scenario'] == 'vault_under_sapphire_way'
    and report['content']['cast'] == 'sunfall_adventuring_band'
    and report['openingCount'] == 1
    and not report['openingBilingualLeak']
    and report['turnCount'] >= 12
    and report['stalls'] == 0
    and report['aiFreeformMisclassifications'] == 0
    and report['noRollActionsThatRolled'] == 0
    and len(report['aiDistinctActions']) >= 5
    and min(report['participation'].values() or [0]) >= 3
)
print(json.dumps(report, ensure_ascii=False, indent=2))
DB.unlink(missing_ok=True)
if not report['ok']:
    raise SystemExit(1)
