"""Read-only native command metadata for the private root reconciliation probe.
No engine getters, lease recovery, state normalization, results or capabilities.
The route wraps this function in engine.session_guard.
"""
from db.database import get_db


def command_status_snapshot(session_id, command_id):
    connection = get_db()
    try:
        connection.execute('PRAGMA query_only=ON')
        session = connection.execute('SELECT active_command_id FROM sessions WHERE id=?', (session_id,)).fetchone()
        if session is None:
            raise KeyError('Session introuvable')
        running = connection.execute("SELECT count(*) FROM session_commands WHERE session_id=? AND status='running'", (session_id,)).fetchone()[0]
        command = connection.execute('SELECT status FROM session_commands WHERE session_id=? AND command_id=?', (session_id, command_id)).fetchone()
        return {'session': session_id, 'hasActiveCommand': bool(session['active_command_id'] or running),
                'commandStatus': str(command['status']) if command else 'not_recorded'}
    finally:
        connection.close()


def contribution_receipt_snapshot(session_id, command_id, actor_id, capability_token):
    """Read an existing receipt without lease recovery, replay, or last-used write."""
    import json
    from branch_demo.session_authority import _token_hash, AuthorityForbidden
    connection=get_db()
    try:
        connection.execute('PRAGMA query_only=ON')
        cap=connection.execute('SELECT * FROM session_capabilities WHERE session_id=? AND token_hash=?',(session_id,_token_hash(capability_token))).fetchone()
        session=connection.execute('SELECT workspace_state,active_command_id FROM sessions WHERE id=?',(session_id,)).fetchone()
        if session is None:raise KeyError('Session introuvable')
        if not cap or cap['revoked'] or cap['role']!='player' or 'command:action' not in json.loads(cap['scopes_json']):raise AuthorityForbidden('Capacité joueur requise')
        state=json.loads(session['workspace_state']);claim=next((r for r in (state.get('tableSync') or {}).get('seatClaims',[]) if r.get('seatId')==cap['seat_id']),None)
        if not claim or claim.get('actorId')!=actor_id or cap['actor_id'] not in ('',actor_id):raise AuthorityForbidden('Personnage différent')
        row=connection.execute('SELECT * FROM session_commands WHERE session_id=? AND command_id=?',(session_id,command_id)).fetchone()
        if row and row['capability_id']!=cap['id']:raise AuthorityForbidden('Commande d’une autre capacité')
        result={'commandStatus':row['status'] if row else 'not_recorded','hasActiveCommand':bool(session['active_command_id'])}
        if row:
            result.update(expectedRevision=row['expected_revision'],resultingRevision=row['resulting_revision'])
            if row['status']=='completed':
                from branch_demo.session_authority import Capability
                from branch_demo.player_commands import project_receipt
                capability=Capability(cap['id'],session_id,cap['role'],cap['seat_id'],actor_id,tuple(json.loads(cap['scopes_json'])))
                captured=json.loads(row['result_json'] or '{}')
                # Do not load today's fictional state to project an old receipt.
                # Use its captured after-state, or its before-state ONLY as a
                # redaction base when the handler returned a standalone answer.
                has_state=isinstance(captured.get('state'),dict)
                source=captured.get('state') if has_state else json.loads(row['before_workspace_state'] or '{}')
                projected=project_receipt(session_id,{**captured,'state':source},capability)
                if not has_state:
                    projected.pop('state',None);projected.pop('view',None)
                result['result']=projected
        return result
    finally:connection.close()


def contribution_context_snapshot(session_id, actor_id, kind, payload):
    """Current revision/eligibility from a read-only canonical snapshot.

    Pure engine helpers may normalize the local copy; nothing is persisted.
    The caller holds the existing party exclusion before preparing an envelope.
    """
    import json
    from branch_demo import engine
    from beta.contribution_context import dependencies_from_projection
    connection=get_db()
    try:
        connection.execute('PRAGMA query_only=ON')
        row=connection.execute('SELECT workspace_state,revision FROM sessions WHERE id=?',(session_id,)).fetchone()
        if row is None:raise KeyError('Session introuvable')
        state=json.loads(row['workspace_state'])
    finally:connection.close()
    actor=engine._get_actor_by_id(state,actor_id)
    if not actor or actor.get('type')!='human':raise ValueError('Personnage humain introuvable')
    if kind not in ('scene','private_question'):raise ValueError('Type de contribution non disponible')
    dependencies=dependencies_from_projection({'state':state},actor_id,payload,kind)
    reason='';code='ready'
    if kind=='scene':
        scene=state.get('scene') or {};turn=engine._runtime_turn_state(state)
        if scene.get('status','active')!='active':code,reason='scene_closed','La scène n’est pas ouverte; une intervention de la table est nécessaire.'
        elif engine._pending_roll_requests_for_turn_loop(state):code,reason='human_roll','Un jet demandé attend son déclenchement humain dans le panneau Dés.'
        elif (state.get('clarificationRuntime') or {}).get('pending'):code,reason='clarification','Une clarification doit être traitée avant la prochaine intention.'
        elif engine._reaction_window_from_turn_state(turn).get('open'):code,reason='reaction','Une réaction ou un passage est nécessaire avant la prochaine intention.'
        elif engine._scene_flow_mode(scene)!='free':
            active=str(turn.get('activeActorId') or scene.get('activeActorId') or '')
            if active!=actor_id:code,reason='initiative','La contribution est reçue; le personnage attend son initiative.'
    return {'revision':int(row['revision'] or 0),'dependencies':dependencies,'eligible':not reason,'reason':reason,'code':code}
