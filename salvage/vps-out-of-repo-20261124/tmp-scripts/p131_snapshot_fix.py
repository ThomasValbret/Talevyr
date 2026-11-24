from pathlib import Path
p=Path('db/database.py');v=p.read_text().replace('        CREATE TABLE IF NOT EXISTS memory_collections (', '''        CREATE TABLE IF NOT EXISTS session_checkpoints (
            id TEXT PRIMARY KEY, project_id TEXT NOT NULL, state_json TEXT NOT NULL,
            sha256 TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS memory_collections (''');p.write_text(v)
p=Path('branch_demo/engine.py');v=p.read_text();start=v.index('def load_game_slot(');end=v.index('\n\ndef get_game_asset_library',start)
old=v[start:end];old=old.replace("def load_game_slot(session_id: str, *, slot_name: str = '', target_session_id: str = '')", "@session_guard\ndef load_game_slot(session_id: str, *, slot_name: str = '', target_session_id: str = '', resume_key: str = '')")
old=old.replace("    return get_game_session(str(selected.get('sessionId') or ''))",'''    checkpoint_id=str(selected.get('sessionId') or '')
    receipt={'source':session_id,'checkpoint':checkpoint_id,'key':resume_key} if resume_key else None
    if receipt:
        for prior in _sessions_api().list_sessions():
            prior_state=json.loads(prior.get('workspace_state') or '{}')
            if isinstance(prior_state,dict) and prior_state.get('meta',{}).get('resumeRequest')==receipt:
                return get_game_session(prior['id'])
    from db.database import get_db
    connection=get_db()
    try:checkpoint=connection.execute('SELECT * FROM session_checkpoints WHERE id=?',(checkpoint_id,)).fetchone()
    finally:connection.close()
    if checkpoint:
        if hashlib.sha256(checkpoint['state_json'].encode()).hexdigest()!=checkpoint['sha256']:
            raise ValueError('Le point de sauvegarde ne correspond plus à son empreinte; reprise refusée.')
        state=json.loads(checkpoint['state_json']);notice='stable_checkpoint'
    else:
        # Old slots may already have been played. Their unknown T0 is not invented.
        available=_sessions_api().get_session(checkpoint_id)
        if not available:raise KeyError(checkpoint_id)
        state=json.loads(available['workspace_state']);notice='legacy_available_state_only'
    state['memoryProjectId']=fork_project_memory(memory_scope(state))
    state.setdefault('meta',{})['resumedFromCheckpoint']=checkpoint_id
    if receipt:state['meta']['resumeRequest']=receipt
    resumed=_sessions_api().create_session(bundle['projectId'],json.dumps(state))
    state['sessionId']=resumed['id']
    _sessions_api().update_session_workspace_state(resumed['id'],json.dumps(state))
    result=get_game_session(resumed['id']);result['checkpointNotice']=notice
    return result''')
v=v[:start]+old+v[end:]
needle="    _sessions_api().update_session_workspace_state(new_session['id'], json.dumps(state))\n    branch_bundle ="
replacement="""    _sessions_api().update_session_workspace_state(new_session['id'], json.dumps(state))
    # Immutable payload/memory lineage is distinct from any playable session.
    immutable=deepcopy(state)
    immutable['memoryProjectId']=fork_project_memory(memory_scope(state))
    snapshot=json.dumps(immutable,ensure_ascii=False,sort_keys=True)
    from db.database import get_db
    connection=get_db()
    try:
        connection.execute('INSERT INTO session_checkpoints(id,project_id,state_json,sha256) VALUES (?,?,?,?)',(new_session['id'],bundle['projectId'],snapshot,hashlib.sha256(snapshot.encode()).hexdigest()))
        connection.commit()
    finally:connection.close()
    branch_bundle ="""
assert needle in v;v=v.replace(needle,replacement,1);p.write_text(v)
p=Path('branch_demo/router.py');v=p.read_text().replace("class PlayLoadSlotRequest(BaseModel):\n    slotName: str = ''\n    sessionId: str = ''", "class PlayLoadSlotRequest(BaseModel):\n    slotName: str = ''\n    sessionId: str = ''\n    resumeKey: str = Field(default='',max_length=160)")
v=v.replace("target_session_id=body.sessionId.strip())", "target_session_id=body.sessionId.strip(), resume_key=body.resumeKey.strip())",1)
# Trusted stable account binding for beta seat receipts, never a browser-supplied field.
v=v.replace("def api_play_session_lobby_join(session_id: str, body: LobbyJoinRequest):", "def api_play_session_lobby_join(session_id: str, body: LobbyJoinRequest, request: Request):")
v=v.replace("actor_id=body.actorId.strip(), bio=body.bio)","actor_id=body.actorId.strip(), bio=body.bio, account_id=(getattr(request.state,'beta_context',None) or {}).get('account',''))",1);p.write_text(v)
p=Path('branch_demo/engine.py');v=p.read_text();v=v.replace("def join_table_seat(session_id: str, *, seat_id: str, display_name: str, actor_id: str = '', role: str = 'player')", "def join_table_seat(session_id: str, *, seat_id: str, display_name: str, actor_id: str = '', role: str = 'player', account_id: str = '')")
needle="    entry = {'seatId': seat_id or f'seat_{len(claims) + 1}'"
idx=v.index(needle);end=v.index('\n',idx);v=v[:end]+"\n    if account_id:entry['betaAccount']=account_id"+v[end:]
v=v.replace("def join_lobby_player(session_id: str, *, seat_name: str, password: str = '', actor_id: str = '', bio: str = '')", "def join_lobby_player(session_id: str, *, seat_name: str, password: str = '', actor_id: str = '', bio: str = '', account_id: str = '')")
needle="    display_name = seat_name.strip() or 'Seat'\n    seat_id = _next_available_seat_id"
replacement="""    if account_id:
        prior=next((claim for claim in state.get('tableSync',{}).get('seatClaims',[]) if claim.get('betaAccount')==account_id),None)
        if prior:
            result=get_lobby_state(session_id,public=True)
            result.update(joinedSeatId=prior['seatId'],joinedActorId=prior['actorId'])
            return result
    display_name = seat_name.strip() or 'Seat'
    seat_id = _next_available_seat_id"""
assert needle in v;v=v.replace(needle,replacement,1)
v=v.replace("display_name=display_name, actor_id=actor_id, role='player')", "display_name=display_name, actor_id=actor_id, role='player', account_id=account_id)",1);p.write_text(v)
p=Path('beta/engine_app.py');v=p.read_text().replace("if not claim:raise HTTPException", "if claim and claim.get('betaAccount') and claim['betaAccount']!=b.get('account'):raise HTTPException(403,'Association de compte différente.')\n    if not claim:raise HTTPException");p.write_text(v)
