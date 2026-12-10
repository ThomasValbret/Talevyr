"""Budget the structured preparation projection, never the canonical world.

The controlled transport rejects JSON envelopes above 64,000 bytes. Account
for nested JSON escaping and transport metadata before sending. Drop only
optional context rows; retained facts and authoritative fields are not
rewritten. Connected thread prefixes preserve the path to the anchor. The transport remains the final admission authority.
"""
from copy import deepcopy
import json
import os

# Leave margin for all currently allowed model/tier/effort/output parameters.
TARGET_WIRE_BYTES = 60_000


def wire_bytes(system, user_text):
    envelope = {'model': 'gpt-5.4-nano', 'messages': [
        {'role': 'system', 'content': system}, {'role': 'user', 'content': user_text}],
        'service_tier': 'default', 'reasoning_effort': 'medium',
        'max_completion_tokens': 8192, 'stream': False}
    return len(json.dumps(envelope).encode('utf-8'))


def serialize(system, request, *, controlled=None):
    if controlled is None:
        controlled = bool(os.environ.get('TALEVYR_PROVIDER_SOCKET'))
    if not controlled:
        return json.dumps(request, ensure_ascii=False)

    def encode(row):
        return json.dumps(row, ensure_ascii=False, separators=(',', ':'))

    text = encode(request)
    if wire_bytes(system, text) <= TARGET_WIRE_BYTES:
        return text

    from branch_demo.causal_narrative import thread_connections
    result = deepcopy(request)
    handoff = result.get('causalHandoff')
    if not isinstance(handoff, dict):
        handoff = None
    graph = handoff if handoff is not None else result
    key = 'threads' if handoff is not None else 'causalThreads'
    rows = graph.get(key)
    rows = rows if isinstance(rows, list) else []
    protected = set(((graph.get('selection') or {}).get('selectedIds') or []))
    # A previously accepted handle may refer to a selected thread. Never
    # remove a thread required by that accepted plan, even when distant.
    protected.update(h.get('threadId') for h in
                     (graph.get('openSituation') or {}).get('handles', []) if h.get('threadId'))
    admission = {'availableThreads': len(rows), 'retainedThreads': len(rows),
                 'omittedLocalContextRows': 0, 'omittedGeographicSites': 0,
                 'omittedCausalFacts': 0,
                 'rule': 'Only optional context is omitted; retained references and canonical facts are unchanged.'}
    result['contextAdmission'] = admission

    def render():
        admission['retainedThreads'] = len(rows)
        if key in graph:
            graph['threadConnections'] = thread_connections(rows)
        return encode(result)

    text = render()
    # Local context is explicitly not causal proof. Remove these advisory
    # rows first, leaving each connected chain intact.
    for row in reversed(rows):
        if wire_bytes(system, text) <= TARGET_WIRE_BYTES:
            break
        local = row.get('localContextNotCausalProof') or []
        if local:
            admission['omittedLocalContextRows'] += len(local)
            row['localContextNotCausalProof'] = []
            text = render()

    # Geography is already a ranked projection, not the complete world.
    # Preserve focus rows, exact selected site data, activity/routine totals
    # and every advertised regional route; drop only distant site details.
    depths = [(result.get('generationContext') or {}).get('geographicDepth')]
    if handoff is not None:
        depths.append(handoff.get('geographicDepth'))
    for depth in reversed(depths):
        if not isinstance(depth, dict):
            continue
        locations = depth.get('locations')
        if not isinstance(locations, list):
            continue
        focused = set(depth.get('focusIds') or [])
        available = len(locations)
        for i in range(len(locations)-1, -1, -1):
            if wire_bytes(system, text) <= TARGET_WIRE_BYTES or len(locations) <= 3:
                break
            if locations[i].get('id') in focused:
                continue
            locations.pop(i)
            admission['omittedGeographicSites'] += 1
            depth['omittedProjectedSiteCount'] = available - len(locations)
            text = render()

    # Threads are ranked/diversified upstream. Preserve the leading thread
    # and accepted bindings; remove entire lower-priority alternatives only.
    for index in range(len(rows)-1, 0, -1):
        if wire_bytes(system, text) <= TARGET_WIRE_BYTES:
            break
        if rows[index]['id'] not in protected:
            rows.pop(index)
            text = render()

    # Even a single connected thread can exceed the remaining budget.
    # The producer's facts are in connected-growth order (anchor first).
    # Retain exact fact rows, remove only a connected suffix and recompute
    # advertised edges/connections. Never shorten an already selected thread:
    # its accepted applications may depend on any of its facts.
    for row in reversed(rows):
        if row.get('id') in protected:
            continue
        facts = row.get('facts')
        if not isinstance(facts, list) or not facts or facts[0].get('id') != row.get('anchorFactId'):
            continue
        while len(facts) > 1 and wire_bytes(system, text) > TARGET_WIRE_BYTES:
            retained = facts[:-1]
            ids = {f['id'] for f in retained}
            edges = [e for e in row.get('causalEdges', [])
                     if e['from'] in ids and e['to'] in ids]
            reachable = {row['anchorFactId']}
            for _ in retained:
                for edge in edges:
                    if edge['from'] in reachable or edge['to'] in reachable:
                        reachable.update((edge['from'], edge['to']))
            if not ids <= reachable:
                break
            facts.pop()
            row['causalEdges'] = edges
            admission['omittedCausalFacts'] += 1
            text = render()

    # Keep the canonical authority, rules, actor roster, place references,
    # historical evidence and numeric economic facts intact. If these plus
    # required threads cannot fit, do not weaken the transport's refusal.
    return text
