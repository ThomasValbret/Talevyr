from __future__ import annotations

import hashlib
import re
from copy import deepcopy
from typing import Any

from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo.temporal_memory import append_canonical_event


WORLD_CONTINUITY_VERSION = 'world_continuity_runtime_v1'

_TIME_BUCKETS = (
    (0, 'night'),
    (300, 'dawn'),
    (480, 'morning'),
    (720, 'midday'),
    (840, 'afternoon'),
    (1080, 'evening'),
    (1260, 'night'),
)



def _clean(value: Any, limit: int = 260) -> str:
    if isinstance(value, bool):
        raw = 'true' if value else 'false'
    elif value is None:
        raw = ''
    else:
        raw = str(value)
    return re.sub(r'\s+', ' ', raw).strip()[:limit]



def _slug(value: Any, fallback: str = 'item') -> str:
    raw = re.sub(r'[^a-z0-9]+', '-', str(value or '').lower()).strip('-')
    return raw or fallback



def _hash(value: Any, size: int = 16) -> str:
    return hashlib.sha256(str(value or '').encode('utf-8')).hexdigest()[:size]



def location_id(value: Any) -> str:
    """Return the canonical lightweight world-memory location id.

    The historical world-memory layer already uses underscore slugs without a
    prefix.  Reusing that shape avoids two records for the same place when the
    v296 continuity runtime ingests older saves or location consequences.
    """
    raw = re.sub(r'[^a-z0-9]+', '_', str(value or '').strip().lower()).strip('_')
    return raw or 'unknown_place'



def _language(state: dict[str, Any]) -> str:
    meta = state.get('meta') if isinstance(state.get('meta'), dict) else {}
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    return str(meta.get('language') or config.get('language') or 'en').lower()



def _is_french(state: dict[str, Any]) -> bool:
    return _language(state).startswith('fr')


def _condition_label(state: dict[str, Any], condition: str) -> str:
    key = str(condition or 'stable').strip().lower()
    if _is_french(state):
        labels = {
            'stable': 'stable',
            'searched_and_disturbed': 'fouillé et dérangé',
            'burned': 'brûlé',
            'collapsed': 'effondré',
            'sealed': 'condamné',
            'forced_open': 'forcé et ouvert',
            'compromised': 'compromis',
            'isolated': 'isolé',
            'damaged': 'endommagé',
            'destroyed': 'détruit',
            'occupied': 'occupé',
            'abandoned': 'abandonné',
            'flooded': 'inondé',
            'provisional_crossing': 'franchissable par un passage provisoire',
        }
        return labels.get(key, key.replace('_', ' '))
    return key.replace('_', ' ')


def _genre(state: dict[str, Any]) -> str:
    automatic = state.get('automaticGameGeneration') if isinstance(state.get('automaticGameGeneration'), dict) else {}
    intent = automatic.get('intent') if isinstance(automatic.get('intent'), dict) else {}
    setting = str(intent.get('settingGenre') or '').lower()
    game_types = {str(value).lower() for value in (intent.get('gameTypes') or []) if str(value)}
    ruleset = str((((state.get('content') or {}).get('ruleset') or {}).get('id') or '')).lower()
    if setting == 'cyberpunk' or ruleset == 'graphwrite_edge':
        return 'cyberpunk'
    if ruleset == 'graphwrite_gothic':
        return 'gothic'
    if 'investigation' in game_types or 'horror' in game_types or ruleset == 'graphwrite_investigation':
        return 'investigation_horror'
    if setting == 'fantasy' or ruleset == 'graphwrite_adventure':
        return 'fantasy_adventure'
    return 'generic'



def _front_cadence_minutes(state: dict[str, Any]) -> int:
    return {
        'cyberpunk': 180,
        'investigation_horror': 360,
        'gothic': 360,
        'fantasy_adventure': 480,
        'generic': 480,
    }.get(_genre(state), 480)



def _npc_cadence_minutes(state: dict[str, Any]) -> int:
    return {
        'cyberpunk': 240,
        'investigation_horror': 420,
        'gothic': 360,
        'fantasy_adventure': 600,
        'generic': 480,
    }.get(_genre(state), 480)



def _time_of_day(minute_of_day: int) -> str:
    result = 'night'
    for threshold, label in _TIME_BUCKETS:
        if minute_of_day >= threshold:
            result = label
    return result



def _clock_payload(total_minutes: int, start_minute_of_day: int = 480) -> dict[str, Any]:
    total_minutes = max(0, int(total_minutes or 0))
    absolute = start_minute_of_day + total_minutes
    day_index = absolute // 1440 + 1
    minute_of_day = absolute % 1440
    hour = minute_of_day // 60
    minute = minute_of_day % 60
    return {
        'elapsedMinutes': total_minutes,
        'dayIndex': day_index,
        'minuteOfDay': minute_of_day,
        'hour': hour,
        'minute': minute,
        'timeOfDay': _time_of_day(minute_of_day),
        'label': f'Day {day_index} · {hour:02d}:{minute:02d}',
    }



def _scene_snapshot(state: dict[str, Any], runtime: dict[str, Any]) -> dict[str, Any]:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    clock = runtime.get('clock') if isinstance(runtime.get('clock'), dict) else _clock_payload(0)
    sequence = max(1, int(runtime.get('nextSceneSeq') or 1))
    current_id = str((runtime.get('currentScene') or {}).get('sceneId') or f'scene_{sequence:04d}')
    location_name = _clean(scene.get('location') or 'Unknown place', 120)
    return {
        'sceneId': current_id,
        'sequence': sequence,
        'locationId': location_id(location_name),
        'locationName': location_name,
        'objective': _clean(scene.get('objective') or '', 220),
        'danger': _clean(scene.get('danger') or '', 220),
        'status': str(scene.get('status') or 'active'),
        'startedAtMinute': int(clock.get('elapsedMinutes') or 0),
        'startedAtLabel': str(clock.get('label') or ''),
        'worldMemorySceneNo': int(((state.get('worldMemory') or {}).get('currentSceneNo') or sequence)),
    }



def _actors(state: dict[str, Any]) -> list[dict[str, Any]]:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    rows: list[dict[str, Any]] = []
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for actor in actors.get(bucket) or []:
            if isinstance(actor, dict) and str(actor.get('id') or ''):
                rows.append(actor)
    return rows



def _npc_rows(state: dict[str, Any]) -> list[dict[str, Any]]:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    return [row for row in (actors.get('npcs') or []) if isinstance(row, dict) and str(row.get('id') or '')]



def _prepared_fronts(state: dict[str, Any]) -> list[dict[str, Any]]:
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    return [row for row in (prepared.get('fronts') or []) if isinstance(row, dict)]



def _ensure_location_record(runtime: dict[str, Any], *, name: str, baseline: str = '') -> dict[str, Any]:
    name = _clean(name or 'Unknown place', 120)
    lid = location_id(name)
    locations = runtime.setdefault('locations', {})
    row = locations.get(lid) if isinstance(locations.get(lid), dict) else {
        'locationId': lid,
        'locationName': name,
        'baselineText': '',
        'firstVisitedAtMinute': int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0)),
        'lastVisitedAtMinute': 0,
        'visitCount': 0,
        'sceneIds': [],
        'persistentChangeIds': [],
        'elementIds': [],
        'threadIds': [],
        'influenceIds': [],
        'npcIds': [],
    }
    row['locationName'] = name
    if baseline and not str(row.get('baselineText') or '').strip():
        row['baselineText'] = str(baseline).strip()[:2400]
    locations[lid] = row
    return row



def _sync_locations_from_world_memory(state: dict[str, Any], runtime: dict[str, Any]) -> None:
    world_memory = state.get('worldMemory') if isinstance(state.get('worldMemory'), dict) else {}
    for raw in (world_memory.get('locations') or {}).values() if isinstance(world_memory.get('locations'), dict) else []:
        if not isinstance(raw, dict):
            continue
        row = _ensure_location_record(runtime, name=str(raw.get('locationName') or 'Unknown place'), baseline=str(raw.get('baselineText') or ''))
        changes = [item for item in (raw.get('persistentChanges') or []) if isinstance(item, dict)]
        for change in changes:
            cid = str(change.get('id') or '')
            if cid and cid not in row['persistentChangeIds']:
                row['persistentChangeIds'].append(cid)



def _sync_npcs(state: dict[str, Any], runtime: dict[str, Any]) -> None:
    current_location_id = str(((runtime.get('currentScene') or {}).get('locationId') or ''))
    now = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    cadence = _npc_cadence_minutes(state)
    npc_store = runtime.setdefault('npcs', {})
    for actor in _npc_rows(state):
        actor_id = str(actor.get('id') or '')
        frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
        anchors = [str(value) for value in (frame.get('locationAnchors') or actor.get('locationAnchors') or []) if str(value)]
        home_name = anchors[0] if anchors else str(((runtime.get('currentScene') or {}).get('locationName') or 'Unknown place'))
        home_id = location_id(home_name)
        row = npc_store.get(actor_id) if isinstance(npc_store.get(actor_id), dict) else {
            'actorId': actor_id,
            'actorName': str(actor.get('name') or ''),
            'homeLocationId': home_id,
            'homeLocationName': home_name,
            'currentLocationId': current_location_id,
            'currentLocationName': str(((runtime.get('currentScene') or {}).get('locationName') or '')),
            'presence': 'present',
            'lifeStatus': 'alive',
            'lastSeenAtMinute': now,
            'lastSeenSceneId': str(((runtime.get('currentScene') or {}).get('sceneId') or '')),
            'agenda': _clean(((actor.get('liveControl') or {}).get('agenda') if isinstance(actor.get('liveControl'), dict) else '') or actor.get('providerAgenda') or actor.get('policy') or '', 220),
            'nextActionAtMinute': now + cadence,
            'offscreenActionCount': 0,
            'lastOffscreenAction': {},
        }
        if actor.get('currentLocation') or actor.get('currentLocationId'):
            row['currentLocationName'] = str(actor.get('currentLocation') or actor['currentLocationId'])
            row['currentLocationId'] = str(actor.get('currentLocationId') or location_id(row['currentLocationName']))
            row['presence'] = 'present' if (row['currentLocationId'] == current_location_id or
                location_id(row['currentLocationName']) == current_location_id) else 'offscreen'
        row['actorName'] = str(actor.get('name') or row.get('actorName') or '')
        row['agenda'] = _clean(((actor.get('liveControl') or {}).get('agenda') if isinstance(actor.get('liveControl'), dict) else '') or actor.get('providerAgenda') or actor.get('policy') or row.get('agenda') or '', 220)
        row['conditions'] = [str(value) for value in (actor.get('conditions') or []) if str(value)][:8]
        if 'dead' in {value.lower() for value in row['conditions']}:
            row['lifeStatus'] = 'dead'
            row['presence'] = 'absent'
        npc_store[actor_id] = row
        for loc_id in {str(row.get('homeLocationId') or ''), str(row.get('currentLocationId') or '')}:
            if not loc_id:
                continue
            loc = runtime.get('locations', {}).get(loc_id)
            if isinstance(loc, dict) and actor_id not in loc['npcIds']:
                loc['npcIds'].append(actor_id)
        actor['currentLocation'] = str(row.get('currentLocationName') or '')
        actor['currentLocationId'] = str(row.get('currentLocationId') or '')
        actor['worldContinuity'] = {
            'currentLocationId': str(row.get('currentLocationId') or ''),
            'currentLocationName': str(row.get('currentLocationName') or ''),
            'presence': str(row.get('presence') or 'offscreen'),
            'lifeStatus': str(row.get('lifeStatus') or 'alive'),
        }



def _sync_fronts(state: dict[str, Any], runtime: dict[str, Any]) -> None:
    now = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    cadence = _front_cadence_minutes(state)
    store = runtime.setdefault('fronts', {})
    for index, front in enumerate(_prepared_fronts(state)):
        name = _clean(front.get('name') or f'Front {index + 1}', 120)
        front_id = f"front_{_slug(front.get('id') or name, str(index + 1))}"
        row = store.get(front_id) if isinstance(store.get(front_id), dict) else {
            'frontId': front_id,
            'name': name,
            'drive': _clean(front.get('drive') or front.get('pressure') or '', 220),
            'progress': 0,
            'status': 'active',
            'cadenceMinutes': cadence,
            'lastAdvancedAtMinute': now,
            'nextAdvanceAtMinute': now + cadence + (index * max(30, cadence // 5)),
            'advanceCount': 0,
            'lastPulse': {},
        }
        row['name'] = name
        row['drive'] = _clean(front.get('drive') or front.get('pressure') or row.get('drive') or '', 220)
        store[front_id] = row



def _ingest_world_memory_entries(state: dict[str, Any], runtime: dict[str, Any]) -> None:
    world_memory = state.get('worldMemory') if isinstance(state.get('worldMemory'), dict) else {}
    ingested = {str(value) for value in (runtime.get('ingestedWorldMemoryIds') or []) if str(value)}
    now = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    influences = runtime.setdefault('influences', {})
    for entry in [row for row in (world_memory.get('entries') or []) if isinstance(row, dict)]:
        entry_id = str(entry.get('id') or '')
        if not entry_id or entry_id in ingested:
            continue
        ingested.add(entry_id)
        # Older saves may have evicted the ingestion marker while retaining
        # the influence. Do not restart a resolved/expired effect on reload.
        influence_id = f"influence_{_hash(entry_id, 18)}"
        if influence_id in influences:
            continue
        kind = str(entry.get('kind') or 'world_fact')
        location_name = str(entry.get('locationName') or ((state.get('scene') or {}).get('location') or 'Unknown place'))
        lid = str(entry.get('locationId') or location_id(location_name))
        loc = _ensure_location_record(runtime, name=location_name)
        persistence = str(entry.get('persistence') or 'session')
        delay = 0
        if kind == 'social_consequence':
            delay = 60
        elif kind == 'world_initiative':
            delay = 120
        influence = {
            'id': influence_id,
            'kind': kind,
            'summary': _clean(entry.get('summary') or '', 320),
            'causeSummary': _clean(entry.get('causeSummary') or '', 220),
            'sourceRef': entry_id,
            'originLocationId': lid,
            'targetLocationId': lid,
            'createdAtMinute': now,
            'dueAtMinute': now + delay,
            'status': 'active' if delay <= 0 else 'scheduled',
            'visibility': 'shared',
            'persistence': persistence,
            'expiresAtMinute': now + 360 if persistence in {'transient', 'ephemeral'} else None,
            'tags': [str(value) for value in (entry.get('tags') or []) if str(value)][:8],
        }
        influences[influence_id] = influence
        if influence_id not in loc['influenceIds']:
            loc['influenceIds'].append(influence_id)
        if persistence not in {'transient', 'ephemeral'} and entry_id not in loc['persistentChangeIds']:
            loc['persistentChangeIds'].append(entry_id)
    ordered_ingested = list(dict.fromkeys(str(value) for value in (runtime.get('ingestedWorldMemoryIds') or []) if str(value)))
    previous_ids = set(ordered_ingested)
    ordered_ingested.extend(sorted(ingested - previous_ids))
    runtime['ingestedWorldMemoryIds'] = ordered_ingested



def _expire_runtime_rows(runtime: dict[str, Any]) -> None:
    now = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    for element in (runtime.get('elements') or {}).values():
        if not isinstance(element, dict):
            continue
        expires = element.get('expiresAtMinute')
        if expires is not None and int(expires or 0) <= now and str(element.get('status') or '') not in {'resolved', 'canonical'}:
            element['status'] = 'expired'
    for influence in (runtime.get('influences') or {}).values():
        if not isinstance(influence, dict):
            continue
        expires = influence.get('expiresAtMinute')
        if expires is not None and int(expires or 0) <= now and str(influence.get('status') or '') not in {'resolved'}:
            influence['status'] = 'expired'



def ensure_world_continuity_runtime(state: dict[str, Any]) -> dict[str, Any]:
    runtime = state.get('worldContinuityRuntime') if isinstance(state.get('worldContinuityRuntime'), dict) else {}
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    current_location_name = _clean(scene.get('location') or 'Unknown place', 120)
    if str(runtime.get('version') or '') != WORLD_CONTINUITY_VERSION:
        runtime = {
            'version': WORLD_CONTINUITY_VERSION,
            'clock': _clock_payload(0),
            'startMinuteOfDay': 480,
            'nextSceneSeq': 1,
            'currentScene': {},
            'sceneLedger': [],
            'locations': {},
            'npcs': {},
            'fronts': {},
            'elements': {},
            'threads': {},
            'influences': {},
            'backgroundEvents': [],
            'ingestedWorldMemoryIds': [],
            'lastTransition': {},
            'stats': {
                'sceneTransitions': 0,
                'minutesAdvanced': 0,
                'frontAdvances': 0,
                'npcOffscreenActions': 0,
                'elementsCarried': 0,
                'locationRevisits': 0,
            },
        }
    else:
        runtime = deepcopy(runtime)
    runtime.setdefault('startMinuteOfDay', 480)
    elapsed = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    runtime['clock'] = _clock_payload(elapsed, int(runtime.get('startMinuteOfDay') or 480))
    for key in ('locations', 'npcs', 'fronts', 'elements', 'threads', 'influences', 'stats'):
        if not isinstance(runtime.get(key), dict):
            runtime[key] = {}
    for key in ('sceneLedger', 'backgroundEvents', 'ingestedWorldMemoryIds'):
        if not isinstance(runtime.get(key), list):
            runtime[key] = []
    if not isinstance(runtime.get('lastTransition'), dict):
        runtime['lastTransition'] = {}
    runtime['nextSceneSeq'] = max(1, int(runtime.get('nextSceneSeq') or 1))
    current = runtime.get('currentScene') if isinstance(runtime.get('currentScene'), dict) else {}
    if not current:
        current = _scene_snapshot(state, runtime)
        runtime['currentScene'] = current
        runtime['nextSceneSeq'] = int(current.get('sequence') or 1) + 1
    current['locationName'] = current_location_name
    current['locationId'] = location_id(current_location_name)
    runtime['currentScene'] = current
    opening = state.get('openingSceneFrame') if isinstance(state.get('openingSceneFrame'), dict) else {}
    loc = _ensure_location_record(runtime, name=current_location_name, baseline=str(opening.get('text') or ''))
    if not int(loc.get('visitCount') or 0):
        loc['visitCount'] = 1
    loc['lastVisitedAtMinute'] = elapsed
    if str(current.get('sceneId') or '') not in loc['sceneIds']:
        loc['sceneIds'].append(str(current.get('sceneId') or ''))
    _sync_locations_from_world_memory(state, runtime)
    _sync_fronts(state, runtime)
    _sync_npcs(state, runtime)
    _ingest_world_memory_entries(state, runtime)
    _expire_runtime_rows(runtime)
    state['worldContinuityRuntime'] = runtime
    return runtime



def sync_world_continuity_from_state(state: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_world_continuity_runtime(state)
    current = runtime.get('currentScene') if isinstance(runtime.get('currentScene'), dict) else {}
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    current['objective'] = _clean(scene.get('objective') or current.get('objective') or '', 220)
    current['danger'] = _clean(scene.get('danger') or current.get('danger') or '', 220)
    current['status'] = str(scene.get('status') or current.get('status') or 'active')
    runtime['currentScene'] = current
    _ingest_world_memory_entries(state, runtime)
    _sync_npcs(state, runtime)
    _expire_runtime_rows(runtime)
    state['worldContinuityRuntime'] = runtime
    return runtime



def _element_persistence(detail: dict[str, Any], now: int) -> tuple[str, int | None]:
    source = str(detail.get('source') or '')
    status = str(detail.get('status') or '')
    interest = int(detail.get('interestCount') or 0)
    if status == 'promoted' or source in {'player_consequence', 'world', 'prepared_scene'}:
        return 'persistent', None
    if status in {'deepened', 'engaged'} or interest > 0:
        return 'lingering', now + 4320
    return 'transient', now + 720



def archive_current_scene(state: dict[str, Any], *, reason: str = '') -> dict[str, Any]:
    runtime = ensure_world_continuity_runtime(state)
    current = deepcopy(runtime.get('currentScene') or {})
    scene_id = str(current.get('sceneId') or '')
    if not scene_id:
        return {}
    if any(str(row.get('sceneId') or '') == scene_id for row in runtime.get('sceneLedger') or [] if isinstance(row, dict)):
        return next((deepcopy(row) for row in runtime['sceneLedger'] if isinstance(row, dict) and str(row.get('sceneId') or '') == scene_id), {})
    now = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    location_id_value = str(current.get('locationId') or '')
    location = runtime.get('locations', {}).get(location_id_value) if isinstance(runtime.get('locations'), dict) else None
    archived_detail_ids: list[str] = []
    archived_thread_ids: list[str] = []
    opportunity = state.get('sceneOpportunityRuntime') if isinstance(state.get('sceneOpportunityRuntime'), dict) else {}
    active_scene_key = str(opportunity.get('sceneKey') or '')
    for detail in (opportunity.get('details') or {}).values() if isinstance(opportunity.get('details'), dict) else []:
        if not isinstance(detail, dict):
            continue
        if active_scene_key and str(detail.get('sceneKey') or '') != active_scene_key:
            continue
        status = str(detail.get('status') or '')
        if status not in {'observed', 'engaged', 'deepened', 'promoted', 'texture', 'dormant'}:
            continue
        persistence, expires = _element_persistence(detail, now)
        element = {
            'id': str(detail.get('id') or ''),
            'sceneId': scene_id,
            'locationId': location_id_value,
            'summary': _clean(detail.get('summary') or '', 320),
            'source': str(detail.get('source') or ''),
            'kind': str(detail.get('kind') or 'detail'),
            'status': 'available' if persistence == 'persistent' else 'dormant',
            'persistence': persistence,
            'expiresAtMinute': expires,
            'playerInterest': int(detail.get('interestCount') or 0),
            'threadId': str(detail.get('threadId') or ''),
            'public': int(detail.get('presentedCount') or 0) > 0 or status in {'observed', 'engaged', 'deepened', 'promoted', 'texture'},
            'lastSeenAtMinute': now,
        }
        runtime['elements'][element['id']] = element
        archived_detail_ids.append(element['id'])
        if isinstance(location, dict) and element['id'] not in location['elementIds']:
            location['elementIds'].append(element['id'])
    for thread in (opportunity.get('threads') or {}).values() if isinstance(opportunity.get('threads'), dict) else []:
        if not isinstance(thread, dict) or str(thread.get('status') or '') == 'resolved':
            continue
        thread_id = str(thread.get('id') or '')
        if not thread_id:
            continue
        continuity_thread = {
            'id': thread_id,
            'detailId': str(thread.get('detailId') or ''),
            'title': _clean(thread.get('title') or '', 160),
            'summary': _clean(thread.get('summary') or '', 320),
            'originLocationId': str(thread.get('originLocationId') or location_id_value),
            'lastLocationId': location_id_value,
            'status': str(thread.get('status') or 'dormant'),
            'optional': True,
            'canonical': False,
            'createdAtMinute': int((runtime.get('threads', {}).get(thread_id) or {}).get('createdAtMinute') or now),
            'lastTouchedAtMinute': now,
            'interestCount': int(thread.get('interestCount') or 0),
            'linkedFront': str(thread.get('linkedFront') or ''),
        }
        runtime['threads'][thread_id] = continuity_thread
        archived_thread_ids.append(thread_id)
        if isinstance(location, dict) and thread_id not in location['threadIds']:
            location['threadIds'].append(thread_id)
    current['endedAtMinute'] = now
    current['endedAtLabel'] = str((runtime.get('clock') or {}).get('label') or '')
    current['endReason'] = _clean(reason or 'scene_transition', 180)
    current['archivedDetailIds'] = archived_detail_ids
    current['archivedThreadIds'] = archived_thread_ids
    current['outcome'] = str(((state.get('scene') or {}).get('status') or 'active'))
    runtime['sceneLedger'].append(current)
    if isinstance(location, dict):
        location['lastVisitedAtMinute'] = now
        location['lastSceneId'] = scene_id
    runtime['stats']['elementsCarried'] = int(runtime['stats'].get('elementsCarried') or 0) + len(archived_detail_ids)
    state['worldContinuityRuntime'] = runtime
    return deepcopy(current)



def _record_influence(
    runtime: dict[str, Any],
    *,
    kind: str,
    summary: str,
    origin_location_id: str = '',
    target_location_id: str = '',
    actor_id: str = '',
    due_at_minute: int | None = None,
    visibility: str = 'gm_only',
    persistence: str = 'session',
    source_ref: str = '',
    payload: dict[str, Any] | None = None,
    occurred_at_minute: int | None = None,
) -> dict[str, Any]:
    now = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    if occurred_at_minute is not None:
        now = int(occurred_at_minute)
    influence_id = f"influence_{_hash('|'.join([kind, summary, origin_location_id, target_location_id, actor_id, source_ref, str(now)]), 18)}"
    row = {
        'id': influence_id,
        'kind': str(kind or 'world_influence'),
        'summary': _clean(summary, 360),
        'originLocationId': str(origin_location_id or ''),
        'targetLocationId': str(target_location_id or origin_location_id or ''),
        'actorId': str(actor_id or ''),
        'createdAtMinute': now,
        'dueAtMinute': int(due_at_minute if due_at_minute is not None else now),
        'status': 'scheduled' if due_at_minute is not None and int(due_at_minute) > now else 'active',
        'visibility': str(visibility or 'gm_only'),
        'persistence': str(persistence or 'session'),
        'sourceRef': str(source_ref or ''),
        'payload': deepcopy(payload or {}),
    }
    runtime.setdefault('influences', {})[influence_id] = row
    target = runtime.get('locations', {}).get(row['targetLocationId']) if isinstance(runtime.get('locations'), dict) else None
    if isinstance(target, dict) and influence_id not in target['influenceIds']:
        target['influenceIds'].append(influence_id)
    return row



def _advance_fronts(state: dict[str, Any], runtime: dict[str, Any], *, previous_minute: int, current_minute: int) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for front in runtime.get('fronts', {}).values():
        if not isinstance(front, dict) or str(front.get('status') or 'active') != 'active':
            continue
        while (str(front.get('status') or 'active') == 'active'
               and int(front.get('nextAdvanceAtMinute') or 0) <= current_minute):
            front['progress'] = min(6, int(front.get('progress') or 0) + 1)
            front['advanceCount'] = int(front.get('advanceCount') or 0) + 1
            front['lastAdvancedAtMinute'] = int(front.get('nextAdvanceAtMinute') or 0)
            occurred = front['lastAdvancedAtMinute']
            front['nextAdvanceAtMinute'] = int(front['lastAdvancedAtMinute']) + max(60, int(front.get('cadenceMinutes') or 480))
            if int(front.get('progress') or 0) >= 6:
                front['status'] = 'escalated'
            if _is_french(state):
                summary = f"{front.get('name')} progresse hors champ : {front.get('drive') or 'sa pression se développe'}."
            else:
                summary = f"{front.get('name')} advances off-screen: {front.get('drive') or 'its pressure develops'}."
            pulse = _record_influence(
                runtime,
                kind='front_offscreen_progress',
                summary=summary,
                target_location_id=str(((runtime.get('currentScene') or {}).get('locationId') or '')),
                due_at_minute=occurred,
                occurred_at_minute=occurred,
                visibility='gm_only',
                source_ref=str(front.get('frontId') or ''),
                payload={'frontId': str(front.get('frontId') or ''), 'progress': int(front.get('progress') or 0)},
            )
            front['lastPulse'] = deepcopy(pulse)
            event = {
                'kind': 'front_offscreen_progress',
                'summary': summary,
                'frontId': str(front.get('frontId') or ''),
                'progress': int(front.get('progress') or 0),
                'atMinute': occurred,
                'visibility': 'gm_only',
            }
            events.append(event)
            append_canonical_event(
                state,
                kind='front_offscreen_progress',
                summary=summary,
                visibility='gm_only',
                source='world_continuity_time_advance',
                canonicality='background_world_event',
                details={'frontId': event['frontId'], 'progress': event['progress'], 'worldMinute': occurred},
            )
            runtime['stats']['frontAdvances'] = int(runtime['stats'].get('frontAdvances') or 0) + 1
    return events



def _npc_hook_summary(state: dict[str, Any], actor: dict[str, Any], npc_row: dict[str, Any]) -> tuple[str, str]:
    frame = actor.get('npcFrame') if isinstance(actor.get('npcFrame'), dict) else {}
    hooks = [row for row in (frame.get('initiativeHooks') or []) if isinstance(row, dict)]
    count = int(npc_row.get('offscreenActionCount') or 0)
    hook = hooks[count % len(hooks)] if hooks else {}
    kind = str(hook.get('kind') or 'world_action')
    label = _clean(hook.get('label') or '', 120)
    trigger = _clean(hook.get('trigger') or '', 220)
    agenda = _clean(npc_row.get('agenda') or '', 220)
    # A provider-authored motive is accepted cast data, not permission to
    # perform a legacy hook. On the clock, report intention only unless an
    # authoritative resolver below establishes an actual effect.
    if actor.get('providerAgenda') and agenda:
        name = npc_row.get('actorName') or ('Un PNJ' if _is_french(state) else 'An NPC')
        summary = (f"{name} poursuit son agenda : {agenda}" if _is_french(state)
                   else f"{name} pursues their agenda: {agenda}")
        return 'agenda_intention', summary
    if _is_french(state):
        summary = f"{npc_row.get('actorName') or 'Un PNJ'} agit hors champ"
        if label:
            summary += f" : {label}"
        elif agenda:
            summary += f" selon son agenda — {agenda}"
    else:
        summary = f"{npc_row.get('actorName') or 'An NPC'} acts off-screen"
        if label:
            summary += f": {label}"
        elif agenda:
            summary += f" according to {agenda}"
    if trigger:
        summary += f" ({trigger})"
    return kind, summary + '.'



def _advance_npcs(state: dict[str, Any], runtime: dict[str, Any], *, current_minute: int) -> list[dict[str, Any]]:
    actor_map = {str(row.get('id') or ''): row for row in _npc_rows(state)}
    cadence = _npc_cadence_minutes(state)
    events: list[dict[str, Any]] = []
    from branch_demo.world_campaign_layers import effective_world_document
    from branch_demo.causal_societies import resolve_member_autonomous_decision
    world = effective_world_document(state)

    for actor_id, npc in runtime.get('npcs', {}).items():
        if not isinstance(npc, dict) or str(npc.get('lifeStatus') or 'alive') != 'alive':
            continue
        actor = actor_map.get(str(actor_id)) or {}
        # Legacy entries without a schedule start at this boundary, not minute zero.
        due = int(npc.get('nextActionAtMinute') if npc.get('nextActionAtMinute') is not None else current_minute)
        while due <= current_minute:
            kind, summary = _npc_hook_summary(state, actor, npc)
            npc['offscreenActionCount'] = int(npc.get('offscreenActionCount') or 0) + 1
            npc['nextActionAtMinute'] = due + cadence
            decision = None
            if world and actor:
                decision = resolve_member_autonomous_decision(
                    state, world, actor_id=str(actor_id),
                    place_id=str(npc.get('currentLocationId') or ''),
                    at_minute=due, agenda=str(npc.get('agenda') or ''),
                    seed=int(state.get('seed') or 0),
                )
            if decision:
                kind = 'institutional_duty'
                name = str(npc.get('actorName') or actor_id)
                status = decision['status']
                if _is_french(state):
                    summary = f"{name} : décision liée à sa charge ({status}). {decision['motive']}"
                else:
                    summary = f"{name}: decision tied to duty ({status}). {decision['motive']}"
            npc['lastOffscreenAction'] = {'kind': kind, 'summary': summary, 'atMinute': due,
                                          'decision': deepcopy(decision),
                                          'effectApplied': bool((decision or {}).get('effectApplied'))}
            influence = _record_influence(
                runtime,
                kind='npc_offscreen_action',
                summary=summary,
                origin_location_id=str(npc.get('currentLocationId') or ''),
                target_location_id=str(npc.get('currentLocationId') or ''),
                actor_id=str(actor_id),
                due_at_minute=due,
                occurred_at_minute=due,
                visibility='gm_only',
                source_ref=f"npc:{actor_id}:{npc['offscreenActionCount']}",
                payload={'hookKind': kind, 'decisionId': (decision or {}).get('id'),
                         'effectApplied': bool((decision or {}).get('effectApplied'))},
            )
            event = {'kind': 'npc_offscreen_action', 'summary': summary, 'actorId': str(actor_id), 'atMinute': due, 'influenceId': influence['id'], 'visibility': 'gm_only',
                     'decision': deepcopy(decision)}
            events.append(event)
            append_canonical_event(
                state,
                kind='npc_offscreen_action',
                summary=summary,
                actor_id=str(actor_id),
                visibility='gm_only',
                source='world_continuity_time_advance',
                canonicality='background_world_event',
                details={'worldMinute': due, 'hookKind': kind, 'locationId': str(npc.get('currentLocationId') or ''),
                         'decisionId': (decision or {}).get('id'), 'practiceShiftId': (decision or {}).get('practiceShiftId')},
            )
            runtime['stats']['npcOffscreenActions'] = int(runtime['stats'].get('npcOffscreenActions') or 0) + 1
            due = npc['nextActionAtMinute']
    return events



def _activate_due_influences(runtime: dict[str, Any], *, current_minute: int) -> list[dict[str, Any]]:
    activated: list[dict[str, Any]] = []
    for influence in runtime.get('influences', {}).values():
        if not isinstance(influence, dict) or str(influence.get('status') or '') != 'scheduled':
            continue
        if int(influence.get('dueAtMinute') or 0) <= current_minute:
            influence['status'] = 'active'
            influence['activatedAtMinute'] = current_minute
            activated.append(deepcopy(influence))
    return activated



def advance_world_time(state: dict[str, Any], *, minutes: int, reason: str = '', source: str = 'scene_transition') -> dict[str, Any]:
    minutes = max(0, min(43_200, int(minutes or 0)))
    from branch_demo.material_economy import advance_material_economy
    from branch_demo.world_campaign_layers import reusable_world_document
    from branch_demo.historical_dossier import guard_clock
    previous_clock = ((state.get('worldContinuityRuntime') or {}).get('clock') or {})
    guard_clock(reusable_world_document(state), int(previous_clock.get('elapsedMinutes') or 0) + minutes)
    established_ids = {a['id'] for a in _npc_rows(state) if a.get('currentLocation') or a.get('currentLocationId')}
    runtime = ensure_world_continuity_runtime(state)
    previous = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    current = previous + minutes
    economic_events = advance_material_economy(
        state, reusable_world_document(state), previous_minute=previous, current_minute=current,
    ) if minutes > 0 else []
    runtime['clock'] = _clock_payload(current, int(runtime.get('startMinuteOfDay') or 480))
    runtime['stats']['minutesAdvanced'] = int(runtime['stats'].get('minutesAdvanced') or 0) + minutes
    activated = _activate_due_influences(runtime, current_minute=current)
    front_events = _advance_fronts(state, runtime, previous_minute=previous, current_minute=current) if minutes > 0 else []
    npc_events = _advance_npcs(state, runtime, current_minute=current) if minutes > 0 else []
    population_events: list[dict[str, Any]] = []
    if minutes > 0:
        try:
            from branch_demo.inhabited_region import advance_offscreen_affairs
            from branch_demo.world_prep_contract import accepted_world_document
            world_doc = accepted_world_document(state)
            if isinstance(world_doc, dict) and (world_doc.get('inhabitedRegion') or {}).get('ready'):
                population_events = advance_offscreen_affairs(
                    world_doc, state, minutes=minutes, reason=reason or source,
                )
                store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
                if store.get('acceptedWorld') is not None:
                    store['acceptedWorld'] = world_doc
                    state['worldPrep'] = store
        except Exception:
            population_events = []
    if minutes > 0:
        from branch_demo.site_routine_runtime import advance_site_routines
        npc_events.extend(advance_site_routines(state, runtime, reusable_world_document(state),
            previous_minute=previous, current_minute=current, established_ids=established_ids))
    time_summary = (
        f"Le temps du monde avance de {minutes} minutes."
        if _is_french(state) else f"World time advances by {minutes} minutes."
    )
    event = {
        'kind': 'world_time_advanced',
        'summary': time_summary,
        'fromMinute': previous,
        'toMinute': current,
        'reason': _clean(reason, 180),
        'source': source,
        'frontEvents': front_events,
        'npcEvents': npc_events,
        'populationEvents': population_events,
        'economicEventCount': len(economic_events),
        'activatedInfluences': activated,
    }
    runtime['backgroundEvents'] = (runtime.get('backgroundEvents') or []) + [event, *front_events, *npc_events]
    state['worldContinuityRuntime'] = runtime
    if minutes > 0:
        append_canonical_event(
            state,
            kind='world_time_advanced',
            summary=(f"Le temps du monde avance de {minutes} minutes : {reason or source}." if _is_french(state) else f"World time advances by {minutes} minutes: {reason or source}."),
            visibility='shared',
            source=source,
            canonicality='world_clock',
            facts=[{
                'key': 'world.clock',
                'value': deepcopy(runtime['clock']),
                'label': 'World clock',
                'category': 'world_time',
                'visibility': 'shared',
                'source': source,
            }],
            details={'minutes': minutes, 'fromMinute': previous, 'toMinute': current, 'reason': reason},
        )
    return event



def infer_transition_minutes(*, location_changed: bool, reason: str = '', travel_mode: str = 'auto') -> int:
    mode = str(travel_mode or 'auto').strip().lower()
    explicit = {
        'instant': 0,
        'brief': 10,
        'short': 30,
        'standard': 60,
        'long': 240,
        'day': 480,
        'overnight': 720,
    }
    if mode in explicit:
        return explicit[mode]
    lower = str(reason or '').lower()
    if any(token in lower for token in ('overnight', 'nuit', 'sleep', 'dormir', 'repos long')):
        return 720
    if any(token in lower for token in ('rest', 'repos', 'camp', 'campement')):
        return 240
    if any(token in lower for token in ('journey', 'voyage', 'traverse', 'cross-country', 'long travel')):
        return 240
    return 60 if location_changed else 10



def _move_npcs_for_transition(state: dict[str, Any], runtime: dict[str, Any], *, destination_id: str, destination_name: str, explicit_moves: list[dict[str, Any]] | None = None) -> tuple[list[str], list[str]]:
    moves = {str(row.get('actorId') or ''): row for row in (explicit_moves or []) if isinstance(row, dict) and str(row.get('actorId') or '')}
    present: list[str] = []
    absent: list[str] = []
    current_scene_id = str(((runtime.get('currentScene') or {}).get('sceneId') or ''))
    from branch_demo.site_routine_runtime import routines
    from branch_demo.world_campaign_layers import reusable_world_document
    scheduled = routines(reusable_world_document(state))
    for actor in _npc_rows(state):
        actor_id = str(actor.get('id') or '')
        row = runtime.get('npcs', {}).get(actor_id)
        if not isinstance(row, dict):
            continue
        move = moves.get(actor_id)
        if isinstance(move, dict):
            target_name = _clean(move.get('location') or destination_name, 120)
            row['currentLocationId'] = location_id(target_name)
            row['currentLocationName'] = target_name
            row['presence'] = 'present' if row['currentLocationId'] == destination_id else 'offscreen'
            row['movementReason'] = _clean(move.get('reason') or 'explicit scene transition', 180)
        elif (str(row.get('currentLocationId') or '') == destination_id or
              (actor_id in scheduled and location_id(row.get('currentLocationName')) == destination_id)):
            row['presence'] = 'present'
        elif actor_id in scheduled:
            # A scene cut is not an implicit journey for an established routine NPC.
            row['presence'] = 'offscreen'
        else:
            anchors = [str(value).lower() for value in ((actor.get('npcFrame') or {}).get('locationAnchors') or []) if str(value)] if isinstance(actor.get('npcFrame'), dict) else []
            anchor_match = any(_slug(value) in destination_id or _slug(destination_name) in _slug(value) for value in anchors)
            if anchor_match and int(row.get('offscreenActionCount') or 0) == 0:
                row['currentLocationId'] = destination_id
                row['currentLocationName'] = destination_name
                row['presence'] = 'present'
            else:
                row['presence'] = 'offscreen'
        if row['presence'] == 'present' and str(row.get('lifeStatus') or 'alive') == 'alive':
            row['lastSeenAtMinute'] = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
            row['lastSeenSceneId'] = current_scene_id
            present.append(str(row.get('actorName') or actor_id))
        else:
            absent.append(str(row.get('actorName') or actor_id))
        actor['currentLocation'] = str(row.get('currentLocationName') or '')
        if actor_id in scheduled:
            actor['currentLocationId'] = str(row.get('currentLocationId') or '')
        actor['worldContinuity'] = {
            'currentLocationId': str(row.get('currentLocationId') or ''),
            'currentLocationName': str(row.get('currentLocationName') or ''),
            'presence': str(row.get('presence') or 'offscreen'),
            'lifeStatus': str(row.get('lifeStatus') or 'alive'),
        }
        apply_canonical_consequence(
            state,
            family='npc_status',
            consequence_id=actor_id,
            actor_id=actor_id,
            data={
                'npcId': actor_id,
                'lifeStatus': str(row.get('lifeStatus') or 'alive'),
                'presence': str(row.get('presence') or 'offscreen'),
                'currentLocationId': str(row.get('currentLocationId') or ''),
                'currentLocationName': str(row.get('currentLocationName') or ''),
                'lastSeenAtMinute': int(row.get('lastSeenAtMinute') or 0),
                'agenda': str(row.get('agenda') or ''),
            },
            summary=f"{row.get('actorName') or actor_id} is {row.get('presence')} at {row.get('currentLocationName') or 'an unknown location'}.",
            visibility='shared' if row.get('presence') == 'present' else 'gm_only',
            source='world_continuity_scene_transition',
        )
    return present, absent



def _surviving_location_elements(runtime: dict[str, Any], location_id_value: str, *, public_only: bool = False) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for element in runtime.get('elements', {}).values():
        if not isinstance(element, dict) or str(element.get('locationId') or '') != location_id_value:
            continue
        if str(element.get('status') or '') == 'expired':
            continue
        if public_only and not bool(element.get('public')):
            continue
        rows.append(element)
    rows.sort(key=lambda row: (0 if row.get('persistence') == 'persistent' else 1, -int(row.get('playerInterest') or 0), -int(row.get('lastSeenAtMinute') or 0)))
    return rows



def _location_changes(state: dict[str, Any], runtime: dict[str, Any], location_id_value: str) -> list[dict[str, Any]]:
    location = runtime.get('locations', {}).get(location_id_value) if isinstance(runtime.get('locations'), dict) else None
    if not isinstance(location, dict):
        return []
    rows: list[dict[str, Any]] = []
    facts = ((state.get('canonicalFacts') or {}).get('facts') or {}) if isinstance(state.get('canonicalFacts'), dict) else {}
    fact = facts.get(f"consequence.location_state.{_slug(location_id_value)}")
    value = fact.get('value') if isinstance(fact, dict) and isinstance(fact.get('value'), dict) else {}
    if value:
        condition = str(value.get('condition') or 'stable')
        accessible = value.get('accessible')
        if condition != 'stable' or accessible is False:
            label = str(value.get('label') or location.get('locationName') or location_id_value)
            readable_condition = _condition_label(state, condition)
            if _is_french(state):
                access_text = "l’accès reste possible" if accessible is not False else "l’accès reste condamné"
                summary = f"{label} reste dans l’état suivant : {readable_condition}; {access_text}."
            else:
                access_text = 'access remains possible' if accessible is not False else 'access remains closed'
                summary = f"{label} remains {readable_condition}; {access_text}."
            rows.append({
                'id': f'canonical_location_{location_id_value}',
                'kind': 'canonical_location_state',
                'summary': summary,
                'createdAtMinute': int(value.get('lastVisitedAtMinute') or 0),
                'status': 'active',
                'visibility': str(fact.get('visibility') or 'shared') if isinstance(fact, dict) else 'shared',
                'persistence': 'canonical',
                'payload': deepcopy(value),
            })
    for influence in runtime.get('influences', {}).values():
        if not isinstance(influence, dict) or str(influence.get('targetLocationId') or '') != location_id_value:
            continue
        if str(influence.get('status') or '') not in {'active', 'resolved'}:
            continue
        if str(influence.get('persistence') or '') in {'transient', 'ephemeral'}:
            continue
        rows.append(influence)
    rows.sort(key=lambda row: int(row.get('createdAtMinute') or 0), reverse=True)
    return rows[:6]


def _scene_opportunity_key(state: dict[str, Any]) -> str:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    return _hash('|'.join([
        _clean(scene.get('id') or ''),
        _clean(scene.get('location') or ''),
        _clean(scene.get('objective') or ''),
        _clean(scene.get('status') or ''),
    ]), 20)


def restore_scene_opportunities_from_continuity(state: dict[str, Any]) -> dict[str, Any]:
    """Re-expose surviving location elements to the current scene runtime.

    The continuity ledger remains authoritative.  This function merely creates
    bounded, scene-local affordance projections so a returning player can once
    again inspect a persistent object, trace, access route, or optional thread.
    """
    runtime = ensure_world_continuity_runtime(state)
    current = runtime.get('currentScene') if isinstance(runtime.get('currentScene'), dict) else {}
    lid = str(current.get('locationId') or '')
    opportunity = state.get('sceneOpportunityRuntime') if isinstance(state.get('sceneOpportunityRuntime'), dict) else {}
    scene_key = str(opportunity.get('sceneKey') or _scene_opportunity_key(state))
    details = opportunity.get('details') if isinstance(opportunity.get('details'), dict) else {}
    threads = opportunity.get('threads') if isinstance(opportunity.get('threads'), dict) else {}
    restored: list[str] = []
    now = int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
    beat = int(((state.get('ludicQualityRuntime') or {}).get('gmBeatCount') or 0)) if isinstance(state.get('ludicQualityRuntime'), dict) else 0
    for element in _surviving_location_elements(runtime, lid, public_only=False)[:12]:
        source_id = str(element.get('id') or '')
        if not source_id:
            continue
        detail_id = f"detail_{_hash('|'.join([scene_key, 'world_continuity', source_id]), 18)}"
        existing = details.get(detail_id) if isinstance(details.get(detail_id), dict) else None
        if not isinstance(existing, dict):
            summary = _clean(element.get('summary') or '', 260)
            existing = {
                'id': detail_id,
                'sceneKey': scene_key,
                'source': 'world_continuity',
                'kind': str(element.get('kind') or 'persistent_detail'),
                'summary': summary,
                'anchor': str(current.get('locationName') or ''),
                'keywords': sorted({token for token in re.sub(r'[^a-z0-9à-ÿ _-]+', '', summary.lower()).replace('-', ' ').split() if len(token) >= 4})[:18],
                'status': 'observed' if bool(element.get('public')) else 'latent',
                'disposition': 'defer',
                'createdBeat': beat,
                'lastPresentedBeat': -999,
                'presentedCount': 0,
                'interestCount': int(element.get('playerInterest') or 0),
                'lastEngagedBeat': -999,
                'linkedLeadId': '',
                'linkedFront': '',
                'threadId': str(element.get('threadId') or ''),
                'aliases': [],
                'canonical': False,
                'continuityElementId': source_id,
                'originSceneId': str(element.get('sceneId') or ''),
                'persistence': str(element.get('persistence') or ''),
                'public': bool(element.get('public')),
                'reappearedAtMinute': now,
            }
            details[detail_id] = existing
        else:
            existing['sceneKey'] = scene_key
            existing['reappearedAtMinute'] = now
            existing['status'] = 'observed' if bool(element.get('public')) else existing.get('status', 'latent')
        restored.append(detail_id)
        thread_id = str(element.get('threadId') or '')
        continuity_thread = runtime.get('threads', {}).get(thread_id) if thread_id and isinstance(runtime.get('threads'), dict) else None
        if thread_id and isinstance(continuity_thread, dict):
            thread = threads.get(thread_id) if isinstance(threads.get(thread_id), dict) else {}
            thread.update({
                'id': thread_id,
                'detailId': detail_id,
                'title': str(continuity_thread.get('title') or existing.get('summary') or ''),
                'summary': str(continuity_thread.get('summary') or existing.get('summary') or ''),
                'status': str(continuity_thread.get('status') or 'dormant'),
                'scope': 'optional_side_thread',
                'lastTouchedBeat': beat,
                'interestCount': int(continuity_thread.get('interestCount') or 0),
                'linkedFront': str(continuity_thread.get('linkedFront') or ''),
                'originSource': 'world_continuity',
                'optional': True,
                'canonical': False,
            })
            threads[thread_id] = thread
    opportunity['sceneKey'] = scene_key
    opportunity['details'] = details
    opportunity['threads'] = threads
    opportunity['restoredContinuityDetailIds'] = restored[-12:]
    state['sceneOpportunityRuntime'] = opportunity
    return {'restoredCount': len(restored), 'detailIds': restored[-12:]}



def _build_transition_frame(
    state: dict[str, Any],
    runtime: dict[str, Any],
    *,
    destination_id: str,
    destination_name: str,
    previous_scene: dict[str, Any],
    minutes: int,
    reason: str,
    present_npcs: list[str],
    absent_npcs: list[str],
    first_visit: bool,
    location_changed: bool,
) -> dict[str, Any]:
    fr = _is_french(state)
    location = runtime.get('locations', {}).get(destination_id) if isinstance(runtime.get('locations'), dict) else {}
    changes = _location_changes(state, runtime, destination_id)
    visible_changes = [row for row in changes if str(row.get('visibility') or 'shared') in {'shared', 'public'}]
    hidden_changes = [row for row in changes if row not in visible_changes]
    elements = _surviving_location_elements(runtime, destination_id, public_only=True)
    threads = [row for row in runtime.get('threads', {}).values() if isinstance(row, dict) and str(row.get('originLocationId') or '') == destination_id and str(row.get('status') or '') != 'resolved']
    clock = runtime.get('clock') if isinstance(runtime.get('clock'), dict) else {}
    background = [row for row in (runtime.get('backgroundEvents') or [])[-12:] if isinstance(row, dict) and int(row.get('atMinute') or row.get('toMinute') or -1) >= int(previous_scene.get('endedAtMinute') or 0)]
    if fr:
        time_line = f"{minutes} minutes s’écoulent" if minutes else "La transition est presque immédiate"
        if minutes >= 720:
            time_line = f"Le temps avance de {minutes // 60} heures"
        elif minutes >= 60:
            time_line = f"Le temps avance d’environ {minutes // 60} heure" + ('s' if minutes // 60 > 1 else '')
        clock_label = f"Jour {int(clock.get('dayIndex') or 1)} · {int(clock.get('hour') or 0):02d}:{int(clock.get('minute') or 0):02d}"
        if not location_changed:
            opening = f"{time_line}. La scène reprend à {destination_name} — {clock_label}."
        elif first_visit:
            opening = f"{time_line}. Vous arrivez à {destination_name} — {clock_label}."
        else:
            opening = f"{time_line}. Vous revenez à {destination_name} — {clock_label}."
        visible_parts: list[str] = []
        if visible_changes:
            visible_parts.append('Le lieu porte encore ces conséquences : ' + '; '.join(_clean(row.get('summary') or '', 140).rstrip(' .;') for row in visible_changes[:2]) + '.')
        if elements:
            visible_parts.append('Certains éléments restent disponibles : ' + '; '.join(_clean(row.get('summary') or '', 140).rstrip(' .;') for row in elements[:3]) + '.')
        if present_npcs:
            visible_parts.append('Sont présents : ' + ', '.join(present_npcs[:6]) + '.')
        if not visible_parts:
            visible_parts.append('Le lieu conserve sa cohérence propre, sans changement visible imposé par le runtime.')
        public_text = '\n\n'.join([opening, ' '.join(visible_parts)])
        gm_parts = [public_text]
        if absent_npcs:
            gm_parts.append('Coulisses PNJ : absents ou actifs ailleurs — ' + ', '.join(absent_npcs[:8]) + '.')
        if hidden_changes:
            gm_parts.append('Conséquences encore cachées : ' + '; '.join(_clean(row.get('summary') or '', 160).rstrip(' .;') for row in hidden_changes[:4]) + '.')
        if threads:
            gm_parts.append('Fils facultatifs survivants : ' + '; '.join(_clean(row.get('title') or row.get('summary') or '', 140) for row in threads[:4]) + '.')
        gm_only = [row for row in background if str(row.get('visibility') or 'gm_only') == 'gm_only']
        if gm_only:
            gm_parts.append('Mouvements hors champ depuis la scène précédente : ' + '; '.join(_clean(row.get('summary') or '', 160) for row in gm_only[-4:]) + '.')
        gm_text = '\n'.join(gm_parts)
    else:
        time_line = f'{minutes} minutes pass' if minutes else 'The transition is nearly immediate'
        if minutes >= 60:
            time_line = f'About {minutes // 60} hour' + ('s pass' if minutes // 60 > 1 else ' passes')
        if not location_changed:
            opening = f"{time_line}. The scene resumes at {destination_name} — {clock.get('label')}."
        elif first_visit:
            opening = f"{time_line}. You arrive at {destination_name} — {clock.get('label')}."
        else:
            opening = f"{time_line}. You return to {destination_name} — {clock.get('label')}."
        visible_parts = []
        if visible_changes:
            visible_parts.append('The place still bears these consequences: ' + '; '.join(_clean(row.get('summary') or '', 140).rstrip(' .;') for row in visible_changes[:2]) + '.')
        if elements:
            visible_parts.append('Some elements remain available: ' + '; '.join(_clean(row.get('summary') or '', 140).rstrip(' .;') for row in elements[:3]) + '.')
        if present_npcs:
            visible_parts.append('Present here: ' + ', '.join(present_npcs[:6]) + '.')
        if not visible_parts:
            visible_parts.append('The place keeps its own continuity without a forced visible change.')
        public_text = '\n\n'.join([opening, ' '.join(visible_parts)])
        gm_parts = [public_text]
        if absent_npcs:
            gm_parts.append('NPC backstage: absent or active elsewhere — ' + ', '.join(absent_npcs[:8]) + '.')
        if hidden_changes:
            gm_parts.append('Still-hidden consequences: ' + '; '.join(_clean(row.get('summary') or '', 160).rstrip(' .;') for row in hidden_changes[:4]) + '.')
        if threads:
            gm_parts.append('Surviving optional threads: ' + '; '.join(_clean(row.get('title') or row.get('summary') or '', 140) for row in threads[:4]) + '.')
        gm_only = [row for row in background if str(row.get('visibility') or 'gm_only') == 'gm_only']
        if gm_only:
            gm_parts.append('Off-screen movements since the prior scene: ' + '; '.join(_clean(row.get('summary') or '', 160) for row in gm_only[-4:]) + '.')
        gm_text = '\n'.join(gm_parts)
    return {
        'version': 'inter_scene_transition_frame_v1',
        'sceneId': str(((runtime.get('currentScene') or {}).get('sceneId') or '')),
        'locationId': destination_id,
        'locationName': destination_name,
        'firstVisit': bool(first_visit),
        'locationChanged': bool(location_changed),
        'elapsedMinutes': minutes,
        'clock': deepcopy(clock),
        'reason': _clean(reason, 180),
        'publicText': public_text,
        'gmText': gm_text,
        'persistentChanges': [deepcopy(row) for row in changes[:6]],
        'publicPersistentChanges': [deepcopy(row) for row in visible_changes[:6]],
        'survivingElements': [deepcopy(row) for row in elements[:8]],
        'survivingThreads': [deepcopy(row) for row in threads[:6]],
        'presentNpcNames': present_npcs[:8],
        'absentNpcNames': absent_npcs[:8],
        'backgroundEventCount': len(background),
    }



def transition_world_scene(
    state: dict[str, Any],
    *,
    location: str,
    objective: str = '',
    danger: str = '',
    reason: str = '',
    elapsed_minutes: int | None = None,
    travel_mode: str = 'auto',
    npc_moves: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    runtime = ensure_world_continuity_runtime(state)
    previous_scene = archive_current_scene(state, reason=reason or 'scene_transition')
    current_scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    previous_location = _clean(previous_scene.get('locationName') or current_scene.get('location') or 'Unknown place', 120)
    destination_name = _clean(location or previous_location, 120) or previous_location
    destination_id = location_id(destination_name)
    location_changed = destination_id != str(previous_scene.get('locationId') or '')
    minutes = infer_transition_minutes(location_changed=location_changed, reason=reason, travel_mode=travel_mode) if elapsed_minutes is None else max(0, int(elapsed_minutes))
    advance_world_time(state, minutes=minutes, reason=reason or ('travel' if location_changed else 'scene shift'), source='scene_transition')
    runtime = ensure_world_continuity_runtime(state)
    existing_destination = runtime.get('locations', {}).get(destination_id) if isinstance(runtime.get('locations'), dict) else None
    first_visit = not isinstance(existing_destination, dict) or int(existing_destination.get('visitCount') or 0) <= 0
    destination = _ensure_location_record(runtime, name=destination_name)
    sequence = max(1, int(runtime.get('nextSceneSeq') or 2))
    scene_id = f'scene_{sequence:04d}'
    runtime['nextSceneSeq'] = sequence + 1
    new_scene = {
        'sceneId': scene_id,
        'sequence': sequence,
        'locationId': destination_id,
        'locationName': destination_name,
        'objective': _clean(objective or current_scene.get('objective') or '', 220),
        'danger': _clean(danger or current_scene.get('danger') or '', 220),
        'status': 'active',
        'startedAtMinute': int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0)),
        'startedAtLabel': str(((runtime.get('clock') or {}).get('label') or '')),
        'worldMemorySceneNo': int(((state.get('worldMemory') or {}).get('currentSceneNo') or sequence)),
        'previousSceneId': str(previous_scene.get('sceneId') or ''),
        'transitionReason': _clean(reason, 180),
    }
    runtime['currentScene'] = new_scene
    if location_changed or first_visit:
        destination['visitCount'] = int(destination.get('visitCount') or 0) + 1
    destination['lastVisitedAtMinute'] = int(new_scene['startedAtMinute'])
    if scene_id not in destination['sceneIds']:
        destination['sceneIds'].append(scene_id)
    if location_changed and not first_visit:
        runtime['stats']['locationRevisits'] = int(runtime['stats'].get('locationRevisits') or 0) + 1
    from branch_demo.prepared_objectives import invalidate as invalidate_prepared_objective
    invalidate_prepared_objective(state)
    scene = state.setdefault('scene', {})
    scene['id'] = scene_id
    scene['location'] = destination_name
    scene['objective'] = new_scene['objective']
    scene['danger'] = new_scene['danger']
    scene['status'] = 'active'
    scene['progress'] = 0
    scene['threat'] = 0
    scene['round'] = 1
    scene['turnCursor'] = 0
    scene['reactionWindow'] = {}
    world_memory = state.get('worldMemory') if isinstance(state.get('worldMemory'), dict) else {}
    world_memory['currentSceneNo'] = int(world_memory.get('currentSceneNo') or 1) + 1
    world_memory['currentLocationId'] = destination_id
    world_memory.setdefault('locations', {})
    if destination_id not in world_memory['locations']:
        world_memory['locations'][destination_id] = {
            'locationId': destination_id,
            'locationName': destination_name,
            'baselineText': '',
            'baselineSceneNo': int(world_memory['currentSceneNo']),
            'visitCount': 0,
            'lastVisitSceneNo': 0,
            'persistentChanges': [],
            'recentEvents': [],
        }
    if location_changed or first_visit:
        world_memory['locations'][destination_id]['visitCount'] = int(world_memory['locations'][destination_id].get('visitCount') or 0) + 1
    world_memory['locations'][destination_id]['lastVisitSceneNo'] = int(world_memory['currentSceneNo'])
    state['worldMemory'] = world_memory
    present, absent = _move_npcs_for_transition(state, runtime, destination_id=destination_id, destination_name=destination_name, explicit_moves=npc_moves)
    frame = _build_transition_frame(
        state,
        runtime,
        destination_id=destination_id,
        destination_name=destination_name,
        previous_scene=previous_scene,
        minutes=minutes,
        reason=reason,
        present_npcs=present,
        absent_npcs=absent,
        first_visit=first_visit,
        location_changed=location_changed,
    )
    runtime['lastTransition'] = deepcopy(frame)
    runtime['stats']['sceneTransitions'] = int(runtime['stats'].get('sceneTransitions') or 0) + 1
    state['worldContinuityRuntime'] = runtime
    append_canonical_event(
        state,
        kind='scene_transitioned',
        summary=(f"La scène se déplace à {destination_name} après {minutes} minutes." if _is_french(state) else f"Scene changes to {destination_name} after {minutes} minutes."),
        visibility='shared',
        source='world_continuity_scene_transition',
        canonicality='scene_transition',
        facts=[
            {
                'key': 'scene.current_location',
                'value': {'locationId': destination_id, 'locationName': destination_name, 'sceneId': scene_id},
                'label': 'Current scene location',
                'category': 'scene',
                'visibility': 'shared',
                'source': 'world_continuity_scene_transition',
            },
            {
                'key': f'location.{destination_id}.visit',
                'value': {
                    'locationId': destination_id,
                    'locationName': destination_name,
                    'visitCount': int(destination.get('visitCount') or 0),
                    'lastVisitedAtMinute': int(destination.get('lastVisitedAtMinute') or 0),
                },
                'label': f'Visit to {destination_name}',
                'category': 'location',
                'visibility': 'shared',
                'source': 'world_continuity_scene_transition',
            },
        ],
        details={'previousSceneId': str(previous_scene.get('sceneId') or ''), 'sceneId': scene_id, 'elapsedMinutes': minutes, 'reason': reason},
    )
    location_fact = (((state.get('canonicalFacts') or {}).get('facts') or {}).get(f"consequence.location_state.{_slug(destination_id)}")) if isinstance(state.get('canonicalFacts'), dict) else None
    prior_location_state = location_fact.get('value') if isinstance(location_fact, dict) and isinstance(location_fact.get('value'), dict) else {}
    location_update = {
        'locationId': destination_id,
        'label': destination_name,
        'visitCount': int(destination.get('visitCount') or 0),
        'lastVisitedAtMinute': int(destination.get('lastVisitedAtMinute') or 0),
        'lastSceneId': scene_id,
    }
    # A revisit must never repair a destroyed bridge, reopen a sealed archive,
    # or otherwise erase a prior canonical mutation merely because the scene is
    # now active there.  Defaults are supplied only for genuinely new places.
    if 'accessible' not in prior_location_state:
        location_update['accessible'] = True
    if 'condition' not in prior_location_state:
        location_update['condition'] = 'stable'
    apply_canonical_consequence(
        state,
        family='location_state',
        consequence_id=destination_id,
        data=location_update,
        summary=(f"{destination_name} devient le lieu actif de la scène." if _is_french(state) else f"{destination_name} is the active scene location."),
        visibility='shared',
        source='world_continuity_scene_transition',
    )
    return frame



def build_world_continuity_prompt_frame(state: dict[str, Any], *, max_elements: int = 4, max_events: int = 4) -> str:
    runtime = sync_world_continuity_from_state(state)
    # Do not tax the opening scene with an inter-scene frame before anything
    # has actually crossed a scene boundary.  The ordinary scene, temporal,
    # and world-memory prompts already cover that state; this frame exists to
    # preserve changes *between* scenes.
    stats = runtime.get('stats') if isinstance(runtime.get('stats'), dict) else {}
    world_memory = state.get('worldMemory') if isinstance(state.get('worldMemory'), dict) else {}
    continuity_started = bool(
        int(stats.get('sceneTransitions') or 0)
        or int(((runtime.get('clock') or {}).get('elapsedMinutes') or 0))
        or (runtime.get('sceneLedger') or [])
        or (runtime.get('lastTransition') or {})
        or int(world_memory.get('currentSceneNo') or 1) > 1
    )
    if not continuity_started:
        return ''
    current = runtime.get('currentScene') if isinstance(runtime.get('currentScene'), dict) else {}
    lid = str(current.get('locationId') or '')
    location = runtime.get('locations', {}).get(lid) if isinstance(runtime.get('locations'), dict) else {}
    elements = _surviving_location_elements(runtime, lid, public_only=False)[:max_elements]
    present = [row for row in runtime.get('npcs', {}).values() if isinstance(row, dict) and str(row.get('presence') or '') == 'present' and str(row.get('currentLocationId') or '') == lid]
    absent = [row for row in runtime.get('npcs', {}).values() if isinstance(row, dict) and str(row.get('presence') or '') != 'present']
    influences = [row for row in runtime.get('influences', {}).values() if isinstance(row, dict) and str(row.get('status') or '') == 'active' and (not str(row.get('targetLocationId') or '') or str(row.get('targetLocationId') or '') == lid)]
    influences.sort(key=lambda row: int(row.get('createdAtMinute') or 0), reverse=True)
    fronts = [row for row in runtime.get('fronts', {}).values() if isinstance(row, dict) and int(row.get('progress') or 0) > 0]
    threads = [row for row in runtime.get('threads', {}).values() if isinstance(row, dict) and str(row.get('status') or '') != 'resolved']
    lines = [
        'Inter-scene world continuity (canonical support, not a script):',
        f"time={str((runtime.get('clock') or {}).get('label') or '')}; scene={current.get('sceneId')}; place={current.get('locationName')}; visitCount={int((location or {}).get('visitCount') or 0)}",
    ]
    if elements:
        lines.append('surviving place elements=' + ' | '.join(_clean(row.get('summary') or '', 150) for row in elements))
    if present:
        lines.append('NPCs present=' + ', '.join(_clean(row.get('actorName') or '', 80) for row in present[:8]))
    if absent:
        lines.append('NPCs known elsewhere=' + ', '.join(f"{_clean(row.get('actorName') or '', 70)}@{_clean(row.get('currentLocationName') or 'unknown', 70)}" for row in absent[:6]))
    if influences:
        lines.append('active influences=' + ' | '.join(_clean(row.get('summary') or '', 160) for row in influences[:max_events]))
    if fronts:
        lines.append('off-screen fronts=' + ' | '.join(f"{_clean(row.get('name') or '', 80)} progress={int(row.get('progress') or 0)}" for row in fronts[:3]))
    if threads:
        lines.append('optional threads surviving=' + ' | '.join(_clean(row.get('title') or row.get('summary') or '', 140) for row in threads[:4]))
    lines.append('Use only observable consequences in public narration. Hidden front/NPC movements remain backstage until they produce a perceptible sign. Time, absence, decay, and prior player-caused changes must remain coherent.')
    return '\n'.join(lines)[:2400]



def public_world_continuity_bundle(state: dict[str, Any], *, actor_id: str = '') -> dict[str, Any]:
    runtime = sync_world_continuity_from_state(state)
    current = runtime.get('currentScene') if isinstance(runtime.get('currentScene'), dict) else {}
    lid = str(current.get('locationId') or '')
    location = runtime.get('locations', {}).get(lid) if isinstance(runtime.get('locations'), dict) else {}
    elements = _surviving_location_elements(runtime, lid, public_only=True)
    present = [
        {'actorId': str(row.get('actorId') or ''), 'actorName': str(row.get('actorName') or ''), 'presence': 'present'}
        for row in runtime.get('npcs', {}).values()
        if isinstance(row, dict) and str(row.get('presence') or '') == 'present' and str(row.get('currentLocationId') or '') == lid
    ]
    shared_influences = [
        {'kind': str(row.get('kind') or ''), 'summary': str(row.get('summary') or '')}
        for row in runtime.get('influences', {}).values()
        if isinstance(row, dict) and str(row.get('status') or '') == 'active' and str(row.get('visibility') or '') == 'shared' and str(row.get('targetLocationId') or '') == lid
    ]
    last = runtime.get('lastTransition') if isinstance(runtime.get('lastTransition'), dict) else {}
    return {
        'version': WORLD_CONTINUITY_VERSION,
        'clock': deepcopy(runtime.get('clock') or {}),
        'currentScene': {
            'sceneId': str(current.get('sceneId') or ''),
            'sequence': int(current.get('sequence') or 1),
            'locationId': lid,
            'locationName': str(current.get('locationName') or ''),
            'objective': str(current.get('objective') or ''),
            'danger': str(current.get('danger') or ''),
        },
        'currentLocation': {
            'visitCount': int((location or {}).get('visitCount') or 0),
            'publicElements': [
                {'id': str(row.get('id') or ''), 'summary': str(row.get('summary') or ''), 'persistence': str(row.get('persistence') or '')}
                for row in elements[:8]
            ],
            'activeInfluences': shared_influences[:6],
        },
        'presentNpcs': present[:12],
        'lastTransition': {
            'publicText': str(last.get('publicText') or ''),
            'elapsedMinutes': int(last.get('elapsedMinutes') or 0),
            'firstVisit': bool(last.get('firstVisit')),
            'locationChanged': bool(last.get('locationChanged')),
            'locationName': str(last.get('locationName') or ''),
        } if last else {},
        'hiddenRuntimeByDesign': True,
    }



def world_continuity_summary(state: dict[str, Any]) -> dict[str, Any]:
    runtime = sync_world_continuity_from_state(state)
    return {
        'version': WORLD_CONTINUITY_VERSION,
        'clock': deepcopy(runtime.get('clock') or {}),
        'currentScene': deepcopy(runtime.get('currentScene') or {}),
        'sceneCount': len(runtime.get('sceneLedger') or []) + 1,
        'archivedSceneCount': len(runtime.get('sceneLedger') or []),
        'locationCount': len(runtime.get('locations') or {}),
        'npcCount': len(runtime.get('npcs') or {}),
        'frontCount': len(runtime.get('fronts') or {}),
        'elementCount': len(runtime.get('elements') or {}),
        'threadCount': len(runtime.get('threads') or {}),
        'activeInfluenceCount': sum(1 for row in (runtime.get('influences') or {}).values() if isinstance(row, dict) and str(row.get('status') or '') == 'active'),
        'scheduledInfluenceCount': sum(1 for row in (runtime.get('influences') or {}).values() if isinstance(row, dict) and str(row.get('status') or '') == 'scheduled'),
        'stats': deepcopy(runtime.get('stats') or {}),
        'lastTransition': deepcopy(runtime.get('lastTransition') or {}),
        'locations': deepcopy(runtime.get('locations') or {}),
        'npcs': deepcopy(runtime.get('npcs') or {}),
        'fronts': deepcopy(runtime.get('fronts') or {}),
        'elements': deepcopy(runtime.get('elements') or {}),
        'threads': deepcopy(runtime.get('threads') or {}),
        'backgroundEvents': deepcopy(runtime.get('backgroundEvents') or [])[-24:],
    }
