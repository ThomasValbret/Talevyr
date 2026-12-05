"""Causal hook handoff across existing LLM roles; no separate plot generator.

The thread is an optional situation, not an ordered list of future events.
Only actual dependency edges assert causality; co-location supplies context.
"""
from __future__ import annotations
from copy import deepcopy
import json
import re


def causal_thread_context(world, state=None, *, place_ids=(), query='', limit=4):
    if not isinstance(world, dict):
        return []
    from branch_demo.causal_geography import effective_causal_geography
    from branch_demo.world_hooks import collect_accepted_facts
    from branch_demo.causal_societies import causal_societies_document
    facts = {str(f['id']): f for f in collect_accepted_facts(world, state)}
    geo = effective_causal_geography(world, state) or {}
    nodes = {}
    def add(row, kind, places=()):
        if not isinstance(row, dict) or not row.get('id'):
            return
        ident = str(row['id'])
        nodes[ident] = {'id': ident, 'kind': kind,
                        'placeIds': [str(p) for p in (row.get('placeIds') or places) if p],
                        'dependsOn': [str(x) for x in row.get('dependsOn') or [] if x],
                        'state': {k: deepcopy(row[k]) for k in (
                            'key', 'value', 'summary', 'label', 'practicable', 'reason', 'enabled',
                            'existence', 'allocationRule', 'organizationRegime', 'holderId',
                            'status', 'values', 'elevationDifferenceM') if k in row}}
    def add_geography(slice_doc):
        for field in ('constraints', 'resources', 'infrastructureNeeds', 'infrastructures', 'accessRules', 'activities'):
            for row in slice_doc.get(field) or []:
                add(row, field, [row.get('fromPlaceId'), row.get('toPlaceId'), row.get('placeId')])
    add_geography(geo)
    eco = world.get('localEcology') or {}
    for row in list(eco.get('facts') or []) + list(eco.get('routeFactors') or []):
        add(row, row['kind'])
    for row in (world.get('causalGeographyNetwork') or {}).get('routes') or []:
        slice_doc = row.get('causalSlice')
        if isinstance(slice_doc, dict):
            current = effective_causal_geography({'causalGeography': slice_doc}, state) or {}
            add_geography(current)
        # Route network summaries are baseline; never expose stale practicability.
        access = nodes.get(str(row.get('accessId') or ''), {}).get('state', {})
        route = {k: v for k, v in row.items() if k not in ('practicable', 'reason')}
        for k in ('practicable', 'reason'):
            if k in access:
                route[k] = access[k]
        add(route, 'route', [row.get('fromPlaceId'), row.get('toPlaceId')])
    soc = causal_societies_document(world) or {}
    env = soc.get('sharedEnvironment') or {}
    if env.get('id'):
        add({**env, 'dependsOn': [env.get('resourceId'), env.get('activityId'), env.get('accessId')]}, 'shared_environment')
    for com in soc.get('communities') or []:
        p = [com.get('placeId')]
        add(com, 'community', p)
        for key in ('institution', 'practice', 'responsibility'):
            add(com.get(key), key, p)
        for member in com.get('members') or []:
            add({**member, 'dependsOn': [com['id']]}, 'member', p)
    # Index only verifiable edges. No assumed causal edge from shared location.
    edges = [(dep, ident) for ident, row in nodes.items() for dep in row['dependsOn'] if dep in nodes]
    neighbours = {ident: set() for ident in nodes}
    for a, b in edges:
        neighbours[a].add(b)
        neighbours[b].add(a)
    q = set(re.findall(r'[^\W_]{3,}', str(query).casefold()))
    focus = {str(x) for x in place_ids if x}
    threads = []
    for hook in (world.get('playHooks') or {}).get('hooks') or []:
        if hook.get('discarded') or not hook.get('ignorable') or hook.get('factId') not in facts:
            continue
        fid = str(hook['factId'])
        fact = facts[fid]
        # Include the fact even if legacy hook facts lack a graph node.
        if fid not in nodes:
            add(fact, fact.get('kind') or 'fact')
        anchor = nodes[fid]
        # Grow a connected neighbourhood from the anchor. Every retained node
        # has an actual path to it; ranking cannot cut out bridge nodes.
        kinds = {'constraints': 0, 'accessRules': 1, 'activities': 2, 'shared_environment': 3,
                 'practice': 4, 'institution': 4, 'responsibility': 5, 'community': 5,
                 'route': 3, 'resources': 3, 'local_physical_conditions': 1}
        chosen = [anchor]
        seen = {fid}
        frontier = set(neighbours.get(fid, ()))
        while frontier and len(chosen) < 12:
            ident = min(frontier, key=lambda x: (kinds.get(nodes[x]['kind'], 10), x))
            frontier.remove(ident)
            seen.add(ident)
            chosen.append(nodes[ident])
            frontier.update(neighbours.get(ident, set()) - seen)
        selected_ids = {r['id'] for r in chosen}
        actual_places = set(anchor['placeIds']) | {str(p) for p in fact.get('placeIds') or [] if p}
        actual_places.update(p for r in chosen for p in r['placeIds'])
        local = [r for r in nodes.values() if r['kind'] in {'local_physical_conditions','water_management_need','ecological_potential','route_relief_cost'}
                 and actual_places.intersection(r['placeIds']) and r['id'] not in selected_ids]
        score = (len(focus.intersection(actual_places)), len(q.intersection(set(re.findall(r'[^\W_]{3,}', json.dumps(chosen, ensure_ascii=False).casefold())))), len(chosen))
        threads.append((score, {'id': hook['id'], 'anchorFactId': fid,
            'placeIds': sorted(actual_places), 'facts': chosen,
            'causalEdges': [{'from': a, 'to': b} for a,b in edges if a in selected_ids and b in selected_ids],
            'localContextNotCausalProof': local[:3],
            'optional': True, 'instruction': 'Use present conditions, competing interests and possible consequences; no predetermined outcome.'}))
    threads.sort(key=lambda item: (-item[0][0], -item[0][1], -item[0][2], item[1]['id']))
    cap = max(0, min(6, int(limit)))
    selected = [row for _, row in threads[:cap]]
    # Keep one ecological opening in the offered portfolio when present;
    # do not let many similar geography hooks consume all the context.
    ecology = next((row for _, row in threads if row['facts'][0]['kind'] in
                    {'route_relief_cost', 'water_management_need', 'ecological_potential'}), None)
    if cap >= 2 and ecology and not any(r['id'] == ecology['id'] for r in selected):
        selected[-1] = ecology
    return selected


def thread_context_for_state(state, *, query='', local=False):
    from branch_demo.world_prep_contract import accepted_world_document, accepted_scenario_document
    world = accepted_world_document(state)
    scene = state.get('scene') or {}
    scenario = accepted_scenario_document(state) or {}
    places = [scene.get('locationId')] if local else scenario.get('regionPlaceIds') or []
    return causal_thread_context(world, state, place_ids=places, query=query, limit=3 if local else 4)


def bind_thread_proposals(plan, advertised):
    """Record which offered threads were selected; reject unadvertised references.

    Missing references are not treated as provider compliance (legacy output).
    No proposed outcome is written into canonical state.
    """
    allowed = {str(r['id']) for r in advertised}
    raw = plan.get('raw') if isinstance(plan.get('raw'), dict) else plan
    refs = raw.get('causalThreadIds')
    requested = [str(x) for x in refs[:8] if isinstance(x, str)] if isinstance(refs, list) else []
    accepted = list(dict.fromkeys(x for x in requested if x in allowed))
    rejected = list(dict.fromkeys(x for x in requested if x not in allowed))
    plan['causalThreadBinding'] = {'selectedIds': accepted, 'rejectedIds': rejected,
                                   'status': 'invalid_reference' if rejected else 'linked' if accepted else 'unlinked',
                                   'outcomesCommitted': False}
    return plan['causalThreadBinding']


def handoff_for_state(state, *, query='', local=False):
    rows = thread_context_for_state(state, query=query, local=local)
    plan = (state.get('preparedScenario') or {}).get('providerScenarioPlan') or {}
    binding = plan.get('causalThreadBinding') or {}
    # Re-evaluate the facts at each call; retain selected IDs even when no longer
    # local, without claiming their old physical values remain current.
    if binding.get('selectedIds'):
        from branch_demo.world_prep_contract import accepted_world_document
        world = accepted_world_document(state) or {}
        selected = set(binding['selectedIds'])
        focused = deepcopy(world)
        h = focused.get('playHooks') or {}
        h['hooks'] = [r for r in h.get('hooks') or [] if r.get('id') in selected]
        extra = causal_thread_context(focused, state, query=query, limit=4)
        rows = (extra + [r for r in rows if r['id'] not in {e['id'] for e in extra}])[:4]
    return {'threads': rows, 'selection': deepcopy(binding),
            'rule': 'Shared situation, not a script. Follow player choices; do not reveal backstage knowledge or declare proposed effects completed.'}


def gm_thread_frame(state, query=''):
    handoff = handoff_for_state(state, query=query, local=True)
    if not handoff['threads']:
        return ''
    # Keep whole records, not mid-JSON truncation.
    lines = ['Causal threads (GM backstage; current facts, optional openings, not a plot to enforce):']
    budget = 4800
    for thread in handoff['threads']:
        text = json.dumps(thread, ensure_ascii=False, separators=(',', ':'))
        if len(text) > budget:
            continue
        lines.append(text)
        budget -= len(text)
    if len(lines) == 1:
        return ''
    lines.append(handoff['rule'])
    return '\n'.join(lines) + '\n'
