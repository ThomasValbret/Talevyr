from pathlib import Path
p=Path('beta/app.py');v=p.read_text();start=v.index('def prepare(');end=v.index('def player_context',start)
v=v[:start]+'''def prepare(space:str,party:str,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    key=req.headers.get('X-Command-Id') or uuid.uuid4().hex
    with operation(u,p,key,'prepare',{},organize=True) as op:
        if op.cached:return op.cached
        result=checked(call_party(p,'/preparation/tick','POST',{'forceComplete':True},u=u));op.ack=True
        progress=result.get('asyncPreparation',{});safe={k:progress.get(k) for k in ['status','percent','completedTaskCount','totalTaskCount','guidance']};safe['operationId']=key
        phase=checked(call_party(p,'',u=u))['state']['lobby']['phase']
        status=p['status'] if p['status'] in ['pause','recruitment'] else ('playable' if phase=='in_play' else 'preparation')
        def finalize(c):
            c.execute('UPDATE parties SET status=? WHERE id=?',(status,party));s.event(c,u['id'],'preparation_requested',space,party)
        op.finish(safe,finalize)
    return safe

@app.post('/api/beta/spaces/{space}/parties/{party}/launch')
def launch(space:str,party:str,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True);key=req.headers.get('X-Command-Id') or uuid.uuid4().hex
    with operation(u,p,key,'launch',{},organize=True) as op:
        if op.cached:return op.cached
        checked(call_party(p,'/preparation/tick','POST',{'forceComplete':True},u=u));op.ack=True
        current=checked(call_party(p,'',u=u));checked(call_party(p,'/lobby/advance','POST',{'phase':'in_play','managerCode':current['state']['lobby']['managerCode']},u=u))
        def finalize(c):
            c.execute("UPDATE parties SET status='playable' WHERE id=?",(party,));s.event(c,u['id'],'party_opened',space,party)
        result={'status':'playable','operationId':key};op.finish(result,finalize)
    return result

class PartyState(Body):status:str
@app.patch('/api/beta/spaces/{space}/parties/{party}/status')
def party_status(space:str,party:str,b:PartyState,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    if b.status not in ['pause','recruitment']:raise HTTPException(422,'Utilisez le lancement pour ouvrir la partie.')
    with operation(u,p,req.headers.get('X-Command-Id') or uuid.uuid4().hex,'party-status',{'status':b.status},organize=True) as op:
        def finalize(c):
            c.execute('UPDATE parties SET status=? WHERE id=?',(b.status,party));s.event(c,u['id'],'party_status_changed',space,party,{'status':b.status})
        result={'status':b.status};op.finish(result,finalize)
    return result

''' +v[end:]
# Reject an obsolete own native explicitly; do not reveal another campaign.
needle="    prefix='api/play/sessions/'+p['native'];suffix=path[len(prefix):] if path.startswith(prefix+'/') else ''"
v=v.replace(needle,needle+"\n    if path.startswith('api/play/sessions/') and not suffix:\n        requested=path.split('/')[3]\n        with s.db() as c:old=c.execute('SELECT 1 FROM party_sources WHERE party=? AND native=?',(party,requested)).fetchone()\n        if old and requested!=p['native']:raise HTTPException(409,'Cette branche a été remplacée. Rechargez la partie; aucune commande redirigée.')")
v=v.replace("current=s.identity(req.cookies.get(COOKIE,''));s.party_access(current,p['space'],p['id'],play=True)", "current=s.identity(req.cookies.get(COOKIE,''));latest,_=s.party_access(current,p['space'],p['id'],play=True)\n                    if latest['native']!=p['native']:raise HTTPException(409,'Flux d’une ancienne branche.')")
# Audit rechecks the actual current grant after the delayed RPC, no withdrawn data returned.
v=v.replace("    return checked(backend(space,'/__beta/audit/'+p['native']))", """    data=checked(backend(space,'/__beta/audit/'+p['native']))
    with s.db() as c:
        fresh=s.current(c,u)
        if not fresh['super']:
            s.membership(c,u,space)
            if not c.execute('SELECT 1 FROM gm WHERE party=? AND user=? AND active=1',(party,u['id'])).fetchone():raise HTTPException(403,'Habilitation MJ retirée.')
        latest=c.execute('SELECT native FROM parties WHERE id=?',(party,)).fetchone()[0]
        if latest!=p['native']:raise HTTPException(409,'Audit de branche antérieure; sélectionner explicitement cet historique.')
    return data""")
p.write_text(v)
# The save button keeps its id while an outcome is unknown.
p=Path('beta/game_bridge.js');v=p.read_text().replace("const ctx=/*CONTEXT*/;", "const ctx=/*CONTEXT*/;let pendingSaveId=null;")
v=v.replace("JSON.stringify({commandId:crypto.randomUUID()})", "JSON.stringify({commandId:pendingSaveId||(pendingSaveId=crypto.randomUUID())})").replace("if(!r.ok)throw Error('Sauvegarde refusée');alert", "if(!r.ok)throw Error('Sauvegarde non confirmée. Réessayez avec ce bouton : son identifiant est conservé.');pendingSaveId=null;alert");p.write_text(v)
