"""Lot 21 — ordinary NPCs vs important characters, without global cast ceilings.

npcDensity is an initial casting / deep-sim preference, not a world population cap.
Ordinary figures can appear from fiction contact and later promote into deeper simulation.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from branch_demo.npc_runtime import maybe_promote_npc, sync_npc_frame

ORDINARY_NPC_VERSION = 'ordinary_npc_v1'

# Initial deep-sim preference when bootstrapping from packs. Extra authored NPCs
# remain available as ordinary roster entries beyond this preference.
INITIAL_DEEP_SIM_PREFERENCE = {
    'off': 0,
    'low': 2,
    'normal': 4,
    'high': 8,
}


def _utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def initial_deep_sim_preference(npc_density: str) -> int:
    return int(INITIAL_DEEP_SIM_PREFERENCE.get(str(npc_density or 'normal'), 4))


def select_initial_npc_cast(
    npc_pool: list[dict[str, Any]],
    *,
    essential: list[dict[str, Any]],
    npc_density: str,
) -> dict[str, Any]:
    """Split pack NPCs into deep-sim starters and ordinary roster (no hard world cap)."""
    preference = initial_deep_sim_preference(npc_density)
    if str(npc_density or '') == 'off':
        return {'deep': [], 'ordinary': [], 'preference': 0, 'totalAvailable': len(npc_pool)}
    deep: list[dict[str, Any]] = []
    seen = set()
    for row in essential:
        key = id(row)
        if key in seen:
            continue
        seen.add(key)
        deep.append(row)
    for row in npc_pool:
        key = id(row)
        if key in seen:
            continue
        if len(deep) >= max(preference, len(essential)):
            break
        seen.add(key)
        deep.append(row)
    ordinary = [row for row in npc_pool if id(row) not in seen]
    return {
        'deep': deep,
        'ordinary': ordinary,
        'preference': preference,
        'totalAvailable': len(npc_pool),
        'note': 'npcDensity prefers deep simulation count at bootstrap; ordinary NPCs remain creatable at runtime',
    }


def spawn_ordinary_npc(
    state: dict[str, Any],
    *,
    name: str = '',
    role: str = 'passerby',
    function_in_scene: str = '',
    traits: list[str] | None = None,
    known_info: list[str] | None = None,
    attitude: str = 'neutral',
    location: str = '',
    source: str = 'fiction_contact',
    provisional: bool = True,
) -> dict[str, Any]:
    """Create a minimal ordinary NPC — prefer individualizing from inhabited population."""
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    npcs = [row for row in (actors.get('npcs') or []) if isinstance(row, dict)]
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    loc = str(location or scene.get('location') or scene.get('locationId') or '')[:120]
    # Continuity: reuse a previously contacted person by name/place before inventing.
    from branch_demo.inhabited_region import (
        individualize_from_population,
        lookup_individualized,
    )
    from branch_demo.world_campaign_layers import effective_world_document
    world_doc = effective_world_document(state)
    from branch_demo.site_life import resolve_site, person_available
    site_id=resolve_site(world_doc or {}, place_name=loc)
    prior = None
    hint = ' '.join([str(name or ''), str(role or ''), str(function_in_scene or '')])
    if name:
        prior = lookup_individualized(state, character_name=name)
    # A place alone does not designate the last interlocutor — require hint fitness.
    if prior is None and loc and hint.strip():
        prior = lookup_individualized(
            state,
            place_id=str(scene.get('locationId') or loc),
            hint=hint,
        )
    if isinstance(prior, dict) and prior.get('characterId'):
        existing = next(
            (r for r in npcs if str(r.get('id') or '') == str(prior.get('characterId'))
             or str(r.get('name') or '').casefold() == str(prior.get('characterName') or '').casefold()),
            None,
        )
        if isinstance(existing, dict) and (not site_id or person_available(world_doc,state,existing['id'],site_id)):
            return deepcopy(existing)
    individualized = None
    if isinstance(world_doc, dict) and (world_doc.get('inhabitedRegion') or {}).get('ready'):
        individualized = individualize_from_population(
            world_doc,
            state,
            place_id=site_id or str(scene.get('locationId') or ''),
            place_name=loc,
            hint=hint,
            seed=int(state.get('seed') or 0) + len(npcs),
        )
        # Do NOT write play overlays back into reusable/accepted world.
    if isinstance(individualized, dict) and individualized.get('outcome') in {'absent', 'lead'}:
        # Desert / no fit: do not invent a roster entry from another quarter.
        return {
            'id': '',
            'name': '',
            'type': 'npc',
            'outcome': individualized.get('outcome'),
            'reason': individualized.get('reason'),
            'fromPopulation': True,
            'absent': individualized.get('outcome') == 'absent',
            'lead': individualized if individualized.get('outcome') == 'lead' else None,
            'lifeStatus': 'absent',
        }
    if isinstance(individualized, dict) and individualized.get('characterId'):
        actor_id = str(individualized['characterId'])
        display_name = str(name or individualized.get('characterName') or '').strip() or (
            'Figurant' if _french(state) else 'Extra'
        )
        # If already on the roster, return it (identity continuity).
        existing = next((r for r in npcs if str(r.get('id') or '') == actor_id), None)
        if isinstance(existing, dict):
            return deepcopy(existing)
        known = list(known_info or [])
        if individualized.get('observed'):
            known.insert(0, str(individualized.get('observed')))
        row = {
            'id': actor_id,
            'name': display_name[:80] if name else str(individualized.get('characterName') or display_name)[:80],
            'type': 'npc',
            'role': str(role or individualized.get('occupation') or 'passerby')[:80],
            'actorCategory': 'npc_figure_support',
            'actorImportance': 'ordinary',
            'biography': str(function_in_scene or individualized.get('personalInterest') or '')[:400],
            'policy': ', '.join(str(t)[:40] for t in (traits or [])[:4]),
            'knownInfo': [str(item)[:160] for item in known[:6] if str(item).strip()],
            'attitude': str(attitude or 'neutral')[:80],
            'currentLocation': loc or str(individualized.get('placeName') or '')[:120],
            'lifeStatus': 'active',
            'placeId': individualized.get('placeId'),
            'fromPopulation': True,
            'magnitudeUnchanged': bool(individualized.get('magnitudeUnchanged')),
            'ordinaryNpc': {
                'version': ORDINARY_NPC_VERSION,
                'provisional': bool(provisional),
                'functionInScene': str(function_in_scene or individualized.get('observed') or '')[:240],
                'spawnedAt': _utc(),
                'source': str(source or 'population_individualize')[:80],
                'simulationTier': 'figure',
                'fromPopulation': True,
            },
        }
        frame = sync_npc_frame(
            row,
            templates=state.get('npcTemplates') if isinstance(state.get('npcTemplates'), list) else [],
            scene_no=int((state.get('scene') or {}).get('round') or 1) if isinstance(state.get('scene'), dict) else 1,
        )
        frame['simulationTier'] = 'figure'
        row['npcFrame'] = frame
        npcs.append(row)
        actors['npcs'] = npcs
        state['actors'] = actors
        log = state.get('ordinaryNpcLog') if isinstance(state.get('ordinaryNpcLog'), list) else []
        entry = {
            'id': f'ord_{uuid4().hex[:10]}',
            'actorId': actor_id,
            'name': row['name'],
            'source': 'population_individualize',
            'at': _utc(),
            'fromPopulation': True,
        }
        log.append(entry)
        state['ordinaryNpcLog'] = log[-48:]
        return deepcopy(row)
    actor_id = f'npc_ord_{uuid4().hex[:10]}'
    display_name = str(name or '').strip() or ('Figurant' if _french(state) else 'Extra')
    row = {
        'id': actor_id,
        'name': display_name[:80],
        'type': 'npc',
        'role': str(role or 'passerby')[:80],
        'actorCategory': 'npc_figure_support',
        'actorImportance': 'ordinary',
        'biography': str(function_in_scene or '')[:400],
        'policy': ', '.join(str(t)[:40] for t in (traits or [])[:4]),
        'knownInfo': [str(item)[:160] for item in (known_info or [])[:6] if str(item).strip()],
        'attitude': str(attitude or 'neutral')[:80],
        'currentLocation': loc,
        'lifeStatus': 'active',
        'ordinaryNpc': {
            'version': ORDINARY_NPC_VERSION,
            'provisional': bool(provisional),
            'functionInScene': str(function_in_scene or '')[:240],
            'spawnedAt': _utc(),
            'source': str(source or 'fiction_contact')[:80],
            'simulationTier': 'figure',
        },
    }
    frame = sync_npc_frame(
        row,
        templates=state.get('npcTemplates') if isinstance(state.get('npcTemplates'), list) else [],
        scene_no=int((state.get('scene') or {}).get('round') or 1) if isinstance(state.get('scene'), dict) else 1,
    )
    frame['simulationTier'] = 'figure'
    row['npcFrame'] = frame
    npcs.append(row)
    actors['npcs'] = npcs
    state['actors'] = actors
    log = state.get('ordinaryNpcLog') if isinstance(state.get('ordinaryNpcLog'), list) else []
    entry = {
        'id': f'ord_{uuid4().hex[:10]}',
        'actorId': actor_id,
        'name': display_name,
        'source': source,
        'at': _utc(),
    }
    log.append(entry)
    state['ordinaryNpcLog'] = log[-48:]
    return deepcopy(row)


def promote_ordinary_if_needed(
    state: dict[str, Any],
    *,
    npc_id: str,
    reason: str = 'player_attachment',
    source_actor_id: str = '',
    source_actor_name: str = '',
) -> dict[str, Any] | None:
    """Promote an ordinary/figure NPC into deeper simulation without rewriting identity."""
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    target = next((row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '') == npc_id), None)
    if not isinstance(target, dict):
        return None
    ordinary = target.get('ordinaryNpc') if isinstance(target.get('ordinaryNpc'), dict) else {}
    if ordinary:
        ordinary = dict(ordinary)
        ordinary['promotedFromOrdinary'] = True
        ordinary['provisional'] = False
        target['ordinaryNpc'] = ordinary
    promo_reason = reason if reason in {
        'repeat_presence', 'player_attachment', 'plot_relevance', 'combat_escalation',
        'investigation_dependency', 'survival_dependency', 'manual_gm_override',
    } else 'player_attachment'
    return maybe_promote_npc(
        state,
        npc_id=npc_id,
        reason=promo_reason,
        source_actor_id=source_actor_id,
        source_actor_name=source_actor_name,
    )


def _french(state: dict[str, Any]) -> bool:
    return str(((state.get('config') or {}) if isinstance(state.get('config'), dict) else {}).get('language') or 'fr').lower().startswith('fr')
