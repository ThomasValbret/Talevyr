from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from branch_demo.canonical_consequences import apply_canonical_consequence, ensure_consequence_ledger
from branch_demo.temporal_memory import ensure_temporal_memory
from branch_demo.character_evolution import character_evolution_projection, character_evolution_prompt_frame, ensure_character_evolution_runtime


CHARACTER_DEVELOPMENT_VERSION = 'character_development_runtime_v2'


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _actor_rows(state: dict[str, Any]) -> list[dict[str, Any]]:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    rows: list[dict[str, Any]] = []
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for row in actors.get(bucket) or []:
            if isinstance(row, dict) and str(row.get('id') or ''):
                rows.append(row)
    return rows


def _actors_by_id(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(row.get('id')): row for row in _actor_rows(state)}


def _relationship_id(a: str, b: str) -> str:
    raw = '-'.join(sorted([str(a or ''), str(b or '')])).lower()
    import re
    return re.sub(r'[^a-z0-9]+', '-', raw).strip('-')[:80]


def _trust_label_score(value: Any) -> int:
    if isinstance(value, (int, float)):
        return max(-5, min(5, int(value)))
    text = str(value or '').strip().lower()
    return {
        'very_low': -3,
        'low': -2,
        'strained': -1,
        'wary': -1,
        'working': 0,
        'neutral': 0,
        'high': 2,
        'trusted': 2,
        'very_high': 3,
    }.get(text, 0)


def _stance_for_trust(score: int) -> str:
    if score <= -3:
        return 'hostile'
    if score <= -1:
        return 'strained'
    if score >= 3:
        return 'trusted'
    if score >= 1:
        return 'warm'
    return 'working'


def seed_relationship_baselines(state: dict[str, Any], *, source: str = 'character_frame_relationship_seed') -> int:
    """Import existing relationshipMap into the v282 canonical relationship family.

    The preparation layer already generated directional ties.  v283 reuses them
    rather than inventing a second relationship ontology.  Existing canonical
    pairs are never overwritten by this seed step.
    """
    ensure_temporal_memory(state)
    ensure_consequence_ledger(state)
    control = state.get('characterControl') if isinstance(state.get('characterControl'), dict) else {}
    relations = [row for row in (control.get('relationshipMap') or []) if isinstance(row, dict)]
    if not relations:
        return 0
    actors = _actors_by_id(state)
    grouped: dict[str, dict[str, Any]] = {}
    for row in relations:
        a = str(row.get('fromActorId') or '')
        b = str(row.get('toActorId') or '')
        if not a or not b or a == b or a not in actors or b not in actors:
            continue
        cid = _relationship_id(a, b)
        bucket = grouped.setdefault(cid, {'actorIds': sorted([a, b]), 'perspectives': {}, 'baselineLabels': {}})
        score = _trust_label_score(row.get('trust'))
        bucket['perspectives'][a] = {
            'trust': score,
            'stance': _stance_for_trust(score),
            'relation': str(row.get('relation') or ''),
            'pressure': str(row.get('pressure') or ''),
            'source': 'character_frame',
        }
        bucket['baselineLabels'][a] = str(row.get('relation') or '')
    count = 0
    records = (state.get('canonicalConsequenceLedger') or {}).get('records') if isinstance(state.get('canonicalConsequenceLedger'), dict) else {}
    records = records if isinstance(records, dict) else {}
    for cid, data in grouped.items():
        key = f'consequence.relationship.{cid}'
        if key in records:
            continue
        perspectives = data.get('perspectives') if isinstance(data.get('perspectives'), dict) else {}
        # If only one directional seed exists, the opposite perspective stays
        # explicitly neutral rather than being hallucinated from the first.
        for aid in data['actorIds']:
            perspectives.setdefault(aid, {'trust': 0, 'stance': 'working', 'relation': '', 'pressure': '', 'source': 'unspecified_baseline'})
        apply_canonical_consequence(
            state,
            family='relationship',
            consequence_id=cid,
            actor_id=data['actorIds'][0],
            target_actor_ids=[data['actorIds'][1]],
            data={
                'actorIds': data['actorIds'],
                'perspectives': perspectives,
                'stance': 'working',
                'trust': 0,
                'conflict': '',
                'baselineLabels': data.get('baselineLabels') or {},
            },
            summary=f"Initial relationship frame established for {actors[data['actorIds'][0]].get('name') or data['actorIds'][0]} and {actors[data['actorIds'][1]].get('name') or data['actorIds'][1]}.",
            source=source,
        )
        count += 1
    return count


def relationship_perspective(state: dict[str, Any], actor_id: str, target_actor_id: str) -> dict[str, Any]:
    if not actor_id or not target_actor_id or actor_id == target_actor_id:
        return {}
    ensure_consequence_ledger(state)
    cid = _relationship_id(actor_id, target_actor_id)
    record = ((state.get('canonicalConsequenceLedger') or {}).get('records') or {}).get(f'consequence.relationship.{cid}')
    if not isinstance(record, dict):
        return {}
    value = record.get('value') if isinstance(record.get('value'), dict) else {}
    perspectives = value.get('perspectives') if isinstance(value.get('perspectives'), dict) else {}
    perspective = perspectives.get(actor_id) if isinstance(perspectives.get(actor_id), dict) else {}
    if perspective:
        result = deepcopy(perspective)
    else:
        # Legacy v282 records only had one scalar. Keep them usable until a
        # directional update occurs, but mark the source as legacy-symmetric.
        result = {
            'trust': int(value.get('trust') or 0),
            'stance': str(value.get('stance') or 'working'),
            'conflict': str(value.get('conflict') or ''),
            'source': 'legacy_symmetric_relationship',
        }
    result.update({
        'actorId': actor_id,
        'targetActorId': target_actor_id,
        'consequenceId': cid,
        'eventSeq': int(record.get('eventSeq') or 0),
    })
    return result


def _relationship_arc_frame(actor: dict[str, Any], target_actor_id: str, *, trust: int, stance: str, perspective: dict[str, Any]) -> dict[str, Any]:
    arcs = [row for row in (actor.get('relationshipArcSeeds') or []) if isinstance(row, dict)]
    match: dict[str, Any] | None = None
    for row in arcs:
        pair = [str(v) for v in (row.get('pair') or []) if str(v)]
        if target_actor_id in pair and str(actor.get('id') or '') in pair:
            match = row
            break
    if not isinstance(match, dict):
        return {}
    phases = [row for row in (match.get('phases') or []) if isinstance(row, dict)]
    source = str(perspective.get('source') or '')
    conflict = str(perspective.get('conflict') or '')
    if 'commitment_fulfilled' in source or (trust >= 2 and str(perspective.get('lastCommitmentId') or '')):
        phase_id = 'reckoning'
        idx = min(2, max(0, len(phases) - 1))
    elif trust < 0 or stance in {'hostile', 'strained', 'guarded'} or conflict:
        phase_id = 'stress_test'
        idx = min(1, max(0, len(phases) - 1))
    else:
        phase_id = 'initial_balance'
        idx = 0
    phase = phases[idx] if phases else {}
    return {
        'phase': phase_id,
        'question': str(phase.get('question') or match.get('dramaQuestion') or ''),
        'sceneHook': str(phase.get('sceneHook') or ''),
        'baseline': str(match.get('baseline') or ''),
        'derivedNotCanonical': True,
    }


def _known_consequence_values(state: dict[str, Any], actor_id: str) -> list[tuple[str, str, dict[str, Any], int]]:
    ensure_temporal_memory(state)
    beliefs = ((state.get('actorBeliefRuntime') or {}).get('actors') or {}).get(actor_id)
    facts = beliefs.get('facts') if isinstance(beliefs, dict) and isinstance(beliefs.get('facts'), dict) else {}
    rows: list[tuple[str, str, dict[str, Any], int]] = []
    for key, fact in facts.items():
        if not str(key).startswith('consequence.') or not isinstance(fact, dict):
            continue
        value = fact.get('value') if isinstance(fact.get('value'), dict) else {}
        parts = str(key).split('.', 2)
        family = parts[1] if len(parts) >= 3 else ''
        rows.append((str(key), family, deepcopy(value), int(fact.get('learnedAtSeq') or fact.get('validFromSeq') or 0)))
    rows.sort(key=lambda item: (item[3], item[0]), reverse=True)
    return rows


def _priority(kind: str, text: str, score: int, *, source_key: str = '', status: str = 'active', target_actor_id: str = '') -> dict[str, Any]:
    return {
        'kind': kind,
        'text': ' '.join(str(text or '').split())[:260],
        'priority': max(0, min(100, int(score))),
        'sourceFactKey': source_key,
        'status': status,
        'targetActorId': target_actor_id,
    }


def rebuild_character_development_runtime(state: dict[str, Any]) -> dict[str, Any]:
    ensure_temporal_memory(state)
    ensure_consequence_ledger(state)
    actors = _actors_by_id(state)
    latest_seq = int((state.get('canonicalTimeline') or {}).get('nextSeq') or 1) - 1
    runtime_actors: dict[str, Any] = {}
    for actor_id, actor in actors.items():
        known = _known_consequence_values(state, actor_id)
        priorities: list[dict[str, Any]] = []
        relationships: list[dict[str, Any]] = []
        active_commitments: list[dict[str, Any]] = []
        recent_clues: list[dict[str, Any]] = []
        own_injury: dict[str, Any] = {}
        baseline = str(actor.get('privateObjective') or '').strip()
        evolution = character_evolution_projection(state, actor_id)
        baseline_goal_state = evolution.get('baselineGoalState') if isinstance(evolution.get('baselineGoalState'), dict) else {}
        baseline_status = str(baseline_goal_state.get('status') or 'active')
        replacement_goal = str(baseline_goal_state.get('replacementText') or '').strip()
        if baseline and baseline_status == 'active':
            priorities.append(_priority('baseline_goal', baseline, 58, status='baseline'))
        elif baseline_status == 'replaced' and replacement_goal:
            priorities.append(_priority('adopted_goal', replacement_goal, 64, status='durable_revision'))

        for key, family, value, seq in known:
            if family == 'commitment':
                status = str(value.get('status') or 'active')
                promisor = str(value.get('promisorActorId') or '')
                beneficiaries = [str(v) for v in (value.get('beneficiaryActorIds') or []) if str(v)]
                text = str(value.get('text') or value.get('label') or 'commitment')
                if promisor == actor_id:
                    active_commitments.append({'key': key, 'status': status, 'text': text, 'beneficiaryActorIds': beneficiaries, 'seq': seq})
                    if status == 'active':
                        priorities.append(_priority('commitment', f'Honor the active commitment: {text}', 88, source_key=key))
                    elif status == 'broken':
                        priorities.append(_priority('repair_or_reckon', f'Deal with the broken commitment: {text}', 82, source_key=key, status='broken'))
                elif actor_id in beneficiaries and status == 'active':
                    priorities.append(_priority('expected_commitment', f'You are relying on a commitment: {text}', 54, source_key=key, target_actor_id=promisor))
            elif family == 'injury' and str(value.get('actorId') or '') == actor_id:
                own_injury = {'key': key, **value, 'seq': seq}
                if str(value.get('status') or '') == 'active' and (int(value.get('harm') or 0) > 0 or value.get('wounds')):
                    severity = int(value.get('severity') or value.get('harm') or 1)
                    priorities.append(_priority('injury_pressure', 'Account for your current injury; avoid treating yourself as unharmed.', 70 + min(15, severity * 3), source_key=key))
            elif family == 'clue':
                if str(value.get('status') or 'discovered') == 'discovered':
                    recent_clues.append({'key': key, 'label': str(value.get('label') or value.get('text') or 'clue'), 'seq': seq})
            elif family == 'relationship':
                ids = [str(v) for v in (value.get('actorIds') or []) if str(v)]
                if actor_id not in ids or len(ids) < 2:
                    continue
                target = ids[1] if ids[0] == actor_id else ids[0]
                perspective = relationship_perspective(state, actor_id, target)
                trust = int(perspective.get('trust') or 0)
                stance = str(perspective.get('stance') or 'working')
                conflict = str(perspective.get('conflict') or value.get('conflict') or '')
                arc_frame = _relationship_arc_frame(actor, target, trust=trust, stance=stance, perspective=perspective)
                relationships.append({
                    'targetActorId': target,
                    'targetName': str((actors.get(target) or {}).get('name') or target),
                    'trust': trust,
                    'stance': stance,
                    'conflict': conflict,
                    'arc': arc_frame,
                    'eventSeq': int(perspective.get('eventSeq') or seq),
                })
                if trust <= -2 or stance in {'hostile', 'strained'}:
                    text = f"Manage the strained relationship with {(actors.get(target) or {}).get('name') or target}; do not assume cooperation"
                    if conflict:
                        text += f" ({conflict})"
                    priorities.append(_priority('relationship_conflict', text + '.', 74, source_key=key, target_actor_id=target))
                elif trust >= 2 or stance in {'trusted', 'warm'}:
                    priorities.append(_priority('trusted_coordination', f"Coordination with {(actors.get(target) or {}).get('name') or target} is currently credible, but not obligatory.", 43, source_key=key, target_actor_id=target))

        for clue in recent_clues[:2]:
            priorities.append(_priority('known_clue', f"Use or protect the known clue when relevant: {clue['label']}", 50, source_key=clue['key']))

        # Stable sort ensures the same canonical state yields the same prompt.
        priorities.sort(key=lambda row: (-int(row.get('priority') or 0), str(row.get('kind') or ''), str(row.get('sourceFactKey') or '')))
        relationships.sort(key=lambda row: (-abs(int(row.get('trust') or 0)), -int(row.get('eventSeq') or 0), str(row.get('targetActorId') or '')))
        active_commitments.sort(key=lambda row: (-int(row.get('seq') or 0), str(row.get('key') or '')))

        active_commitment_count = sum(1 for row in active_commitments if str(row.get('status') or '') == 'active')
        broken_commitment_count = sum(1 for row in active_commitments if str(row.get('status') or '') == 'broken')
        conflict_count = sum(1 for row in relationships if int(row.get('trust') or 0) <= -2 or str(row.get('stance') or '') in {'hostile', 'strained'})
        trusted_count = sum(1 for row in relationships if int(row.get('trust') or 0) >= 2 or str(row.get('stance') or '') in {'trusted', 'warm'})
        harm = int(own_injury.get('harm') or 0) if own_injury else int(actor.get('harm') or 0)
        risk_posture = 'cautious' if harm > 0 or broken_commitment_count > 0 else 'steady'
        cooperation_posture = 'guarded' if conflict_count else 'cooperative' if trusted_count else 'independent'
        current_goals = [
            {
                'goalKind': str(item.get('kind') or ''),
                'text': str(item.get('text') or ''),
                'priority': int(item.get('priority') or 0),
                'sourceFactKey': str(item.get('sourceFactKey') or ''),
                'status': str(item.get('status') or 'active'),
            }
            for item in priorities[:6]
        ]
        runtime_actors[actor_id] = {
            'actorId': actor_id,
            'actorName': str(actor.get('name') or actor_id),
            'baselineObjective': baseline,
            'baselineGoalState': deepcopy(baseline_goal_state),
            'dominantGoal': deepcopy(current_goals[0]) if current_goals else {},
            'currentGoals': current_goals,
            'priorities': priorities[:8],
            'relationships': relationships[:8],
            'activeCommitments': active_commitments[:8],
            'recentKnownClues': recent_clues[:5],
            'posture': {
                'risk': risk_posture,
                'cooperation': cooperation_posture,
                'activeCommitmentCount': active_commitment_count,
                'brokenCommitmentCount': broken_commitment_count,
                'relationshipConflictCount': conflict_count,
                'trustedRelationshipCount': trusted_count,
            },
            'derivedFromCanonicalSeq': latest_seq,
            'updatedAt': _utc_stamp(),
        }

    ensure_character_evolution_runtime(state)
    runtime = {
        'version': CHARACTER_DEVELOPMENT_VERSION,
        'derivedFromCanonicalSeq': latest_seq,
        'actors': runtime_actors,
        'updatedAt': _utc_stamp(),
        'truth': 'derived_projection_not_independent_canon',
    }
    state['characterDevelopmentRuntime'] = runtime
    return runtime


def ensure_character_development_runtime(state: dict[str, Any], *, seed_relationships: bool = True) -> dict[str, Any]:
    ensure_temporal_memory(state)
    ensure_consequence_ledger(state)
    if seed_relationships:
        seed_relationship_baselines(state)
    latest_seq = int((state.get('canonicalTimeline') or {}).get('nextSeq') or 1) - 1
    runtime = state.get('characterDevelopmentRuntime') if isinstance(state.get('characterDevelopmentRuntime'), dict) else {}
    if (
        str(runtime.get('version') or '') != CHARACTER_DEVELOPMENT_VERSION
        or int(runtime.get('derivedFromCanonicalSeq') or -1) != latest_seq
        or not isinstance(runtime.get('actors'), dict)
    ):
        return rebuild_character_development_runtime(state)
    return runtime


def character_development_projection(state: dict[str, Any], actor_id: str) -> dict[str, Any]:
    runtime = ensure_character_development_runtime(state)
    row = (runtime.get('actors') or {}).get(str(actor_id or '')) if isinstance(runtime.get('actors'), dict) else None
    return deepcopy(row) if isinstance(row, dict) else {}


def character_development_prompt_frame(state: dict[str, Any], actor_id: str, *, max_priorities: int = 4, max_relationships: int = 3) -> str:
    row = character_development_projection(state, actor_id)
    if not row:
        return ''
    lines = [
        'Current character development (derived from canonical history; priorities may conflict and do not overwrite your baseline identity):'
    ]
    priorities = [item for item in (row.get('priorities') or []) if isinstance(item, dict)][:max(1, int(max_priorities))]
    for item in priorities:
        lines.append(f"- priority {item.get('priority')}: {str(item.get('text') or '')[:220]}")
    relationships = [item for item in (row.get('relationships') or []) if isinstance(item, dict)][:max(0, int(max_relationships))]
    if relationships:
        lines.append('Relationship state you currently know:')
        for item in relationships:
            conflict = f"; conflict={str(item.get('conflict') or '')[:120]}" if str(item.get('conflict') or '') else ''
            arc = item.get('arc') if isinstance(item.get('arc'), dict) else {}
            arc_note = f"; arc={arc.get('phase')}: {str(arc.get('question') or '')[:120]}" if str(arc.get('question') or '') else ''
            lines.append(f"- {item.get('targetName')}: trust={item.get('trust')}; stance={item.get('stance')}{conflict}{arc_note}")
    posture = row.get('posture') if isinstance(row.get('posture'), dict) else {}
    lines.append(f"Adaptive posture: risk={posture.get('risk') or 'steady'}; cooperation={posture.get('cooperation') or 'independent'}.")
    evolution_frame = character_evolution_prompt_frame(state, actor_id, max_items=3)
    if evolution_frame:
        lines.append(evolution_frame)
    return '\n'.join(lines)
