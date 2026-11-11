from __future__ import annotations

from typing import Any

from core.schemas import ModuleLibraryEntry


DEFAULT_TAB_ID = 'play_session'


def materialize_runtime_settings_from_modules(modules: list[ModuleLibraryEntry], *, tab_id: str = DEFAULT_TAB_ID) -> dict[str, Any]:
    prompt_library: list[dict[str, Any]] = []
    prompt_assignments: list[dict[str, Any]] = []
    subagent_groups_by_name: dict[str, dict[str, Any]] = {}
    runtime_context: list[dict[str, str]] = []

    for module in modules:
        for strip in module.promptStrips:
            prompt_library.append({**strip.model_dump(), 'origin': 'artifact'})
        for preset in module.promptAssignments:
            target: dict[str, Any] = {'kind': preset.targetKind, 'tabId': tab_id}
            if preset.targetKind == 'subagent':
                target['groupName'] = preset.groupName
                target['agentName'] = preset.agentName
            prompt_assignments.append({
                'id': f'{module.id}_{preset.id}',
                'stripId': preset.stripId,
                'target': target,
                'mergeMode': preset.mergeMode,
                'order': preset.order,
                'enabled': preset.enabled,
            })
        for group in module.subagentGroups:
            existing = subagent_groups_by_name.setdefault(group.name, {'name': group.name, 'agents': []})
            existing_names = {agent['name'] for agent in existing['agents']}
            for agent in group.agents:
                if agent.name not in existing_names:
                    existing['agents'].append(agent.model_dump())
                    existing_names.add(agent.name)
        for ctx in module.runtimeContext:
            runtime_context.append({'key': str(ctx.get('key') or ''), 'value': str(ctx.get('value') or '')})

    return {
        'recursionLimit': 50,
        'streamMode': 'updates',
        'debug': False,
        'inheritParentBindings': True,
        'storeBackend': 'in_memory',
        'storePath': 'runtime_store.db',
        'checkpointEnabled': False,
        'promptStripLibrary': prompt_library,
        'promptStripAssignments': prompt_assignments,
        'moduleLibrary': [module.model_dump() for module in modules],
        'loadedModuleIds': [module.id for module in modules],
        'subagentLibrary': list(subagent_groups_by_name.values()),
        'runtimeContext': runtime_context,
        'shellExecutionEnabled': False,
    }


def find_subagent_prompt(runtime_settings: dict[str, Any], *, group_name: str, agent_name: str) -> str:
    for group in runtime_settings.get('subagentLibrary') or []:
        if str(group.get('name') or '') != group_name:
            continue
        for agent in group.get('agents') or []:
            if str(agent.get('name') or '') == agent_name:
                return str(agent.get('systemPrompt') or '')
    return ''
