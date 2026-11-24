"""Project command receipts without returning the canonical workspace to a seat."""
from copy import deepcopy


def public_own_roll(state, actor_id):
    own = next((r for r in reversed(state.get('diceTray', {}).get('history', []))
                if r.get('actorId') == actor_id and r.get('visibility') == 'public'), None)
    if not own:
        return None
    fields = ('id','requestId','actorId','actorName','formula','rolls','total','modifier','createdAt','label','visibility')
    result = {key:deepcopy(own[key]) for key in fields if key in own}
    resolution = state.get('lastResolution') or {}
    if own.get('requestId') and resolution.get('requestId') == own['requestId']:
        outcome = resolution.get('outcome')
        if outcome in {'success','failure','mishap','mixed success','strong success','critical success'}:
            result['outcome'] = outcome
    return result


def project_receipt(session_id, result, capability):
    if capability.role == 'operator':
        return result
    from branch_demo import engine as e
    state = result.get('state')
    if not isinstance(state, dict):
        state = e._load_session_state(session_id)
    allowed = ('sessionId','projectId','projectName','authority','request',
               'arbitrationDecision','playerIntent','clarification','answer','knowledge',
               'yielded','oppositionCancelled','autoEnabled','advanced','readingSeconds',
               'ability','status','guidance')
    receipt = {key:deepcopy(result[key]) for key in allowed if key in result}
    if 'state' in result:
        receipt['state'] = e._player_state_projection(state)
    # The roll receipt must carry the result of this committed state. A polling
    # refresh can still be in flight, so the browser cannot depend on it to show
    # the number the player just rolled. Only this seat's public dice qualify.
    own_roll = public_own_roll(state, capability.actor_id)
    if own_roll:
        receipt['view'] = {'lastOwnRoll': own_roll}
    if isinstance(receipt.get('request'), dict):
        keys = ('id','actorId','actorName','formula','label','visibility','reason','difficulty',
                'stat','skill','status','createdAt','source')
        receipt['request'] = {key:receipt['request'][key] for key in keys if key in receipt['request']}
    lobby = state.get('lobby', {})
    return e._redact_player_view_payload(receipt, secret_values=(
        str(lobby.get('managerCode') or ''), str(lobby.get('joinCode') or ''),
        *e._collect_actor_private_secret_values(state, viewer_actor_id=capability.actor_id)))
