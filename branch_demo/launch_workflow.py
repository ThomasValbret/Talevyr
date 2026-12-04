"""Public, content-free preparation milestones and opening policy.

Task completion is authoritative; lobby phase alone never proves generation.
The scene handoff is an outcome, not one of its own prerequisites.
"""
from typing import Any
from branch_demo.lobby_readiness import player_readiness


TASK_LABELS = {
    'world_context': 'Monde', 'rules_context': 'Règles',
    'scenario_plan': 'Scénario', 'npc_and_cast': 'Évènements, PNJ et lieux',
    'memory_seed': 'Mémoire initiale', 'opening_frame': 'Première scène',
}
DONE = {'done', 'skipped'}


def launch_workflow(state: dict[str, Any]) -> dict[str, Any]:
    config = state.get('config') or {}
    lobby = state.get('lobby') or {}
    phase = str(lobby.get('phase') or 'world_vote')
    policy = str(config.get('launchPreparationMode') or '')
    tasks = (state.get('asyncPreparation') or {}).get('tasks') or {}
    readiness = player_readiness(state)
    expected, joined, ready_count = readiness['expected'], readiness['joined'], readiness['ready']
    wait_players = bool(config.get('waitForPlayers', True))

    def task_status(keys):
        statuses = [str((tasks.get(k) or {}).get('status') or 'queued') for k in keys]
        if 'failed' in statuses:
            return 'failed'
        if all(s in DONE for s in statuses):
            return 'done'
        return 'running' if any(s == 'running' or s in DONE for s in statuses) else 'pending'

    generation_keys = list(dict.fromkeys([*TASK_LABELS, *tasks]))
    required = generation_keys if policy == 'complete' else [
        k for k in generation_keys if k in {'world_context', 'rules_context', 'scenario_plan', 'npc_and_cast', 'opening_frame'}
        or bool((tasks.get(k) or {}).get('blocksOpening'))
    ]
    blockers = [TASK_LABELS.get(k, 'Préparation complémentaire') for k in required
                if str((tasks.get(k) or {}).get('status') or '') not in DONE]
    # Accepted world/scenario artefacts gate opening on the staged prep path.
    if bool((state.get('asyncPreparation') or {}).get('enabled')):
        try:
            from branch_demo.world_prep_contract import world_prep_opening_blockers
            blockers.extend(world_prep_opening_blockers(state))
        except Exception:
            blockers.append('Validation des artefacts du monde indisponible')
    if wait_players and joined < expected:
        blockers.append(f'{expected - joined} joueur(s) à accueillir')
    if wait_players and ready_count < expected:
        blockers.append(f'{expected - ready_count} confirmation(s) de préparation attendue(s)')
    if phase not in {'ready_check', 'in_play'}:
        blockers.append('Passer à la vérification des joueurs')
    character_status = 'done' if ready_count >= expected else ('running' if phase in {'character_build', 'ready_check', 'in_play'} else 'pending')
    stages = [
        {'id': 'parameters', 'label': 'Paramètres de partie', 'status': 'done'},
        {'id': 'world', 'label': 'Monde et règles', 'status': task_status(['world_context', 'rules_context'])},
        {'id': 'scenario', 'label': 'Scénario', 'status': task_status(['scenario_plan'])},
        {'id': 'entities', 'label': 'Évènements, PNJ et lieux', 'status': task_status(['npc_and_cast'])},
        {'id': 'characters', 'label': 'Fiches des joueurs', 'status': character_status},
        {'id': 'opening', 'label': 'Préparation de l’ouverture', 'status': task_status(['memory_seed', 'opening_frame'])},
    ]
    return {
        'version': 'talevyr_launch_v1', 'enforced': policy in {'complete', 'essential'},
        'mode': policy or 'legacy', 'phase': phase, 'waitForPlayers': wait_players,
        'stages': stages, 'completedTasks': sum(str((tasks.get(k) or {}).get('status')) in DONE for k in generation_keys),
        'totalTasks': len(generation_keys), 'joinedPlayers': joined,
        'expectedPlayers': expected, 'readyPlayers': ready_count,
        'players': readiness['players'],
        'canOpen': not blockers, 'blockers': blockers,
    }
