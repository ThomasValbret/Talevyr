"""World / campaign / scenario preparation contract (Lot22 priority pass).

Separates durable reference objects from prompt-scoped context. Reuses
world_studio, campaign_studio, campaign_frame fingerprints, and generation_cost
checkpoints. Prompt or batch limits must never truncate stored content.
"""
from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from branch_demo.campaign_studio import generate_campaign_frame
from branch_demo.content import build_inline_pack
from branch_demo.world_studio import COMPLEXITY_BLUEPRINTS, GENRE_BLUEPRINTS, generate_world_frame

WORLD_PREP_CONTRACT_VERSION = 'world_prep_contract_v1'
ARTIFACT_PLAN_VERSION = 'world_prep_artifact_plan_v1'

REQUIRED_WORLD_CATEGORIES = (
    'geography',
    'history',
    'civilizations',
    'establishments',
    'technologies',
    'fauna_flora',
    'characters',
)

ARTIFACT_STEPS = (
    'choices_constraints',
    'physical_world',
    'history_societies',
    'establishments_characters',
    'present_state',
    'local_scenario',
    'verify_publish',
)

_SAFE = re.compile(r'[^a-z0-9_\-]+')


def _utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def stable_id(prefix: str, *parts: str, digest: str = '') -> str:
    """Stable entity id. Long names never collide: content hash survives truncation."""
    raw = '-'.join(str(p).strip().lower() for p in parts if str(p).strip())
    slug = _SAFE.sub('-', raw).strip('-') or 'anon'
    content_hash = hashlib.sha256(f'{raw}|{digest}'.encode()).hexdigest()[:10]
    short_slug = slug[:48]
    return f'{prefix}.{short_slug}.{content_hash}'


def empty_artifact_plan(*, extent: str = 'medium', genre: str = 'fantasy') -> dict[str, Any]:
    return {
        'version': ARTIFACT_PLAN_VERSION,
        'extent': str(extent or 'medium'),
        'genre': str(genre or 'fantasy'),
        'createdAt': _utc(),
        'updatedAt': _utc(),
        'steps': {
            step: {
                'id': step,
                'status': 'pending',
                'accepted': False,
                'fingerprint': '',
                'artifact': None,
                'missing': [],
                'updatedAt': '',
            }
            for step in ARTIFACT_STEPS
        },
    }


def artifact_fingerprint(artifact: dict[str, Any] | None) -> str:
    payload = artifact if isinstance(artifact, dict) else {}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def _accept_step(plan: dict[str, Any], step_id: str, artifact: dict[str, Any], *, missing: list[str] | None = None) -> None:
    steps = plan.setdefault('steps', {})
    row = steps.setdefault(step_id, {'id': step_id})
    gaps = [str(x) for x in (missing or []) if str(x).strip()]
    row.update({
        'status': 'incomplete' if gaps else 'accepted',
        'accepted': not gaps,
        'fingerprint': artifact_fingerprint(artifact),
        'artifact': deepcopy(artifact),
        'missing': gaps,
        'updatedAt': _utc(),
    })
    plan['updatedAt'] = _utc()


def world_readiness(world_doc: dict[str, Any], *, extent: str = 'medium') -> dict[str, Any]:
    """Criteria for declaring an initial world ready for the chosen extent."""
    blueprint = COMPLEXITY_BLUEPRINTS.get(str(extent or 'medium')) or COMPLEXITY_BLUEPRINTS['medium']
    categories = world_doc.get('categories') if isinstance(world_doc.get('categories'), dict) else {}
    places = world_doc.get('places') if isinstance(world_doc.get('places'), list) else []
    characters = world_doc.get('characters') if isinstance(world_doc.get('characters'), list) else []
    institutions = world_doc.get('institutions') if isinstance(world_doc.get('institutions'), list) else []
    missing: list[str] = []
    if not str(world_doc.get('worldId') or '').strip():
        missing.append('worldId')
    for key in REQUIRED_WORLD_CATEGORIES:
        block = categories.get(key)
        if not isinstance(block, dict) or not (block.get('entries') or block.get('summary')):
            missing.append(f'category:{key}')
    if len(places) < int(blueprint.get('regions') or 2):
        missing.append('places_below_extent')
    if len(characters) < max(2, int(blueprint.get('factions') or 2)):
        missing.append('characters_below_extent')
    if len(institutions) < 1:
        missing.append('institutions')
    # Stable cross-refs: every character/institution placeRef must resolve when set.
    place_ids = {str(p.get('id') or '') for p in places if isinstance(p, dict)}
    seen_ids: set[str] = set()
    for row in places + characters + institutions:
        if not isinstance(row, dict):
            continue
        eid = str(row.get('id') or '').strip()
        if not eid:
            missing.append('entity_missing_id')
            continue
        if eid in seen_ids:
            missing.append(f'duplicate_id:{eid}')
        seen_ids.add(eid)
    for row in characters + institutions:
        if not isinstance(row, dict):
            continue
        ref = str(row.get('placeId') or '')
        if ref and ref not in place_ids:
            missing.append(f'broken_place_ref:{ref}')
    # Structural vs creative: empty-looking filler summaries are structural failures.
    for key in ('geography', 'history', 'civilizations'):
        block = categories.get(key) if isinstance(categories.get(key), dict) else {}
        summary = str(block.get('summary') or '').strip()
        entries = block.get('entries') or []
        if summary and len(summary) < 12 and not entries:
            missing.append(f'category_thin:{key}')
    return {
        'ready': not missing,
        'extent': extent,
        'missing': sorted(set(missing)),
        'counts': {
            'places': len(places),
            'characters': len(characters),
            'institutions': len(institutions),
            'categories': len([k for k in REQUIRED_WORLD_CATEGORIES if categories.get(k)]),
        },
        'validationKind': 'structural',
    }


def scenario_readiness(scenario_doc: dict[str, Any], world_doc: dict[str, Any]) -> dict[str, Any]:
    """Scenario must reference world entities, not redefine them."""
    missing: list[str] = []
    if not str(scenario_doc.get('scenarioId') or '').strip():
        missing.append('scenarioId')
    if not str(scenario_doc.get('worldId') or '').strip():
        missing.append('worldId')
    elif str(scenario_doc.get('worldId')) != str(world_doc.get('worldId') or ''):
        missing.append('worldId_mismatch')
    world_place_ids = {str(p.get('id') or '') for p in (world_doc.get('places') or []) if isinstance(p, dict)}
    world_char_ids = {str(c.get('id') or '') for c in (world_doc.get('characters') or []) if isinstance(c, dict)}
    region_ids = [str(x) for x in (scenario_doc.get('regionPlaceIds') or []) if str(x).strip()]
    cast_ids = [str(x) for x in (scenario_doc.get('castCharacterIds') or []) if str(x).strip()]
    if not region_ids:
        missing.append('regionPlaceIds')
    for pid in region_ids:
        if pid not in world_place_ids:
            missing.append(f'unknown_place:{pid}')
    if not cast_ids:
        missing.append('castCharacterIds')
    for cid in cast_ids:
        if cid not in world_char_ids:
            missing.append(f'unknown_character:{cid}')
    stakes = scenario_doc.get('personalStakes') if isinstance(scenario_doc.get('personalStakes'), list) else []
    approaches = scenario_doc.get('openApproaches') if isinstance(scenario_doc.get('openApproaches'), list) else []
    if len(stakes) < 1:
        missing.append('personalStakes')
    else:
        # Personal stakes must point at real PCs (or attached cast) when bindings exist.
        pc_ids = {str(x) for x in (scenario_doc.get('playerCharacterIds') or []) if str(x).strip()}
        attach_ids = {str(x) for x in (scenario_doc.get('attachmentCharacterIds') or []) if str(x).strip()}
        allowed = pc_ids | attach_ids | set(cast_ids) | world_char_ids
        for stake in stakes:
            if not isinstance(stake, dict):
                missing.append('stake_shape')
                continue
            ref = str(stake.get('actorRef') or stake.get('playerCharacterId') or '').strip()
            if not ref:
                missing.append('stake_missing_actor_ref')
            elif allowed and ref not in allowed:
                missing.append(f'stake_unknown_actor:{ref}')
    if len(approaches) < 2:
        missing.append('openApproaches')
    else:
        # Approaches must declare distinct consequences when structured.
        structured = [a for a in approaches if isinstance(a, dict)]
        if structured:
            consequences = [str(a.get('consequence') or a.get('outcome') or '').strip() for a in structured]
            if any(not c for c in consequences):
                missing.append('approach_missing_consequence')
            elif len(set(consequences)) < 2:
                missing.append('approaches_not_distinct')
    optional = scenario_doc.get('optionalThreads') if isinstance(scenario_doc.get('optionalThreads'), list) else []
    if optional and not any(isinstance(t, dict) and t.get('required') is False for t in optional):
        missing.append('optional_threads_unmarked')
    causal = scenario_doc.get('causalSituation') if isinstance(scenario_doc.get('causalSituation'), dict) else {}
    if not str(causal.get('summary') or '').strip():
        missing.append('causalSituation')
    playable = scenario_doc.get('playablePlaces') if isinstance(scenario_doc.get('playablePlaces'), list) else []
    if region_ids and len(playable) < 1:
        missing.append('playablePlaces')
    developments = scenario_doc.get('possibleDevelopments') if isinstance(scenario_doc.get('possibleDevelopments'), list) else []
    if len(developments) < 1:
        missing.append('possibleDevelopments')
    if not isinstance(scenario_doc.get('ifIgnored'), dict) or not str((scenario_doc.get('ifIgnored') or {}).get('summary') or '').strip():
        missing.append('ifIgnored')
    return {
        'ready': not missing,
        'missing': sorted(set(missing)),
        'counts': {
            'regionPlaceIds': len(region_ids),
            'castCharacterIds': len(cast_ids),
            'stakes': len(stakes),
            'approaches': len(approaches),
            'optionalThreads': len(optional),
            'playablePlaces': len(playable),
            'developments': len(developments),
        },
        'validationKind': 'structural',
    }


def select_call_context(
    *,
    world_doc: dict[str, Any],
    scenario_doc: dict[str, Any] | None = None,
    place_ids: list[str] | None = None,
    character_ids: list[str] | None = None,
    max_entities: int = 12,
) -> dict[str, Any]:
    """Prompt-scoped projection. Never mutates or truncates the stored documents."""
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict)]
    characters = [c for c in (world_doc.get('characters') or []) if isinstance(c, dict)]
    wanted_places = {str(x) for x in (place_ids or []) if str(x).strip()}
    wanted_chars = {str(x) for x in (character_ids or []) if str(x).strip()}
    if scenario_doc:
        wanted_places |= {str(x) for x in (scenario_doc.get('regionPlaceIds') or []) if str(x)}
        wanted_chars |= {str(x) for x in (scenario_doc.get('castCharacterIds') or []) if str(x)}
    selected_places = [p for p in places if not wanted_places or str(p.get('id')) in wanted_places]
    selected_chars = [c for c in characters if not wanted_chars or str(c.get('id')) in wanted_chars]
    # Projection may limit what is *sent* to a model; stored docs remain full.
    return {
        'version': WORLD_PREP_CONTRACT_VERSION,
        'kind': 'call_context',
        'worldId': str(world_doc.get('worldId') or ''),
        'scenarioId': str((scenario_doc or {}).get('scenarioId') or ''),
        'places': deepcopy(selected_places[: max(1, int(max_entities))]),
        'characters': deepcopy(selected_chars[: max(1, int(max_entities))]),
        'storedPlaceCount': len(places),
        'storedCharacterCount': len(characters),
        'truncatedForPromptOnly': len(selected_places) > max(1, int(max_entities)) or len(selected_chars) > max(1, int(max_entities)),
        'note': 'Prompt limits affect this projection only; world/scenario documents keep full populations.',
    }


def _genre_constraints(genre: str, magic_level: str) -> dict[str, Any]:
    blueprint = GENRE_BLUEPRINTS.get(genre) or GENRE_BLUEPRINTS.get('fantasy') or {}
    forbidden = (blueprint.get('forbidden_templates') or {}).get(magic_level) or (blueprint.get('forbidden_templates') or {}).get('medium') or []
    return {
        'genre': genre,
        'pillars': list(blueprint.get('world_pillar_templates') or [])[:6],
        'forbidden': list(forbidden)[:6],
        'tags': list(blueprint.get('tags') or []),
    }


def build_world_document_from_frame(frame_result: dict[str, Any], *, extent: str, seed: int, genre: str = 'fantasy') -> dict[str, Any]:
    """Normalize world_studio generate_world_frame output into a durable world doc."""
    record = frame_result.get('record') if isinstance(frame_result.get('record'), dict) else {}
    preview = frame_result.get('preview') if isinstance(frame_result.get('preview'), dict) else {}
    game = record.get('game') if isinstance(record.get('game'), dict) else {}
    frame = game.get('frame') if isinstance(game.get('frame'), dict) else {}
    foundry = game.get('worldFoundry') if isinstance(game.get('worldFoundry'), dict) else {}
    title = str(record.get('title') or preview.get('title') or 'Untitled world')
    world_id = stable_id('world', title, digest=f'{seed:x}')
    resolved_genre = str(genre or frame.get('genre') or preview.get('genre') or 'fantasy')
    magic = str(frame.get('magicLevel') or 'medium')
    tech = str(frame.get('techLevel') or 'iron')

    places: list[dict[str, Any]] = []
    for idx, row in enumerate(list(preview.get('regions') or [])):
        if not isinstance(row, dict):
            continue
        name = str(row.get('name') or f'Region {idx + 1}')
        places.append({
            'id': stable_id('place', world_id, name, digest=f'{seed + idx:x}'),
            'name': name,
            'kind': 'region',
            'summary': str(row.get('function') or row.get('pressure') or '')[:800],
            'landmark': str(row.get('landmark') or ''),
            'tags': [str(row.get('pressure') or ''), str(row.get('function') or '')][:4],
        })
    for idx, name in enumerate(list(game.get('startingLocations') or [])[:8]):
        label = str(name).strip()
        if not label:
            continue
        places.append({
            'id': stable_id('place', world_id, 'start', label, digest=f'{seed + 40 + idx:x}'),
            'name': label,
            'kind': 'location',
            'summary': 'Starting location from the world frame.',
            'tags': ['starting'],
            'parentRegionId': places[0]['id'] if places else '',
        })

    institutions: list[dict[str, Any]] = []
    for idx, fac in enumerate(list(preview.get('factions') or [])):
        if not isinstance(fac, dict):
            continue
        name = str(fac.get('name') or f'Faction {idx + 1}')
        place_id = places[idx % len(places)]['id'] if places else ''
        institutions.append({
            'id': stable_id('inst', world_id, name, digest=f'{seed + 80 + idx:x}'),
            'name': name,
            'kind': 'institution',
            'summary': ' · '.join(str(fac.get(k) or '') for k in ('agenda', 'method', 'signature') if fac.get(k))[:800],
            'placeId': place_id,
            'weakness': str(fac.get('weakness') or ''),
        })

    characters: list[dict[str, Any]] = []
    npc_rows = [dict(n) for n in (game.get('npcs') or []) if isinstance(n, dict)]
    archetypes = list((GENRE_BLUEPRINTS.get(resolved_genre) or {}).get('archetypes') or ['Witness', 'Guide', 'Rival', 'Keeper'])
    # Population may exceed legacy create_game_session [:8] truncations; selection stays lot-based.
    target_pop = max(12, int((COMPLEXITY_BLUEPRINTS.get(extent) or {}).get('factions') or 4) * 3)
    while len(npc_rows) < target_pop:
        i = len(npc_rows)
        role = archetypes[i % len(archetypes)]
        place = places[i % len(places)] if places else {}
        npc_rows.append({
            'name': f'{role} of {place.get("name") or "the marches"} {i + 1}',
            'role': role,
            'summary': f'{role} tied to {place.get("name") or "the prepared region"}.',
            'knownInfo': [f'Knows a local detail about {place.get("name") or "here"}.'],
            'secrets': [f'Private pressure linked to {place.get("landmark") or place.get("name") or "the site"}.'],
        })
    for idx, npc in enumerate(npc_rows):
        name = str(npc.get('name') or f'Character {idx + 1}')
        place_id = places[idx % len(places)]['id'] if places else ''
        characters.append({
            'id': str(npc.get('id') or stable_id('char', world_id, name, digest=f'{seed + 120 + idx:x}')),
            'name': name,
            'role': str(npc.get('role') or 'witness'),
            'summary': str(npc.get('summary') or npc.get('biography') or '')[:800],
            'placeId': place_id,
            'secrets': list(npc.get('secrets') or [])[:6],
            'knownInfo': list(npc.get('knownInfo') or npc.get('known_info') or [])[:8],
            'genre': resolved_genre,
        })

    constraints = _genre_constraints(resolved_genre, magic)
    timeline = list(preview.get('worldTimeline') or foundry.get('worldTimeline') or [])[:12]
    categories = {
        'geography': {
            'summary': str(game.get('summary') or preview.get('premise') or '')[:600],
            'entries': [{'id': p['id'], 'label': p['name']} for p in places],
        },
        'history': {
            'summary': 'History threads and clocks prepared with the world frame.',
            'entries': timeline or list(preview.get('adventureSeeds') or [])[:8],
        },
        'civilizations': {
            'summary': 'Societies and customs derived from factions and genre pillars.',
            'entries': institutions[:12],
        },
        'establishments': {
            'summary': 'Persistent institutions and signatures.',
            'entries': [{'id': i['id'], 'label': i['name'], 'placeId': i.get('placeId')} for i in institutions],
        },
        'technologies': {
            'summary': f'Tech/magic posture: tech={tech}, magic={magic}.',
            'entries': list(constraints.get('pillars') or [])[:6],
        },
        'fauna_flora': {
            'summary': 'Local landmarks and ecological pressure points.',
            'entries': [p.get('landmark') for p in places if p.get('landmark')][:8],
        },
        'characters': {
            'summary': f'{len(characters)} characterized figures; prompt batches select subsets without truncating storage.',
            'entries': [{'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')} for c in characters],
        },
    }
    return {
        'version': WORLD_PREP_CONTRACT_VERSION,
        'kind': 'world_initial',
        'worldId': world_id,
        'title': title,
        'extent': extent,
        'genre': resolved_genre,
        'constraints': constraints,
        'categories': categories,
        'places': places,
        'institutions': institutions,
        'characters': characters,
        'sourcePackId': str(record.get('id') or ''),
        'createdAt': _utc(),
    }


def build_scenario_document(
    *,
    world_doc: dict[str, Any],
    campaign_pack: dict[str, Any],
    seed: int,
    region_count: int = 2,
    cast_count: int = 4,
    player_character_ids: list[str] | None = None,
    attachment_character_ids: list[str] | None = None,
) -> dict[str, Any]:
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict)]
    characters = [c for c in (world_doc.get('characters') or []) if isinstance(c, dict)]
    region_ids = [str(p['id']) for p in places[: max(1, region_count)]]
    cast_ids = [str(c['id']) for c in characters[: max(2, cast_count)]]
    pc_ids = [str(x) for x in (player_character_ids or []) if str(x).strip()]
    attach_ids = [str(x) for x in (attachment_character_ids or []) if str(x).strip()]
    record = campaign_pack.get('record') if isinstance(campaign_pack.get('record'), dict) else {}
    preview = campaign_pack.get('preview') if isinstance(campaign_pack.get('preview'), dict) else {}
    game = record.get('game') if isinstance(record.get('game'), dict) else (
        campaign_pack.get('game') if isinstance(campaign_pack.get('game'), dict) else campaign_pack
    )
    title = str(record.get('title') or preview.get('title') or campaign_pack.get('title') or game.get('title') or 'Local scenario')
    scenario_id = stable_id('scenario', world_doc.get('worldId', 'world'), title, digest=f'{seed:x}')
    hooks = list(preview.get('entryFrames') or preview.get('openingVariations') or game.get('hooks') or [])
    approaches: list[dict[str, Any]] = []
    for idx, item in enumerate(hooks[:6]):
        if isinstance(item, dict):
            text = str(item.get('text') or item.get('label') or item.get('summary') or item.get('visibleHook') or '').strip()
        else:
            text = str(item).strip()
        if text:
            approaches.append({
                'id': stable_id('approach', scenario_id, text[:40], digest=f'{seed + 10 + idx:x}'),
                'label': text[:240],
                'consequence': str(item.get('consequence') if isinstance(item, dict) else '')[:240]
                or f'Consequence path {idx + 1}: alters pressure at a concrete place.',
            })
    visible = str(preview.get('visibleHook') or '').strip()
    if visible and not any(a.get('label') == visible[:240] for a in approaches):
        approaches.insert(0, {
            'id': stable_id('approach', scenario_id, 'visible', digest=f'{seed + 9:x}'),
            'label': visible[:240],
            'consequence': 'Public commitment that shifts faction attention.',
        })
    if len(approaches) < 2:
        approaches = [
            {
                'id': stable_id('approach', scenario_id, 'negotiate', digest=f'{seed + 11:x}'),
                'label': 'Négocier avec les figures présentes sur place.',
                'consequence': 'Gagne un allié local mais expose une dette publique.',
            },
            {
                'id': stable_id('approach', scenario_id, 'observe', digest=f'{seed + 12:x}'),
                'label': 'Observer discrètement un site persistant avant d’agir.',
                'consequence': 'Conserve la discrétion mais laisse avancer une horloge adverse.',
            },
            {
                'id': stable_id('approach', scenario_id, 'side', digest=f'{seed + 13:x}'),
                'label': 'Suivre une piste secondaire facultative sans bloquer l’objectif.',
                'consequence': 'Ouvre une intrigue optionnelle sans résoudre le front principal.',
            },
        ]
    # Bind stakes to real PCs when available, else to cast attachments.
    stake_targets = pc_ids or attach_ids or cast_ids
    stakes = []
    if stake_targets:
        stakes.append({
            'actorRef': stake_targets[0],
            'playerCharacterId': stake_targets[0] if stake_targets[0] in pc_ids else '',
            'text': 'Protéger une obligation personnelle avant la fermeture du lieu.',
        })
    if len(stake_targets) > 1:
        stakes.append({
            'actorRef': stake_targets[1],
            'playerCharacterId': stake_targets[1] if stake_targets[1] in pc_ids else '',
            'text': 'Obtenir une information que seul un personnage local détient.',
        })
    elif stake_targets:
        stakes.append({
            'actorRef': stake_targets[0],
            'playerCharacterId': stake_targets[0] if stake_targets[0] in pc_ids else '',
            'text': 'Choisir quelle attache personnelle sacrifier pour avancer.',
        })
    antagonist_id = ''
    for c in characters:
        role = str(c.get('role') or '').casefold()
        if any(tok in role for tok in ('rival', 'antagon', 'hunter', 'warden', 'tax')):
            antagonist_id = str(c.get('id') or '')
            break
    if not antagonist_id and cast_ids:
        antagonist_id = cast_ids[-1]
    optional_threads = [
        {'id': stable_id('thread', scenario_id, 'side', digest=f'{seed + 1:x}'), 'label': 'Rumeur locale facultative', 'required': False},
        {'id': stable_id('thread', scenario_id, 'debt', digest=f'{seed + 2:x}'), 'label': 'Dettes d’un établissement', 'required': False},
    ]
    concrete_places = [
        {
            'placeId': pid,
            'detail': next((str(p.get('landmark') or p.get('summary') or p.get('name') or '') for p in places if str(p.get('id')) == pid), ''),
        }
        for pid in region_ids
    ]
    return {
        'version': WORLD_PREP_CONTRACT_VERSION,
        'kind': 'scenario_dossier',
        'scenarioId': scenario_id,
        'worldId': str(world_doc.get('worldId') or ''),
        'title': title,
        'regionPlaceIds': region_ids,
        'castCharacterIds': cast_ids,
        'playerCharacterIds': pc_ids,
        'attachmentCharacterIds': attach_ids,
        'personalStakes': stakes,
        'openApproaches': approaches,
        'optionalThreads': optional_threads,
        'concretePlaces': concrete_places,
        'antagonistCharacterId': antagonist_id,
        'genreConstraints': deepcopy(world_doc.get('constraints') or {}),
        'concretePuzzle': {
            'id': stable_id('puzzle', scenario_id, digest=f'{seed + 3:x}'),
            'label': 'Repère concret à vérifier sur place',
            'text': 'Un détail matériel du lieu (sceau, registre, mécanisme) doit être confronté avant de conclure.',
            'placeId': region_ids[0] if region_ids else '',
        },
        'createdAt': _utc(),
    }


def run_deterministic_prep_chain(
    *,
    extent: str = 'medium',
    genre: str = 'fantasy',
    seed: int = 4222,
    resume_plan: dict[str, Any] | None = None,
    stop_after: str | None = None,
) -> dict[str, Any]:
    """First verifiable prep chain: choices → world → scenario → verify.

    Deterministic studios only (no paid provider). Supports resume of accepted steps.
    """
    plan = deepcopy(resume_plan) if isinstance(resume_plan, dict) else empty_artifact_plan(extent=extent, genre=genre)
    plan['extent'] = extent
    plan['genre'] = genre

    steps = plan.get('steps') if isinstance(plan.get('steps'), dict) else {}

    def done(step_id: str) -> bool:
        row = steps.get(step_id) if isinstance(steps.get(step_id), dict) else {}
        return bool(row.get('accepted')) and isinstance(row.get('artifact'), dict)

    # 1. choices / constraints
    if not done('choices_constraints'):
        choices = {
            'extent': extent,
            'genre': genre,
            'seed': seed,
            'complexity': deepcopy(COMPLEXITY_BLUEPRINTS.get(extent) or COMPLEXITY_BLUEPRINTS['medium']),
            'constraints': _genre_constraints(genre, 'medium' if genre != 'hard_science' else 'none'),
        }
        _accept_step(plan, 'choices_constraints', choices)
        if stop_after == 'choices_constraints':
            return {'plan': plan, 'world': None, 'scenario': None, 'stoppedAfter': stop_after, 'worldReady': False, 'scenarioReady': False}

    choices = (steps.get('choices_constraints') or {}).get('artifact') or {}

    # 2–5. physical world + societies + establishments/characters + present state
    # (single studio frame, then split into inspectable artifacts)
    if not done('physical_world'):
        frame = generate_world_frame({
            'seed': seed,
            'complexityLevel': extent,
            'genre': genre,
            'detailDepth': 'table_ready',
            'title': f'Prepared world ({genre}/{extent})',
        })
        world_doc = build_world_document_from_frame(frame, extent=extent, seed=seed, genre=genre)
        _accept_step(plan, 'physical_world', {
            'places': world_doc['places'],
            'geography': world_doc['categories']['geography'],
        })
        _accept_step(plan, 'history_societies', {
            'history': world_doc['categories']['history'],
            'civilizations': world_doc['categories']['civilizations'],
            'constraints': world_doc['constraints'],
        })
        _accept_step(plan, 'establishments_characters', {
            'institutions': world_doc['institutions'],
            'characters': world_doc['characters'],
            'establishments': world_doc['categories']['establishments'],
        })
        _accept_step(plan, 'present_state', {
            'worldId': world_doc['worldId'],
            'technologies': world_doc['categories']['technologies'],
            'fauna_flora': world_doc['categories']['fauna_flora'],
            'worldDocument': world_doc,
        })
        if stop_after in {'physical_world', 'history_societies', 'establishments_characters', 'present_state'}:
            ready = world_readiness(world_doc, extent=extent)
            return {'plan': plan, 'world': world_doc, 'scenario': None, 'stoppedAfter': stop_after, 'worldReady': ready['ready'], 'scenarioReady': False, 'worldReadiness': ready}

    world_doc = ((steps.get('present_state') or {}).get('artifact') or {}).get('worldDocument')
    if not isinstance(world_doc, dict):
        # Rebuild from physical_world if resume mid-chain without present_state artifact body
        frame = generate_world_frame({'seed': seed, 'complexityLevel': extent, 'genre': genre, 'detailDepth': 'table_ready'})
        world_doc = build_world_document_from_frame(frame, extent=extent, seed=seed, genre=genre)

    world_ready = world_readiness(world_doc, extent=extent)
    if not world_ready['ready']:
        _accept_step(plan, 'verify_publish', {'worldReadiness': world_ready, 'scenarioReadiness': None}, missing=world_ready['missing'])
        return {
            'plan': plan,
            'world': world_doc,
            'scenario': None,
            'worldReady': False,
            'scenarioReady': False,
            'worldReadiness': world_ready,
            'blocked': True,
            'reason': 'world_incomplete',
        }

    # 6. local scenario referencing world entities
    if not done('local_scenario'):
        world_pack = build_inline_pack(
            'world',
            {
                'id': str(world_doc.get('sourcePackId') or world_doc['worldId']),
                'title': str(world_doc.get('title') or 'World'),
                'description': '',
                'game': {
                    'genre': genre,
                    'npcs': world_doc.get('characters') or [],
                    'regions': world_doc.get('places') or [],
                },
            },
            fallback_id=str(world_doc.get('worldId') or 'world_prep'),
            fallback_title=str(world_doc.get('title') or 'World'),
        )
        campaign = generate_campaign_frame(
            {'seed': seed + 17, 'title': 'Région de scénario', 'prepDepth': 'table_ready'},
            world=world_pack,
        )
        scenario_doc = build_scenario_document(world_doc=world_doc, campaign_pack=campaign, seed=seed + 17)
        scenario_doc = enrich_scenario_from_provider_plan(scenario_doc, world_doc, None, player_rows=[], npc_cast=None)
        _accept_step(plan, 'local_scenario', {'scenarioDocument': scenario_doc, 'campaignTitle': str(campaign.get('title') or '')})
        if stop_after == 'local_scenario':
            sready = scenario_readiness(scenario_doc, world_doc)
            return {'plan': plan, 'world': world_doc, 'scenario': scenario_doc, 'stoppedAfter': stop_after, 'worldReady': True, 'scenarioReady': sready['ready'], 'scenarioReadiness': sready}

    scenario_doc = ((steps.get('local_scenario') or {}).get('artifact') or {}).get('scenarioDocument')
    if isinstance(scenario_doc, dict) and not (scenario_doc.get('causalSituation') or {}).get('summary'):
        scenario_doc = enrich_scenario_from_provider_plan(scenario_doc, world_doc, None, player_rows=[], npc_cast=None)
    scenario_ready = scenario_readiness(scenario_doc or {}, world_doc)

    # 7. verify / publish
    missing = list(world_ready['missing']) + [f'scenario:{m}' for m in scenario_ready['missing']]
    publish = {
        'worldId': world_doc.get('worldId'),
        'scenarioId': (scenario_doc or {}).get('scenarioId'),
        'worldReadiness': world_ready,
        'scenarioReadiness': scenario_ready,
        'callContextSample': select_call_context(world_doc=world_doc, scenario_doc=scenario_doc, max_entities=4),
        'publishedAt': _utc() if not missing else '',
    }
    _accept_step(plan, 'verify_publish', publish, missing=missing)

    return {
        'plan': plan,
        'world': world_doc,
        'scenario': scenario_doc,
        'worldReady': world_ready['ready'],
        'scenarioReady': scenario_ready['ready'],
        'worldReadiness': world_ready,
        'scenarioReadiness': scenario_ready,
        'published': not missing,
        'callContextSample': publish['callContextSample'],
    }


def apply_recorded_world_event(world_doc: dict[str, Any], *, event_id: str, place_id: str, summary: str, changes: dict[str, Any] | None = None) -> dict[str, Any]:
    """Campaign-facing evolution: record an event and update a place without rewriting ids."""
    doc = deepcopy(world_doc)
    history = doc.setdefault('eventLog', [])
    if not isinstance(history, list):
        history = []
        doc['eventLog'] = history
    history.append({
        'id': str(event_id or stable_id('evt', doc.get('worldId', 'world'))),
        'placeId': place_id,
        'summary': str(summary or '')[:500],
        'at': _utc(),
        'changes': deepcopy(changes or {}),
    })
    for place in doc.get('places') or []:
        if isinstance(place, dict) and str(place.get('id')) == str(place_id):
            if changes and changes.get('condition'):
                place['condition'] = str(changes.get('condition'))
            place['lastEventId'] = history[-1]['id']
            break
    return doc


def actor_knowledge_slice(
    world_doc: dict[str, Any],
    character_id: str,
    *,
    viewer_actor_id: str = '',
    viewer_role: str = '',
    include_gm_secrets: bool = False,
) -> dict[str, Any]:
    """Project knowledge for one character. Passing character_id alone never authorizes secrets.

    Secrets are returned only when the viewer is that character, or when an explicit
    GM/operator role is authorized via viewer_role / include_gm_secrets.
    """
    row = next(
        (c for c in (world_doc.get('characters') or []) if isinstance(c, dict) and str(c.get('id')) == str(character_id)),
        None,
    )
    if not isinstance(row, dict):
        return {'characterId': character_id, 'knownInfo': [], 'secrets': [], 'missing': True, 'authorized': False}
    known = list(row.get('knownInfo') or [])
    secrets = list(row.get('secrets') or [])
    gm_roles = {'gm', 'gm_presenter', 'operator', 'creative_critique', 'campaign_architect', 'world_foundry'}
    is_self = bool(viewer_actor_id) and str(viewer_actor_id) == str(character_id)
    is_gm = bool(include_gm_secrets) or str(viewer_role or '').strip().lower() in gm_roles
    authorized = is_self or is_gm
    return {
        'characterId': character_id,
        'knownInfo': known,
        'secrets': secrets if authorized else [],
        'authorized': authorized,
        'authorization': 'self' if is_self else ('gm_role' if is_gm else 'denied'),
        'note': 'character_id alone does not authorize secret disclosure.',
    }


def ensure_world_prep_store(state: dict[str, Any]) -> dict[str, Any]:
    """Persist worldPrep beside preparationArtifacts; not a second orchestrator."""
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    if str(store.get('version') or '') != WORLD_PREP_CONTRACT_VERSION:
        extent = str(((state.get('config') or {}).get('worldComplexity') or (state.get('meta') or {}).get('worldComplexity') or 'medium'))
        genre = str((((state.get('meta') or {}).get('launchIntent') or {}).get('settingGenre') or ((state.get('config') or {}).get('launchIntent') or {}).get('settingGenre') or 'fantasy'))
        store = {
            'version': WORLD_PREP_CONTRACT_VERSION,
            'plan': empty_artifact_plan(extent=extent or 'medium', genre=genre or 'fantasy'),
            'acceptedWorld': None,
            'acceptedScenario': None,
            'provisional': {},
            'updatedAt': _utc(),
        }
    state['worldPrep'] = store
    return store


def accepted_world_document(state: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(state, dict):
        return None
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    doc = store.get('acceptedWorld')
    return deepcopy(doc) if isinstance(doc, dict) else None


def accepted_scenario_document(state: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(state, dict):
        return None
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    doc = store.get('acceptedScenario')
    return deepcopy(doc) if isinstance(doc, dict) else None


def world_prep_opening_blockers(state: dict[str, Any]) -> list[str]:
    """Opening depends on accepted world + scenario artefacts."""
    blockers: list[str] = []
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    world = store.get('acceptedWorld') if isinstance(store.get('acceptedWorld'), dict) else None
    scenario = store.get('acceptedScenario') if isinstance(store.get('acceptedScenario'), dict) else None
    if not world:
        blockers.append('Monde préparé non accepté')
    else:
        ready = world_readiness(world, extent=str((store.get('plan') or {}).get('extent') or world.get('extent') or 'medium'))
        if not ready['ready']:
            blockers.append('Monde incomplet: ' + ', '.join(ready['missing'][:4]))
    if not scenario:
        blockers.append('Dossier de scénario non accepté')
    elif world:
        sready = scenario_readiness(scenario, world)
        if not sready['ready']:
            blockers.append('Scénario incomplet: ' + ', '.join(sready['missing'][:4]))
    return blockers


def invalidate_world_prep_steps(state: dict[str, Any], *, task_ids: list[str] | None = None) -> list[str]:
    """Clear accepted artefacts when upstream prep tasks are invalidated."""
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else None
    if not isinstance(store, dict):
        return []
    changed = set(task_ids or [])
    cleared: list[str] = []
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else empty_artifact_plan()
    steps = plan.get('steps') if isinstance(plan.get('steps'), dict) else {}
    if 'world_context' in changed:
        for step_id in ('physical_world', 'history_societies', 'establishments_characters', 'present_state', 'local_scenario', 'verify_publish'):
            row = steps.get(step_id) if isinstance(steps.get(step_id), dict) else None
            if row:
                row.update({'status': 'pending', 'accepted': False, 'fingerprint': '', 'artifact': None, 'missing': [], 'updatedAt': _utc()})
                cleared.append(step_id)
        store['acceptedWorld'] = None
        store['acceptedScenario'] = None
        store['provisional'] = {}
    elif 'scenario_plan' in changed:
        for step_id in ('local_scenario', 'verify_publish'):
            row = steps.get(step_id) if isinstance(steps.get(step_id), dict) else None
            if row:
                row.update({'status': 'pending', 'accepted': False, 'fingerprint': '', 'artifact': None, 'missing': [], 'updatedAt': _utc()})
                cleared.append(step_id)
        store['acceptedScenario'] = None
    plan['steps'] = steps
    store['plan'] = plan
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    return cleared


def _label_of(item: Any) -> str:
    if isinstance(item, dict):
        return str(item.get('name') or item.get('label') or item.get('title') or item.get('text') or '').strip()
    return str(item or '').strip()


def _merge_unique_entries(existing: list[Any], incoming: list[Any], *, keyfn) -> list[Any]:
    seen = {keyfn(row) for row in existing if keyfn(row)}
    out = list(existing)
    for row in incoming:
        key = keyfn(row)
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def enrich_world_from_provider_foundry(
    world_doc: dict[str, Any],
    foundry: dict[str, Any] | None,
    critique: dict[str, Any] | None = None,
    *,
    seed: int = 0,
) -> dict[str, Any]:
    """Fold validated LLM foundry/critique into durable world entities without wiping ids."""
    doc = deepcopy(world_doc)
    if not isinstance(foundry, dict):
        return doc
    world_id = str(doc.get('worldId') or 'world')
    places = doc.setdefault('places', [])
    institutions = doc.setdefault('institutions', [])
    categories = doc.setdefault('categories', {})
    provenance = doc.setdefault('creativeProvenance', {})
    provenance['worldFoundry'] = {
        'provider': str(foundry.get('provider') or ''),
        'model': str(foundry.get('model') or ''),
        'version': str(foundry.get('version') or ''),
        'integratedAt': _utc(),
    }

    # Geography → places (routes/resources when present).
    new_places = []
    for idx, row in enumerate(list(foundry.get('geography') or [])):
        if isinstance(row, dict):
            name = _label_of(row)
            summary = str(row.get('pressure') or row.get('summary') or row.get('function') or '')[:800]
            resources = list(row.get('resources') or [])[:6]
            routes = list(row.get('routes') or row.get('distances') or [])[:6]
        else:
            name = _label_of(row)
            summary = ''
            resources, routes = [], []
        if not name:
            continue
        place = {
            'id': stable_id('place', world_id, 'foundry', name, digest=f'{seed + 900 + idx:x}'),
            'name': name,
            'kind': 'region' if not routes else 'route_node',
            'summary': summary or f'Geography pressure around {name}.',
            'resources': resources,
            'routes': routes,
            'source': 'provider_world_foundry',
        }
        new_places.append(place)
    places[:] = _merge_unique_entries(
        [p for p in places if isinstance(p, dict)],
        new_places,
        keyfn=lambda p: str(p.get('name') or '').casefold(),
    )

    # History beats → history category + present pressures (not forced antagonists).
    history_entries = list((categories.get('history') or {}).get('entries') or [])
    for beat in list(foundry.get('historyBeats') or []):
        text = _label_of(beat) if not isinstance(beat, dict) else str(beat.get('text') or beat.get('label') or beat.get('name') or '')
        if text:
            history_entries.append({'id': stable_id('hist', world_id, text[:40], digest=hashlib.sha256(text.encode()).hexdigest()[:8]), 'label': text[:240], 'source': 'provider_world_foundry'})
    categories['history'] = {
        'summary': str((categories.get('history') or {}).get('summary') or '') or 'History threads enriched by world foundry.',
        'entries': history_entries[:24],
    }

    # Factions → institutions (no automatic antagonist flag).
    place_ids = [str(p.get('id')) for p in places if isinstance(p, dict) and p.get('id')]
    new_inst = []
    for idx, fac in enumerate(list(foundry.get('factions') or [])):
        if not isinstance(fac, dict):
            name = _label_of(fac)
            fac = {'name': name} if name else {}
        name = _label_of(fac)
        if not name:
            continue
        new_inst.append({
            'id': stable_id('inst', world_id, 'foundry', name, digest=f'{seed + 950 + idx:x}'),
            'name': name,
            'kind': 'faction',
            'summary': ' · '.join(str(fac.get(k) or '') for k in ('agenda', 'method', 'signature', 'pressure') if fac.get(k))[:800]
            or str(fac.get('summary') or '')[:800],
            'placeId': place_ids[idx % len(place_ids)] if place_ids else '',
            'objectives': [str(fac.get('agenda') or '')] if fac.get('agenda') else [],
            'source': 'provider_world_foundry',
        })
    institutions[:] = _merge_unique_entries(
        [i for i in institutions if isinstance(i, dict)],
        new_inst,
        keyfn=lambda i: str(i.get('name') or '').casefold(),
    )

    pillars = [str(x) for x in (foundry.get('pillars') or []) if str(x).strip()]
    invariants = [str(x) for x in (foundry.get('invariants') or []) if str(x).strip()]
    if pillars or invariants:
        constraints = doc.setdefault('constraints', {})
        constraints['pillars'] = list(dict.fromkeys(list(constraints.get('pillars') or []) + pillars))[:12]
        constraints['invariants'] = list(dict.fromkeys(list(constraints.get('invariants') or []) + invariants))[:12]

    # Present pressures / independent evolutions (not player-triggered crises by default).
    pressures = []
    for hook in list(foundry.get('improvisationHooks') or []):
        text = _label_of(hook)
        if text:
            pressures.append({'id': stable_id('pressure', world_id, text[:40], digest=hashlib.sha256(text.encode()).hexdigest()[:8]), 'text': text[:240], 'source': 'provider_world_foundry'})
    contradictions = [str(x) for x in (foundry.get('contradictionsToWatch') or []) if str(x).strip()]
    doc['presentState'] = {
        'pressures': pressures[:12],
        'contradictionsToWatch': contradictions[:8],
        'independentEvolutions': [
            {'id': stable_id('evol', world_id, 'clock', digest=f'{seed + 990:x}'), 'text': 'Local clocks advance even if the party stays idle.', 'source': 'provider_world_foundry'}
        ],
    }

    if isinstance(critique, dict) and critique.get('revisedSummary'):
        provenance['creativeCritique'] = {
            'subject': str(critique.get('subject') or 'world_foundry'),
            'revisedSummary': str(critique.get('revisedSummary') or '')[:1200],
            'revisedHooks': list(critique.get('revisedHooks') or [])[:8],
            'integratedAt': _utc(),
        }
        for hook in list(critique.get('revisedHooks') or []):
            text = str(hook).strip()
            if text:
                doc['presentState']['pressures'].append({
                    'id': stable_id('pressure', world_id, 'critique', text[:40], digest=hashlib.sha256(text.encode()).hexdigest()[:8]),
                    'text': text[:240],
                    'source': 'provider_creative_critique',
                })
        geo = categories.setdefault('geography', {'summary': '', 'entries': []})
        geo['summary'] = (str(critique.get('revisedSummary') or '')[:600] + ' ' + str(geo.get('summary') or '')).strip()[:800]

    # Refresh category indexes from entities (do not invent antagonists per region).
    categories['geography'] = {
        'summary': str((categories.get('geography') or {}).get('summary') or doc.get('presentState', {}).get('pressures', [{}])[0].get('text') or 'Geography enriched by foundry.')[:800],
        'entries': [{'id': p['id'], 'label': p['name'], 'resources': p.get('resources'), 'routes': p.get('routes')} for p in places if isinstance(p, dict)][:40],
    }
    categories['civilizations'] = {
        'summary': str((categories.get('civilizations') or {}).get('summary') or 'Societies and customs from factions and foundry pillars.')[:800],
        'entries': institutions[:24],
    }
    categories['establishments'] = {
        'summary': str((categories.get('establishments') or {}).get('summary') or 'Persistent institutions and signatures.')[:800],
        'entries': [{'id': i['id'], 'label': i['name'], 'placeId': i.get('placeId')} for i in institutions if isinstance(i, dict)][:24],
    }
    categories['characters'] = {
        'summary': str((categories.get('characters') or {}).get('summary') or f"{len(doc.get('characters') or [])} characterized figures.")[:800],
        'entries': [{'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')} for c in (doc.get('characters') or []) if isinstance(c, dict)][:80],
    }
    doc['places'] = places
    doc['institutions'] = institutions
    doc['categories'] = categories
    return doc


def enrich_world_from_session_actors(world_doc: dict[str, Any], state: dict[str, Any], *, seed: int = 0) -> dict[str, Any]:
    """Sync NPC roster into accepted world characters without truncating population."""
    doc = deepcopy(world_doc)
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    places = doc.get('places') or []
    characters = list(doc.get('characters') or [])
    by_id = {str(c.get('id')): idx for idx, c in enumerate(characters) if isinstance(c, dict)}
    by_name = {str(c.get('name') or '').casefold(): idx for idx, c in enumerate(characters) if isinstance(c, dict)}
    for idx, npc in enumerate(actors.get('npcs') or []):
        if not isinstance(npc, dict):
            continue
        nid = str(npc.get('id') or '')
        name = str(npc.get('name') or '')
        secrets = []
        if npc.get('providerSecret'):
            secrets.append(str(npc.get('providerSecret')))
        if npc.get('secret'):
            secrets.append(str(npc.get('secret')))
        secrets.extend([str(s) for s in (npc.get('secrets') or []) if str(s).strip()])
        known = list(npc.get('knownInfo') or [])
        if npc.get('providerNpcHook'):
            known.append(str(npc.get('providerNpcHook')))
        payload = {
            'id': nid or stable_id('char', doc.get('worldId', 'world'), name or f'npc-{idx}', digest=f'{seed + 700 + idx:x}'),
            'name': name or f'NPC {idx + 1}',
            'role': str(npc.get('narrativeRole') or npc.get('role') or 'witness'),
            'summary': str(npc.get('biography') or npc.get('summary') or npc.get('providerAgenda') or '')[:800],
            'placeId': places[idx % len(places)]['id'] if places else '',
            'secrets': list(dict.fromkeys(secrets))[:8],
            'knownInfo': list(dict.fromkeys(str(x) for x in known if str(x).strip()))[:10],
            'objectives': [str(npc.get('providerAgenda') or '')] if npc.get('providerAgenda') else [],
            'source': 'session_actors',
        }
        target = by_id.get(nid) if nid else None
        if target is None:
            target = by_name.get(name.casefold()) if name else None
        if target is None:
            characters.append(payload)
            by_id[payload['id']] = len(characters) - 1
            by_name[payload['name'].casefold()] = len(characters) - 1
        else:
            # Enrich without erasing prior facts / stable id.
            prev = characters[target]
            payload['id'] = str(prev.get('id') or payload['id'])
            payload['secrets'] = list(dict.fromkeys(list(prev.get('secrets') or []) + payload['secrets']))[:8]
            payload['knownInfo'] = list(dict.fromkeys(list(prev.get('knownInfo') or []) + payload['knownInfo']))[:10]
            if prev.get('summary') and not payload.get('summary'):
                payload['summary'] = prev.get('summary')
            if prev.get('placeId'):
                payload['placeId'] = prev.get('placeId')
            characters[target] = payload
    doc['characters'] = characters
    cats = doc.setdefault('categories', {})
    cats['characters'] = {
        'summary': f'{len(characters)} characterized figures; lots select subsets without truncating storage.',
        'entries': [{'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')} for c in characters if isinstance(c, dict)],
    }
    return doc


def enrich_scenario_from_provider_plan(
    scenario_doc: dict[str, Any],
    world_doc: dict[str, Any],
    provider_plan: dict[str, Any] | None,
    *,
    player_rows: list[dict[str, Any]] | None = None,
    npc_cast: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a true scenario dossier on top of accepted world + provider plan + PCs."""
    doc = deepcopy(scenario_doc)
    plan = provider_plan if isinstance(provider_plan, dict) else {}
    world_chars = {str(c.get('id')): c for c in (world_doc.get('characters') or []) if isinstance(c, dict)}
    world_places = {str(p.get('id')): p for p in (world_doc.get('places') or []) if isinstance(p, dict)}

    if plan.get('title'):
        doc['title'] = str(plan.get('title'))
    causal_summary = str(
        plan.get('summary')
        or plan.get('openingPressure')
        or (doc.get('causalSituation') or {}).get('summary')
        or ''
    ).strip()
    if not causal_summary:
        approaches = doc.get('openApproaches') or []
        first = approaches[0] if approaches else {}
        approach_label = first.get('label') if isinstance(first, dict) else str(first or '')
        causal_summary = (
            f"{doc.get('title') or 'Situation locale'} — "
            f"pression initiale sur les lieux persistants"
            f"{(' ; amorce : ' + approach_label) if approach_label else ''}."
        )
    doc['causalSituation'] = {
        'summary': causal_summary[:1200],
        'tone': str(plan.get('tone') or ''),
        'openingPressure': str(plan.get('openingPressure') or '')[:800],
        'source': 'provider_scenario_plan' if plan else 'local_bootstrap',
    }
    # Collective + individual stakes from real PCs.
    pcs = [p for p in (player_rows or []) if isinstance(p, dict) and p.get('id')]
    stakes = list(doc.get('personalStakes') or [])
    for pc in pcs:
        pid = str(pc.get('id'))
        if any(str(s.get('actorRef')) == pid for s in stakes if isinstance(s, dict)):
            continue
        stakes.append({
            'actorRef': pid,
            'playerCharacterId': pid,
            'text': str(pc.get('privateObjective') or pc.get('biography') or f"Obligation personnelle de {pc.get('name') or 'PJ'} dans la région.")[:320],
            'scope': 'individual',
        })
    if pcs and not any(s.get('scope') == 'collective' for s in stakes if isinstance(s, dict)):
        stakes.append({
            'actorRef': str(pcs[0].get('id')),
            'playerCharacterId': str(pcs[0].get('id')),
            'text': str(plan.get('summary') or 'Tenir ensemble face à la pression locale sans perdre leurs attaches.')[:320],
            'scope': 'collective',
        })
    doc['personalStakes'] = stakes

    # Important NPCs: objectives + knowledge from world / cast updates.
    important = []
    for cid in list(doc.get('castCharacterIds') or [])[:8]:
        char = world_chars.get(str(cid)) or {}
        important.append({
            'characterId': str(cid),
            'name': str(char.get('name') or ''),
            'objectives': list(char.get('objectives') or [])[:4],
            'knownInfo': list(char.get('knownInfo') or [])[:6],
            'secrets': list(char.get('secrets') or [])[:4],
        })
    if isinstance(npc_cast, dict):
        for upd in list(npc_cast.get('npcUpdates') or [])[:8]:
            if not isinstance(upd, dict):
                continue
            important.append({
                'characterId': str(upd.get('id') or ''),
                'name': str(upd.get('name') or ''),
                'objectives': [str(upd.get('agenda') or '')] if upd.get('agenda') else [],
                'knownInfo': [str(upd.get('hook') or '')] if upd.get('hook') else [],
                'secrets': [str(upd.get('secret') or '')] if upd.get('secret') else [],
                'source': 'provider_npc_cast',
            })
    doc['importantNpcs'] = important

    # Playable places with persistent layout elements.
    playable = []
    for pid in list(doc.get('regionPlaceIds') or []):
        place = world_places.get(str(pid)) or {}
        playable.append({
            'placeId': str(pid),
            'name': str(place.get('name') or ''),
            'disposition': str(place.get('summary') or '')[:400],
            'persistentElements': [
                x for x in [place.get('landmark'), *(place.get('resources') or [])] if x
            ][:6],
            'opportunities': [str(h) for h in (doc.get('openApproaches') or [])[:2]],
            'obstacles': list((doc.get('concretePuzzle') and [doc['concretePuzzle'].get('label')]) or [])[:3],
        })
    doc['playablePlaces'] = playable
    doc['cluesAndInfo'] = [str(x) for x in (plan.get('memorySeeds') or plan.get('npcHooks') or []) if str(x).strip()][:10]

    # Possible developments + ignore/abandon branch.
    fronts = [f for f in (plan.get('fronts') or []) if isinstance(f, dict)]
    developments = []
    for fr in fronts[:6]:
        developments.append({
            'id': stable_id('dev', doc.get('scenarioId', 'sc'), _label_of(fr), digest=hashlib.sha256(_label_of(fr).encode()).hexdigest()[:8]),
            'label': _label_of(fr),
            'ifPlayersAct': str(fr.get('pressure') or 'La pression se déplace selon l’approche choisie.')[:320],
            'ifPlayersIgnore': str(fr.get('pressure') or 'La situation empire hors champ.')[:320],
        })
    if not developments:
        developments = [{
            'id': stable_id('dev', doc.get('scenarioId', 'sc'), 'idle', digest='idle'),
            'label': 'Pression locale',
            'ifPlayersAct': 'Les approches ouvertes modifient les lieux persistants.',
            'ifPlayersIgnore': 'Les horloges du présentState avancent sans les PJ.',
        }]
    doc['possibleDevelopments'] = developments
    doc['ifIgnored'] = {
        'summary': 'Si les PJ abandonnent, les pressions du présent et les fronts locaux évoluent sans réécrire les identités.',
        'developments': [d.get('ifPlayersIgnore') for d in developments][:4],
    }

    # Antagonist / puzzle only when fronts or plan warrant it — do not invent per region.
    if fronts:
        ant = str(doc.get('antagonistCharacterId') or '')
        if ant:
            doc['antagonist'] = {'characterId': ant, 'reason': 'Front pressure implies opposition', 'optional': False}
    else:
        doc.pop('antagonist', None)

    doc['prepTools'] = {
        'fronts': fronts[:6],
        'beats': list(plan.get('beats') or [])[:8],
        'note': 'Fronts and beats are preparation tools, not a mandatory script.',
    }
    doc['creativeProvenance'] = {
        'providerScenarioPlan': bool(plan),
        'provider': str(plan.get('provider') or ''),
        'model': str(plan.get('model') or ''),
        'integratedAt': _utc(),
    }
    return doc


def project_knowledge_for_capability(
    world_doc: dict[str, Any],
    character_id: str,
    *,
    capability: Any = None,
) -> dict[str, Any]:
    """Secrets only when capability frontier authorizes (operator/GM scopes or self actor)."""
    role = str(getattr(capability, 'role', '') or '')
    actor_id = str(getattr(capability, 'actor_id', '') or getattr(capability, 'actorId', '') or '')
    scopes = set(getattr(capability, 'scopes', ()) or [])
    is_operator = role == 'operator' or '*' in scopes or 'view:canonical' in scopes and role in {'operator', 'human_gm', 'gm'}
    # Player tokens with only view:player must not read others' secrets even if they pass character_id.
    if role in {'player', ''} and 'view:canonical' not in scopes and '*' not in scopes:
        return actor_knowledge_slice(
            world_doc, character_id,
            viewer_actor_id=actor_id,
            viewer_role='player',
            include_gm_secrets=False,
        )
    if is_operator or role in {'operator', 'human_gm', 'gm', 'gm_presenter'}:
        return actor_knowledge_slice(
            world_doc, character_id,
            viewer_role='gm_presenter',
            include_gm_secrets=True,
        )
    return actor_knowledge_slice(
        world_doc, character_id,
        viewer_actor_id=actor_id,
        viewer_role=role,
        include_gm_secrets=False,
    )


def _world_doc_from_session_content(state: dict[str, Any], *, seed: int) -> dict[str, Any]:
    """Build a durable world document from session packs / choices (deterministic scaffold)."""
    content = state.get('content') if isinstance(state.get('content'), dict) else {}
    world_snap = content.get('world') if isinstance(content.get('world'), dict) else {}
    game = world_snap.get('gameSnapshot') if isinstance(world_snap.get('gameSnapshot'), dict) else {}
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    intent = config.get('launchIntent') if isinstance(config.get('launchIntent'), dict) else {}
    genre = str(intent.get('settingGenre') or game.get('genre') or 'fantasy')
    extent = str(config.get('worldComplexity') or (state.get('meta') or {}).get('worldComplexity') or 'medium') or 'medium'
    # Prefer regenerating a structured frame from table choices so categories are complete.
    frame = generate_world_frame({
        'seed': seed,
        'complexityLevel': extent,
        'genre': genre,
        'detailDepth': 'table_ready',
        'title': str(world_snap.get('title') or f'Prepared world ({genre}/{extent})'),
    })
    world_doc = build_world_document_from_frame(frame, extent=extent, seed=seed, genre=genre)
    # Preserve authored NPC population from the pack when larger than generated cast.
    pack_npcs = [n for n in (game.get('npcs') or []) if isinstance(n, dict)]
    if len(pack_npcs) > len(world_doc.get('characters') or []):
        places = world_doc.get('places') or []
        characters = []
        for idx, npc in enumerate(pack_npcs):
            name = str(npc.get('name') or f'Character {idx + 1}')
            place_id = places[idx % len(places)]['id'] if places else ''
            characters.append({
                'id': str(npc.get('id') or stable_id('char', world_doc['worldId'], name, digest=f'{seed + 120 + idx:x}')),
                'name': name,
                'role': str(npc.get('role') or 'witness'),
                'summary': str(npc.get('summary') or npc.get('biography') or '')[:800],
                'placeId': place_id,
                'secrets': list(npc.get('secrets') or [])[:6],
                'knownInfo': list(npc.get('knownInfo') or npc.get('known_info') or [])[:8],
                'genre': genre,
            })
        world_doc['characters'] = characters
        world_doc['categories']['characters'] = {
            'summary': f'{len(characters)} characterized figures retained from session pack.',
            'entries': [{'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')} for c in characters],
        }
    # Also fold session actors that are NPCs into the world cast without truncating.
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    existing_ids = {str(c.get('id')) for c in (world_doc.get('characters') or []) if isinstance(c, dict)}
    existing_names = {str(c.get('name') or '').casefold() for c in (world_doc.get('characters') or []) if isinstance(c, dict)}
    places = world_doc.get('places') or []
    for idx, npc in enumerate(actors.get('npcs') or []):
        if not isinstance(npc, dict):
            continue
        nid = str(npc.get('id') or '')
        name = str(npc.get('name') or '')
        if nid in existing_ids or name.casefold() in existing_names:
            continue
        place_id = places[idx % len(places)]['id'] if places else ''
        world_doc['characters'].append({
            'id': nid or stable_id('char', world_doc['worldId'], name or f'npc-{idx}', digest=f'{seed + 500 + idx:x}'),
            'name': name or f'NPC {idx + 1}',
            'role': str(npc.get('role') or 'witness'),
            'summary': str(npc.get('biography') or npc.get('summary') or '')[:800],
            'placeId': place_id,
            'secrets': [str(npc.get('secret') or '')] if npc.get('secret') else list(npc.get('secrets') or [])[:6],
            'knownInfo': list(npc.get('knownInfo') or [])[:8],
            'genre': genre,
        })
        existing_ids.add(str(world_doc['characters'][-1]['id']))
    world_doc['categories']['characters']['entries'] = [
        {'id': c['id'], 'label': c['name'], 'placeId': c.get('placeId')}
        for c in world_doc['characters'] if isinstance(c, dict)
    ]
    world_doc['categories']['characters']['summary'] = f"{len(world_doc['characters'])} characterized figures; prompt batches select subsets without truncating storage."
    return world_doc


def materialize_world_artifacts_for_session(state: dict[str, Any], *, seed: int = 0) -> dict[str, Any]:
    """Accept distinct world artefacts into state['worldPrep'] during world_context."""
    store = ensure_world_prep_store(state)
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else empty_artifact_plan()
    steps = plan.setdefault('steps', {})
    # Resume: reuse accepted present_state world document when fingerprint still valid.
    present = steps.get('present_state') if isinstance(steps.get('present_state'), dict) else {}
    if present.get('accepted') and isinstance(store.get('acceptedWorld'), dict):
        world_doc = deepcopy(store['acceptedWorld'])
        ready = world_readiness(world_doc, extent=str(plan.get('extent') or 'medium'))
        return {
            'worldReady': ready['ready'],
            'world': world_doc,
            'readiness': ready,
            'acceptedSteps': [k for k, v in steps.items() if isinstance(v, dict) and v.get('accepted')],
            'resumed': True,
        }
    world_doc = _world_doc_from_session_content(state, seed=seed or int(state.get('seed') or 0))
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    foundry = prepared.get('providerWorldFoundry') if isinstance(prepared.get('providerWorldFoundry'), dict) else None
    critique = prepared.get('providerCreativeCritique') if isinstance(prepared.get('providerCreativeCritique'), dict) else None
    # Creative productions must land in accepted entities (not only preparedScenario.*).
    world_doc = enrich_world_from_provider_foundry(world_doc, foundry, critique, seed=seed or int(state.get('seed') or 0))
    world_doc = enrich_world_from_session_actors(world_doc, state, seed=seed or int(state.get('seed') or 0))
    store['provisional']['worldDocument'] = deepcopy(world_doc)
    choices = {
        'extent': plan.get('extent'),
        'genre': plan.get('genre'),
        'seed': seed,
        'launchIntent': deepcopy(((state.get('config') or {}).get('launchIntent') or {})),
        'constraints': deepcopy(world_doc.get('constraints') or {}),
    }
    _accept_step(plan, 'choices_constraints', choices)
    _accept_step(plan, 'physical_world', {
        'places': world_doc['places'],
        'geography': world_doc['categories']['geography'],
        'resources': [p.get('resources') for p in world_doc['places'] if isinstance(p, dict) and p.get('resources')],
        'routes': [p.get('routes') for p in world_doc['places'] if isinstance(p, dict) and p.get('routes')],
        'creativeSource': bool(foundry),
    })
    _accept_step(plan, 'history_societies', {
        'history': world_doc['categories']['history'],
        'civilizations': world_doc['categories']['civilizations'],
        'constraints': world_doc['constraints'],
        'creativeSource': bool(foundry),
    })
    _accept_step(plan, 'establishments_characters', {
        'institutions': world_doc['institutions'],
        'characters': world_doc['characters'],
        'establishments': world_doc['categories']['establishments'],
        'creativeSource': bool(foundry),
    })
    _accept_step(plan, 'present_state', {
        'worldId': world_doc['worldId'],
        'technologies': world_doc['categories']['technologies'],
        'fauna_flora': world_doc['categories']['fauna_flora'],
        'presentState': world_doc.get('presentState') or {},
        'worldDocument': world_doc,
        'creativeSource': bool(foundry or critique),
    })
    ready = world_readiness(world_doc, extent=str(plan.get('extent') or 'medium'))
    if ready['ready']:
        store['acceptedWorld'] = deepcopy(world_doc)
        store['provisional'].pop('worldDocument', None)
    else:
        store['acceptedWorld'] = None
    store['plan'] = plan
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    return {
        'worldReady': ready['ready'],
        'world': world_doc,
        'readiness': ready,
        'acceptedSteps': [k for k, v in steps.items() if isinstance(v, dict) and v.get('accepted')],
        'creativeIntegrated': bool(foundry or critique),
        'resumed': False,
    }


def materialize_scenario_artifact_for_session(state: dict[str, Any], *, seed: int = 0) -> dict[str, Any]:
    """Accept scenario dossier into state['worldPrep'] during scenario_plan."""
    store = ensure_world_prep_store(state)
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else empty_artifact_plan()
    steps = plan.setdefault('steps', {})
    world_doc = store.get('acceptedWorld') if isinstance(store.get('acceptedWorld'), dict) else None
    if not isinstance(world_doc, dict):
        # World must already be accepted via world_context; do not invent a parallel path.
        return {
            'scenarioReady': False,
            'scenario': None,
            'readiness': {'ready': False, 'missing': ['accepted_world_required']},
        }
    local = steps.get('local_scenario') if isinstance(steps.get('local_scenario'), dict) else {}
    if local.get('accepted') and isinstance(store.get('acceptedScenario'), dict):
        scenario_doc = deepcopy(store['acceptedScenario'])
        ready = scenario_readiness(scenario_doc, world_doc)
        return {
            'scenarioReady': ready['ready'],
            'scenario': scenario_doc,
            'readiness': ready,
            'resumed': True,
        }
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    pc_ids = [str(a.get('id')) for a in (actors.get('humans') or []) if isinstance(a, dict) and a.get('id')]
    # Attachments: NPCs explicitly linked to a PC via relationship or attachment field.
    attach_ids: list[str] = []
    for npc in actors.get('npcs') or []:
        if not isinstance(npc, dict):
            continue
        linked = str(npc.get('attachedToActorId') or npc.get('attachmentActorId') or '')
        if linked and linked in pc_ids:
            attach_ids.append(str(npc.get('id')))
    content = state.get('content') if isinstance(state.get('content'), dict) else {}
    scenario_snap = content.get('scenario') if isinstance(content.get('scenario'), dict) else {}
    campaign_pack = {
        'title': str(scenario_snap.get('title') or 'Local scenario'),
        'game': scenario_snap.get('gameSnapshot') if isinstance(scenario_snap.get('gameSnapshot'), dict) else {},
        'preview': {},
        'record': {'title': scenario_snap.get('title'), 'game': scenario_snap.get('gameSnapshot') if isinstance(scenario_snap.get('gameSnapshot'), dict) else {}},
    }
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    provider_plan = prepared.get('providerScenarioPlan') if isinstance(prepared.get('providerScenarioPlan'), dict) else {}
    if provider_plan:
        campaign_pack['preview'] = {
            'visibleHook': str(provider_plan.get('openingPressure') or provider_plan.get('summary') or ''),
            'entryFrames': list(provider_plan.get('beats') or [])[:6],
        }
        campaign_pack['title'] = str(provider_plan.get('title') or campaign_pack['title'])
    scenario_doc = build_scenario_document(
        world_doc=world_doc,
        campaign_pack=campaign_pack,
        seed=seed or int(state.get('seed') or 0) + 17,
        player_character_ids=pc_ids,
        attachment_character_ids=attach_ids,
    )
    npc_cast = prepared.get('providerNpcCast') if isinstance(prepared.get('providerNpcCast'), dict) else None
    scenario_doc = enrich_scenario_from_provider_plan(
        scenario_doc,
        world_doc,
        provider_plan,
        player_rows=list(actors.get('humans') or []),
        npc_cast=npc_cast,
    )
    # Scenario readiness requires causal situation when provider plan existed or always for dossier depth.
    if not str((scenario_doc.get('causalSituation') or {}).get('summary') or '').strip():
        scenario_doc['causalSituation'] = {
            'summary': str(scenario_doc.get('title') or 'Situation locale') + ' — pression initiale sur les lieux persistants.',
            'source': 'local_bootstrap',
        }
    store['provisional']['scenarioDocument'] = deepcopy(scenario_doc)
    ready = scenario_readiness(scenario_doc, world_doc)
    _accept_step(plan, 'local_scenario', {'scenarioDocument': scenario_doc}, missing=ready['missing'])
    missing = list(world_readiness(world_doc, extent=str(plan.get('extent') or 'medium'))['missing'])
    missing.extend([f'scenario:{m}' for m in ready['missing']])
    _accept_step(plan, 'verify_publish', {
        'worldId': world_doc.get('worldId'),
        'scenarioId': scenario_doc.get('scenarioId'),
        'publishedAt': _utc() if not missing else '',
    }, missing=missing)
    if ready['ready'] and not missing:
        store['acceptedScenario'] = deepcopy(scenario_doc)
        store['provisional'].pop('scenarioDocument', None)
    else:
        store['acceptedScenario'] = None
    store['plan'] = plan
    store['updatedAt'] = _utc()
    state['worldPrep'] = store
    # Mirror into preparedScenario for GM consultation without a second orchestrator.
    prepared['acceptedWorldPrep'] = {
        'worldId': world_doc.get('worldId'),
        'scenarioId': scenario_doc.get('scenarioId'),
        'acceptedAt': store.get('updatedAt'),
    }
    state['preparedScenario'] = prepared
    return {
        'scenarioReady': ready['ready'] and not missing,
        'scenario': scenario_doc,
        'readiness': ready,
        'resumed': False,
    }


def _sim_token(genre: str, kind: str, seed: int, index: int = 0) -> str:
    """Opaque procedural label — not a proper name, not a pre-written scenario title."""
    g = _SAFE.sub('-', str(genre or 'genre').casefold()).strip('-') or 'genre'
    return f'{g}-{kind}-{int(seed) % 997}-{index}'


def simulate_llm_world_foundry_response(
    *,
    genre: str = 'fantasy',
    seed: int = 0,
    choice_tags: list[str] | None = None,
) -> dict[str, Any]:
    """Generic free fixture. Labels are procedural from genre/seed/choices — no proper nouns."""
    tags = [str(t) for t in (choice_tags or []) if str(t).strip()][:4]
    tag_note = f" (choices: {', '.join(tags)})" if tags else ''
    primary = _sim_token(genre, 'region', seed, 0)
    secondary = _sim_token(genre, 'region', seed, 1)
    faction_a = _sim_token(genre, 'faction', seed, 0)
    faction_b = _sim_token(genre, 'faction', seed, 1)
    return {
        'pillars': [f'{genre} coherence pillar', f'{genre} travel constraint'],
        'invariants': ['No silent truncation of stored cast', 'Genre constraints bind improvisation'],
        'factions': [
            {'name': faction_a, 'agenda': f'Hold a local access point{tag_note}'},
            {'name': faction_b, 'agenda': f'Conceal a contested resource{tag_note}'},
        ],
        'geography': [
            {
                'name': primary,
                'pressure': f'environmental clock on the primary site{tag_note}',
                'resources': [f'{genre}-resource-a', f'{genre}-resource-b'],
                'routes': [{'to': secondary, 'distance': 'half day'}],
            },
            {
                'name': secondary,
                'pressure': f'secondary corridor under contested access{tag_note}',
                'resources': [f'{genre}-resource-c'],
                'routes': [{'to': primary, 'distance': 'short crawl'}],
            },
        ],
        'historyBeats': [f'A prior settlement failure reshaped {primary}'],
        'improvisationHooks': [f'A courier refuses a sealed pouch near {primary}'],
        'contradictionsToWatch': [f'Official records omit a path between {primary} and {secondary}'],
    }


def simulate_llm_creative_critique_response(
    *,
    subject: str = 'world_foundry',
    genre: str = 'fantasy',
    seed: int = 0,
) -> dict[str, Any]:
    """Generic critique fixture — revises structure, does not invent named scenarios."""
    primary = _sim_token(genre, 'region', seed, 0)
    return {
        'revisedSummary': f'Revised {subject}: keep {primary} and its corridor as playable geography under {genre} constraints.',
        'strengths': ['Concrete places', 'Distinct approaches'],
        'risks': ['Cast density may overwhelm opening'],
        'revisedHooks': [
            f'Inspect the contested record at {primary} before the clock advances',
            f'Offer safe passage along the secondary corridor without revealing the omitted path',
        ],
        'keepInvariants': ['Genre constraints', 'Stable entity ids'],
    }


def simulate_llm_scenario_plan_response(
    *,
    genre: str = 'fantasy',
    seed: int = 0,
    choice_tags: list[str] | None = None,
) -> dict[str, Any]:
    """Generic scenario-plan fixture with fields required by replace_generated_plan."""
    tags = [str(t) for t in (choice_tags or []) if str(t).strip()][:4]
    tag_note = f" informed by {', '.join(tags)}" if tags else ''
    primary = _sim_token(genre, 'region', seed, 0)
    situation = _sim_token(genre, 'situation', seed, 0)
    return {
        'title': situation,
        'summary': f'A local pressure at {primary} forces a choice between public and covert approaches{tag_note}.',
        'tone': f'{genre}-table tension',
        'openingPressure': f'The clock at {primary} advances while evidence can still be secured or lost.',
        'fronts': [{'name': _sim_token(genre, 'front', seed, 0), 'pressure': 'evidence fades if ignored for a day'}],
        'beats': [{'label': _sim_token(genre, 'beat', seed, 0), 'purpose': 'force a visible public or covert choice'}],
        'npcHooks': [f'A local witness knows which access point was altered near {primary}.'],
        'memorySeeds': [f'A path around {primary} is missing from official records.'],
        # Required by narrative_focus.replace_generated_plan for generate mode:
        'hiddenTruth': f'The omitted path around {primary} is deliberate{tag_note}.',
        'objective': f'Secure or expose the contested access at {primary} before the clock closes.',
        'openingLocation': primary,
        'leadWeb': [
            {'playerView': f'Public rumor points to {primary} as the immediate site.'},
            {'playerView': f'A quieter corridor offers another approach without committing the table.'},
        ],
    }


def simulate_llm_npc_cast_response(*, genre: str = 'fantasy', seed: int = 0) -> dict[str, Any]:
    """Generic cast fixture: update roster roles; optional extra figure uses procedural label only."""
    extra = _sim_token(genre, 'figure', seed, 9)
    return {
        'npcUpdates': [
            {
                'name': 'Figure 0',
                'role': 'local access keeper',
                'voice': 'measured, guarded',
                'hook': 'Saw the access point altered at first light',
                'agenda': 'Keep the keepers blameless',
                'secret': 'Accepted a quiet favor to look away',
            }
        ],
        'newNpcs': [
            {
                'name': extra,
                'role': 'corridor guide',
                'voice': 'soft, precise',
                'hook': 'Offers a route map for protection',
                'agenda': 'Trade the omitted route once',
                'secret': 'Still holds the original omitted sketch',
                'importance': 'secondary',
            }
        ],
        'castNotes': ['Local pressure links the keeper and the corridor guide.'],
        'memorySeeds': [f'{extra} stays near the secondary corridor between shifts.'],
    }


def gm_accepted_prep_context(state: dict[str, Any]) -> dict[str, Any]:
    """Projection for MJ consultation of accepted artefacts and their evolutions."""
    world = accepted_world_document(state)
    scenario = accepted_scenario_document(state)
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    return {
        'version': WORLD_PREP_CONTRACT_VERSION,
        'world': {
            'worldId': (world or {}).get('worldId'),
            'title': (world or {}).get('title'),
            'placeCount': len((world or {}).get('places') or []),
            'characterCount': len((world or {}).get('characters') or []),
            'eventLog': list((world or {}).get('eventLog') or [])[-8:],
        } if world else None,
        'scenario': {
            'scenarioId': (scenario or {}).get('scenarioId'),
            'title': (scenario or {}).get('title'),
            'regionPlaceIds': list((scenario or {}).get('regionPlaceIds') or []),
            'personalStakes': list((scenario or {}).get('personalStakes') or [])[:6],
            'openApproaches': list((scenario or {}).get('openApproaches') or [])[:6],
            'optionalThreads': list((scenario or {}).get('optionalThreads') or [])[:4],
        } if scenario else None,
        'plan': deepcopy(store.get('plan') or {}),
        'provisionalKeys': list((store.get('provisional') or {}).keys()),
        'openingBlockers': world_prep_opening_blockers(state),
    }
