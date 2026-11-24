from pathlib import Path
p=Path('branch_demo/router.py');v=p.read_text();needle="        payload = body.model_dump()\n        payload['_explicitFields']"
replacement="""        payload = body.model_dump()
        # Only the authenticated, private beta bridge can provide this context.
        beta_context = getattr(request.state, 'beta_context', None)
        if isinstance(beta_context, dict) and beta_context.get('party'):
            from db.sessions import list_sessions
            for previous in reversed(list_sessions()):
                old_state = json.loads(previous.get('workspace_state') or '{}')
                if old_state.get('meta', {}).get('betaContext', {}).get('party') == beta_context['party']:
                    return {'sessionId': previous['id'], 'operatorCapability': issue_capability(previous['id'], role='operator')}
            payload['_betaContext'] = dict(beta_context)
        payload['_explicitFields']"""
assert needle in v; p.write_text(v.replace(needle,replacement,1))
p=Path('branch_demo/engine.py');v=p.read_text();needle="    _sessions_api().update_session_workspace_state(session['id'], json.dumps(state))\n    if staged_launch:"
assert needle in v;v=v.replace(needle,"    if config.get('_betaContext'):\n        state.setdefault('meta', {})['betaContext'] = deepcopy(config['_betaContext'])\n"+needle,1);p.write_text(v)
p=Path('beta/engine_app.py');v=p.read_text().replace('import os,json,secrets','import os,json,secrets,asyncio');v=v.replace("assert len(self.token)>=60, 'Invalid private bridge configuration'","assert len(self.token)>=60, 'Invalid private bridge configuration';self.bootstrap_lock=asyncio.Lock()")
v=v.replace("        return await self.inner(scope,receive,send)\napp=Guard", "        if scope.get('path')=='/api/play/bootstrap' and scope.get('method')=='POST':\n            async with self.bootstrap_lock:\n                return await self.inner(scope,receive,send)\n        return await self.inner(scope,receive,send)\napp=Guard");p.write_text(v)
p=Path('beta/app.py');v=p.read_text();start=v.index("    with s.db() as c:\n",v.index('def create_party'));end=v.index("@app.get('/api/beta/spaces/{space}/parties/{party}')",start)
v=v[:start]+'''    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');s.membership(c,u,space,True);sp=c.execute('SELECT * FROM spaces WHERE id=?',(space,)).fetchone()
        if sp['status']!='ready':raise HTTPException(409,'Espace en préparation; réessayez quand il sera disponible.')
        old=c.execute('SELECT * FROM parties WHERE space=? AND request_id=?',(space,b.requestId)).fetchone()
        if old:
            if old['native']:return {'id':old['id'],'status':old['status']}
            ident=old['id'];join=old['join_code']
        else:
            ident=s.uid();join=secrets.token_urlsafe(32)
            c.execute('INSERT INTO parties VALUES (?,?,?,?,?,?,?,?,?)',(ident,space,b.name,'','',join,'creating',u['id'],b.requestId))
            c.execute('INSERT INTO participants(party,user) VALUES (?,?)',(ident,u['id']))
            s.event(c,u['id'],'party_creation_reserved',space,ident)
    # The UUID and request key are durable before sending to the engine. A lost
    # response is recovered by the engine's canonical betaContext, not a new game.
    cfg={'campaignName':b.name,'humanPlayers':b.humanPlayers,'aiPlayers':0,'settingGenre':b.settingGenre,'scenarioMode':'generate','language':json.loads(u['preferences']).get('language','fr'),'gmMode':'human_gm','stagedLaunch':True,'asyncPreparationSpeed':'slow','setupVoteCategories':[],'embeddingPlan':{'enabled':False},'managerCode':secrets.token_urlsafe(32),'joinCode':join,'seed':time.time_ns()%10000000}
    result=checked(backend(space,'/api/play/bootstrap','POST',cfg,context={'account':u['id'],'space':space,'party':ident}))
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');s.membership(c,u,space,True)
        c.execute("UPDATE parties SET native=?,op=?,status='preparation' WHERE id=? AND native=''",(result['sessionId'],result['operatorCapability']['token'],ident));s.event(c,u['id'],'party_created',space,ident)
    return {'id':ident,'status':'preparation'}
''' +v[end:]
needle="        c.execute('INSERT INTO gm VALUES"
idx=v.index(needle);v=v[:idx]+"        p=c.execute('SELECT space FROM parties WHERE id=?',(party,)).fetchone();target=c.execute('SELECT * FROM users WHERE id=?',(b.user,)).fetchone()\n        if not p or not target:raise HTTPException(404,'Partie ou compte introuvable.')\n        s.membership(c,dict(target),p['space'])\n"+v[idx:];p.write_text(v)
p=Path('beta/portal.html');v=p.read_text().replace('requestId:crypto.randomUUID()','requestId:partyRequestId');v=v.replace("bind('party',async b=>", "const partyRequestId=crypto.randomUUID();bind('party',async b=>")
v=v.replace("${d.organize?'<button id=\"prepare\">", "${d.organize?`<p><a href=\"/costs?space=${sp}&party=${id}\">Coûts IA de la partie</a></p>`:''}${d.organize?'<button id=\"prepare\">")
p.write_text(v)
