"""Activity-aware, optional situation affordances. No effects are executed here."""
from copy import deepcopy
import hashlib
import json
import re

VERSION = 'open_situation_v1'
PROFILES = {
    'adventure': {'channels': ['exploration', 'practical', 'negotiation', 'combat'],
                  'rule': 'Explore existing places, logistics and interests; no compulsory fight or destination.'},
    'investigation': {'channels': ['observation', 'document', 'testimony', 'experiment'],
                      'rule': 'Independent evidence channels; no single clue, specialist or die roll is a mandatory bottleneck. A hypothesis is not evidence.'},
    'romance': {'channels': ['conversation', 'shared_activity', 'personal_choice', 'relationship'],
                'rule': 'Independent desires and consent; affection is not a reward or guaranteed outcome. Refusal and friendship remain valid.'},
    'horror': {'channels': ['observation', 'protective_action', 'withdrawal', 'negotiation'],
               'rule': 'Uncertainty, atmosphere and meaningful safety options; do not introduce supernatural laws unsupported by the world.'},
    'combat': {'channels': ['combat', 'negotiation', 'withdrawal', 'protective_action'],
               'rule': 'Opposition, terrain and stakes; use actual rules only after action resolution. Surrender, retreat and avoidance remain possible.'},
    'social': {'channels': ['conversation', 'negotiation', 'shared_activity', 'personal_choice'],
               'rule': 'Concrete interests and commitments; no compulsory secret or antagonist.'},
    'exploration': {'channels': ['exploration', 'observation', 'practical', 'withdrawal'],
                    'rule': 'Use established geography and access; no invented route.'},
    'survival': {'channels': ['practical', 'protective_action', 'negotiation', 'withdrawal'],
                 'rule': 'Use actual resources and conditions, not fictional scarcity or automatic harm.'},
}
_ID = re.compile(r'^[a-z][a-z0-9_-]{0,63}$')


def activities(state):
    config = state.get('config') or {}
    intent = config.get('launchIntent') or {}
    raw = intent.get('gameTypes') or config.get('gameTypes') or ['adventure']
    if isinstance(raw, str):
        raw = raw.split(',')
    return list(dict.fromkeys(x for x in raw if x in PROFILES)) or ['adventure']


def request_contract(state):
    selected = activities(state)
    return {'version': VERSION, 'activities': selected,
            'profiles': {a: deepcopy(PROFILES[a]) for a in selected},
            'rule': 'Build a shared situation, not sequential scenes. Every requested activity has two independent optional handles; mix activities through shared facts. A handle is a possibility, never an executed effect. Do not prescribe player choices.'}


def add_request(state, request):
    request['activityContract'] = request_contract(state)
    request['requiredJsonShape']['openSituation'] = {
        'premise': 'one concrete situation compatible with the same world and selected threads',
        'handles': [{'id': 'unique lowercase identifier', 'activity': 'one requested activity',
                     'channel': 'one allowed channel from activityContract',
                     'threadId': 'one advertised and selected causal thread, or empty only if none used',
                     'factIds': ['exact fact IDs in that thread'], 'placeId': 'exact accepted place id',
                     'offer': 'concrete optional action or encounter',
                     'possibleChange': 'conditional consequence, never an accomplished event'}],
        'ifIgnored': 'possible evolution if the group does something else; no compulsory escalation',
    }
    request['hardConstraints'].append(
        'For generated scenarios return openSituation with independent channels, not a mandatory beat sequence. '
        'Do not invent a hidden crime, villain, puzzle or combat for romance or ordinary social play. '
        'Use exact thread/fact/place IDs and keep consent, retreat and refusal possible. Historical applications still require the historical evidence contract.')
    return request


def _text(row, key, limit):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError('open_situation_invalid_' + key)
    return value.strip()


def validate(plan, request):
    """Validate structured proposals before applying any provider-authored state."""
    raw = plan.get('raw') or plan
    proposal = raw.get('openSituation')
    if proposal is None:
        return {'version': VERSION, 'status': 'legacy_unqualified'}
    if not isinstance(proposal, dict) or set(proposal) != {'premise','handles','ifIgnored'}:
        raise ValueError('open_situation_invalid_shape')
    selected = request['activityContract']['activities']
    threads = {t['id']: t for t in request.get('causalThreads') or []}
    binding = plan.get('causalThreadBinding') or {}
    bound = set(binding.get('selectedIds') or [])
    places = {p['id'] for p in (request.get('world') or {}).get('places') or []}
    rows = proposal.get('handles')
    if not isinstance(rows, list) or not 2 <= len(rows) <= 24:
        raise ValueError('open_situation_invalid_handles')
    ids, offers, channels, handles = set(), set(), {a:set() for a in selected}, []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'id','activity','channel','threadId','factIds','placeId','offer','possibleChange'}:
            raise ValueError('open_situation_invalid_handle')
        ident, activity, channel = row['id'], row['activity'], row['channel']
        if not isinstance(ident,str) or not _ID.fullmatch(ident) or ident in ids:
            raise ValueError('open_situation_duplicate_or_invalid_id')
        if not isinstance(activity,str) or activity not in channels or channel not in PROFILES[activity]['channels']:
            raise ValueError('open_situation_unrequested_activity_or_channel')
        tid, refs, place = row['threadId'], row['factIds'], row['placeId']
        if not isinstance(tid,str) or not isinstance(refs,list) or len(refs)>12 or any(not isinstance(x,str) for x in refs):
            raise ValueError('open_situation_invalid_refs')
        if not isinstance(place,str) or place not in places:
            raise ValueError('open_situation_unknown_place')
        if tid:
            thread = threads.get(tid)
            if not thread or tid not in bound or not refs or not set(refs) <= {f['id'] for f in thread.get('facts') or []}:
                raise ValueError('open_situation_unknown_thread_or_fact')
            if thread.get('placeIds') and place not in thread['placeIds']:
                raise ValueError('open_situation_nonlocal_thread')
        elif refs or bound:
            raise ValueError('open_situation_unbound_handle')
        offer = _text(row,'offer',300)
        if offer.casefold() in offers:
            raise ValueError('open_situation_duplicate_offer')
        ids.add(ident); offers.add(offer.casefold()); channels[activity].add(channel)
        handles.append({**deepcopy(row), 'offer':offer, 'possibleChange':_text(row,'possibleChange',300),
                        'optional':True, 'outcomesCommitted':False})
    if any(len(c)<2 for c in channels.values()):
        raise ValueError('open_situation_activity_bottleneck')
    return {'version':VERSION,'status':'structured_proposal','activities':selected,
            'premise':_text(proposal,'premise',1000),'handles':handles,
            'ifIgnored':_text(proposal,'ifIgnored',500),'outcomesCommitted':False}


def current_situation(state):
    prepared = state.get('preparedScenario') or {}
    return deepcopy(prepared.get('openSituation') or
                    ((prepared.get('providerScenarioPlan') or {}).get('openSituation')) or {})


def live_context(state, query='', limit=4):
    situation = current_situation(state)
    if situation.get('status') not in {'structured_proposal','local_current_world'}:
        return {}
    from branch_demo.causal_narrative import causal_thread_context
    from branch_demo.world_prep_contract import accepted_world_document
    world = accepted_world_document(state) or {}
    place = (state.get('scene') or {}).get('locationId')
    handles = situation.get('handles') or []
    ids = {h['threadId'] for h in handles if h.get('threadId')}
    # Re-check references against current world, including the historical date.
    # A missing or discarded thread is not silently revived from old prose.
    current = {}
    for tid in sorted(ids):
        rows = causal_thread_context(world,state,only_hook_ids={tid},limit=1)
        if rows:
            current[tid] = {f['id'] for f in rows[0].get('facts') or []}
    tokens = set(re.findall(r'\w+',query.casefold()))
    usable = [h for h in handles if not h.get('threadId') or
              (h['threadId'] in current and set(h['factIds']) <= current[h['threadId']])]
    usable.sort(key=lambda h:(-int(h.get('placeId')==place),
                              -len(tokens & set(re.findall(r'\w+',h['offer'].casefold()))),h['id']))
    return {'status':situation['status'],'activities':situation['activities'],
            'premise':situation['premise'],'handles':usable[:limit],
            'ifIgnored':situation['ifIgnored'],
            'rule':'GM only. Optional possibilities, no sequence, no completed effects. Re-evaluate current facts; never force a prepared handle or reveal backstage information.'}


def apply_dossier(doc, situation):
    """Use validated opportunities instead of generic puzzle/antagonist defaults."""
    if situation.get('status') not in {'structured_proposal','local_current_world'}:
        return
    from branch_demo.world_prep_contract import normalize_approach
    doc['openSituation'] = deepcopy(situation)
    doc['causalSituation']['summary'] = situation['premise']
    doc['ifIgnored'] = {'summary':situation['ifIgnored'],'developments':[]}
    doc['possibleDevelopments'] = []
    doc['optionalThreads'] = [{'id':h['id'],'label':h['offer'],'required':False} for h in situation['handles']]
    approaches = []
    for i,h in enumerate(situation['handles']):
        row = normalize_approach({'label':h['offer'],'consequence':{'kind':'possible','text':h['possibleChange']}},
                                 scenario_id=doc['scenarioId'],idx=i,seed=i)
        if row:
            approaches.append({**row,'handleId':h['id'],'activity':h['activity'],'placeId':h['placeId']})
    doc['openApproaches'] = approaches
    # Opportunities are not cloned to unrelated locations.
    for p in doc.get('playablePlaces') or []:
        local = [a for a in approaches if a['placeId']==p['placeId']]
        if local:
            p['opportunities'] = [{'id':a['id'],'approachId':a['id'],'label':a['label'],
                                  'consequence':a['consequence'],'consequenceKind':a['consequenceKind']} for a in local]
        else:
            p['opportunities'] = [{'id':p['placeId']+'-free','label':'Interaction libre / free interaction',
                                   'consequence':'Possible local interaction; no predetermined outcome','consequenceKind':'possible'}]
        p['obstacles'] = []
    for key in ('antagonist','antagonistCharacterId','concretePuzzle','mysteryFacts'):
        doc.pop(key,None)


def local_successor(state, world):
    """Fresh, explicitly local candidate from current facts, not old provider prose."""
    from branch_demo.causal_narrative import causal_thread_context
    place = (state.get('scene') or {}).get('locationId')
    threads = causal_thread_context(world,state,place_ids=[place],limit=7)
    selected = activities(state)
    handles = []
    french = str((state.get('config') or {}).get('language','fr')).startswith('fr')
    for activity in selected:
        for i,channel in enumerate(PROFILES[activity]['channels'][:2]):
            t = threads[(len(handles))%len(threads)] if threads else {}
            pid = next((p for p in t.get('anchorPlaceIds') or [] if p==place),None) or next(iter(t.get('anchorPlaceIds') or []),None) or place
            if pid not in {p['id'] for p in world.get('places') or []}:
                continue
            offer = (f'Explorer une possibilité locale ({activity}/{channel})' if french else f'Explore a local opportunity ({activity}/{channel})')
            handles.append({'id':f'{activity}-{channel}-{i}','activity':activity,'channel':channel,
                            'threadId':t.get('id',''),'factIds':[t['anchorFactId']] if t else [],
                            'placeId':pid,'offer':offer,'possibleChange':('Une relation, une information ou une possibilité peut évoluer selon les actes.' if french else 'A relationship, information or opportunity may change through action.'),
                            'optional':True,'outcomesCommitted':False})
    return {'version':VERSION,'status':'local_current_world','activities':selected,
            'premise':'Reprise à partir des conditions présentes du monde.' if french else 'Resume from current world conditions.',
            'handles':handles,'ifIgnored':'Le monde poursuit son évolution sans intervention imposée.' if french else 'The world continues without compulsory intervention.',
            'outcomesCommitted':False}
