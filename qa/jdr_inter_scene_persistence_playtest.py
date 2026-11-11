#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo.scene_affordances import ensure_scene_opportunity_runtime
from branch_demo.world_continuity import (
    build_world_continuity_prompt_frame,
    ensure_world_continuity_runtime,
    public_world_continuity_bundle,
    restore_scene_opportunities_from_continuity,
    transition_world_scene,
    world_continuity_summary,
)


CASES: dict[str, dict[str, Any]] = {
    'investigation_horror': {
        'language': 'fr',
        'setting': 'realistic',
        'gameTypes': ['investigation', 'horror'],
        'ruleset': 'graphwrite_investigation',
        'locations': ['Archives du Pont', 'Pension de la Veuve', 'Entrepôt de la Rive'],
        'objectives': ['Comprendre les suppressions de registres.', 'Retrouver le témoin disparu.', 'Identifier la chaîne de transport.'],
        'dangers': ['La fermeture administrative approche.', 'Un pensionnaire surveille les allées.', 'La marée recouvre les traces.'],
        'fronts': [
            {'id': 'sealed_office', 'name': 'Le bureau des scellés', 'drive': 'efface les traces administratives'},
            {'id': 'bridge_watch', 'name': 'La garde du pont', 'drive': 'isole les témoins gênants'},
        ],
        'npcs': [
            ('npc_clerk', 'Iven Dask', 'Archives du Pont', 'déplace un registre compromettant'),
            ('npc_widow', 'Mara Vell', 'Pension de la Veuve', 'fait prévenir un parent du témoin'),
        ],
        'persistentDetail': 'Le loquet forcé de la fenêtre des archives laisse un accès latéral.',
        'transientDetail': 'Une odeur de cire chaude flotte près du pupitre vide.',
        'playerInfluence': 'La fenêtre latérale des archives ne ferme plus correctement.',
        'locationCondition': 'searched_and_disturbed',
        'returnReason': 'retour après la marée et les démarches',
    },
    'fantasy_adventure': {
        'language': 'fr',
        'setting': 'fantasy',
        'gameTypes': ['adventure'],
        'ruleset': 'graphwrite_adventure',
        'locations': ['Pont de Verre', 'Village des Ronces', 'Sanctuaire du Cerf'],
        'objectives': ['Sécuriser le passage.', 'Obtenir des vivres et des informations.', 'Comprendre le pacte du sanctuaire.'],
        'dangers': ['Les câbles anciens vibrent sous le vent.', 'Deux factions réclament le même tribut.', 'Les gardiens interprètent toute arme dégainée comme une menace.'],
        'fronts': [
            {'id': 'ash_company', 'name': 'La Compagnie des Cendres', 'drive': 's’empare des routes praticables'},
            {'id': 'old_guardians', 'name': 'Les Gardiens anciens', 'drive': 'réveillent les défenses du sanctuaire'},
        ],
        'npcs': [
            ('npc_guide', 'Teren le Guide', 'Pont de Verre', 'cherche un détour praticable'),
            ('npc_warden', 'Sœur Alne', 'Sanctuaire du Cerf', 'renforce les marques de garde'),
        ],
        'persistentDetail': 'La corde fixée par le groupe au pilier fendu demeure utilisable.',
        'transientDetail': 'Des pétales rouges s’accumulent un moment sur la dalle centrale.',
        'playerInfluence': 'Le groupe a installé une ligne de sécurité sur le pont.',
        'locationCondition': 'damaged_with_provisional_crossing',
        'returnReason': 'retour avec les outils du village',
    },
    'cyberpunk': {
        'language': 'fr',
        'setting': 'cyberpunk',
        'gameTypes': ['adventure', 'investigation'],
        'ruleset': 'graphwrite_edge',
        'locations': ['Nœud de Maintenance 7', 'Marché Nocturne', 'Étage du Courtier'],
        'objectives': ['Comprendre l’anomalie réseau.', 'Trouver un accès non enregistré.', 'Négocier les journaux de sécurité.'],
        'dangers': ['La trace réseau monte.', 'Les vendeurs changent de canal dès qu’une patrouille approche.', 'Le courtier peut revendre la présence du groupe.'],
        'fronts': [
            {'id': 'trace_team', 'name': 'L’équipe de traçage', 'drive': 'corrèle les signatures des intrus'},
            {'id': 'broker_network', 'name': 'Le réseau du Courtier', 'drive': 'monétise chaque accès compromis'},
        ],
        'npcs': [
            ('npc_tech', 'Nara-9', 'Nœud de Maintenance 7', 'efface un journal de diagnostic'),
            ('npc_broker', 'Vale Sorn', 'Étage du Courtier', 'vend une copie partielle des logs'),
        ],
        'persistentDetail': 'Le pontage manuel posé par le groupe reste caché derrière le panneau 7-C.',
        'transientDetail': 'Une LED orange clignote selon un rythme irrégulier.',
        'playerInfluence': 'Le panneau 7-C porte encore les traces du pontage manuel.',
        'locationCondition': 'compromised_but_isolated',
        'returnReason': 'retour après la rotation des patrouilles',
    },
}


def _scene_key(state: dict[str, Any]) -> str:
    return str(ensure_scene_opportunity_runtime(state).get('sceneKey') or '')


def _add_scene_details(state: dict[str, Any], persistent: str, transient: str) -> None:
    runtime = ensure_scene_opportunity_runtime(state)
    key = runtime['sceneKey']
    suffix = str((state.get('scene') or {}).get('id') or key)
    runtime['details'][f'detail_persistent_{suffix}'] = {
        'id': f'detail_persistent_{suffix}', 'sceneKey': key, 'source': 'player_consequence',
        'kind': 'access', 'summary': persistent, 'status': 'engaged', 'disposition': 'deepen',
        'interestCount': 2, 'presentedCount': 1, 'threadId': f'thread_{suffix}',
        'createdBeat': 0, 'lastPresentedBeat': 0, 'lastEngagedBeat': 0,
    }
    runtime['details'][f'detail_transient_{suffix}'] = {
        'id': f'detail_transient_{suffix}', 'sceneKey': key, 'source': 'ambient',
        'kind': 'sensory', 'summary': transient, 'status': 'observed', 'disposition': 'texture',
        'interestCount': 0, 'presentedCount': 1, 'threadId': '',
        'createdBeat': 0, 'lastPresentedBeat': 0, 'lastEngagedBeat': -999,
    }
    runtime['threads'][f'thread_{suffix}'] = {
        'id': f'thread_{suffix}', 'detailId': f'detail_persistent_{suffix}',
        'title': persistent[:80], 'summary': persistent, 'status': 'active',
        'interestCount': 2, 'linkedFront': '', 'optional': True, 'canonical': False,
    }
    state['sceneOpportunityRuntime'] = runtime


def _state_for(case: dict[str, Any]) -> dict[str, Any]:
    opening = case['locations'][0]
    state: dict[str, Any] = {
        'version': 'table_vivante_rpg_v6',
        'meta': {'language': case['language'], 'generationCostProfile': 'balanced'},
        'config': {'language': case['language']},
        'turn': 0,
        'scene': {
            'id': 'scene_opening', 'location': opening,
            'objective': case['objectives'][0], 'danger': case['dangers'][0],
            'status': 'active', 'round': 1, 'turnCursor': 0, 'progress': 0, 'threat': 0,
        },
        'actors': {'humans': [{'id': 'human_1', 'name': 'Maelin'}], 'aiPlayers': [], 'npcs': []},
        'preparedScenario': {'fronts': deepcopy(case['fronts'])},
        'content': {'ruleset': {'id': case['ruleset']}},
        'automaticGameGeneration': {
            'completeMinimum': True,
            'intent': {'settingGenre': case['setting'], 'gameTypes': list(case['gameTypes'])},
        },
        'openingSceneFrame': {'text': f"La partie commence à {opening}."},
        'worldMemory': {
            'version': 'lightweight_world_memory_v1', 'policy': 'session_ephemeral',
            'currentSceneNo': 1, 'currentLocationId': '', 'locations': {},
            'entries': [{
                'id': 'wm_player_influence', 'kind': 'physical_consequence',
                'locationId': '', 'locationName': opening,
                'summary': case['playerInfluence'], 'causeSummary': 'action antérieure du groupe',
                'persistence': 'session', 'tags': ['player_consequence', 'persistent'],
            }],
        },
        'ludicQualityRuntime': {'gmBeatCount': 0},
    }
    for actor_id, name, anchor, hook in case['npcs']:
        state['actors']['npcs'].append({
            'id': actor_id, 'name': name, 'role': 'support', 'conditions': [],
            'liveControl': {'agenda': hook},
            'npcFrame': {
                'locationAnchors': [anchor],
                'initiativeHooks': [{'kind': 'world_action', 'label': hook, 'trigger': 'si le temps passe'}],
            },
        })
    _add_scene_details(state, case['persistentDetail'], case['transientDetail'])
    runtime = ensure_world_continuity_runtime(state)
    # Align the imported world-memory location with the canonical id created by v296.
    state['worldMemory']['entries'][0]['locationId'] = runtime['currentScene']['locationId']
    state['worldContinuityRuntime'] = runtime
    ensure_world_continuity_runtime(state)
    apply_canonical_consequence(
        state,
        family='location_state',
        consequence_id=runtime['currentScene']['locationId'],
        data={
            'locationId': runtime['currentScene']['locationId'],
            'label': opening,
            'condition': case['locationCondition'],
            'accessible': True,
        },
        summary=f"{opening} conserve la conséquence: {case['locationCondition']}.",
        source='v296_playtest_setup',
    )
    runtime = ensure_world_continuity_runtime(state)
    for row in runtime['fronts'].values():
        row['nextAdvanceAtMinute'] = 120
    for row in runtime['npcs'].values():
        row['nextActionAtMinute'] = 120
    state['worldContinuityRuntime'] = runtime
    return state


def run_case(case_name: str) -> dict[str, Any]:
    case = CASES[case_name]
    state = _state_for(case)
    origin = case['locations'][0]
    transitions = [
        {
            'location': case['locations'][1], 'objective': case['objectives'][1], 'danger': case['dangers'][1],
            'elapsed': 90, 'reason': 'déplacement vers une piste latérale',
            'moves': [{'actorId': case['npcs'][0][0], 'location': origin, 'reason': 'reste sur place'}, {'actorId': case['npcs'][1][0], 'location': case['locations'][1], 'reason': 'agit dans ce lieu'}],
        },
        {
            'location': case['locations'][2], 'objective': case['objectives'][2], 'danger': case['dangers'][2],
            'elapsed': 270, 'reason': 'poursuite de la branche choisie',
            'moves': [{'actorId': case['npcs'][0][0], 'location': case['locations'][1], 'reason': 'suit sa propre affaire'}, {'actorId': case['npcs'][1][0], 'location': case['locations'][2], 'reason': 'prend les devants'}],
        },
        {
            'location': case['locations'][2], 'objective': 'Laisser agir les conséquences et préparer la suite.', 'danger': case['dangers'][2],
            'elapsed': 240, 'reason': 'repos, surveillance et travail prolongé sur place',
            'moves': [{'actorId': case['npcs'][1][0], 'location': case['locations'][2], 'reason': 'reste disponible'}],
        },
        {
            'location': origin, 'objective': case['objectives'][0], 'danger': case['dangers'][0],
            'elapsed': 900, 'reason': case['returnReason'],
            'moves': [{'actorId': case['npcs'][0][0], 'location': origin, 'reason': 'revient à son ancrage'}, {'actorId': case['npcs'][1][0], 'location': case['locations'][2], 'reason': 'reste actif ailleurs'}],
        },
    ]
    frames: list[dict[str, Any]] = []
    restored_counts: list[int] = []
    for index, item in enumerate(transitions, start=1):
        frame = transition_world_scene(
            state,
            location=item['location'], objective=item['objective'], danger=item['danger'],
            reason=item['reason'], elapsed_minutes=item['elapsed'], npc_moves=item['moves'],
        )
        ensure_scene_opportunity_runtime(state)
        restored = restore_scene_opportunities_from_continuity(state)
        restored_counts.append(int(restored.get('restoredCount') or 0))
        frame['transitionIndex'] = index
        frame['restoredCount'] = restored_counts[-1]
        frame['publicBundle'] = public_world_continuity_bundle(state)
        frames.append(frame)
        if index < 4:
            _add_scene_details(
                state,
                f"Une conséquence persistante propre à {item['location']} reste après le passage du groupe.",
                f"Un bruit secondaire traverse brièvement {item['location']}.",
            )
    summary = world_continuity_summary(state)
    elements = summary['elements']
    persistent_origin = [row for row in elements.values() if row.get('locationId') == summary['currentScene']['locationId'] and row.get('persistence') in {'persistent', 'lingering'} and row.get('status') != 'expired']
    expired = [row for row in elements.values() if row.get('status') == 'expired']
    public = public_world_continuity_bundle(state)
    public_serialized = json.dumps(public, ensure_ascii=False)
    timeline = state.get('canonicalTimeline') if isinstance(state.get('canonicalTimeline'), dict) else {}
    return {
        'scope': 'synthetic_structural_inter_scene_world_persistence_playtest',
        'realModelQualityClaim': False,
        'case': case_name,
        'providerCalls': 0,
        'openingLocation': origin,
        'finalLocation': summary['currentScene']['locationName'],
        'returnedToOpeningLocation': summary['currentScene']['locationName'] == origin,
        'transitions': frames,
        'restoredCounts': restored_counts,
        'summary': summary,
        'persistentOriginElementCount': len(persistent_origin),
        'expiredElementCount': len(expired),
        'canonicalEventKinds': [str(row.get('kind') or '') for row in (timeline.get('events') or []) if isinstance(row, dict)],
        'promptFrame': build_world_continuity_prompt_frame(state),
        'publicBundle': public,
        'publicLeakChecks': {
            'frontsAbsent': 'fronts' not in public,
            'backgroundEventsAbsent': 'backgroundEvents' not in public,
            'gmOnlyFrontDriveAbsent': all(str(front.get('drive') or '') not in public_serialized for front in case['fronts']),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--case', choices=sorted(CASES), required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    payload = run_case(args.case)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({
        'status': 'ok', 'case': args.case,
        'elapsedMinutes': payload['summary']['clock']['elapsedMinutes'],
        'archivedScenes': payload['summary']['archivedSceneCount'],
        'frontAdvances': payload['summary']['stats']['frontAdvances'],
        'npcOffscreenActions': payload['summary']['stats']['npcOffscreenActions'],
        'returned': payload['returnedToOpeningLocation'],
        'providerCalls': 0,
    }, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
