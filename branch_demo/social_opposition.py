"""Durable continuation for a social check whose defender is a human.

The existing rule engine compares the rolls and applies the single consequence.
This module only holds that operation between the two explicit dice commands.
"""
from copy import deepcopy
import uuid


def engine():
    from branch_demo import engine as e
    return e


def pending(state):
    return state.setdefault('rollArbitration', {}).setdefault('socialOppositions', [])


def defer(state, *, frame, continuation):
    e = engine()
    defender_id = str(frame.get('defenseProfile', {}).get('actorId') or '')
    defender = e._get_actor_by_id(state, defender_id) or {}
    if defender.get('type') != 'human':
        return False
    if pending(state):
        raise ValueError('Une opposition attend déjà une réponse. Terminez-la ou suspendez-la avant une autre action.')
    source_id = continuation['actor_id']
    if source_id == defender_id:
        raise ValueError('Une opposition sociale demande deux personnages distincts.')
    source = e._get_actor_by_id(state, source_id) or {}
    oid = 'op_' + uuid.uuid4().hex
    fr = e._is_french(state)
    reason = (f"{source.get('name', 'Un personnage')} tente de vous influencer. Lancez votre défense ou suspendez cette opposition. Le jet ne choisit pas vos paroles à votre place."
              if fr else f"{source.get('name', 'A character')} attempts to influence you. Roll your defense or suspend this contest. The roll does not choose your words for you.")
    profile = frame['defenseProfile']
    request = e._queue_roll_request(state, actor_id=defender_id,
        formula=profile['formula'], label='social_defense', reason=reason,
        stat=profile.get('stat', ''), skill=profile.get('skill', ''), difficulty='opposed',
        pending_action={'kind':'social_defense', 'oppositionId':oid}, source='human_social_defense')
    row = {'id':oid, 'sourceActorId':source_id, 'defenderActorId':defender_id,
           'sourceName':source.get('name', ''), 'defenderName':defender.get('name', ''),
           'requestId':request['id'], 'createdAt':e._utc_stamp(),
           'continuation':deepcopy(continuation)}
    pending(state).append(row)
    state['lastResolution'] = {'phase':'awaiting_defense', 'status':'pending',
        'actorId':source_id, 'roll':deepcopy(continuation['resolved_roll']),
        'trayEntry':deepcopy(continuation.get('tray_entry')), 'oppositionId':oid,
        'guidance':reason}
    notice = (f"Le jet de {row['sourceName']} est conservé. L’opposition attend la défense de {row['defenderName']} ; aucune conséquence n’est encore appliquée."
              if fr else f"{row['sourceName']}'s roll is saved. Waiting for {row['defenderName']}'s defense; no consequence has been applied.")
    e._append_history(state, e._history_event('gm', 'MJ' if fr else 'GM', notice,
        details={'messageClass':'opposition_pending'}, source='social_opposition'))
    e._touch_table_sync(state, kind='opposition_pending')
    return True


def finish(state, *, request, roll, entry):
    oid = request.get('pendingAction', {}).get('oppositionId')
    row = next((r for r in pending(state) if r['id'] == oid and r['requestId'] == request['id']), None)
    if row is None:
        raise ValueError('Cette opposition est déjà terminée ou suspendue.')
    # Removed only in this command's working state. A failed command is rolled back
    # by the authoritative command boundary; successful retries reuse its result.
    continuation = deepcopy(row['continuation'])
    pending(state).remove(row)
    return engine()._apply_action_resolution(state, **continuation,
        social_defense={'roll':deepcopy(roll), 'entry':deepcopy(entry)})


def cancel_for_actor(state, actor_id):
    rows = [r for r in pending(state) if actor_id in (r['sourceActorId'], r['defenderActorId'])]
    if not rows:
        return False
    e = engine()
    request_ids = {r['requestId'] for r in rows}
    requests = e._pending_roll_requests(state)
    requests[:] = [r for r in requests if r['id'] not in request_ids]
    pending(state)[:] = [r for r in pending(state) if r not in rows]
    state['lastResolution'] = {'phase':'opposition_cancelled', 'status':'cancelled', 'actorId':actor_id,
        'guidance':('Opposition suspendue sans conséquence. Les jets déjà lancés restent au journal.' if e._is_french(state)
                    else 'Contest suspended without consequences. Existing rolls remain in the log.')}
    e._append_history(state, e._history_event('gm', 'MJ' if e._is_french(state) else 'GM',
        state['lastResolution']['guidance'], source='social_opposition', details={'messageClass':'opposition_cancelled'}))
    e._touch_table_sync(state, kind='opposition_cancelled')
    return True


def public_view(state, actor_id):
    """No continuation, modifiers, posture, private objectives or provider prompts."""
    return [{k:deepcopy(row[k]) for k in ('id','sourceActorId','defenderActorId','sourceName','defenderName','requestId')}
            for row in pending(state) if actor_id in (row['sourceActorId'], row['defenderActorId'])]
