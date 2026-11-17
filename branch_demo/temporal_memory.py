from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


TIMELINE_VERSION = 'canonical_timeline_v1'
FACTS_VERSION = 'canonical_facts_v1'
BELIEF_VERSION = 'actor_belief_runtime_v1'
TEMPORAL_MEMORY_VERSION = 'temporal_memory_v1'


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _round_turn(state: dict[str, Any]) -> tuple[int, int]:
    turn_state = state.get('runtimeTurnState') if isinstance(state.get('runtimeTurnState'), dict) else {}
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    return (
        max(1, int(turn_state.get('round') or scene.get('round') or 1)),
        max(0, int(state.get('turn') or 0)),
    )


def _actor_rows(state: dict[str, Any]) -> list[dict[str, Any]]:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    rows: list[dict[str, Any]] = []
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for actor in actors.get(bucket) or []:
            if isinstance(actor, dict) and str(actor.get('id') or ''):
                rows.append(actor)
    return rows


def _scene_snapshot(state: dict[str, Any]) -> dict[str, Any]:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    return {
        'id': str(scene.get('id') or ''),
        'location': str(scene.get('location') or ''),
        'objective': str(scene.get('objective') or ''),
        'danger': str(scene.get('danger') or ''),
        'status': str(scene.get('status') or 'active'),
        'progress': int(scene.get('progress') or 0),
        'threat': int(scene.get('threat') or 0),
        'clockTarget': int(scene.get('clockTarget') or 4),
    }


def ensure_temporal_memory(state: dict[str, Any], *, bootstrap: bool = True) -> dict[str, Any]:
    timeline = state.get('canonicalTimeline') if isinstance(state.get('canonicalTimeline'), dict) else {}
    events = [row for row in (timeline.get('events') or []) if isinstance(row, dict)]
    next_seq = max(
        int(timeline.get('nextSeq') or 1),
        max((int(row.get('seq') or 0) for row in events), default=0) + 1,
    )
    timeline = {
        'version': TIMELINE_VERSION,
        'nextSeq': next_seq,
        'events': events,
        'updatedAt': str(timeline.get('updatedAt') or _utc_stamp()),
    }
    state['canonicalTimeline'] = timeline

    facts = state.get('canonicalFacts') if isinstance(state.get('canonicalFacts'), dict) else {}
    fact_rows = facts.get('facts') if isinstance(facts.get('facts'), dict) else {}
    versions = [row for row in (facts.get('versions') or []) if isinstance(row, dict)]
    facts = {
        'version': FACTS_VERSION,
        'facts': fact_rows,
        'versions': versions,
        'updatedAt': str(facts.get('updatedAt') or _utc_stamp()),
    }
    state['canonicalFacts'] = facts

    beliefs = state.get('actorBeliefRuntime') if isinstance(state.get('actorBeliefRuntime'), dict) else {}
    belief_rows = beliefs.get('actors') if isinstance(beliefs.get('actors'), dict) else {}
    for actor in _actor_rows(state):
        actor_id = str(actor.get('id') or '')
        row = belief_rows.get(actor_id) if isinstance(belief_rows.get(actor_id), dict) else {}
        row.setdefault('actorId', actor_id)
        row.setdefault('actorName', str(actor.get('name') or ''))
        row.setdefault('eventIds', [])
        row.setdefault('facts', {})
        row.setdefault('updatedAt', '')
        belief_rows[actor_id] = row
    beliefs = {
        'version': BELIEF_VERSION,
        'actors': belief_rows,
        'updatedAt': str(beliefs.get('updatedAt') or _utc_stamp()),
    }
    state['actorBeliefRuntime'] = beliefs

    if bootstrap and not events:
        seed_initial_timeline(state, source='legacy_snapshot_bootstrap')

    return {
        'version': TEMPORAL_MEMORY_VERSION,
        'timeline': state['canonicalTimeline'],
        'facts': state['canonicalFacts'],
        'beliefs': state['actorBeliefRuntime'],
    }


def _event_visible_to_actor(event: dict[str, Any], actor_id: str) -> bool:
    visibility = str(event.get('visibility') or 'shared')
    if visibility == 'shared':
        return True
    if visibility == 'gm_only':
        return False
    actor_ids = {str(value) for value in (event.get('visibleActorIds') or []) if str(value)}
    return bool(actor_id and actor_id in actor_ids)


def _fact_visible_to_actor(fact: dict[str, Any], actor_id: str) -> bool:
    visibility = str(fact.get('visibility') or 'shared')
    if visibility == 'shared':
        return True
    if visibility == 'gm_only':
        return False
    actor_ids = {str(value) for value in (fact.get('visibleActorIds') or []) if str(value)}
    return bool(actor_id and actor_id in actor_ids)


def _apply_fact_mutation(state: dict[str, Any], event: dict[str, Any], mutation: dict[str, Any]) -> dict[str, Any] | None:
    key = str(mutation.get('key') or '').strip()
    if not key:
        return None
    store = state['canonicalFacts']
    facts = store['facts']
    previous = facts.get(key) if isinstance(facts.get(key), dict) else None
    if (previous is not None and previous.get('value') == mutation.get('value')
            and str(previous.get('visibility') or 'shared') == str(mutation.get('visibility') or 'shared')
            and set(previous.get('visibleActorIds') or []) == set(mutation.get('visibleActorIds') or [])
            and str(previous.get('label') or key) == str(mutation.get('label') or key)
            and str(previous.get('category') or 'state') == str(mutation.get('category') or 'state')):
        return previous

    version = {
        'key': key,
        'value': deepcopy(mutation.get('value')),
        'label': str(mutation.get('label') or key),
        'category': str(mutation.get('category') or 'state'),
        'visibility': str(mutation.get('visibility') or 'shared'),
        'visibleActorIds': [str(value) for value in (mutation.get('visibleActorIds') or []) if str(value)],
        'validFromEventId': str(event.get('id') or ''),
        'validFromSeq': int(event.get('seq') or 0),
        'validToEventId': '',
        'supersedesEventId': str((previous or {}).get('validFromEventId') or ''),
        'source': str(mutation.get('source') or event.get('source') or ''),
        'updatedAt': str(event.get('occurredAt') or _utc_stamp()),
    }
    if previous is not None:
        previous_version = deepcopy(previous)
        previous_version['validToEventId'] = str(event.get('id') or '')
        previous_version['supersededByEventId'] = str(event.get('id') or '')
        store['versions'].append(previous_version)
    facts[key] = version
    store['updatedAt'] = version['updatedAt']
    return version


def _update_actor_beliefs_from_event(state: dict[str, Any], event: dict[str, Any], applied_facts: list[dict[str, Any]]) -> None:
    runtime = state['actorBeliefRuntime']
    actors = runtime['actors']
    event_id = str(event.get('id') or '')
    for actor in _actor_rows(state):
        actor_id = str(actor.get('id') or '')
        if not actor_id or not _event_visible_to_actor(event, actor_id):
            continue
        row = actors.get(actor_id) if isinstance(actors.get(actor_id), dict) else {
            'actorId': actor_id,
            'actorName': str(actor.get('name') or ''),
            'eventIds': [],
            'facts': {},
        }
        event_ids = [str(value) for value in (row.get('eventIds') or []) if str(value)]
        if event_id and event_id not in event_ids:
            event_ids.append(event_id)
        row['eventIds'] = event_ids[-240:]
        fact_map = row.get('facts') if isinstance(row.get('facts'), dict) else {}
        for fact in applied_facts:
            if not _fact_visible_to_actor(fact, actor_id):
                continue
            fact_map[str(fact.get('key') or '')] = {
                'key': str(fact.get('key') or ''),
                'value': deepcopy(fact.get('value')),
                'label': str(fact.get('label') or fact.get('key') or ''),
                'category': str(fact.get('category') or 'state'),
                'sourceEventId': event_id,
                'factVersionSeq': int(fact.get('validFromSeq') or event.get('seq') or 0),
                'learnedAtSeq': int(event.get('seq') or 0),
                'learnedAt': str(event.get('occurredAt') or ''),
                'status': 'believed_current',
            }
        row['facts'] = fact_map
        row['updatedAt'] = str(event.get('occurredAt') or _utc_stamp())
        actors[actor_id] = row
    runtime['updatedAt'] = str(event.get('occurredAt') or _utc_stamp())


def append_canonical_event(
    state: dict[str, Any],
    *,
    kind: str,
    summary: str,
    actor_id: str = '',
    target_actor_ids: list[str] | None = None,
    visibility: str = 'shared',
    visible_actor_ids: list[str] | None = None,
    source: str = '',
    canonicality: str = 'event',
    facts: list[dict[str, Any]] | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ensure_temporal_memory(state, bootstrap=False)
    timeline = state['canonicalTimeline']
    seq = int(timeline.get('nextSeq') or 1)
    round_no, turn_no = _round_turn(state)
    event = {
        'id': f'evt_{seq:06d}',
        'seq': seq,
        'occurredAt': _utc_stamp(),
        'round': round_no,
        'turn': turn_no,
        'scene': _scene_snapshot(state),
        'kind': str(kind or 'event'),
        'canonicality': str(canonicality or 'event'),
        'summary': str(summary or '').strip()[:1200],
        'actorId': str(actor_id or ''),
        'targetActorIds': [str(value) for value in (target_actor_ids or []) if str(value)],
        'visibility': str(visibility or 'shared'),
        'visibleActorIds': [str(value) for value in (visible_actor_ids or []) if str(value)],
        'source': str(source or ''),
        'details': deepcopy(details or {}),
        'factKeys': [],
    }
    applied_facts: list[dict[str, Any]] = []
    for mutation in facts or []:
        if not isinstance(mutation, dict):
            continue
        applied = _apply_fact_mutation(state, event, mutation)
        if applied is not None:
            applied_facts.append(deepcopy(applied))
            event['factKeys'].append(str(applied.get('key') or ''))
    timeline['events'].append(event)
    timeline['events'] = timeline['events'][-1200:]
    timeline['nextSeq'] = seq + 1
    timeline['updatedAt'] = event['occurredAt']
    _update_actor_beliefs_from_event(state, event, applied_facts)
    return event


def seed_initial_timeline(state: dict[str, Any], *, source: str = 'session_creation') -> dict[str, Any]:
    ensure_temporal_memory(state, bootstrap=False)
    if state['canonicalTimeline']['events']:
        return state['canonicalTimeline']['events'][0]
    scene = _scene_snapshot(state)
    legacy_import = str(source or '').startswith('legacy_')
    summary = (
        ("Legacy snapshot imported; earlier chronology is unavailable. Current state: " if legacy_import else "Campaign state established: ")
        + f"location {scene['location'] or 'unknown'}; objective {scene['objective'] or 'unspecified'}; danger {scene['danger'] or 'unspecified'}."
    )
    facts = [
        {'key': 'scene.location', 'value': scene['location'], 'label': 'Scene location'},
        {'key': 'scene.objective', 'value': scene['objective'], 'label': 'Scene objective'},
        {'key': 'scene.danger', 'value': scene['danger'], 'label': 'Scene danger'},
        {'key': 'scene.status', 'value': scene['status'], 'label': 'Scene status'},
        {'key': 'scene.progress', 'value': scene['progress'], 'label': 'Scene progress'},
        {'key': 'scene.threat', 'value': scene['threat'], 'label': 'Scene threat'},
    ]
    for actor in _actor_rows(state):
        actor_id = str(actor.get('id') or '')
        facts.append({
            'key': f'actor.{actor_id}.conditions',
            'value': list(actor.get('conditions') or []),
            'label': f"{actor.get('name') or actor_id} conditions",
        })
    return append_canonical_event(
        state,
        kind='legacy_snapshot_import' if legacy_import else 'session_state_established',
        summary=summary,
        source=source,
        canonicality='state_checkpoint',
        facts=facts,
    )


def actor_known_fact(state: dict[str, Any], key: str, actor_id: str) -> dict[str, Any] | None:
    """The value actually learned, never the latest global value behind that key."""
    ensure_temporal_memory(state)
    actor = state['actorBeliefRuntime']['actors'].get(str(actor_id or ''), {})
    fact = actor.get('facts', {}).get(str(key))
    if not isinstance(fact, dict) or 'value' not in fact:
        return None
    return deepcopy(fact)


def share_known_fact_snapshots(state: dict[str, Any], *, source_actor_id: str,
                               recipient_ids: list[str], snapshots: list[dict[str, Any]],
                               event: dict[str, Any]) -> list[str]:
    """Learn the speaker's recorded answer without rewriting the world fact.

    Called only with server-built answer evidence, never a client-supplied fact.
    An older answer remains that version even if the speaker later learns more.
    Existing newer knowledge is retained; speech is still recorded in the event.
    """
    ensure_temporal_memory(state)
    runtime = state['actorBeliefRuntime']
    actor_ids = {str(a.get('id')) for a in _actor_rows(state)}
    learned = []
    if source_actor_id not in actor_ids or event.get('actorId')!=source_actor_id:
        return learned
    source_keys=set(runtime['actors'][source_actor_id].get('facts') or {})
    for recipient in dict.fromkeys(recipient_ids):
        if recipient == source_actor_id or recipient not in actor_ids or not _event_visible_to_actor(event,recipient):
            continue
        row = runtime['actors'][recipient]
        for snapshot in snapshots:
            key = str(snapshot.get('key') or '')
            if not key or key not in source_keys or 'value' not in snapshot:
                continue
            version = int(snapshot.get('factVersionSeq') or snapshot.get('learnedAtSeq') or 0)
            previous = row['facts'].get(key) or {}
            prior_version = int(previous.get('factVersionSeq') or previous.get('learnedAtSeq') or 0)
            if previous and prior_version > version:
                continue
            known = deepcopy(snapshot)
            known.update(sourceEventId=event['id'], learnedAtSeq=event['seq'],
                         learnedAt=event['occurredAt'], sourceActorId=source_actor_id,
                         factVersionSeq=version, status='believed_current')
            row['facts'][key] = known
            learned.append(key)
        row['updatedAt'] = event['occurredAt']
    runtime['updatedAt'] = event['occurredAt']
    return list(dict.fromkeys(learned))


def actor_temporal_projection(state: dict[str, Any], actor_id: str, *, max_events: int = 8, max_facts: int = 12) -> dict[str, Any]:
    ensure_temporal_memory(state)
    runtime = state['actorBeliefRuntime']
    actor_row = runtime.get('actors', {}).get(str(actor_id or '')) if isinstance(runtime.get('actors'), dict) else None
    actor_row = actor_row if isinstance(actor_row, dict) else {'eventIds': [], 'facts': {}}
    event_ids = {str(value) for value in (actor_row.get('eventIds') or []) if str(value)}
    events = [
        deepcopy(event)
        for event in (state['canonicalTimeline'].get('events') or [])
        if isinstance(event, dict) and str(event.get('id') or '') in event_ids
    ][-max(1, max_events):]
    fact_rows = [deepcopy(row) for row in (actor_row.get('facts') or {}).values() if isinstance(row, dict)]
    fact_rows.sort(key=lambda row: (int(row.get('learnedAtSeq') or 0), str(row.get('key') or '')), reverse=True)
    fact_rows = fact_rows[:max(1, max_facts)]
    return {
        'version': TEMPORAL_MEMORY_VERSION,
        'actorId': str(actor_id or ''),
        'events': events,
        'facts': fact_rows,
        'eventCount': len(event_ids),
        'factCount': len(actor_row.get('facts') or {}),
        'latestSeq': max((int(row.get('seq') or 0) for row in events), default=0),
    }



def _compact_value(value: Any, *, limit: int = 180) -> str:
    if isinstance(value, (dict, list, tuple)):
        text = str(value)
    else:
        text = str(value)
    text = ' '.join(text.split())
    return text[:limit] + ('…' if len(text) > limit else '')

def actor_temporal_prompt_frame(state: dict[str, Any], actor_id: str, *, max_events: int = 5, max_facts: int = 8) -> str:
    projection = actor_temporal_projection(state, actor_id, max_events=max_events, max_facts=max_facts)
    lines = [
        'Campaign memory (only events/facts this character could know; unseen updates are not known):'
    ]
    facts = [row for row in (projection.get('facts') or []) if not str(row.get('key') or '').startswith('scene.')]
    if facts:
        lines.append('Facts as learned (may be outdated; not universal certainty):')
        for row in facts:
            lines.append(f"- {row.get('label') or row.get('key')}: {_compact_value(row.get('value'))}")
    events = [row for row in (projection.get('events') or []) if str(row.get('kind') or '') not in {'session_state_established', 'legacy_snapshot_import'}]
    if events:
        lines.append('Remembered events:')
        for row in events:
            lines.append(f"- r{row.get('round')} t{row.get('turn')} · {str(row.get('summary') or '')[:240]}")
    if len(lines) == 1:
        lines.append('- [no campaign events learned yet]')
    return '\n'.join(lines)


def public_temporal_bundle(state: dict[str, Any], *, actor_id: str = '') -> dict[str, Any]:
    ensure_temporal_memory(state)
    if actor_id:
        return actor_temporal_projection(state, actor_id)
    events = [
        deepcopy(row)
        for row in (state['canonicalTimeline'].get('events') or [])
        if isinstance(row, dict) and str(row.get('visibility') or 'shared') == 'shared'
    ]
    facts = [
        deepcopy(row)
        for row in (state['canonicalFacts'].get('facts') or {}).values()
        if isinstance(row, dict) and str(row.get('visibility') or 'shared') == 'shared'
    ]
    facts.sort(key=lambda row: (int(row.get('validFromSeq') or 0), str(row.get('key') or '')), reverse=True)
    return {
        'version': TEMPORAL_MEMORY_VERSION,
        'events': events[-40:],
        'facts': facts[:40],
        'eventCount': len(events),
        'factCount': len(facts),
    }


def canonical_temporal_prompt_frame(state: dict[str, Any], *, max_events: int = 6, max_facts: int = 10, actor_id: str = '') -> str:
    """Compact authoritative frame for the GM/operator side.

    Unlike actor projections this may include role-scoped facts because the GM is
    the canonical authority.  It remains derived exclusively from committed
    timeline/fact records, never from lexical retrieval guesses.
    """
    ensure_temporal_memory(state)
    events = [
        row for row in (state['canonicalTimeline'].get('events') or [])
        if isinstance(row, dict)
        and str(row.get('kind') or '') not in {'session_state_established', 'legacy_snapshot_import'}
        and (not actor_id or _event_visible_to_actor(row, actor_id))
    ][-max(1, max_events):]
    if actor_id:
        # A private later version must neither replace nor erase the earlier
        # version this actor actually learned.
        facts = list((state['actorBeliefRuntime']['actors'].get(actor_id, {}).get('facts') or {}).values())
        facts = [deepcopy(row) for row in facts if isinstance(row, dict) and not str(row.get('key') or '').startswith('scene.')]
        facts.sort(key=lambda row: (int(row.get('learnedAtSeq') or 0), str(row.get('key') or '')), reverse=True)
    else:
        facts = [row for row in (state['canonicalFacts'].get('facts') or {}).values()
                 if isinstance(row, dict) and not str(row.get('key') or '').startswith('scene.')]
        facts.sort(key=lambda row: (int(row.get('validFromSeq') or 0), str(row.get('key') or '')), reverse=True)
    facts = facts[:max(1, max_facts)]
    lines = [('Campaign timeline (actor-known versions; unseen updates are not known):' if actor_id
              else 'Canonical campaign timeline (authoritative; newer facts supersede older ones):')]
    if actor_id:
        lines.append('Knowledge scope: only shared facts and facts this acting character has actually learned; omit another seat’s private discoveries.')
    if facts:
        lines.append('Facts as learned by this actor:' if actor_id else 'Current facts:')
        for row in facts:
            scope = 'actor_known_version' if actor_id else str(row.get('visibility') or 'shared')
            suffix = '' if scope == 'shared' else f' [{scope}]'
            lines.append(f"- {row.get('label') or row.get('key')}: {_compact_value(row.get('value'))}{suffix}")
    if events:
        lines.append('Recent committed events:')
        for row in events:
            lines.append(f"- r{row.get('round')} t{row.get('turn')} · {str(row.get('summary') or '')[:240]}")
    return '\n'.join(lines)
