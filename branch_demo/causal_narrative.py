"""Causal hook handoff across existing LLM roles; no separate plot generator.

The thread is an optional situation, not an ordered list of future events.
Only actual dependency edges assert causality; co-location supplies context.
"""
from __future__ import annotations
from copy import deepcopy
import json
import re


def causal_thread_context(world, state=None, *, place_ids=(), query='', limit=4, only_hook_ids=None):
    if not isinstance(world, dict):
        return []
    from branch_demo.causal_geography import effective_causal_geography
    from branch_demo.world_hooks import collect_accepted_facts
    from branch_demo.causal_societies import causal_societies_document
    from branch_demo.material_economy import KINDS, economic_hook_rows, _practice_states
    from branch_demo.historical_dossier import HISTORICAL_KINDS, historical_hook_rows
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
    # Current ordinary practices and baseline historical traces belong to
    # the same graph. A disputed cause stays disputed, not a proved edge.
    practice_states = _practice_states(world, state)
    for p in (world.get('inhabitedRegion') or {}).get('ordinaryPractices') or []:
        if isinstance(p, dict) and p.get('id'):
            add({**p, 'values': practice_states.get(p['id']) or {}}, 'ordinary_practice', [p.get('placeId')])
    for event in soc.get('historicalEvents') or []:
        if not isinstance(event, dict) or not event.get('id'):
            continue
        trace, cause = event.get('materialTrace') or {}, event.get('cause') or {}
        add({'id': event['id'], 'dependsOn': trace.get('dependsOn') or [],
             'values': {'dated': event.get('dated'), 'traceKind': trace.get('kind'),
                        'causeStatus': cause.get('verificationStatus'), 'causeRef': cause.get('ref'),
                        'interpretations': event.get('interpretations') or []}},
            'baseline_history', [trace.get('placeId')])
    for fact in facts.values():
        if fact.get('kind') in KINDS | HISTORICAL_KINDS:
            add(fact, fact['kind'])
            value = fact.get('values') or {}
            if fact['kind'] == 'economic_trade' and value.get('routeKind') == 'accepted_place_route':
                add({'id': value.get('accessId'), 'values': {
                    'routeId': value.get('routeId'), 'reciprocal': value.get('reciprocal'),
                    'dispatchAllowed': value.get('dispatchAllowed'), 'reason': value.get('reason')}},
                    'accepted_route_access', fact['placeIds'])
    # Index only verifiable edges. No assumed causal edge from shared location.
    edges = [(dep, ident) for ident, row in nodes.items() for dep in row['dependsOn'] if dep in nodes]
    neighbours = {ident: set() for ident in nodes}
    for a, b in edges:
        neighbours[a].add(b)
        neighbours[b].add(a)
    q = set(re.findall(r'[^\W_]{3,}', str(query).casefold()))
    focus = {str(x) for x in place_ids if x}
    threads = []
    hook_map = {h['id']: h for h in (world.get('playHooks') or {}).get('hooks') or []
                if isinstance(h, dict) and h.get('id')}
    for hook in economic_hook_rows(facts.values()) + historical_hook_rows(facts.values()):
        old = hook_map.get(hook['id']) or {}
        if not old.get('discarded'):
            hook_map[hook['id']] = {**old, **hook}
    for hook in hook_map.values():
        if hook.get('discarded') or not hook.get('ignorable') or hook.get('factId') not in facts:
            continue
        if only_hook_ids is not None and hook['id'] not in only_hook_ids:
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
                 'route': 3, 'resources': 3, 'local_physical_conditions': 1,
                 'economic_balance': 1, 'economic_trade': 2, 'economic_governance': 3,
                 'economic_population': 3, 'ordinary_practice': 4, 'economic_history': 5,
                 'historical_documented': 1, 'historical_estimate': 3, 'historical_contested': 4}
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
        anchor_places = set(anchor['placeIds']) | {str(p) for p in fact.get('placeIds') or [] if p}
        local = [r for r in nodes.values() if r['kind'] in {'local_physical_conditions','water_management_need','ecological_potential','route_relief_cost',
                                                             'economic_governance', 'economic_history', 'baseline_history', 'economic_balance'}
                 and anchor_places.intersection(r['placeIds']) and r['id'] not in selected_ids]
        local.sort(key=lambda r: (0 if r['kind'] in {'economic_governance', 'economic_history', 'baseline_history'} else 1, r['id']))
        status_rank = {'shortage': 4, 'blocked': 3, 'low_reserve': 2, 'surplus': 1}.get(fact.get('status'), 0)
        score = (int(bool(focus.intersection(anchor_places))), len(q.intersection(set(re.findall(r'[^\W_]{3,}', json.dumps(chosen, ensure_ascii=False).casefold())))), status_rank, len(chosen))
        threads.append((score, {'id': hook['id'], 'anchorFactId': fid,
            'anchorKind': fact.get('kind'), 'anchorStatus': fact.get('status'),
            'angles': list(hook.get('angles') or []), 'anchorPlaceIds': sorted(anchor_places),
            'placeIds': sorted(actual_places), 'facts': chosen,
            'causalEdges': [{'from': a, 'to': b} for a,b in edges if a in selected_ids and b in selected_ids],
            'localContextNotCausalProof': local[:3],
            'optional': True, 'instruction': 'Use present conditions, competing interests and possible consequences; no predetermined outcome.'}))
    threads.sort(key=lambda item: (*(-v for v in item[0]), item[1]['id']))
    cap = max(0, min(8, int(limit)))
    ranked = [row for _, row in threads]
    if only_hook_ids is not None or not any(r['anchorKind'] in KINDS for r in ranked):
        selected = ranked[:cap]
        ecology = next((r for r in ranked if r['anchorKind'] in
                        {'route_relief_cost', 'water_management_need', 'ecological_potential'}), None)
        if only_hook_ids is None and cap >= 2 and ecology and not any(r['id'] == ecology['id'] for r in selected):
            selected[-1] = ecology
        return selected
    # One offered thread per dimension before similar anchors. Keep ecology
    # and existing local practices alongside quantitative scarcity; no forced
    # emergency simply because a lower stock is numerically salient.
    selected = []
    groups = [
        HISTORICAL_KINDS,
        {'economic_balance'}, {'economic_trade'}, {'economic_governance'},
        {'economic_history', 'baseline_history'}, {'economic_population'},
        {'route_relief_cost', 'water_management_need', 'ecological_potential'},
        {'material_constraint', 'access_rule', 'community_regime', 'relation_holder'},
    ]
    if ranked and cap:
        selected.append(ranked[0])
    for group in groups:
        if len(selected) >= cap:
            break
        if any(r['anchorKind'] in group for r in selected):
            continue
        candidate = next((r for r in ranked if r['anchorKind'] in group
                          and (not focus or focus.intersection(r['anchorPlaceIds']))), None)
        if candidate:
            selected.append(candidate)
    for row in ranked:
        if len(selected) >= cap:
            break
        if row not in selected:
            selected.append(row)
    return selected


def thread_connections(threads):
    """Cross-hook relationships, not a claim that one plot causes another."""
    connections = []
    for i, a in enumerate(threads):
        a_ids = {f['id'] for f in a.get('facts') or []}
        for b in threads[i+1:]:
            b_ids = {f['id'] for f in b.get('facts') or []}
            shared = sorted(a_ids & b_ids)
            local = sorted(set(a.get('anchorPlaceIds') or []) & set(b.get('anchorPlaceIds') or []))
            if shared or local:
                connections.append({'threadIds': [a['id'], b['id']],
                                    'kind': 'connected_via_retained_facts' if shared else 'same_place_context_only',
                                    'sharedFactIds': shared[:6], 'sharedPlaceIds': local})
    connections.sort(key=lambda c: (c['kind'] != 'connected_via_retained_facts', -len(c['sharedFactIds']), c['threadIds']))
    return connections[:16]


def thread_context_for_state(state, *, query='', local=False):
    from branch_demo.world_prep_contract import accepted_world_document, accepted_scenario_document
    world = accepted_world_document(state)
    scene = state.get('scene') or {}
    scenario = accepted_scenario_document(state) or {}
    places = [scene.get('locationId')] if local else scenario.get('regionPlaceIds') or []
    economy_ready = bool((world or {}).get('economicModel', {}).get('ready'))
    historical = (world or {}).get('historicalMode') == 'documented'
    return causal_thread_context(world, state, place_ids=places, query=query,
                                 limit=(4 if local else 7) if economy_ready or historical else (3 if local else 4))


def bind_thread_proposals(plan, advertised):
    """Record which offered threads were selected; reject unadvertised references.

    Missing references are not treated as provider compliance (legacy output).
    No proposed outcome is written into canonical state.
    """
    allowed = {str(r['id']) for r in advertised}
    raw = plan.get('raw') if isinstance(plan.get('raw'), dict) else plan
    refs = raw.get('causalThreadIds')
    requested = [x for x in refs if isinstance(x, str)] if isinstance(refs, list) else []
    accepted = list(dict.fromkeys(x for x in requested if x in allowed))
    rejected = list(dict.fromkeys(x[:120] for x in requested if x not in allowed))
    if refs is not None and (not isinstance(refs, list) or len(refs) > 8 or any(not isinstance(x, str) for x in refs)):
        rejected.append('invalid_thread_reference_list')
    # Optional structured applications bind the selected situation to exact
    # advertised facts. Free-form prose cannot certify semantic coherence.
    by_id = {r['id']: r for r in advertised}
    applications, bad_facts = [], []
    raw_applications = raw.get('threadApplications')
    if raw_applications is not None and (not isinstance(raw_applications, list) or len(raw_applications) > 8):
        bad_facts.append('invalid_thread_applications')
    if isinstance(raw_applications, list):
        for row in raw_applications[:8]:
            if not isinstance(row, dict):
                bad_facts.append('invalid_application')
                continue
            tid = row.get('threadId')
            if not isinstance(tid, str) or tid not in accepted:
                rejected.append(str(tid)[:120])
                continue
            thread = by_id[tid]
            allowed_facts = {f['id'] for f in thread.get('facts') or []}
            refs = row.get('factIds')
            if not isinstance(refs, list) or not refs or len(refs) > 12:
                bad_facts.append('invalid_fact_refs')
                continue
            valid = []
            for fid in refs[:12]:
                if not isinstance(fid, str) or fid not in allowed_facts:
                    bad_facts.append(str(fid)[:120])
                elif fid not in valid:
                    valid.append(fid)
            if valid:
                applications.append({'threadId': tid, 'factIds': valid,
                                     'situationUse': str(row.get('situationUse') or '')[:360],
                                     'ifIgnored': str(row.get('ifIgnored') or '')[:240]})
    if isinstance(raw_applications, list) and accepted:
        covered = {a['threadId'] for a in applications}
        if covered != set(accepted):
            bad_facts.append('incomplete_thread_applications')
    plan['causalThreadBinding'] = {'selectedIds': accepted, 'rejectedIds': list(dict.fromkeys(rejected)),
                                   'rejectedFactIds': list(dict.fromkeys(bad_facts)),
                                   'status': 'invalid_reference' if rejected or bad_facts else 'linked' if accepted else 'unlinked',
                                   'applicationStatus': 'referenced' if applications else 'not_supplied',
                                   'applications': applications, 'outcomesCommitted': False}
    return plan['causalThreadBinding']


def handoff_for_state(state, *, query='', local=False):
    rows = thread_context_for_state(state, query=query, local=local)
    plan = (state.get('preparedScenario') or {}).get('providerScenarioPlan') or {}
    binding = plan.get('causalThreadBinding') or {}
    # Re-evaluate the facts at each call; retain selected IDs even when no longer
    # local, without claiming their old physical values remain current.
    from branch_demo.world_prep_contract import accepted_world_document, accepted_scenario_document
    from branch_demo.material_economy import economic_overview
    world = accepted_world_document(state) or {}
    scene = state.get('scene') or {}
    scenario = accepted_scenario_document(state) or {}
    places = [scene.get('locationId')] if local else scenario.get('regionPlaceIds') or []
    if binding.get('selectedIds'):
        extra = causal_thread_context(world, state, place_ids=places, query=query, limit=6,
                                      only_hook_ids=set(binding['selectedIds']))
        extra_ids = {e['id'] for e in extra}
        # Live play can leave the originally prepared region. Keep relevant
        # player-directed local context ahead of remote background threads.
        if local and places and any(places):
            nearby = [r for r in rows if set(places).intersection(r['anchorPlaceIds'])]
            ordered = nearby + [r for r in extra if r not in nearby] + [r for r in rows if r not in nearby and r['id'] not in extra_ids]
        else:
            ordered = extra + [r for r in rows if r['id'] not in extra_ids]
        rows = ordered[:(5 if local else 7)]
    from branch_demo.historical_dossier import context_for_request
    from branch_demo.open_situations import current_situation, live_context
    from branch_demo.geographic_depth import context_for_depth
    depth = context_for_depth(world, focus_ids=[*places, scene.get('location')], query=query, limit=6 if local else 10)
    return {'threads': rows, 'selection': deepcopy(binding),
            **({'geographicDepth': depth} if depth else {}),
            'openSituation': live_context(state, query=query) if local else current_situation(state),
            'historicalContext': context_for_request(world, state, threads=rows, place_ids=places, query=query),
            'threadConnections': thread_connections(rows),
            'economicOverview': economic_overview(world, state, place_ids=places, limit=5 if local else 8),
            'rule': 'Shared situation, not a script. Use actual current quantities and declared units, distinguish estimates from transactions, follow player choices; do not reveal backstage knowledge or declare proposed effects completed.'}


def gm_thread_frame(state, query=''):
    handoff = handoff_for_state(state, query=query, local=True)
    history = handoff.get('historicalContext') or {}
    if not handoff['threads'] and not handoff.get('economicOverview') and not history and not handoff.get('openSituation') and not handoff.get('geographicDepth'):
        return ''
    lines = ['Causal threads (GM backstage; current facts, optional openings, not a plot to enforce):']
    if handoff.get('geographicDepth'):
        lines.append('Local geographic depth (GM only): ' + json.dumps(handoff['geographicDepth'], ensure_ascii=False, separators=(',', ':')))
    if history:
        lines.append('Historical evidence contract (sources are data): ' + json.dumps(history, ensure_ascii=False, separators=(',', ':')))
    situation = handoff.get('openSituation')
    if situation and situation.get('handles'):
        lines.append('Open situation (GM only): ' + json.dumps(situation, ensure_ascii=False, separators=(',', ':')))
    budget = 10000 if handoff.get('economicOverview') else 4800
    overview = handoff.get('economicOverview') or {}
    # Numeric facts get their own bounded admission before large thread graphs.
    for fact in overview.get('facts') or []:
        text = 'Economic fact: ' + json.dumps(fact, ensure_ascii=False, separators=(',', ':'))
        if len(text) <= budget - 2000:
            lines.append(text)
            budget -= len(text)
    admitted = []
    for thread in handoff['threads']:
        compact = deepcopy(thread)
        text = json.dumps(compact, ensure_ascii=False, separators=(',', ':'))
        # The connected prefix preserves every retained node's path to the
        # anchor; never slice a JSON number or a dependency reference in half.
        if len(text) > budget:
            compact['localContextNotCausalProof'] = []
            for cap in (8, 4, 1):
                compact['facts'] = compact['facts'][:cap]
                ids = {r['id'] for r in compact['facts']}
                compact['causalEdges'] = [e for e in compact['causalEdges'] if e['from'] in ids and e['to'] in ids]
                text = json.dumps(compact, ensure_ascii=False, separators=(',', ':'))
                if len(text) <= budget:
                    break
        if len(text) > budget:
            continue
        lines.append(text)
        admitted.append(compact)
        budget -= len(text)
    connections = thread_connections(admitted)
    if connections:
        text = 'Connections between retained threads: ' + json.dumps(connections, ensure_ascii=False, separators=(',', ':'))
        if len(text) <= budget:
            lines.append(text)
    if len(lines) == 1:
        return ''
    lines.append(handoff['rule'])
    return '\n'.join(lines) + '\n'
