from pathlib import Path
p=Path('beta/app.py');v=p.read_text().replace('from beta import store as s','from beta import store as s\nfrom beta.operations import operation')
start=v.index('def player_context(');end=v.index('PLAYER_GET=',start)
v=v[:start]+'''def player_context(u,space,party,expected_native=None):
    p,m=s.party_access(u,space,party,play=True)
    if expected_native is not None and p['native']!=expected_native:raise HTTPException(409,'Branche remplacée; rechargez votre partie.')
    with s.db() as c:
        waiting=c.execute('SELECT status FROM participant_state WHERE party=? AND user=?',(party,u['id'])).fetchone()
    if waiting and waiting[0]=='awaiting_assignment':raise HTTPException(409,'Votre personnage n’est pas attesté dans cette sauvegarde. Réassociation explicite requise auprès du gestionnaire; aucun autre personnage attribué.')
    if m['cap']:return p,m
    key='join:'+u['id']+':'+p['native']
    with operation(u,p,key,'join',{'user':u['id']},play=True) as op:
        if op.cached:return p,op.cached
        if m['seat']:
            result=checked(backend(space,'/__beta/capability','POST',{'session':p['native'],'seat':m['seat'],'actor':m['actor'],'account':u['id']}));seat=m['seat'];actor=m['actor'];cap=result['token']
        else:
            result=checked(call_party(p,'/lobby/join','POST',{'seatName':u['name'],'password':p['join_code']},u=u));seat=result['joinedSeatId'];actor=result['joinedActorId'];cap=result['playerCapability']['token']
        op.ack=True;value={'seat':seat,'actor':actor,'cap':cap}
        def finalize(c):c.execute('UPDATE participants SET seat=?,actor=?,cap=? WHERE party=? AND user=?',(seat,actor,cap,party,u['id']))
        op.finish(value,finalize)
    return p,value

def guarded_engine_call(u,p,suffix,method,body,cap,headers,organize):
    key=headers.get('X-Command-Id') or uuid.uuid4().hex
    with operation(u,p,key,'engine:'+suffix.split('?')[0],{'body':body,'path':suffix},organize=organize,play=not organize) as op:
        if op.cached is not None:return op.cached
        with s.db() as c:current=op.check(c)
        if current['status'] in ['pause','recruitment']:raise HTTPException(409,'Partie en pause ou recrutement.')
        result=checked(call_party(p,suffix,method,body,cap=cap,headers=headers,u=u));op.ack=True
        def finalize(c):
            if suffix=='/ai-cost-sharing':
                c.execute('INSERT INTO party_policy VALUES (?,?) ON CONFLICT(party) DO UPDATE SET cost_sharing=excluded.cost_sharing',(p['id'],int(result.get('sharingEnabled',False))))
                s.event(c,u['id'],'cost_sharing_changed',p['space'],p['id'],{'enabled':bool(result.get('sharingEnabled',False))})
        op.finish(result,finalize)
        return result
''' +v[end:]
v=v.replace('run_in_threadpool(player_context,u,space,party)',"run_in_threadpool(player_context,u,space,party,p['native'])")
v=v.replace("if req.method!='GET':s.throttle('game-write:'+u['id'],60,60)","if req.method!='GET':await run_in_threadpool(s.throttle,'game-write:'+u['id'],60,60)")
old="""        response=await run_in_threadpool(call_party,p,suffix+('?' + urlencode(query) if query else ''),req.method,body,cap=p['op'] if organization else m['cap'],headers=headers,u=u)
        data=checked(response)"""
new="""        target=suffix+('?' + urlencode(query) if query else '')
        if req.method!='GET':data=await run_in_threadpool(guarded_engine_call,u,p,target,req.method,body,p['op'] if organization else m['cap'],headers,organization)
        else:
            response=await run_in_threadpool(call_party,p,target,req.method,body,cap=m['cap'],headers=headers,u=u);data=checked(response)
            latest,_=s.party_access(u,space,party,play=True)
            if latest['native']!=p['native']:raise HTTPException(409,'Réponse d’une ancienne branche écartée. Rechargez la partie.')"""
assert old in v;v=v.replace(old,new)
start=v.index("        if suffix=='/ai-cost-sharing' and req.method=='PATCH':",v.index('async def proxy'));end=v.index('        from branch_demo.regie import clean',start);v=v[:start]+v[end:]
start=v.index("    with s.db() as c:\n",v.index('def save(space:'));end=v.index('class GM(',start)
v=v[:start]+'''    with operation(u,p,b.commandId,'save',{},play=True) as op:
        if op.cached:return op.cached
        with s.db() as c:
            old=c.execute('SELECT * FROM saves WHERE id=?',(ident,)).fetchone()
            if old:
                result={'id':ident,'slot':old['slot']};op.finish(result);return result
        if not op.plan:
            current=checked(call_party(p,'',u=u));rev=current['authority']['revision']
            with s.db() as c:bindings=[dict(row) for row in c.execute("SELECT user,seat,actor FROM participants WHERE party=? AND seat!='' AND active=1",(party,))]
            op.prepare({'revision':rev,'slot':'beta-'+ident,'bindings':bindings})
        slot=op.plan['slot'];result=checked(call_party(p,'/save','POST',{'slotName':slot},headers={'X-Command-Id':b.commandId,'X-Expected-Revision':str(op.plan['revision'])},u=u));op.ack=True
        def finalize(c):
            c.execute('INSERT INTO saves VALUES (?,?,?,?,?)',(ident,party,result['sessionId'],slot,time.time()))
            c.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)',(party,p['native']))
            c.executemany('INSERT INTO save_bindings VALUES (?,?,?,?)',[(ident,x['user'],x['seat'],x['actor']) for x in op.plan['bindings']])
            s.event(c,u['id'],'game_saved',space,party)
        receipt={'id':ident,'slot':slot};op.finish(receipt,finalize)
    return receipt
@app.post('/api/beta/spaces/{space}/parties/{party}/restore')
def restore(space:str,party:str,b:Restore,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    with operation(u,p,b.commandId,'restore',{'saveId':b.saveId},organize=True) as op:
        if op.cached:return op.cached
        if not op.plan:
            with s.db() as c:saved=c.execute('SELECT * FROM saves WHERE id=? AND party=?',(b.saveId,party)).fetchone()
            if not saved:raise HTTPException(404,'Sauvegarde introuvable.')
            op.prepare({'slot':saved['slot'],'checkpoint':saved['native']})
        result=checked(call_party(p,'/load-slot','POST',{'slotName':op.plan['slot'],'sessionId':op.plan['checkpoint'],'resumeKey':b.commandId},u=u));op.ack=True
        oldop=checked(backend(space,'/__beta/operator','POST',{'session':result['sessionId']}))
        def finalize(c):
            c.executemany('INSERT OR IGNORE INTO party_sources VALUES (?,?)',[(party,p['native']),(party,result['sessionId'])])
            c.execute('UPDATE parties SET native=?,op=? WHERE id=?',(result['sessionId'],oldop['token'],party))
            bindings={row['user']:row for row in c.execute('SELECT * FROM save_bindings WHERE save=?',(b.saveId,))}
            for participant in c.execute('SELECT user FROM participants WHERE party=?',(party,)).fetchall():
                binding=bindings.get(participant['user']);status='ready' if binding else 'awaiting_assignment'
                c.execute("UPDATE participants SET seat=?,actor=?,cap='' WHERE party=? AND user=?",(binding['seat'] if binding else '',binding['actor'] if binding else '',party,participant['user']))
                c.execute('INSERT INTO participant_state VALUES (?,?,?) ON CONFLICT(party,user) DO UPDATE SET status=excluded.status',(party,participant['user'],status))
            s.event(c,u['id'],'fiction_restored',space,party,{'source':op.plan['checkpoint'],'native':result['sessionId']})
        receipt={'restored':True,'native':result['sessionId'],'checkpointNotice':result.get('checkpointNotice'),'participants':'Les personnages absents du point sauvegardé restent en attente de réassociation.'};op.finish(receipt,finalize)
    return receipt
@app.get('/api/beta/spaces/{space}/parties/{party}/operations')
def operation_status(space:str,party:str,req:Request):
    u=user(req);s.party_access(u,space,party)
    with s.db() as c:return {'operations':[dict(row) for row in c.execute('SELECT command,kind,native,status,error FROM party_operations WHERE party=? AND user=? ORDER BY rowid DESC LIMIT 30',(party,u['id']))]}
''' +v[end:]
# Expose explicit membership suspension separately from revocation.
v=v.replace('SELECT u.id,u.name,m.role,m.active FROM memberships', "SELECT u.id,u.name,m.role,m.active,coalesce(ms.status,CASE WHEN m.active THEN 'active' ELSE 'revoked' END) AS access_state FROM memberships")
v=v.replace('m JOIN users u ON u.id=m.user WHERE m.space=?', 'm JOIN users u ON u.id=m.user LEFT JOIN membership_state ms ON ms.space=m.space AND ms.user=m.user WHERE m.space=?')
p.write_text(v)
p=Path('beta/operations.py');v=p.read_text().replace('self.prior_uncertain=False','self.prior_uncertain=False;self.ack=False').replace("            old=c.execute('SELECT * FROM party_operations", "            self.check(c)\n            old=c.execute('SELECT * FROM party_operations").replace("and not op.prior_uncertain", "and not op.prior_uncertain and not op.ack");p.write_text(v)
