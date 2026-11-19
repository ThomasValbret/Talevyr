"""Lot 21 — specialized role contexts for a single LLM with many functional roles.

Roles are contexts, not separate model identities. Each builder filters what the
model may see for that responsibility so the same provider does not become
omniscient when switching from GM to NPC to companion.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from branch_demo.director_stack import DIRECTOR_ROLE_ORDER, ROLE_MEMORY_PLANES

ROLE_SYSTEM_PROMPT_KEYS = {
    'world_foundry': 'worldGenesisPrompt',
    'campaign_architect': 'campaignGenesisPrompt',
    'rules_arbiter': 'rulesPrompt',
    'perception_dispatcher': 'perceptionPrompt',
    'npc_director': 'npcDirectorPrompt',
    'companion_director': 'companionDirectorPrompt',
    'narrator': 'narratorPrompt',
    'gm_presenter': 'gmMasterPrompt',
}

ROLE_FALLBACK_SYSTEM = {
    'world_foundry': 'You are the world foundry. Propose coherent geography, societies and invariants. Do not start play.',
    'campaign_architect': 'You are the campaign architect. Build fronts, stakes and playable openings. Do not narrate table turns.',
    'rules_arbiter': 'You are the rules arbiter. Interpret mechanics and semantic edge cases. Do not invent world secrets.',
    'perception_dispatcher': 'You are the perception dispatcher. Provide interpretive aids only for what the actor can sense.',
    'npc_director': 'You speak and decide only as the assigned NPC. Stay inside their knowledge, motives and relations.',
    'companion_director': 'You speak and decide only as the assigned companion. Keep personal goals and limited knowledge.',
    'narrator': 'You frame public scene texture. Do not resolve mechanics or reveal GM-only secrets.',
    'gm_presenter': 'You are the game master presenter. Frame the table, respect rulings, and keep playable choices open.',
}


def role_system_prompt(state: dict[str, Any], role: str, *, actor: dict[str, Any] | None = None) -> str:
    """Pick the dossier system prompt that matches the functional role."""
    role_name = str(role or 'gm_presenter').strip() or 'gm_presenter'
    dossier = state.get('promptDossier') if isinstance(state.get('promptDossier'), dict) else {}
    key = ROLE_SYSTEM_PROMPT_KEYS.get(role_name, 'gmMasterPrompt')
    text = str(dossier.get(key) or '').strip()
    if not text:
        text = str(ROLE_FALLBACK_SYSTEM.get(role_name) or ROLE_FALLBACK_SYSTEM['gm_presenter'])
    if actor and role_name in {'npc_director', 'companion_director'}:
        name = str(actor.get('name') or '').strip()
        role_label = str(actor.get('role') or actor.get('type') or '').strip()
        if name:
            text = f"{text}\nYou are embodying {name}{f' ({role_label})' if role_label else ''}."
    return text


def memory_plane_for_role(role: str) -> str:
    return str(ROLE_MEMORY_PLANES.get(str(role or ''), 'presentation') or 'presentation')


def _actor_private_slice(actor: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(actor, dict):
        return {}
    return {
        'id': str(actor.get('id') or ''),
        'name': str(actor.get('name') or ''),
        'type': str(actor.get('type') or ''),
        'role': str(actor.get('role') or ''),
        'biography': str(actor.get('biography') or '')[:600],
        'policy': str(actor.get('policy') or '')[:240],
        'privateObjective': str(actor.get('privateObjective') or '')[:400],
        'secret': str(actor.get('secret') or actor.get('providerSecret') or '')[:400],
        'voice': str(actor.get('voice') or '')[:160],
        'currentLocation': str(actor.get('currentLocation') or ''),
        'simulationTier': str(((actor.get('npcFrame') or {}) if isinstance(actor.get('npcFrame'), dict) else {}).get('simulationTier') or actor.get('actorImportance') or ''),
    }


def _scene_public_slice(state: dict[str, Any]) -> dict[str, Any]:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    return {
        'location': scene.get('location'),
        'objective': scene.get('objective'),
        'danger': scene.get('danger'),
        'progress': scene.get('progress'),
        'threat': scene.get('threat'),
        'round': scene.get('round'),
        'tags': list(scene.get('tags') or [])[:12],
    }


def build_role_context(
    state: dict[str, Any],
    *,
    role: str,
    actor: dict[str, Any] | None = None,
    query: str = '',
    include_gm_secrets: bool = False,
) -> dict[str, Any]:
    """Assemble a filtered context packet for one functional role invocation."""
    role_name = str(role or 'gm_presenter').strip() or 'gm_presenter'
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    content = state.get('content') if isinstance(state.get('content'), dict) else {}
    packet = {
        'version': 'role_context_v1',
        'role': role_name,
        'memoryPlane': memory_plane_for_role(role_name),
        'systemPromptKey': ROLE_SYSTEM_PROMPT_KEYS.get(role_name, 'gmMasterPrompt'),
        'scene': _scene_public_slice(state),
        'query': str(query or '')[:1200],
        'actor': _actor_private_slice(actor) if role_name in {'npc_director', 'companion_director', 'perception_dispatcher'} else {},
        'sources': [],
    }
    if role_name in {'world_foundry', 'campaign_architect', 'gm_presenter', 'narrator'} or include_gm_secrets:
        packet['world'] = {
            'id': (content.get('world') or {}).get('id') if isinstance(content.get('world'), dict) else '',
            'title': (content.get('world') or {}).get('title') if isinstance(content.get('world'), dict) else '',
            'summary': str(((content.get('world') or {}) if isinstance(content.get('world'), dict) else {}).get('summary') or '')[:800],
        }
        packet['sources'].append('content.world')
    if role_name in {'campaign_architect', 'gm_presenter'} or include_gm_secrets:
        packet['scenarioPlan'] = {
            'title': prepared.get('providerScenarioPlan', {}).get('title') if isinstance(prepared.get('providerScenarioPlan'), dict) else '',
            'summary': str((prepared.get('providerScenarioPlan') or {}).get('summary') or '')[:800] if isinstance(prepared.get('providerScenarioPlan'), dict) else '',
            'fronts': deepcopy((prepared.get('providerScenarioPlan') or {}).get('fronts') or [])[:6] if isinstance(prepared.get('providerScenarioPlan'), dict) else [],
        }
        packet['sources'].append('preparedScenario.providerScenarioPlan')
    if role_name == 'gm_presenter' or include_gm_secrets:
        packet['gmPrep'] = {
            'hasAssistPrimer': bool(str(((state.get('promptDossier') or {}) if isinstance(state.get('promptDossier'), dict) else {}).get('gmAssistPrimer') or '')),
            'hiddenPrepPresent': bool(state.get('gmPrepRuntime')),
        }
        packet['sources'].append('gmPrepRuntime')
    if role_name in {'npc_director', 'companion_director'}:
        # Character roles never receive GM-only prep or other actors' secrets.
        packet['knowledgeBoundary'] = 'actor_visible_only'
        packet['sources'].extend(['actor.private', 'scene.public', 'actor.memory'])
    elif role_name == 'perception_dispatcher':
        packet['knowledgeBoundary'] = 'sensorium_only'
        packet['sources'].extend(['scene.public', 'actor.senses'])
    else:
        packet['knowledgeBoundary'] = 'role_plane'
    return packet


def format_role_context_for_prompt(packet: dict[str, Any]) -> str:
    """Compact prompt appendix derived from a role context packet."""
    if not isinstance(packet, dict):
        return ''
    lines = [
        f"Role context: {packet.get('role')} / plane={packet.get('memoryPlane')} / boundary={packet.get('knowledgeBoundary')}",
    ]
    scene = packet.get('scene') if isinstance(packet.get('scene'), dict) else {}
    if scene:
        lines.append(
            f"Scene: location={scene.get('location') or ''} objective={scene.get('objective') or ''} danger={scene.get('danger') or ''}"
        )
    actor = packet.get('actor') if isinstance(packet.get('actor'), dict) else {}
    if actor.get('name'):
        lines.append(
            f"Actor: {actor.get('name')} ({actor.get('role') or actor.get('type')}) "
            f"objective={actor.get('privateObjective') or '[none]'} "
            f"secret={actor.get('secret') or '[none]'} "
            f"tier={actor.get('simulationTier') or 'ordinary'}"
        )
    if packet.get('scenarioPlan'):
        plan = packet['scenarioPlan']
        lines.append(f"Campaign frame: {plan.get('title') or ''} — {str(plan.get('summary') or '')[:240]}")
    return '\n'.join(lines)


def list_executable_roles() -> list[str]:
    return list(DIRECTOR_ROLE_ORDER)
