"""Bounded same-call world mutations. The model proposes; the kernel applies.

No generated field can change statistics, grant XP, spend another human's turn,
or grant a power. Updates are validated on a copy before any are committed.
"""
from copy import deepcopy
import json
import re
from branch_demo.table_intents import asserted_text, normalized, intent_kind, without_question_clauses, asserted_route_movement


def actors(state):
    return {a['id']: a for group in state.get('actors', {}).values()
            if isinstance(group, list) for a in group if isinstance(a, dict) and a.get('id')}


def requested_change(text):
    value = asserted_text(text)
    if _movement_requested(text):
        return 'move'
    if _possession_intent(text) or _seizure_requested(text):
        return 'possession'
    # Include emporte / copy-note production: otherwise GM may narrate a take
    # without a mandatory state_changes confirmation (scene-blocking for QA).
    if re.search(
        r'\b(?:je (?:ramasse|prends|depose|jette|emporte)|j emporte|i (?:take|drop|pick up))\b',
        value,
    ):
        return 'possession'
    if re.search(r'\bje (?:realise|effectue|fais)\b.{0,100}\bcopie\b', value):
        return 'possession'
    if re.search(r'\bje (?:copie|note)\b.{0,80}\b(?:feuillets?|pages?|registre|notes?)\b', value):
        return 'possession'
    if re.search(r'\bje range (?:les |mes )?notes\b', value):
        return 'possession'
    return ''


def _seizure_requested(text):
    """An asserted attempt to take an NPC-held object by force."""
    value = asserted_text(text)
    return bool(re.search(r'\bje (?:recupere|prends|saisis|arrache)\b.{0,180}\b(?:de force|a|au|aux|que|qu)\b', value))


def grounded_seizure_request(state, actor_id, text):
    """Resolve a clear contested acquisition before a requested roll is queued."""
    if not _seizure_requested(text):
        return None
    roster = actors(state)
    actor = roster.get(str(actor_id or ''))
    if not actor or actor.get('type') != 'human':
        return None
    raw = normalized(re.sub(r'«[^»]*»|“[^”]*”|"[^"]*"', ' ', str(text or '')))
    candidates = []
    for target in roster.values():
        if target.get('type') not in {'npc', 'ai'} or target.get('id') == actor_id:
            continue
        if not actor.get('currentLocation') or target.get('currentLocation') != actor.get('currentLocation'):
            continue
        if not _name_is_unambiguous_in_raw_declaration(target, roster, text):
            continue
        items = target.get('inventory') if isinstance(target.get('inventory'), list) else []
        matched = [item for item in dict.fromkeys(items) if _declared_item_matches(item, items, text)]
        if len(matched) == 1:
            candidates.append((target, matched[0]))
    if len(candidates) != 1:
        return None
    target, item = candidates[0]
    return {'kind':'seize_possession', 'actorId':str(actor_id), 'sourceActorId':str(target['id']), 'item':str(item)}


def _assert_playable_link_allows_move(state, *, origin: str, destination: str) -> None:
    """Reject arrival across a playable link that a location_state consequence has closed.

    Other routes from the same origin remain usable when they are not that link.
    Origin/destination may be a place name or a stable placeId (resume often pins ids).
    """
    try:
        from branch_demo.world_prep_contract import (
            accepted_world_document,
            effective_link_access,
            playable_region_for_prompt,
        )
    except Exception:
        return
    world = accepted_world_document(state)
    if not world:
        return
    access = effective_link_access(state, world)
    if not access.get('ready') or access.get('accessible', True):
        return
    region = playable_region_for_prompt(world)
    places_by_id = {
        str(p.get('id') or ''): str(p.get('name') or '')
        for p in (region.get('places') or [])
        if isinstance(p, dict) and p.get('id')
    }
    # Also index full accepted world places so resume ids outside the compact region resolve.
    for place in (world.get('places') or []) if isinstance(world, dict) else []:
        if isinstance(place, dict) and place.get('id'):
            places_by_id.setdefault(str(place.get('id') or ''), str(place.get('name') or ''))
    places_by_name = {
        name.casefold(): pid
        for pid, name in places_by_id.items()
        if name
    }
    from_id = str(access.get('fromPlaceId') or '')
    to_id = str(access.get('toPlaceId') or '')

    def _canonical_place_id(ref: str) -> str:
        raw = str(ref or '').strip()
        if not raw:
            return ''
        if raw in places_by_id:
            return raw
        return str(places_by_name.get(raw.casefold()) or '')

    origin_id = _canonical_place_id(origin)
    dest_id = _canonical_place_id(destination)
    ends = {x for x in (from_id, to_id) if x}
    if origin_id and dest_id and origin_id in ends and dest_id in ends and origin_id != dest_id:
        raise ValueError(
            f"Passage indisponible ({access.get('condition') or 'sealed'}). "
            f"Utilisez un autre accès du lieu."
        )
    # Name-only fallback when ids cannot be resolved (label fragments, aliases).
    names = {places_by_id.get(from_id, ''), places_by_id.get(to_id, ''), str(access.get('label') or '')}
    origin_n = normalized(origin)
    dest_n = normalized(destination)
    endpoints = {normalized(n) for n in names if n}
    if origin_n in endpoints and dest_n in endpoints and origin_n != dest_n:
        raise ValueError(
            f"Passage indisponible ({access.get('condition') or 'sealed'}). "
            f"Utilisez un autre accès du lieu."
        )


def _movement_requested(text):
    """Recognize asserted travel while leaving questions, negations and plans alone."""
    if intent_kind(text) == 'move' or asserted_route_movement(text):
        return True
    raw = re.sub(r'«[^»]*»|“[^”]*”|"[^"]*"', ' ', str(text or ''))
    raw = without_question_clauses(raw)
    for clause in re.split(r'[.!?;,\n]|\b(?:mais|puis|ensuite|but|then)\b',raw):
        raw_value=normalized(clause)
        if re.search(r'\bje vais (?:a|au|aux|vers)\b',raw_value) and not re.search(r'\b(?:demain|plus tard|un jour|je compte|j espere|si|if|je dis|je demande|je propose|je voudrais|j aimerais)\b',raw_value):
            return True
    value = asserted_text(text)
    if not value:
        return False
    # A present-tense following declaration is a movement even without "leave".
    # Requiring both a route verb and a route/destination phrase avoids treating
    # "je suis Aster" (identity) or "je demande le chemin" as travel.
    following = re.search(
        r'\bje (?:suis (?:[a-z0-9]+(?: [a-z0-9]+){0,2}|le guide|la guide|mon guide|ma guide|le sentier|la route)|(?:la|le|les) suis)\b', value
    )
    route = re.search(r'\b(?:depuis|jusqu(?:\s+a|\s+au|\s+aux)?|vers|par le sentier|par la route|en suivant)\b', value)
    if following and route:
        return True
    # Direct arrival/return verbs are not part of the original generic intent
    # map; keep these bounded to first-person present assertions.
    if re.search(r'\bje (?:rejoins|retourne|m?e rends|vais (?:a|au|aux|vers)|pars pour)\b', value):
        if not re.search(r'\b(?:demain|plus tard|un jour|je compte|j espere|j aimerais)\b', value):
            return True
    return False


def _possession_intent(text):
    """Return (direction, mode) only for an explicit handoff/request/offer.

    A handoff still needs an accepted state_changes row from the GM. This
    classifier only marks the declaration so a provider failure can roll back
    the turn and so an unrelated answer cannot authorize a possession change.
    """
    raw = str(text or '').lower().replace('’', "'")
    raw = re.sub(r'«[^»]*»|“[^”]*”|"[^"]*"', ' ', raw)
    raw = normalized(raw)
    value = asserted_text(raw)
    # Explicit direct handoff by the acting player.
    match = re.search(
        r'\bje (?:me |le |la |lui |leur |te |vous )?(donne|cede|remets|passe|tends|confie|prete|emprunte|rends)\b',
        value,
    )
    if match:
        verb = match.group(1)
        return ('outgoing', 'loan' if verb in {'confie', 'prete', 'emprunte'} else 'return' if verb == 'rends' else 'gift')
    # Direct, named requests for an NPC to return a borrowed object.
    if re.search(r'\b(?:rends?|remets?) moi\b', value):
        return ('incoming', 'return')
    # Offers and requests are eligible only if the GM explicitly accepts them;
    # inspect clauses so negation cannot authorize a handoff.
    for clause in re.split(r'[.!?;\n]|\b(?:mais|but|then)\b', raw):
        if re.search(r'\b(?:ne|n)\b.{0,50}\b(?:pas|jamais|plus|aucun)\b|\b(?:not|never|dont|won t)\b', clause):
            continue
        if re.search(r'\bje (?:propose|offre)\b', clause) and re.search(r'\b(?:donner|preter|confier|remettre|passer|tendre)\b', clause):
            direction = 'incoming' if re.search(r'\bme (?:le |la |les )?(?:donner|preter|confier|remettre)\b', clause) else 'outgoing'
            mode = 'loan' if re.search(r'\b(?:preter|confier)\b', clause) else 'gift'
            return direction, mode
        # A specific request is eligible only if the NPC accepts and owns it.
        if re.search(r'\bje demande\b', clause) and re.search(r'\b(?:me (?:le |la |les )?(?:donner|preter|confier|remettre|rendre)|emprunter)\b', clause):
            mode = 'return' if re.search(r'\bme (?:le |la |les )?rendre\b', clause) else 'loan' if re.search(r'\b(?:preter|confier|emprunter)\b', clause) else 'gift'
            return 'incoming', mode
        # Statements that an NPC is handing something over remain GM-mediated.
        if re.search(r'\b(?:aster|pnj|compagnon)\b.{0,100}\b(?:me (?:donne|prete|confie|remet|tend))\b', clause):
            mode = 'loan' if re.search(r'\bme (?:prete|confie)\b', clause) else 'gift'
            return 'incoming', mode
    return None


def grounded_possession_request(state, actor_id, text):
    """Identify an explicit handoff only when the named source owns a matching item."""
    intent = _possession_intent(text)
    roster = actors(state)
    if not intent or actor_id not in roster:
        return False
    direction, _ = intent
    if direction == 'outgoing':
        source = roster[actor_id]
        targets = [a for a in roster.values() if a.get('type') in {'ai', 'npc'}
                   and a['id'] != actor_id
                   and _name_is_unambiguous_in_raw_declaration(a, roster, text)]
        if not targets:
            return False
    else:
        sources = [a for a in roster.values() if a.get('type') in {'ai', 'npc'}
                   and a['id'] != actor_id
                   and _name_is_unambiguous_in_raw_declaration(a, roster, text)]
        if len(sources) != 1:
            return False
        source = sources[0]
    inventory = source.get('inventory') if isinstance(source.get('inventory'), list) else []
    return any(_declared_item_matches(item, inventory, text) for item in set(inventory))


_ITEM_STOP_WORDS = {'a', 'au', 'aux', 'de', 'des', 'du', 'et', 'la', 'le', 'les', 'l', 'un', 'une', 'mon', 'ma', 'mes', 'ton', 'ta', 'tes', 'son', 'sa', 'ses', 'the', 'my', 'your', 'to'}


def _declared_item_matches(item, inventory, action_text):
    """Resolve an exact inventory label or a unique, informative player alias."""
    label = normalized(item).strip()
    declaration = normalized(action_text)
    if not label:
        return False
    if label in declaration:
        return True
    tokens = set(label.split()) - _ITEM_STOP_WORDS
    mentioned = set(declaration.split())
    if not tokens.intersection(mentioned):
        return False
    candidates = []
    for candidate in inventory:
        candidate_tokens = set(normalized(candidate).split()) - _ITEM_STOP_WORDS
        if normalized(candidate).strip() in declaration or candidate_tokens.intersection(mentioned):
            candidates.append(candidate)
    # Repeated identical labels are left to the canonical instance/owner
    # validator below. In particular, a return can still be unambiguous when
    # the NPC has another copy but only one canonical loan belongs to this actor.
    return bool(candidates) and set(candidates) == {item}


def _name_is_unambiguous_in_declaration(actor, roster, action_text):
    name = normalized(actor.get('name', '')).strip()
    if not name:
        return False
    declaration = normalized(asserted_text(action_text))
    aliases = [name]
    parts = name.split()
    if len(parts) > 1:
        first = parts[0]
        matches = [row for row in roster.values()
                   if normalized(row.get('name', '')).strip().split()[:1] == [first]]
        if len(matches) == 1:
            aliases.append(first)
    return any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', declaration)
               for alias in aliases)


def _name_is_unambiguous_in_raw_declaration(actor, roster, action_text):
    raw = re.sub(r'«[^»]*»|“[^”]*”|"[^"]*"', ' ', str(action_text or ''))
    declaration = normalized(raw).strip()
    name = normalized(actor.get('name', '')).strip()
    if not name:
        return False
    aliases = [name]
    parts = name.split()
    if len(parts) > 1:
        first = parts[0]
        matches = [row for row in roster.values()
                   if normalized(row.get('name', '')).strip().split()[:1] == [first]]
        if len(matches) == 1:
            aliases.append(first)
    return any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', declaration) for alias in aliases)


def _actor_name_positions(actor, roster, text):
    value = ' ' + normalized(text).strip() + ' '
    name = normalized(actor.get('name', '')).strip()
    if not name:
        return []
    aliases = [name]
    parts = name.split()
    if len(parts) > 1:
        first = parts[0]
        matches = [row for row in roster.values()
                   if normalized(row.get('name', '')).strip().split()[:1] == [first]]
        if len(matches) == 1:
            aliases.append(first)
    return [match.start() for alias in aliases
            for match in re.finditer(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', value)]


def _handoff_confirmed(evidence, confirmation_actor, roster, public_text, direction):
    """Require a cited handoff and a directionally valid acceptance in public prose."""
    value = normalized(evidence)
    public = normalized(public_text)
    if direction == 'outgoing':
        handoff_verbs = r'\b(?:remet(?:s|tent|tez)?|confie(?:s|z|nt)?|prete(?:s|z|nt)?|donne(?:s|z|nt)?|tend(?:s|ez|ent)?|passe(?:s|z|nt)?|glisse(?:s|z|nt)?|hand(?:s|ed)?|lend(?:s)?)\b'
        acceptance_verbs = r'\b(?:accept(?:e|ent|s|ed)?|agree(?:s|d)?|prend(?:s|ent)?|recoit|recoivent|recueille|receive(?:s|d)?|take(?:s|n)?|keeps?|garde)\b'
    else:
        handoff_verbs = r'\b(?:accepte|agree(?:s|d)?|remet(?:s|tent|tez)?|rend(?:s|ent|ez)?|prete(?:s|z|nt)?|confie(?:s|z|nt)?|tend(?:s|ez|ent)?|glisse(?:s|z|nt)?|passe(?:s|z|nt)?|hand(?:s|ed)?|lend(?:s)?|return(?:s|ed)?|donne(?:s|z|nt)?)\b'
        acceptance_verbs = r'\b(?:accepte(?: de)?|agree(?:s|d)?|remet(?:s|tent|tez)?|rend(?:s|ent|ez)?|prete(?:s|z|nt)?|confie(?:s|z|nt)?|tend(?:s|ez|ent)?|glisse(?:s|z|nt)?|passe(?:s|z|nt)?|hand(?:s|ed)?|lend(?:s)?|return(?:s|ed)?|donne(?:s|z|nt)?)\b'
    if not re.search(handoff_verbs, value):
        return False
    names = _actor_name_positions(confirmation_actor, roster, evidence)
    handoffs = [m.start() for m in re.finditer(handoff_verbs, value)]
    public_names = _actor_name_positions(confirmation_actor, roster, public_text)
    confirmations = [m.start() for m in re.finditer(acceptance_verbs, public)]
    return bool(names and handoffs and min(abs(n - h) for n in names for h in handoffs) <= 360
                and public_names and confirmations
                and min(abs(n - h) for n in public_names for h in confirmations) <= 360)


def _loan_return_is_planned(text):
    value = normalized(text)
    return bool(re.search(r'\b(?:me (?:le |la |les )?rendra|rendra (?:ensuite|apres)|pour (?:me )?le rendre|will return|return it later)\b', value))


def _destination_supported_by_declaration(destination, action_text, public_text):
    """Allow an unambiguous narrative shortening of a destination the player named."""
    normalized_destination = normalized(destination)
    if normalized_destination and normalized_destination in normalized(action_text) \
            and normalized_destination in normalized(public_text):
        return True
    ignored = _ITEM_STOP_WORDS | {'dans', 'sur', 'chez', 'entre', 'sous', 'depuis', 'jusqua'}
    destination_tokens = [t for t in normalized_destination.split() if t not in ignored]
    action = normalized(action_text)
    if not destination_tokens or ' '.join(destination_tokens) not in ' '.join(
            t for t in action.split() if t not in ignored):
        return False
    narrative_tokens = [t for t in normalized(public_text).split() if t not in ignored]
    # Longest common subsequence retains order, so two scattered generic words
    # cannot authorize a move to a different place.
    previous = [0] * (len(narrative_tokens) + 1)
    for token in destination_tokens:
        current = [0]
        for j, narrative_token in enumerate(narrative_tokens, 1):
            current.append(previous[j - 1] + 1 if token == narrative_token
                           else max(previous[j], current[j - 1]))
        previous = current
    shared = previous[-1]
    return shared >= 3 and shared / len(destination_tokens) >= 0.6



def _movement_arrival_confirmed(actor, roster, *, acting_actor_id, destination, evidence, public_text):
    """Bounded confirmation of the settled position, not a truth/route solver.

    An exact quote of a departure is not an arrival. The quote must belong to
    an affirmative arrival sentence naming the actor (or addressing the acting
    character), with the destination in that same sentence. The existing
    destination matcher retains its bounded shortening compatibility.
    """
    def spans(who,text):
        name=' '.join(normalized(who.get('name','')).split())
        if not name:return []
        aliases=[name];first=name.split()[0]
        if ' ' in name and sum(' '.join(normalized(a.get('name','')).split()).split()[:1]==[first] for a in roster.values())==1:aliases.append(first)
        return [m.span() for alias in aliases for m in re.finditer(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',text)]
    quoted = ' '.join(normalized(evidence).split())
    arrival = re.compile(r'\b(?:arriv(?:e|es|ee|ees|ent|ons|ez)|rejoins|rejoint|rejoignent|rejoignons|rejoignez|'
                         r'atteins|atteint|atteignent|atteignons|atteignez|entr(?:e|es|ent|ons|ez)|'
                         r'penetr(?:e|es|ent|ons|ez)|arriv(?:e|es|ed)|reach(?:es|ed)?|enter(?:s|ed)?|join(?:s|ed)?)\b')
    for raw_sentence in re.split(r'(?<=[.!?])\s+|[\n]+', str(public_text or '')):
        sentence = ' '.join(normalized(raw_sentence).split())
        if quoted not in sentence or raw_sentence.rstrip().endswith('?'):
            continue
        # Guided travel to an explicit endpoint is a maintained contract: the
        # full sentence supplies the endpoint even when each actor's quote is
        # a fragment of the joint sentence.
        guides_to_end = re.search(r'\b(?:guide(?:nt|s)?|conduit|conduisent)\b.{0,80}\bjusqu(?: a| au| aux)?\b', sentence)
        if guides_to_end and re.search(r'\b(?:ne|n|pas|not|never|si|if|will|would)\b',guides_to_end.group()):
            guides_to_end = None
        predicates = list(arrival.finditer(sentence)) + ([guides_to_end] if guides_to_end else [])
        for match in predicates:
            prefix = sentence[:match.start()]
            # Contrast clauses stay independent; a later named actor is not
            # silently treated as the acting character's arrival.
            clause_prefix = re.split(r'[,;]|\b(?:mais|but|puis|then)\b', prefix)[-1]
            if re.search(r'\b(?:ne|n|pas|not|never|cannot|si|if|will|would|sera|serez|serons)\b', clause_prefix):
                continue
            positions = spans(actor,prefix)
            second_person = actor.get('id') == acting_actor_id and bool(re.search(r'\b(?:tu|vous|you)\b', clause_prefix))
            if second_person and re.search(r'\b(?:il|elle|ils|elles|he|she|they|qui|who)\b', clause_prefix):
                second_person = False
            if second_person and not guides_to_end:
                address=list(re.finditer(r'\b(?:tu|vous|you)\b',prefix))[-1]
                for other in roster.values():
                    if other.get('id')==actor.get('id'):continue
                    for start,_ in spans(other,prefix):
                        if start>=address.end() and not re.fullmatch(r'\s*(?:et|and)\s*',prefix[address.end():start]):second_person=False
            if positions:
                own_end = max(end for _, end in positions)
                later = [(other, pos) for other in roster.values() if other.get('id') != actor.get('id')
                         for pos, _ in spans(other,prefix) if pos >= own_end]
                # Joint subjects are allowed; following an explicitly named
                # guide to the endpoint is checked separately above.
                if later:
                    first_later = min(pos for _, pos in later)
                    connector=prefix[own_end:first_later]
                    if not re.fullmatch(r'\s*(?:et|and)\s*',connector) and not (guides_to_end and re.search(r'\b(?:suit|suivent|suivez|accompagne|accompagnent|follows?|accompanies)\b',connector)):
                        positions = []
            guided_object=bool(guides_to_end and spans(actor,guides_to_end.group()))
            if not positions and not second_person and not guided_object:
                continue
            if _destination_supported_by_declaration(destination, destination, sentence[match.start():]):
                return True
    return False


def split_changes(text):
    match = re.search(r'<state_changes>(.*?)</state_changes>', text, re.S)
    if not match:
        return text, None
    try:
        rows = json.loads(match.group(1))
    except (ValueError, TypeError):
        raise ValueError('state_changes doit être une liste JSON.')
    if not isinstance(rows, list) or len(rows) > 8 or any(not isinstance(r, dict) for r in rows):
        raise ValueError('Liste de changements invalide.')
    return (text[:match.start()] + text[match.end():]).strip(), rows


def instruction(state, actor_id, action_text):
    roster = [{'id': a['id'], 'name': a.get('name'), 'location': a.get('currentLocation'),
               'inventory': a.get('inventory', [])} for a in actors(state).values()]
    from branch_demo.local_travel import local_travel_context
    travel = local_travel_context(state, actor_id, query=action_text)
    travel_frame = ('\nLOCAL TRAVEL AUTHORITY (GM only): ' + json.dumps(travel, ensure_ascii=False)) if travel else ''
    return ('\nSTATE MUTATION CONTRACT: if an object is acquired, transferred or dropped, or a character moves to a different place, '
            'append <state_changes>[...]</state_changes> in this same answer. Otherwise append <state_changes>[]</state_changes>, never a bare array in the public prose. '
            'Each row: {"op":"acquire|transfer|seize|drop|move","actorId":"id","mode":"gift|loan|return","sourceActorId":"holder id","evidence":"exact short phrase in your public prose",'
            '"item":"object label","targetActorId":"recipient id","location":"short destination name"}. '
            'Evidence is REQUIRED for EVERY row, including move. Quote an exact short sentence from your own public answer, never the player declaration or a fact outside that answer. '
            'A departure, route heading, future plan or statement that the character has not arrived is NOT an arrival confirmation. Do not invent an intermediate destination label to turn departure into arrival. If the destination has not been reached, return no move row and do not announce it as reached. The exact evidence quote must name the actor (or address the acting character as tu/vous/you), affirm arrival/reaching/entering, and name the settled destination in the same sentence; a named guide leading the character to that endpoint is also supported. '
            'A movement row has exactly this shape: {"op":"move","actorId":"acting id","location":"short destination","evidence":"exact arrival sentence already narrated"}. '
            'Exception for a meaningful journey pause: if a validated itinerary has an intermediate waypoint, you may include journeyDestination with the exact final name explicitly declared by the player. location must be the exact reached waypoint on that itinerary, not an invented place. Narrate the stop, never arrival at the final destination. Only one mutation row is allowed for such a pause. The remainder requires a new player action; no automatic continuation. Do not interrupt every trip artificially. '
            'For a transfer, actorId is the current holder and targetActorId is the new holder. Add mode="gift|loan|return" to every transfer row. Use the exact item label shown in that holder’s inventory. The evidence must quote the public sentence that confirms the handoff, name the NPC, and include a directionally correct confirmation: for a human-to-NPC transfer, quote the NPC accepting/receiving/taking/keeping the item (the human merely offering or handing it over is NOT acceptance); for NPC-to-human, quote the NPC giving/returning/handing it to the human. It may refer to an already identified item as “it” instead of repeating the full inventory label. '
            'A clear gift or loan can be accepted or refused by the recipient; do not apply an offer, question, showing, or mention unless the recipient accepts in the public answer. Use op transfer only for an accepted handoff. For an explicitly contested taking, use op seize only after a successful roll, name the NPC sourceActorId, preserve the established owner, and quote the confirmed taking. '
            'Keep ownership with the lender for a loan; a gift changes ownership. A return transfers the item to its established owner. A request to receive an item from an NPC can transfer only if that present NPC holds it and the NPC accepts. Include one transfer row for every actual accepted handoff narrated in this answer. If a loan is returned during the same answer, include BOTH the accepted loan row and a separate return row, with separate evidence quotes. If you cannot provide valid rows for every narrated handoff, narrate no handoff or return. Never create an item or transfer another human player’s possession. '
            'Only use fields relevant to the operation. Acquire/drop requires a grounded object the acting character can actually take or carries. '
            'A move may include a co-located AI companion or NPC explicitly named in the declaration, voluntarily accompanying or guiding the acting character to the SAME destination. Include the acting character move too. Never move another human without their own action. '
            'Narrate only confirmed outcomes. Possessions and moves must match this block; '
            'injury and recovery must match the authoritative resolution and resource receipt, not this block. '
            'Use inventory labels exactly. Keep destination names short. Do not turn an attempted action into success against its roll. '
            f'Acting ID: {actor_id}. Requested change: {requested_change(action_text) or "none required"}. Current state: '
            + json.dumps(roster, ensure_ascii=False) + travel_frame)


def validate_power(state, actor, text, action_id=''):
    value = asserted_text(text)
    magical = bool(re.search(r'\b(?:sort|sorts|magie|magique|telekinesie|incantation|spell|magic|telekinesis)\b', value))
    powers = actor.get('rulesSheet', {}).get('powers', [])
    attempts_magic = magical and bool(re.search(r'\b(?:utilise|lance|invoque|telekinesie|telekinesis|cast|channel)\b', value))
    if (attempts_magic or action_id == 'cast_power' or intent_kind(text) == 'cast_power') and actor.get('characterBuild'):
        if not state.get('characterCatalog', {}).get('magic') or not any(p.get('kind') == 'magic' for p in powers):
            raise ValueError('Votre personnage ne possède pas ce pouvoir magique. Décrivez une tentative utilisant ses compétences ou son matériel.')


_REFUSAL_TAKE_CLAUSE = re.compile(
    r'\b(?:ne (?:pouvez|peux|peut) pas (?:le |la |les )?(?:prendre|porter|emporter|ramasser)'
    r'|impossible (?:de |a )?prendre|n aboutit pas|reste[nt]? fix|ne change pas de detenteur'
    r'|you (?:cannot|can t|couldn t) (?:take|carry)|does not change (?:hands|holders?))\b'
)
_GRANT_TAKE_CLAUSE = re.compile(
    r'\b(?:'
    r'(?:vous|tu) (?:prenez|prends|emportez|emportes|recuperez|recuperes|ramassez|ramasses)'
    r'|rang[eé]e?s? contre (?:vous|toi)'
    r'|passent? sous votre garde'
    r'|you (?:take|took|pocket|now (?:hold|have|carry))'
    r'|now (?:in|inside) your (?:bag|pack|hand|hands|inventory)'
    r')\b'
)
# Complements that mention an already-held container/tool, not the acquired object.
_CONTAINER_OR_INSTRUMENT_COMPLEMENT = re.compile(
    r'\b(?:'
    r'dans (?:mon|ma|mes|ton|ta|tes|son|sa|ses|votre|vos|le|la|les|l|un|une)'
    r'|avec (?:mon|ma|mes|ton|ta|tes|son|sa|ses|votre|vos|le|la|les|l|un|une)'
    r'|in (?:my|your|his|her|their|the|a|an)'
    r'|with (?:my|your|his|her|their|the|a|an)'
    r') (?:[A-Za-zÀ-ÿ0-9\'-]+(?:\s+[A-Za-zÀ-ÿ0-9\'-]+){0,2})',
    re.I,
)


def _clauses(text: str) -> list[str]:
    return [
        part for part in re.split(r'[.!?;:\n]|\b(?:mais|but|puis|ensuite|then)\b', str(text or ''))
        if str(part or '').strip()
    ]


def _gm_prose_asserts_possession_grant(public_text: str) -> bool:
    """True when at least one clause claims the acting player obtained an object.

    A refusal clause about one object must not cancel a grant clause about another.
    Whole-answer refusals with no grant clause keep empty state_changes valid.
    """
    saw_grant = False
    for clause in _clauses(public_text):
        value = normalized(clause)
        if not value:
            continue
        if _REFUSAL_TAKE_CLAUSE.search(value):
            continue
        if _GRANT_TAKE_CLAUSE.search(value):
            saw_grant = True
    return saw_grant


def _declaration_without_held_complements(action_text: str) -> str:
    """Strip container/instrument complements so held bags/tools are not the take focus."""
    return _CONTAINER_OR_INSTRUMENT_COMPLEMENT.sub(' ', str(action_text or ''))


def _actor_already_holds_declared_item(state, actor_id, action_text) -> bool:
    """True only when inventory already holds the object being taken/stowed.

    Mentions of a held container or tool in the declaration do not count.
    """
    actor = actors(state).get(str(actor_id or '')) or {}
    inventory = actor.get('inventory') if isinstance(actor.get('inventory'), list) else []
    if not inventory:
        return False
    focus_text = _declaration_without_held_complements(action_text)
    if not normalized(asserted_text(focus_text)).strip():
        return False
    return any(_declared_item_matches(item, inventory, focus_text) for item in dict.fromkeys(inventory))


def apply_changes(state, rows, *, actor_id, action_text, public_text, outcome='freeform'):
    from branch_demo.canonical_consequences import apply_canonical_consequence
    from branch_demo.temporal_memory import append_canonical_event
    if rows is None and requested_change(action_text):
        raise ValueError('Le MJ doit confirmer les changements, ou une liste vide si la tentative échoue.')
    rows = rows or []
    if not rows:
        seizure = grounded_seizure_request(state, actor_id, action_text)
        if seizure and outcome in {'success', 'critical success', 'strong success'}:
            raise ValueError('Une réussite au jet exige la validation de la prise contestée déjà établie.')
        # Empty list means "no mutation". It must not accompany prose that claims
        # a successful take unless the actor already holds the declared item.
        if (
            requested_change(action_text) == 'possession'
            and _gm_prose_asserts_possession_grant(public_text)
            and not _actor_already_holds_declared_item(state, actor_id, action_text)
        ):
            raise ValueError(
                'La prose affirme une acquisition sans ligne state_changes correspondante.'
            )
        return []
    if rows and outcome in {'failure', 'mishap'}:
        raise ValueError('Un échec ne peut pas accorder le déplacement ou l’objet tenté.')
    trial = deepcopy(state); roster = actors(trial)
    if actor_id not in roster:
        raise ValueError('Acteur du changement introuvable.')
    origin = roster[actor_id].get('currentLocation')
    travel_minutes = 5
    local_travel_applied = False
    acting_moves = [r for r in rows if r.get('op') == 'move' and r.get('actorId') == actor_id]
    moved_ids = [r.get('actorId') for r in rows if r.get('op') == 'move']
    if len(moved_ids) != len(set(moved_ids)):
        raise ValueError('Un personnage ne peut avoir qu’une destination par déplacement.')
    waypoint_rows=[r for r in rows if 'journeyDestination' in r]
    if waypoint_rows and (len(rows)!=1 or len(waypoint_rows)!=1 or
                          waypoint_rows[0].get('op')!='move' or
                          waypoint_rows[0].get('actorId')!=actor_id):
        raise ValueError('Une étape de voyage concerne uniquement le personnage agissant et une arrivée par réponse.')

    for row in rows:
        aid = row.get('actorId'); op = row.get('op'); actor = roster.get(aid)
        evidence = normalized(row.get('evidence', '')).strip()
        compact_evidence = ' '.join(evidence.split())
        compact_public = ' '.join(normalized(public_text).split())
        if not actor or len(compact_evidence) < 8 or compact_evidence not in compact_public:
            raise ValueError('Changement sans acteur ou preuve narrative valide.')
        if aid != actor_id:
            accompanied_move = (
                op == 'move' and actor.get('type') in {'ai', 'npc'}
                and _name_is_unambiguous_in_declaration(actor, roster, action_text)
                and origin and actor.get('currentLocation') == origin and len(acting_moves) == 1
                and normalized(row.get('location', '')) == normalized(acting_moves[0].get('location', ''))
            )
            npc_handoff = (
                op == 'transfer' and actor.get('type') in {'ai', 'npc'}
                and str(row.get('targetActorId') or '') == actor_id
                and _name_is_unambiguous_in_raw_declaration(actor, roster, action_text)
            )
            if not (accompanied_move or npc_handoff):
                raise ValueError('Le changement appartient à un autre personnage.')
        if op == 'move':
            if requested_change(action_text) != 'move':
                raise ValueError('Déplacement non demandé.')
            destination = str(row.get('location') or '').strip()
            if not 2 <= len(destination) <= 120 or (not waypoint_rows and not _destination_supported_by_declaration(
                    destination, action_text, public_text)):
                raise ValueError('Destination absente ou imprécise.')
            if not _movement_arrival_confirmed(actor, roster, acting_actor_id=actor_id, destination=destination, evidence=row.get('evidence',''), public_text=public_text):
                raise ValueError('Arrivée du personnage à cette destination non confirmée par la narration.')
            from branch_demo.local_travel import validate_local_travel
            if waypoint_rows:
                from branch_demo.journey_waypoint import validate_waypoint
                route = validate_waypoint(trial,origin=str(origin or ''),waypoint=destination,
                    final=row.get('journeyDestination'),action_text=action_text,public_text=public_text)
                # Test each sentence, not the quoted intermediate arrival alone:
                # a provider must not also narrate arrival at the final destination.
                final_name=route['journey']['intendedDestinationName']
                for sentence in re.split(r'(?<=[.!?])\s+|[\n]+',str(public_text or '')):
                    if sentence.strip() and _movement_arrival_confirmed(actor,roster,
                        acting_actor_id=actor_id,destination=final_name,evidence=sentence,public_text=public_text):
                        raise ValueError('Le récit affirme aussi l’arrivée finale : étape contradictoire.')
            else:
                route = validate_local_travel(trial, str(origin or ''), destination)
            if route is None:
                _assert_playable_link_allows_move(trial, origin=str(origin or ''), destination=destination)
            if route is not None:
                destination = route['destinationName']
                if aid == actor_id:
                    travel_minutes = route['durationMinutes']
                    local_travel_applied = True
            actor['currentLocation'] = destination
            if route is not None:
                actor['currentLocationId'] = route['destinationId']
            elif 'currentLocationId' in actor:
                actor.pop('currentLocationId')
            facts = [{'key': f'actor.{aid}.location', 'value': destination, 'visibility':'actors', 'visibleActorIds':[aid]}]
            if aid == actor_id:
                trial['scene']['location'] = destination
                if route is not None:
                    trial['scene']['locationId'] = route['destinationId']
                elif 'locationId' in trial['scene']:
                    trial['scene'].pop('locationId')
                facts.append({'key':'scene.location', 'value':destination, 'visibility':'actors', 'visibleActorIds':[aid]})
            append_canonical_event(trial, kind='movement', summary=row['evidence'], actor_id=aid, visibility='actors', visible_actor_ids=[aid], facts=facts, details={'localRoute': route} if route is not None else {})
        elif op in {'acquire', 'transfer', 'seize', 'drop'}:
            item = str(row.get('item') or '').strip()
            if not 2 <= len(item) <= 120:
                raise ValueError('Objet absent ou imprécis.')
            if op != 'transfer' and normalized(item) not in normalized(public_text):
                raise ValueError('Objet absent ou imprécis.')
            source_inventory = actor.get('inventory', [])
            source_actor = roster.get(str(row.get('sourceActorId') or '')) if op == 'seize' else actor
            if op == 'seize':
                seizure = grounded_seizure_request(trial, actor_id, action_text)
                if (not seizure or not source_actor
                        or seizure.get('sourceActorId') != source_actor.get('id')
                        or seizure.get('item') != item
                        or source_actor.get('type') not in {'npc', 'ai'}
                        or source_actor.get('currentLocation') != actor.get('currentLocation')
                        or outcome not in {'success', 'critical success', 'strong success'}):
                    raise ValueError('La prise contestée ne correspond pas à une demande claire, à sa cible ou à une réussite.')
                source_inventory = source_actor.get('inventory', [])
            if op in {'transfer', 'drop'} and item not in source_inventory:
                raise ValueError('Le personnage ne possède pas cet objet.')
            if op == 'seize' and item not in source_inventory:
                raise ValueError('La cible ne détient plus cet objet.')
            mode = ''
            if op == 'transfer':
                intent = _possession_intent(action_text)
                target = roster.get(row.get('targetActorId'))
                if not intent:
                    raise ValueError('Aucun transfert n’a été demandé.')
                declared_direction, declared_mode = intent
                row_mode = str(row.get('mode') or '').strip().lower()
                if row_mode and row_mode not in {'gift', 'loan', 'return'}:
                    raise ValueError('Le type de transfert est invalide.')
                target_id = str(row.get('targetActorId') or '')
                if not target or target_id == aid or not actor.get('currentLocation') or target.get('currentLocation') != actor.get('currentLocation'):
                    raise ValueError('Le destinataire est absent ou hors de portée.')
                if not _declared_item_matches(item, source_inventory, action_text):
                    raise ValueError('L’objet demandé est absent ou ambigu dans l’inventaire.')
                if aid == actor_id:
                    direction = 'outgoing'
                    mode = row_mode or declared_mode
                    if declared_direction != 'outgoing' or mode != declared_mode:
                        raise ValueError('Le transfert ne correspond pas à la demande du joueur.')
                    if target.get('type') not in {'ai', 'npc'} or not _name_is_unambiguous_in_raw_declaration(target, roster, action_text):
                        raise ValueError('Le donneur ou le destinataire ne correspond pas à la demande.')
                elif target_id == actor_id:
                    direction = 'incoming'
                    acting_actor = roster[actor_id]
                    if (declared_direction == 'incoming' and row_mode in {'', declared_mode}):
                        mode = row_mode or declared_mode
                    elif (declared_direction == 'outgoing' and declared_mode == 'loan'
                          and _loan_return_is_planned(action_text) and row_mode in {'', 'return'}):
                        mode = 'return'
                    else:
                        raise ValueError('Ce retour n’est pas justifié par la demande de prêt.')
                    if (acting_actor.get('type') != 'human'
                            or actor.get('type') not in {'ai', 'npc'}
                            or not _name_is_unambiguous_in_raw_declaration(actor, roster, action_text)):
                        raise ValueError('La source du transfert n’est pas désignée sans ambiguïté.')
                else:
                    raise ValueError('Le donneur et le destinataire ne correspondent pas à la demande.')
                confirmation_actor = target if direction == 'outgoing' else actor
                if not _handoff_confirmed(evidence, confirmation_actor, roster, public_text, direction):
                    raise ValueError('La réponse du MJ ne confirme pas clairement la remise ou son destinataire.')
                if target.get('type') == 'human' and target_id != actor_id:
                    raise ValueError('Un autre joueur humain doit autoriser son propre transfert.')
            elif op == 'seize':
                target = actor
                if not _declared_item_matches(item, source_inventory, action_text):
                    raise ValueError('L’objet tenu par la cible est absent ou ambigu.')
            else:
                target = actor
                if requested_change(action_text) != 'possession':
                    raise ValueError('La prise ou le dépôt n’a pas été demandé.')
            records = list(trial.get('canonicalConsequenceLedger', {}).get('records', {}).values())
            item_records = [r for r in records if r.get('family') == 'possession'
                            and r.get('value', {}).get('itemLabel') == item and 'items' not in r.get('value', {})]
            holder_for_lookup = str(source_actor.get('id') or '') if op == 'seize' else aid
            held_records = [r for r in item_records if r.get('value', {}).get('holderActorId') == holder_for_lookup]
            if mode == 'return' and op == 'transfer':
                owner_records = [r for r in held_records if r.get('value', {}).get('ownerActorId') == target['id']]
                if len(owner_records) != 1:
                    raise ValueError('Plusieurs prêts identiques ou aucun prêt correspondant; le retour est ambigu.')
                previous = owner_records[0]
            else:
                accounted_instances = len(held_records) if held_records else 1
                if len(held_records) > 1 or (op in {'transfer', 'drop', 'seize'}
                                              and source_inventory.count(item) > accounted_instances):
                    raise ValueError('Plusieurs objets identiques sont détenus ici; leur instance doit être précisée.')
                previous = held_records[0] if held_records else {}
            base_cid = 'item-' + re.sub('[^a-z0-9]+', '-', normalized(item)).strip('-')
            if previous.get('consequenceId'):
                cid = previous['consequenceId']
            else:
                # The same printed label can describe separate physical copies
                # held by different actors. Keep their canonical identities apart.
                holder_suffix = re.sub('[^a-z0-9]+', '-', normalized(aid)).strip('-') or 'actor'
                version = 1 + sum(1 for r in item_records if str(r.get('consequenceId') or '').startswith(f'{base_cid}-from-'))
                cid = f'{base_cid}-from-{holder_suffix}-{version}'
            audience = [a['id'] for a in roster.values() if actor.get('currentLocation') and a.get('currentLocation') == actor.get('currentLocation')]
            owner_id = str((previous.get('value') or {}).get('ownerActorId') or (source_actor.get('id') if op == 'seize' else aid))
            if op == 'seize':
                next_owner = owner_id
                next_holder = actor['id']
            elif op == 'transfer':
                if mode == 'return':
                    if owner_id == aid or target['id'] != owner_id:
                        raise ValueError('Aucun prêt à ce personnage ne justifie ce retour.')
                elif mode == 'loan' and owner_id != aid:
                    raise ValueError('Un objet emprunté ne peut pas être prêté une seconde fois.')
                elif mode == 'gift' and owner_id != aid:
                    raise ValueError('Le personnage ne possède pas cet objet en propre.')
                next_owner = owner_id if mode in {'loan', 'return'} else target['id']
                next_holder = target['id']
            else:
                next_owner = target['id'] if op == 'acquire' else ''
                next_holder = target['id'] if op == 'acquire' else ''
            apply_canonical_consequence(trial, family='possession', consequence_id=cid, actor_id=aid, visibility='actors', visible_actor_ids=audience,
                data={'itemLabel':item, 'holderActorId': next_holder,
                      'ownerActorId':next_owner, 'previousHolderActorId':holder_for_lookup if op == 'seize' else aid if op != 'acquire' else '',
                      'status':'held' if op != 'drop' else 'dropped', 'quantity':1}, summary=row['evidence'])
            from branch_demo.canonical_consequences import sync_actor_inventory_snapshot
            affected = {actor['id']: actor}
            if op == 'transfer':
                affected[target['id']] = target
            elif op == 'seize':
                affected[source_actor['id']] = source_actor
            for changed_actor in affected.values():
                sync_actor_inventory_snapshot(trial, changed_actor, source='state_change_possession_projection')
        else:
            raise ValueError('Type de changement non autorisé.')
    if any(r.get('op') == 'move' and r.get('actorId') == actor_id for r in rows):
        from branch_demo.world_continuity import advance_world_time
        advance_world_time(trial, minutes=travel_minutes, reason='déplacement entre lieux', source='player_action')
    # An empty list explicitly confirms a refusal or an impossible action. The
    # contract must never force the model to invent success to satisfy a schema.
    # Preserve references held by the ongoing turn resolver.
    for aid, updated in roster.items():
        original = actors(state)[aid]; original.clear(); original.update(updated)
    state['scene'].clear(); state['scene'].update(trial['scene'])
    for key in ('canonicalTimeline','canonicalFacts','actorBeliefRuntime','canonicalConsequenceLedger','worldContinuityRuntime'):
        if key in trial: state[key] = trial[key]
    if local_travel_applied:
        # Preserve economic/population effects of the same accepted clock tick.
        for key in ('campaignContinuity', 'populationContinuity'):
            if key in trial:
                state[key] = trial[key]
    return rows


def project_possession(state, row, previous):
    """Project individual possessions; aggregate inventory snapshots are receipts."""
    if 'items' in row:
        return
    roster = actors(state); item = row.get('itemLabel')
    old = previous.get('holderActorId') or row.get('previousHolderActorId')
    holder = row.get('holderActorId') if row.get('status') == 'held' else ''
    if holder and holder not in roster:
        raise ValueError('Détenteur inconnu.')
    if old == holder:
        return
    if old and old in roster:
        actor = roster[old]
        inventory = actor.setdefault('inventory', [])
        if item in inventory:
            inventory.remove(item)
        equipment = actor.get('equipment')
        if isinstance(equipment, dict):
            for slot in ('equipped', 'bag'):
                entries = equipment.setdefault(slot, [])
                if item in entries:
                    entries.remove(item)
    if holder:
        actor = roster[holder]
        inventory = actor.setdefault('inventory', [])
        inventory.append(item)
        equipment = actor.get('equipment')
        if not isinstance(equipment, dict):
            equipment = {'equipped': [], 'bag': [], 'capacity': max(6, len(inventory))}
            actor['equipment'] = equipment
        if item not in equipment.get('equipped', []):
            equipment.setdefault('bag', []).append(item)


def xp_for_resolution(state, actor, resolution, target_id):
    """Reward one resolved challenge per scene/action/target, never command count."""
    if not resolution.roll or resolution.outcome in {'failure','mishap'} or resolution.action_kind in {'freeform','move','recover'}:
        return 0
    key = '|'.join(str(x) for x in (state.get('scene',{}).get('id'), state.get('worldMemory',{}).get('currentSceneNo',1), resolution.action_kind, target_id))
    seen = actor.setdefault('progressionChallenges', [])
    if key in seen: return 0
    seen.append(key); del seen[:-200]
    return 1
