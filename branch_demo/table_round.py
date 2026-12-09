"""Table pacing and private knowledge. No extra LLM or independent persistence layer.

Knowledge permissions are evaluated before answering. A question cannot create a
fact, increase a skill, roll again or consume a character's action budget.
"""
from copy import deepcopy
import hashlib
import json
import re
import time
import unicodedata
from threading import RLock

_activity = {}
_activity_lock = RLock()


def api():
    from branch_demo import engine
    return engine


def french(state):
    return str(state.get('config', {}).get('language', 'fr')).startswith('fr')


def words(text):
    from branch_demo.knowledge_retrieval import words as tokens
    return tokens(text)


def skill_score(actor, skill):
    row = next((r for r in actor.get('rulesSheet', {}).get('skills', []) if r.get('id') == skill), None)
    if not row:
        return 0
    return max(0, min(100, round(100 * float(row.get('value', 0)) / max(1, float(row.get('cap', 100))))))


def knowledge_entries(state, actor_id):
    """Only explicit public material, own biography and authored eligibility rules.

    Never feed raw scenario/preparation, another actor's biography, or hidden
    canonical facts to a query classifier. Unknown knowledge stays unknown.
    """
    actor = api()._get_actor_by_id(state, actor_id)
    if not actor:
        return []
    fr = french(state)
    entries = []
    def add(key, title, text, source, tags=()):
        if isinstance(text, str) and text.strip():
            entries.append({'id': key, 'title': title, 'text': text.strip(), 'source': source, 'tags': list(tags)})
    catalog = state.get('characterCatalog') or {}
    from branch_demo.language_policy import localized_seed
    world_brief=localized_seed(catalog.get('worldBrief'), 'fr' if fr else 'en', ('Votre cadre de vie : ' if fr else 'Your home world: ') + str(catalog.get('worldTitle') or ''))
    add('world', catalog.get('worldTitle') or ('Le monde' if fr else 'World'), world_brief, 'world_public', ('monde','world','contexte','context'))
    add('biography', 'Mon histoire' if fr else 'My history', actor.get('biography'), 'own_biography', ('biographie','histoire','passe','biography','past'))
    add('mission', 'Ce qui m’amène ici' if fr else 'Why I am here', actor.get('scenarioBond', {}).get('publicBrief'), 'character_brief', ('mission','objectif','objective'))
    skills=actor.get('rulesSheet', {}).get('skills', [])
    add('profession', ('Mon métier : ' if fr else 'My role: ') + str(actor.get('archetype') or actor.get('role') or ''), '; '.join(str(r.get('name') or r.get('id')) + ': ' + str(r.get('value', 0)) + '/' + str(r.get('cap', 0)) for r in skills), 'character_sheet', ('metier','competences','profession','skills'))
    add('objective', 'Mon objectif personnel' if fr else 'My personal objective', actor.get('privateObjective'), 'own_objective', ('objectif','objective'))
    # Authored/generated entries must name their scope explicitly. No permissive
    # default: forgotten visibility is not permission to reveal a scenario secret.
    for row in state.get('knowledgeCatalog', []):
        if not isinstance(row, dict) or row.get('visibility') not in ('shared', 'actors', 'skill'):
            continue
        if row.get('visibility') == 'actors' and actor_id not in row.get('actorIds', []):
            continue
        requirement = row.get('requires') or {}
        if row.get('visibility') == 'skill' and not requirement.get('skillId'):
            continue
        if requirement.get('skillId') and (not any(s.get('id')==requirement['skillId'] for s in skills)
                or skill_score(actor, requirement['skillId']) < float(requirement.get('minimum', 100))):
            continue
        if requirement.get('roleIds') and actor.get('characterBuild', {}).get('roleId') not in requirement['roleIds']:
            continue
        add('lore:' + str(row.get('id')), str(row.get('title') or 'Lore'), row.get('text'), 'scenario_knowledge', row.get('tags', []))
    # Already observed canonical facts are filtered by the existing belief engine.
    from branch_demo.temporal_memory import actor_temporal_projection
    known_actors=(state.get('actorBeliefRuntime') or {}).get('actors') or {}
    known_count=len((known_actors.get(actor_id) or {}).get('facts') or {})
    projection = actor_temporal_projection(state, actor_id, max_facts=max(12,known_count))
    for row in projection.get('facts', []):
        if not isinstance(row,dict):
            continue
        value=row.get('value')
        if isinstance(value,str):
            from branch_demo.language_policy import public_label, text_matches_language
            if text_matches_language(value, 'fr' if fr else 'en'):
                add('fact:' + str(row.get('key')), public_label(row.get('label') or 'Observation', 'fr' if fr else 'en'), value, 'observed_fact')
        elif row.get('category')=='clue' and isinstance(value,dict):
            label=str(value.get('label') or '').strip()
            content=str(value.get('text') or value.get('finding') or label).strip()
            if not label or not content:
                continue
            kind='testimony' if row.get('sourceActorId') else str(value.get('informationKind') or 'unspecified')
            source={'observation':'observed_fact','testimony':'reported_statement','hypothesis':'hypothesis','document':'document'}.get(kind,'known_information')
            entry={'id':'fact:'+str(row['key']),'title':label,'text':content,'source':source,
                   'informationKind':kind,'tags':['indice','clue'],'factSnapshot':deepcopy(row)}
            attributed=str(row.get('sourceActorId') or value.get('attributedToActorId') or '')
            if attributed:
                entry['attributedToActorId']=attributed
                if row.get('sourceActorId'):
                    speaker=api()._get_actor_by_id(state,attributed) or {}
                    entry['sourceLabel']=str(speaker.get('name') or '')
            entries.append(entry)
    from branch_demo.knowledge_retrieval import narration_entries
    entries.extend(narration_entries(api()._visible_history(state.get('history', []), actor_id=actor_id), french=fr))
    known_keys={r.get('key') for r in projection.get('facts',[])}
    for row in state.get('knowledgeLedger', {}).get(actor_id, {}).get('sharedEntries', []):
        if (row.get('factSnapshot') or {}).get('key') in known_keys:
            continue # The actor's versioned fact is authoritative; speech remains in history.
        add(row['id'], row['title'], row['text'], 'shared_by_character')
    return entries


def knowledge_view(state, actor_id):
    return {'entries': knowledge_entries(state, actor_id),
            'answers': deepcopy(state.get('knowledgeLedger', {}).get(actor_id, {}).get('answers', [])[-30:]),
            'policy': 'authorized_evidence_only'}


def question(session_id, actor_id, text, topic_id=''):
    bundle = api().get_game_session(session_id)
    state = bundle['state']
    actor = api()._get_actor_by_id(state, actor_id)
    if not actor or actor.get('type') != 'human':
        raise ValueError('Personnage joueur requis.')
    text = str(text).strip()[:2000]
    if not text:
        raise ValueError('Écrivez votre question.')
    entries = knowledge_entries(state, actor_id)
    from branch_demo.knowledge_retrieval import select, topic, concise_evidence, words as query_words
    selected = select(entries, text, topic_id)
    asks_unknown = 'uncertainty' in query_words(text)
    if not topic_id and not topic(text):
        primary = concise_evidence(selected, text, limit=1, exclude_uncertainty=asks_unknown)
        selected = primary
        if asks_unknown:
            # The broad top-three retrieval can miss a short explicit
            # uncertainty sentence; search all authorized evidence for that
            # second clause without changing the primary answer's ranking.
            uncertain = concise_evidence(entries, text, limit=1, uncertainty_only=True)
            if uncertain and (not primary or uncertain[0]['text'] != primary[0]['text']):
                selected += uncertain
    evidence = [{k:r[k] for k in ('id','title','text','source','informationKind','attributedToActorId','sourceLabel','factSnapshot') if k in r} for r in selected]
    answer = '\n\n'.join(r['title'] + ' — ' + r['text'] for r in evidence)
    if asks_unknown:
        mentioned = []
        for group in state.get('actors', {}).values():
            for other in group if isinstance(group, list) else []:
                name = str(other.get('name') or '').strip()
                parts = name.split()
                if name and (name.casefold() in text.casefold() or (len(parts) > 1 and re.search(r'(?<!\w)' + re.escape(parts[0]) + r'(?!\w)', text, re.I))):
                    mentioned.append(name)
        if mentioned:
            target = max(mentioned, key=len)
            answer += ('\n\nLe savoir accessible ne précise pas ce que ' + target + ' ignore personnellement.' if french(state)
                       else '\n\nThe available knowledge does not establish what ' + target + ' personally does not know.')
    if answer and topic(text) and not topic_id:
        answer = (('Votre fiche établit les éléments suivants. Un lien personnel absent de ces éléments reste à préciser.\n\n' if french(state) else 'Your sheet establishes the following. Any personal relationship absent from this evidence is not established.\n\n') + answer)
    if not answer:
        answer = ('Votre fiche et vos connaissances acquises ne permettent pas de répondre. Une observation, une enquête ou un interlocuteur pourra apporter un nouvel indice ; reformuler cette question ne révèle rien de plus.' if french(state) else 'Your character sheet and acquired knowledge do not establish an answer. Observation, investigation or another character may provide evidence; rephrasing cannot reveal more.')
    fingerprint = hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()[:20]
    ledger = state.setdefault('knowledgeLedger', {}).setdefault(actor_id, {'answers': [], 'sharedEntries': []})
    row = {'id': fingerprint, 'question': text, 'answer': answer, 'evidence': evidence, 'private': True}
    # Stable answers: repeated paraphrases reuse evidence and never trigger a roll.
    ledger['answers'] = [r for r in ledger['answers'] if r['id'] != fingerprint][-29:] + [row]
    api()._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    return {'sessionId': session_id, 'knowledge': knowledge_view(state, actor_id), 'answer': row}


def share_knowledge(session_id, actor_id, answer_id):
    bundle = api().get_game_session(session_id)
    state = bundle['state']
    actor = api()._get_actor_by_id(state, actor_id)
    ledger = state.get('knowledgeLedger', {}).get(actor_id, {})
    answer = next((r for r in ledger.get('answers', []) if r['id'] == answer_id), None)
    if not actor or not answer or not answer['evidence']:
        raise ValueError('Aucune connaissance à partager.')
    # Knowledge sharing is explicit public speech; it does not imply an action.
    audience=hearers(state, actor_id)
    all_ids=[a['id'] for group in state.get('actors',{}).values() for a in group]
    visibility='shared' if set(audience)==set(all_ids) else 'actors'
    api()._append_history(state, api()._history_event('player', actor['name'], answer['answer'], visibility=visibility, actor_ids=audience, details={'actorId': actor_id, 'messageClass': 'knowledge_share'}))
    from branch_demo.temporal_memory import append_canonical_event, share_known_fact_snapshots
    event=append_canonical_event(state,kind='knowledge_shared',summary=answer['answer'],visibility=visibility,visible_actor_ids=audience,actor_id=actor_id)
    share_known_fact_snapshots(state,source_actor_id=actor_id,recipient_ids=audience,
                              snapshots=[r['factSnapshot'] for r in answer['evidence'] if isinstance(r.get('factSnapshot'),dict)],event=event)
    for group in state.get('actors', {}).values():
        for recipient in group:
            if recipient['id'] not in audience:continue
            target = state.setdefault('knowledgeLedger', {}).setdefault(recipient['id'], {'answers': [], 'sharedEntries': []})
            existing = {r['id'] for r in target['sharedEntries']}
            for entry in answer['evidence']:
                if entry['id'] not in existing:
                    shared=deepcopy(entry);shared['id']=actor_id+':'+entry['id'];shared['title']=actor['name']+' · '+entry['title']
                    if not any(r['id']==shared['id'] for r in target['sharedEntries']):target['sharedEntries'].append(shared)
    api()._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    return {'sessionId': session_id, 'shared': True}


def activity(session_id, actor_id, typing=True, now=None):
    now = time.time() if now is None else now
    with _activity_lock:
        # A lease expires after disconnect; no indefinite blocking by a dead tab.
        for key, row in list(_activity.items()):
            if now - row['at'] > 60:
                _activity.pop(key, None)
        _activity[(session_id, actor_id)] = {'at': now, 'until': now + (22 if typing else 16)}
    return {'ok': True}


def blocked_by_human(session_id, now=None):
    now = time.time() if now is None else now
    with _activity_lock:
        return any(sid == session_id and row['until'] > now for (sid, _), row in _activity.items())


def focus_actor(state, actor_id):
    """Free scenes let any character act; strict scenes retain their turn order."""
    e = api()
    scene = state.get('scene') or {}
    turn = e._runtime_turn_state(state)
    if e._scene_flow_mode(scene) != 'free' or e._pending_roll_requests_for_turn_loop(state) or e._reaction_window_from_turn_state(turn).get('open'):
        return False
    order = turn.get('turnOrder', [])
    if actor_id not in order:
        return False
    index = order.index(actor_id)
    turn.update(turnCursor=index, activeActorId=actor_id, activeActorName=(e._get_actor_by_id(state, actor_id) or {}).get('name',''), phase='awaiting_action')
    row = turn.get('actors', {}).get(actor_id, {})
    row['currentBudgets'] = deepcopy(row.get('baseBudgets', row.get('currentBudgets', {})))
    state['runtimeTurnState'] = turn
    scene.update(turnCursor=index, activeActorId=actor_id, activeActorName=turn['activeActorName'], runtimePhase='awaiting_action')
    state['scene'] = scene
    e._sync_scene_runtime_from_turn_state(state)
    return True


def yield_turn(session_id, actor_id):
    bundle = api().get_game_session(session_id)
    state = bundle['state']
    from branch_demo.social_opposition import cancel_for_actor
    if cancel_for_actor(state, actor_id):
        api()._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
        activity(session_id, actor_id, typing=False)
        return {'sessionId':session_id, 'yielded':True, 'oppositionCancelled':True}
    runtime = state.get('clarificationRuntime', {})
    pending = runtime.get('pending') or {}
    cancelled = pending.get('sourceActorId') == actor_id
    if cancelled:
        runtime.update(pending=None, status='cancelled')
    requests = state.get('rollArbitration', {}).get('pendingRequests', [])
    own = [r for r in requests if r.get('actorId') == actor_id]
    if own:
        requests[:] = [r for r in requests if r.get('actorId') != actor_id]
        cancelled = True
    if cancelled:
        state['lastResolution'] = {'phase':'cancelled', 'status':'cancelled', 'actorId':actor_id}
        api()._append_history(state, api()._history_event('system', 'MJ', 'Déclaration retirée : aucun jet ni conséquence.', details={'actorId':actor_id}))
        api()._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    reaction = api()._reaction_window_from_turn_state(api()._runtime_turn_state(state))
    if reaction.get('open') and actor_id in reaction.get('eligibleActorIds', []):
        api().submit_reaction(session_id, {'actorId':actor_id, 'skip':True})
        state = api().get_game_session(session_id)['state']
    elif api()._scene_flow_mode(state.get('scene')) != 'free':
        api().skip_current_turn(session_id, actor_id=actor_id)
        state = api().get_game_session(session_id)['state']
    state.setdefault('tablePacing', {})['yieldSerial'] = int(state.get('tablePacing', {}).get('yieldSerial', 0)) + 1
    api()._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    activity(session_id, actor_id, typing=False)
    return {'sessionId': session_id, 'yielded': True}


def mark_reading_pause(state, *, history_start=None, now=None):
    """Time the new visible AI/MJ prose, not private diagnostics or human speech."""
    history = state.get('history') or []
    rows = history[history_start:] if history_start is not None else history[-2:]
    humans = {a.get('id') for a in (state.get('actors') or {}).get('humans', [])}
    word_count = sum(len(str(row.get('text') or '').split()) for row in rows
                     if isinstance(row, dict) and row.get('type') in {'gm', 'ai', 'npc'}
                     and (row.get('visibility', 'shared') == 'shared'
                          or (row.get('visibility') == 'actors' and humans.intersection(row.get('actorIds') or [])))
                     and (row.get('details') or {}).get('messageClass') != 'service_notice')
    finished = time.time() if now is None else now
    pacing = state.setdefault('tablePacing', {})
    if word_count:
        duration = max(int(pacing.get('readingSeconds', 45)), min(120, word_count * .4))
        pacing['readUntil'] = max(float(pacing.get('readUntil') or 0), finished + duration)
    return finished


def auto_step(session_id):
    e = api()
    bundle = e.get_game_session(session_id)
    state = bundle['state']
    pacing = state.setdefault('tablePacing', {})
    now = time.time()
    if not pacing.get('startedAt'):
        pacing['startedAt'] = now
        e._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    if (pacing.get('autoEnabled') is False or state.get('lobby', {}).get('phase') != 'in_play' or state.get('scene', {}).get('status') != 'active'
            or blocked_by_human(session_id, now) or now - pacing['startedAt'] < 20
            or now < pacing.get('readUntil', pacing.get('lastAiAt', 0) + 45)
            or e._pending_roll_requests_for_turn_loop(state) or state.get('clarificationRuntime', {}).get('pending')):
        return {'sessionId': session_id, 'advanced': False}
    if awaiting_human_reply(state):
        return {'sessionId': session_id, 'advanced': False, 'reason': 'human_reply'}
    beat = pacing_beat(state)
    if pacing.get('consumedBeat') == beat:
        return {'sessionId': session_id, 'advanced': False}
    turn = e._runtime_turn_state(state)
    if e._scene_flow_mode(state.get('scene')) == 'free' and not e._reaction_window_from_turn_state(turn).get('open'):
        candidates = _initiative_candidates(state, turn)
        if not candidates:
            return {'sessionId': session_id, 'advanced': False}
        chosen = candidates[0]
        if not focus_actor(state, chosen['id']):
            return {'sessionId': session_id, 'advanced': False}
        pacing['aiCursor'] = int(pacing.get('aiCursor', 0)) + 1
        pacing['lastInitiativeActorId'] = chosen['id']
        pacing['lastInitiativeReason'] = 'eligible_local_character'
    actor = e._get_actor_by_id(state, state.get('runtimeTurnState', {}).get('activeActorId', '')) or {}
    if actor.get('type') not in ('ai', 'npc'):
        return {'sessionId': session_id, 'advanced': False}
    pacing.update(consumedBeat=beat, lastAiAt=now)
    e._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    history_start = len(state.get('history') or [])
    e.advance_ai_table(session_id, steps=1)
    latest = e.get_game_session(session_id)['state']
    # Start the reading interval AFTER generation finishes, including slow providers.
    finished = mark_reading_pause(latest, history_start=history_start)
    latest['tablePacing']['lastAiAt'] = finished
    e._sessions_api().update_session_workspace_state(session_id, json.dumps(latest))
    return {'sessionId': session_id, 'advanced': True}


def normalize_knowledge_catalog(rows, *, allowed_skills=None):
    result=[]
    from branch_demo.character_rules import SKILLS
    allowed=set(SKILLS) | set(allowed_skills or ())
    def strings(value):return [str(v) for v in value] if isinstance(value,list) else []
    for row in (rows if isinstance(rows,list) else [])[:60]:
        if not isinstance(row,dict) or row.get('visibility') not in ('shared','skill','actors'):
            continue
        requirement=row.get('requires') if isinstance(row.get('requires'),dict) else {}
        skill=str(requirement.get('skillId') or '')
        if skill and skill not in allowed:
            continue
        try: minimum=max(0,min(100,float(requirement.get('minimum',100))))
        except (ValueError,TypeError):continue
        if row['visibility']=='skill' and not skill:continue
        text=str(row.get('text') or '').strip()[:2000]
        if not text:continue
        result.append({'id':str(row.get('id') or len(result))[:80],'title':str(row.get('title') or 'Connaissance')[:120],
            'text':text,'visibility':row['visibility'],'actorIds':strings(row.get('actorIds'))[:20],
            'requires':{'skillId':skill,'minimum':minimum,'roleIds':strings(requirement.get('roleIds'))},
            'tags':[v[:60] for v in strings(row.get('tags'))][:20]})
    return result


def personal_question(text):
    plain=' '.join(unicodedata.normalize('NFKD',str(text)).encode('ascii','ignore').decode().lower().replace('-', ' ').split())
    return bool(re.match(r"^(est ce que je (sais|connais|reconnais|me souviens)|ai je deja|qu.est ce que je sais|que sais je|do i (know|remember|recognize)|have i (seen|heard)|what do i know)",plain))


def _actor_locus(state, actor):
    """Use canonical IDs when available, resolving legacy display names."""
    scene = state.get('scene') or {}
    actor = actor or {}
    from branch_demo.world_continuity import location_id
    actor_id = str(actor.get('currentLocationId') or '')
    actor_name = str(actor.get('currentLocation') or '')
    raw = actor_id or actor_name or str(scene.get('locationId') or scene.get('location') or '')
    label = actor_name if actor_id or actor_name else str(scene.get('location') or '')
    world = (state.get('worldPrep') or {}).get('acceptedWorld') or {}
    places = [p for p in world.get('places') or [] if isinstance(p, dict) and p.get('id')]
    # An actual accepted ID outranks a stale display label. Legacy world
    # continuity IDs are name slugs, not the IDs of the travel graph.
    if raw and any(raw == str(p['id']) for p in places):
        return raw
    candidates = [p for p in places if raw and raw.casefold() == str(p.get('name') or '').casefold()]
    if not candidates and label and raw == location_id(label):
        candidates = [p for p in places if label.casefold() == str(p.get('name') or '').casefold()]
    if len(candidates) == 1:
        return str(candidates[0]['id'])
    if len(candidates) > 1:
        return ''
    if raw == str(scene.get('location') or '') and scene.get('locationId'):
        return str(scene['locationId'])
    return raw


def _initiative_candidates(state, turn):
    """Eligible local actors; prefer an addressed character, then rotate fairly."""
    location = _actor_locus(state, {})
    allowed = set(turn.get('turnOrder') or [])
    candidates = [a for bucket in ('aiPlayers', 'npcs')
                  for a in (state.get('actors') or {}).get(bucket, [])
                  if a.get('id') in allowed and a.get('type') in ('ai', 'npc')
                  and _actor_locus(state, a) == location
                  and (a.get('worldContinuity') or {}).get('lifeStatus') != 'dead'
                  and 'dead' not in {str(v).casefold() for v in a.get('conditions') or []}]
    if not candidates:
        return []
    pacing = state.get('tablePacing') or {}
    index = int(pacing.get('aiCursor', 0)) % len(candidates)
    ordered = candidates[index:] + candidates[:index]
    messages = _human_fiction_messages(state)
    last = messages[-1] if messages else {}
    details = last.get('details') or {}
    target = details.get('addressedToActorId') or details.get('targetActorId')
    # No extra speech merely because a character was named: the existing
    # consumed-beat and typing gates still apply in auto_step.
    if target:
        ordered.sort(key=lambda actor: actor['id'] != target)
    return ordered


def hearers(state, actor_id):
    speaker = api()._get_actor_by_id(state, actor_id) or {}
    if not speaker:
        return []
    location = _actor_locus(state, speaker)
    return [a['id'] for group in (state.get('actors') or {}).values()
            if isinstance(group, list) for a in group
            if isinstance(a, dict) and a.get('id') and location and _actor_locus(state, a) == location
            and a.get('lifeStatus') not in {'dead', 'absent'}
            and (a.get('worldContinuity') or {}).get('lifeStatus') != 'dead'
            and 'dead' not in {str(v).casefold() for v in a.get('conditions') or []}]


def _human_fiction_messages(state):
    humans = {a['id'] for a in (state.get('actors') or {}).get('humans', [])}
    return [r for r in state.get('history', []) if isinstance(r, dict)
            and r.get('type') == 'player'
            and (r.get('details') or {}).get('actorId') in humans
            and (r.get('details') or {}).get('messageClass') not in {'table_talk', 'service_notice'}
            and r.get('visibility', 'shared') in {'shared', 'actors'}
            and str((r.get('details') or {}).get('privacyMode') or 'public') in {'public', 'shared', 'table'}]


def awaiting_human_reply(state):
    """An addressed human has the floor in free play until speech or explicit yield."""
    if api()._scene_flow_mode(state.get('scene')) != 'free':
        return False
    messages = _human_fiction_messages(state)
    if not messages:
        return False
    details = messages[-1].get('details') or {}
    target = details.get('addressedToActorId') or details.get('targetActorId')
    speaker = details.get('actorId')
    humans = {a.get('id') for a in (state.get('actors') or {}).get('humans', [])}
    if not target or target == speaker or target not in humans or 'floorYieldSerial' not in details:
        return False
    if details.get('floorSceneNo') != (state.get('worldMemory') or {}).get('currentSceneNo', 1):
        return False
    if int(details['floorYieldSerial']) != int((state.get('tablePacing') or {}).get('yieldSerial', 0)):
        return False
    # A distant addressee cannot hold a local conversation hostage.
    return target in hearers(state, speaker)


def pacing_beat(state):
    messages = _human_fiction_messages(state)
    scene = state.get('scene') or {}
    scene_key = [(state.get('worldMemory') or {}).get('currentSceneNo', 1),
                 scene.get('id'), scene.get('locationId') or scene.get('location')]
    return hashlib.sha256(json.dumps([scene_key, len(messages), messages[-1:] or ['opening'],
        (state.get('tablePacing') or {}).get('yieldSerial', 0),
        scene.get('activeActorId') if api()._scene_flow_mode(scene) != 'free' else 'free'],
        sort_keys=True).encode()).hexdigest()


def auto_may_run(session_id):
    # Read-only preflight avoids a new command/revision every five idle seconds.
    # auto_step repeats all checks inside the authoritative command boundary.
    state=api()._load_session_state(session_id)
    pacing=state.get('tablePacing',{})
    if state.get('lobby',{}).get('phase')!='in_play' or state.get('scene',{}).get('status')!='active':return False
    if pacing.get('autoEnabled') is False or blocked_by_human(session_id):return False
    now=time.time()
    if pacing.get('startedAt') and now-pacing['startedAt']<20:return False
    if now < pacing.get('readUntil', pacing.get('lastAiAt',0)+45):return False
    if awaiting_human_reply(state):return False
    if pacing.get('consumedBeat')==pacing_beat(state):return False
    if state.get('clarificationRuntime',{}).get('pending'):return False
    if any(r.get('status','pending')=='pending' for r in state.get('rollArbitration',{}).get('pendingRequests',[])):return False
    if api()._scene_flow_mode(state.get('scene'))!='free':
        actor=api()._get_actor_by_id(state,state.get('scene',{}).get('activeActorId','')) or {}
        if actor.get('type') not in ('ai','npc'):return False
    else:
        turn = api()._runtime_turn_state(state)
        if not api()._reaction_window_from_turn_state(turn).get('open') and not _initiative_candidates(state, turn):
            return False
    return True


def automation(session_id, actor_id, enabled):
    state=api().get_game_session(session_id)['state']
    state.setdefault('tablePacing',{}).update(autoEnabled=bool(enabled),pausedByActorId='' if enabled else actor_id)
    api()._sessions_api().update_session_workspace_state(session_id,json.dumps(state))
    return {'sessionId':session_id,'autoEnabled':bool(enabled)}


def pacing_view(state, session_id):
    pacing = state.get('tablePacing', {})
    now = time.time()
    until = max(float(pacing.get('readUntil', 0)), float(pacing.get('startedAt', 0)) + 20)
    reason = 'ready'
    if not pacing.get('autoEnabled', True): reason = 'paused'
    elif state.get('lobby', {}).get('phase') != 'in_play': reason = 'preparation'
    elif state.get('scene', {}).get('status') != 'active': reason = 'scene_finished'
    elif state.get('rollArbitration', {}).get('pendingRequests'): reason = 'roll'
    elif state.get('clarificationRuntime', {}).get('pending'): reason = 'clarification'
    elif blocked_by_human(session_id): reason = 'typing'
    elif until > now: reason = 'reading'
    elif awaiting_human_reply(state): reason = 'human_reply'
    elif pacing.get('consumedBeat') == pacing_beat(state): reason = 'human_floor'
    elif api()._scene_flow_mode(state.get('scene')) != 'free':
        active = api()._get_actor_by_id(state, state.get('scene', {}).get('activeActorId', '')) or {}
        if active.get('type') not in ('ai','npc'): reason = 'human_turn'
    return {'autoEnabled':pacing.get('autoEnabled', True), 'readingSeconds':pacing.get('readingSeconds', 45),
            'waitSeconds':max(0, int(until-now)+1) if reason == 'reading' else 0, 'reason':reason}


def configure_pacing(session_id, reading_seconds):
    if reading_seconds not in (15,45,75,120):
        raise ValueError('Choisissez un rythme de 15, 45, 75 ou 120 secondes.')
    state = api().get_game_session(session_id)['state']
    state.setdefault('tablePacing', {})['readingSeconds'] = reading_seconds
    # A shorter preference never silently cuts the current reading interval.
    api()._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    return {'sessionId':session_id, 'readingSeconds':reading_seconds}
